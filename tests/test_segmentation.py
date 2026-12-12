
from sqlrag.enrichment.identifier_segmenter import (
    build_vocabulary,
    segment_identifier,
)

database_identifiers = [
    "CUST_ORD_AMT",
    "CUSTOMER_ACCOUNT_ID",
    "ORDER_AMOUNT",
    "FINANCIAL_PROFILE",
    "TRANSACTION_DATE",
    "USD",
]

vocabulary = build_vocabulary(database_identifiers)

test_identifiers = [
    "CUSTORDAMT_USD",
    "CUSTOMERACCOUNTID",
    "ORDER2025AMOUNT",
    "VW_CUSTOMER_FINANCIAL_PROFILE",
    "TRANSACTIONDATE",
    "UNKNOWNXYZ",
]

for identifier in test_identifiers:
    result = segment_identifier(identifier, vocabulary)
    print(identifier, "->", result)
