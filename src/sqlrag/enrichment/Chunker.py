import hashlib
import re
from dataclasses import dataclass, field

from sqlrag.enrichment.abbrevation_miner import tokenize
from sqlrag.enrichment.generic_glossary import GENERIC_GLOSSARY
from sqlrag.sources.base import ColumnMeta, ObjectMeta

MAX_CHUNK_TOKENS = 200


@dataclass
class Chunk:
    chunk_id: str
    level: str                      # "parent" or "child"
    text: str
    metadata: dict = field(default_factory=dict)


# ----------------------------------------------------------------------
# Small helpers
# ----------------------------------------------------------------------
def estimate_tokens(text: str) -> int:
    """
    Rough token count: every word and every punctuation mark counts as one.
    Real embedding tokenizers split words further, so this is a floor.
    """
    return len(re.findall(r"\w+|[^\w\s]", text))


def type_family(data_type: str) -> str:
    """INTEGER, BIGINT -> 'integer'.  VARCHAR(50) -> 'text'.  etc."""
    t = data_type.upper()

    if any(k in t for k in ("INT", "SERIAL")):
        return "integer"
    if any(k in t for k in ("CHAR", "TEXT", "CLOB", "STRING", "UUID")):
        return "text"
    if any(k in t for k in ("DEC", "NUM", "REAL", "FLOAT", "DOUBLE", "MONEY")):
        return "numeric"
    if any(k in t for k in ("TIME", "DATE")):
        return "datetime"
    if "BOOL" in t:
        return "boolean"
    return "other"


def humanize(name: str, abbreviations: dict[str, str]) -> str:
    """
    cust_ord_amt -> 'customer order amount'
    Uses mined abbreviations first, then the generic glossary.
    Whole tokens only, so ID never matches inside PAID.
    """
    words = []

    for token in tokenize(name):
        if token in abbreviations:
            words.append(abbreviations[token].lower())
        elif token in GENERIC_GLOSSARY:
            words.append(GENERIC_GLOSSARY[token].replace("_", " "))
        else:
            words.append(token.lower())

    return " ".join(words)


def plain(name: str) -> str:
    """The name split into lowercase words, with nothing expanded."""
    return " ".join(token.lower() for token in tokenize(name))


def content_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


# ----------------------------------------------------------------------
# The chunker
# ----------------------------------------------------------------------
class Chunker:
    def __init__(self, abbreviations: dict[str, str] | None = None,
                 max_tokens: int = MAX_CHUNK_TOKENS):
        self.abbreviations = abbreviations or {}
        self.max_tokens = max_tokens

    def chunk(self, obj: ObjectMeta) -> list[Chunk]:
        """One parent chunk, then one child chunk per column."""
        chunks = [self._parent_chunk(obj)]
        chunks.extend(self._child_chunks(obj))
        return chunks

    # ---- parent ------------------------------------------------------
    def _parent_chunk(self, obj: ObjectMeta) -> Chunk:
        lines = [f"{obj.object_type.title()}: {obj.fqn}"]

        if obj.comment:
            lines.append("Description: " + obj.comment)

        if obj.sources:
            lines.append("Upstream: " + ", ".join(obj.sources))

        if obj.primary_key:
            lines.append("Primary key: " + ", ".join(obj.primary_key))

        for fk in obj.foreign_keys:
            tag = " (inferred)" if fk.inferred else ""
            lines.append(
                "Joins: " + ", ".join(fk.columns)
                + " -> " + fk.ref_fqn
                + "(" + ", ".join(fk.ref_columns) + ")" + tag
            )

        if obj.indexes:
            parts = [
                ix.name + "(" + ", ".join(ix.columns) + ")"
                + (" unique" if ix.unique else "")
                for ix in obj.indexes
            ]
            lines.append("Indexes: " + "; ".join(parts))

        # Column names go LAST: if we run out of room, they are cut first.
        lines.append(self._columns_line(obj, lines))

        text = "\n".join(line for line in lines if line)

        metadata = {
            "level": "parent",
            "fqn": obj.fqn,
            "fqn_key": obj.fqn.upper(),
            "object_type": obj.object_type,
            "primary_key": ",".join(obj.primary_key),
            "fk_targets": ",".join(sorted({fk.ref_fqn.upper() for fk in obj.foreign_keys})),
            "col_keys": ",".join(c.name.upper() for c in obj.columns),
            "content_hash": content_hash(text),
        }
        return Chunk(chunk_id=obj.fqn, level="parent", text=text, metadata=metadata)

    def _columns_line(self, obj: ObjectMeta, lines_so_far: list[str]) -> str:
        """Add column names one by one until the token budget is used up."""
        used = estimate_tokens("\n".join(lines_so_far))
        reserve = 4          # room for the ", ..." marker added when we cut
        names = []

        for column in obj.columns:
            candidate = "Columns: " + ", ".join(names + [column.name])
            if used + estimate_tokens(candidate) > self.max_tokens - reserve:
                names.append("...")
                break
            names.append(column.name)

        return "Columns: " + ", ".join(names) if names else ""

    # ---- children ----------------------------------------------------
    def _child_chunks(self, obj: ObjectMeta) -> list[Chunk]:
        # Work these out once per table, not once per column.
        pk = {c.upper() for c in obj.primary_key}
        fk_cols = {c.upper() for fk in obj.foreign_keys for c in fk.columns}
        ix_cols = {c.upper() for ix in obj.indexes for c in ix.columns}

        children = []

        for column in obj.columns:
            flags = []
            key = column.name.upper()
            if key in pk:
                flags.append("PK")
            if key in fk_cols:
                flags.append("FK")
            if key in ix_cols:
                flags.append("indexed")

            # Contextual header: a column chunk always says which table it is in.
            header = f"Column of {obj.object_type.lower()} {obj.fqn}"
            text = header + "\n" + self._column_line(column, flags)
            text = self._truncate(text)

            children.append(Chunk(
                chunk_id=f"{obj.fqn}#{column.name}",
                level="child",
                text=text,
                metadata={
                    "level": "child",
                    "fqn": obj.fqn,
                    "fqn_key": obj.fqn.upper(),
                    "parent_id": obj.fqn,
                    "column": column.name,
                    "content_hash": content_hash(text),
                },
            ))

        return children

    def _column_line(self, column: ColumnMeta, flags: list[str]) -> str:
        meaning = humanize(column.name, self.abbreviations)
        shown = f"{column.name} ({meaning})" if meaning != plain(column.name) else column.name

        nullability = "nullable" if column.nullable else "not null"
        tags = ", ".join([type_family(column.data_type), nullability] + flags)

        line = f"- {shown}: {column.data_type} [{tags}]"
        if column.comment:
            line += " - " + column.comment
        return line

    def _truncate(self, text: str) -> str:
        """Safety net: cut words from the end until the chunk fits."""
        words = text.split(" ")
        while estimate_tokens(" ".join(words)) > self.max_tokens and len(words) > 1:
            words.pop()
        return " ".join(words)