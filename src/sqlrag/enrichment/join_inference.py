from sqlrag.enrichment.abbrevation_miner import tokenize
from sqlrag.enrichment.identifier_segmenter import discover_abbreviation_candidates
from sqlrag.sources.base import ForeignKeyMeta, ObjectMeta


def singular(word: str) -> str:
    """Very simple English singular: customers -> customer, categories -> category."""
    word = word.lower()

    if word.endswith("ies") and len(word) > 3:
        return word[:-3] + "y"

    if word.endswith("s") and not word.endswith("ss") and len(word) > 1:
        return word[:-1]

    return word


def build_abbreviation_map(objects: list[ObjectMeta]) -> dict[str, str]:
    """
    Learn abbreviations (CUST -> CUSTOMER) from the column names themselves.

    Only candidates with real evidence (parallel identifiers such as
    CUST_ID / CUSTOMER_ID) are kept, and an abbreviation that could mean
    two different words is dropped. Precision matters more than coverage.
    """
    identifiers = [
        column.name
        for obj in objects
        for column in obj.columns
    ]

    candidates = discover_abbreviation_candidates(identifiers)

    meanings = {}
    for (short, long), info in candidates.items():
        if info["alignment_evidence"] >= 1:
            meanings.setdefault(short, set()).add(long)

    return {
        short: next(iter(longs))
        for short, longs in meanings.items()
        if len(longs) == 1
    }


def normalize_name(name: str, abbreviations: dict[str, str]) -> str:
    """
    cust_id, custId, CUSTOMER_ID  ->  customer_id
    Splits the name, expands known abbreviations, joins with underscores.
    """
    tokens = tokenize(name)
    expanded = [abbreviations.get(token, token) for token in tokens]
    return "_".join(expanded).lower()


def build_target_lookup(
    objects: list[ObjectMeta],
    abbreviations: dict[str, str],
) -> dict:
    """
    Map (schema, normalized_column_name) -> table that column probably points to.

    Rules:
      1. A table whose single primary key is customer_id can be pointed
         to by any column that normalizes to customer_id.
      2. A table whose single primary key is just "id" can be pointed to
         by <singular table name>_id  (customers.id <- customer_id).
    """
    lookup = {}

    for obj in objects:
        if obj.object_type != "TABLE" or len(obj.primary_key) != 1:
            continue

        pk = obj.primary_key[0]          # keep original case: camelCase matters

        if pk.lower() == "id":
            raw_key = singular(obj.name) + "_id"
        else:
            raw_key = pk

        key = (obj.schema, normalize_name(raw_key, abbreviations))

        # If two tables claim the same key, it is ambiguous: use neither.
        if key in lookup and lookup[key] is not obj:
            lookup[key] = None
        else:
            lookup[key] = obj

    return lookup


def infer_joins(objects: list[ObjectMeta], use_abbreviations: bool = True) -> int:
    """
    Add foreign keys (marked inferred=True) for columns whose names
    match another table's primary key. Returns how many were added.
    """
    abbreviations = build_abbreviation_map(objects) if use_abbreviations else {}
    lookup = build_target_lookup(objects, abbreviations)
    added = 0

    for obj in objects:
        if obj.object_type != "TABLE":
            continue

        declared = {c.lower() for fk in obj.foreign_keys for c in fk.columns}
        own_pk = {c.lower() for c in obj.primary_key}

        for column in obj.columns:
            name = column.name.lower()
            # Normalize the ORIGINAL name so camelCase (productId) still splits.
            target = lookup.get(
                (obj.schema, normalize_name(column.name, abbreviations))
            )

            if target is None:                 # no match, or ambiguous
                continue
            if target.fqn == obj.fqn:          # a table's own key
                continue
            if name in declared or name in own_pk:
                continue

            obj.foreign_keys.append(
                ForeignKeyMeta(
                    columns=[column.name],
                    ref_fqn=target.fqn,
                    ref_columns=list(target.primary_key),
                    inferred=True,
                )
            )
            added += 1

    return added