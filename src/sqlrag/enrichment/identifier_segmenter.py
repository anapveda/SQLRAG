from collections import defaultdict
from functools import lru_cache

from sqlrag.enrichment.abbrevation_miner import tokenize

#could short plausibly be an abbreviation of long, and which kind?
def abbreviation_kind(short: str, long: str) -> str | None:
    """Return 'prefix', 'skeleton', or None."""
    if (
        len(short) < 3
        or len(short) >= len(long)
        or not short.isalpha()
        or not long.isalpha()
        or short[0] != long[0]          # anchor on the first letter
    ):
        return None

    if long.startswith(short):
        return "prefix"

    # Vowel-dropped style (AMT -> AMOUNT, QTY -> QUANTITY).
    if is_subsequence(short, long) and len(short) / len(long) >= 0.4:
        return "skeleton"

    return None


def is_concatenation(token: str, known: set[str], min_piece: int = 3) -> bool:
    """True if token is built from 2+ other known tokens (e.g. CUSTORDAMT)."""
    #A list comprehension that builds the allowed building blocks: known tokens 
    # at least 3 letters long, excluding the token itself 
    # (otherwise every word would be "made of" itself).
    pieces = [w for w in known if len(w) >= min_piece and w != token]
# When checking CUSTORDAMT:

# ID is dropped because it has only 2 letters. Tiny pieces would match almost anything (ID + ER...) and create false matches.
# CUSTORDAMT itself is dropped. Otherwise the token would always be "made of" itself and everything would look like a concatenation.

# Result: CUST, ORD, AMT, CUSTOMER, ACCOUNT, ORDER, AMOUNT, USD
    @lru_cache(maxsize=None)
    def min_parts(pos: int):
        if pos == len(token):
            return 0
        best = None
        for w in pieces:
            if token.startswith(w, pos):
                rest = min_parts(pos + len(w))
                if rest is not None and (best is None or rest + 1 < best):
                    best = rest + 1
        return best

    parts = min_parts(0)
    return parts is not None and parts >= 2


def discover_abbreviation_candidates(identifiers: list[str]) -> dict:
    # Collapse identifiers with identical token sequences
    # (customerAccountId == customer_account_id).

#  A = ('CUST', 'ORD', 'AMT')
# B = ('CUSTOMER', 'ACCOUNT', 'ID')          ← customerAccountId and customer_account_id merged
# C = ('ORDER', '2025', 'AMOUNT')
# D = ('CUSTORDAMT', 'USD')
# E = ('CUSTOMER', 'ORDER', 'AMOUNT')
    unique = {
        tuple(t.upper() for t in tokenize(i))
        for i in identifiers
    }
# CUST        : {A}
# ORD         : {A}
# AMT         : {A}
# CUSTOMER    : {B, E}      ← appears in 2 identifiers
# ACCOUNT     : {B}
# ID          : {B}
# ORDER       : {C, E}
# AMOUNT      : {C, E}
# CUSTORDAMT  : {D}
# USD         : {D}
    token_support = defaultdict(set)
    for tokens in unique:
        for t in tokens:
            if t.isalpha() and len(t) >= 2:
                token_support[t].add(tokens)
# 'C': [CUST, CUSTOMER, CUSTORDAMT]
# 'O': [ORD, ORDER]
# 'A': [AMT, ACCOUNT, AMOUNT]
# 'I': [ID]
# 'U': [USD]
    by_first_letter = defaultdict(list)
    for t in token_support:
        by_first_letter[t[0]].append(t)

    # Pass 1: generate candidates.
    candidates = {}
    for short in token_support:
        for long in by_first_letter[short[0]]:
            kind = abbreviation_kind(short, long)
            if kind:
                candidates[(short, long)] = {
                    "abbreviation": short,
                    "meaning": long,
                    "kind": kind,
                    "short_support": len(token_support[short]),
                    "long_support": len(token_support[long]),
                    "alignment_evidence": 0,
                    "shared_context": set(),
                }
#     {
#   ('CUST', 'CUSTOMER')   : {kind: 'prefix',   short_support: 1, long_support: 2, alignment_evidence: 0, ...},
#   ('CUST', 'CUSTORDAMT') : {kind: 'prefix',   short_support: 1, long_support: 1, alignment_evidence: 0, ...},
#   ('ORD',  'ORDER')      : {kind: 'prefix',   short_support: 1, long_support: 2, alignment_evidence: 0, ...},
#   ('AMT',  'AMOUNT')     : {kind: 'skeleton', short_support: 1, long_support: 2, alignment_evidence: 0, ...},
# }            

    # Pass 2: reject "meanings" that are just glued-together tokens.
    known = set(token_support)
    for key in list(candidates):
        if is_concatenation(key[1], known):
            del candidates[key]
# candidates now has 3 entries: CUST→CUSTOMER, ORD→ORDER, AMT→AMOUNT

    # Pass 3: score by parallel identifiers.
    related = set(candidates)
    for a in unique:
        for b in unique:
            if a == b or len(a) != len(b):
                continue

            pairs = list(zip(a, b))
            hits = [p for p in pairs if p in related]
            fully_aligned = all(x == y or (x, y) in related for x, y in pairs)

            if hits and fully_aligned:
                context = {x for x, y in pairs if x == y}
                for hit in hits:
                    candidates[hit]["alignment_evidence"] += 1
                    candidates[hit]["shared_context"] |= context
# ('CUST', 'CUSTOMER') : {..., 'alignment_evidence': 1, 'shared_context': set()}
# ('ORD',  'ORDER')    : {..., 'alignment_evidence': 1, 'shared_context': set()}
# ('AMT',  'AMOUNT')   : {..., 'alignment_evidence': 1, 'shared_context': set()}
# Take two identifiers: CUST_ID and CUSTOMER_ID.

# a = ('CUST', 'ID')
# b = ('CUSTOMER', 'ID')

# pairs   = [('CUST','CUSTOMER'), ('ID','ID')]
# hits    = [('CUST','CUSTOMER')]
# fully_aligned = True          # position 2 is identical, position 1 is a known pair
# context = {'ID'}              # the position where x == y
    return candidates

#do the letters of short appear in long, in the same order, with gaps allowed?
def is_subsequence(short: str, long: str) -> bool:
    """
    Return True when all characters in short appear
    in long in the same order.
    """
    short = short.upper()
    long = long.upper()

    position = 0

    for char in long:
        if position < len(short) and short[position] == char:
            position += 1

    return position == len(short)