from sqlrag.enrichment.abbrevation_miner import tokenize
from sqlrag.enrichment.identifier_segmenter import discover_abbreviation_candidates

identifiers = [
    "CUST_ORD_AMT",
    "customerAccountId",
    "customer_account_id",
    "ORDER2025AMOUNT",
    "CUSTORDAMT_USD",
]

for identifier in identifiers:
    print(identifier, "->", tokenize(identifier))


candidates = discover_abbreviation_candidates(identifiers)

for candidate in candidates.values():
    print(candidate)    