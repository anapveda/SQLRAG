
import re
from typing import Iterable


SPLIT_RE = re.compile(
    r"[_\W]+|"
    r"(?<=[a-z])(?=[A-Z])|"
    r"(?<=\D)(?=\d)|"
    r"(?<=\d)(?=\D)"
)


def tokenize(identifier: str) -> list[str]:
    """
    Split database identifiers into normalized tokens.

    Handles:
    - Underscores
    - Special characters
    - camelCase
    - Digit boundaries
    """

    if not identifier:
        return []

    parts = SPLIT_RE.split(identifier)

    return [
        part.upper()
        for part in parts
        if part
    ]
