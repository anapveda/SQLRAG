import re
from dataclasses import dataclass

from sqlrag.sources.base import ObjectMeta


_CAMEL_CASE_BOUNDARY = re.compile(r"(?<=[a-z0-9])(?=[A-Z])")
_WORD = re.compile(r"[A-Za-z]+")


@dataclass(frozen=True)
class AbbreviationCandidate:
    abbreviation: str
    expansion: str
    confidence: float
    evidence: tuple[str, ...]


class AbbreviationMiner:
    """Finds possible identifier expansions from local schema metadata.

    Confidence is a lexical prefix-match score, not a probability.
    """

    MIN_ABBREVIATION_LENGTH = 3
    MAX_ABBREVIATION_LENGTH = 5
    MIN_PREFIX_MATCH_RATIO = 0.7

    def mine(self, objects: list[ObjectMeta]) -> list[AbbreviationCandidate]:
        identifier_sources: dict[str, set[str]] = {}
        term_sources: dict[str, set[str]] = {}

        for obj in objects:
            self._add_identifier(obj.name, obj.fqn, identifier_sources, term_sources)
            self._add_comment(obj.comment, f"{obj.fqn} comment", term_sources)

            for column in obj.columns:
                location = f"{obj.fqn}.{column.name}"
                self._add_identifier(
                    column.name,
                    location,
                    identifier_sources,
                    term_sources,
                )
                self._add_comment(
                    column.comment,
                    f"{location} comment",
                    term_sources,
                )

        candidates = []
        for abbreviation, abbreviation_locations in identifier_sources.items():
            if not (
                self.MIN_ABBREVIATION_LENGTH
                <= len(abbreviation)
                <= self.MAX_ABBREVIATION_LENGTH
            ):
                continue

            for expansion, expansion_locations in term_sources.items():
                if len(expansion) < len(abbreviation) + 2:
                    continue

                matched_prefix = self._common_prefix_length(
                    abbreviation,
                    expansion,
                )
                confidence = matched_prefix / len(abbreviation)
                if confidence < self.MIN_PREFIX_MATCH_RATIO:
                    continue

                evidence = tuple(
                    sorted(
                        {
                            f"'{abbreviation}' appears in {location}"
                            for location in abbreviation_locations
                        }
                        | {
                            f"'{expansion}' appears in {location}"
                            for location in expansion_locations
                        }
                    )
                )
                candidates.append(
                    AbbreviationCandidate(
                        abbreviation=abbreviation,
                        expansion=expansion,
                        confidence=confidence,
                        evidence=evidence,
                    )
                )

        return sorted(
            candidates,
            key=lambda candidate: (
                candidate.abbreviation,
                -candidate.confidence,
                candidate.expansion,
            ),
        )

    def _add_identifier(
        self,
        identifier: str,
        location: str,
        identifier_sources: dict[str, set[str]],
        term_sources: dict[str, set[str]],
    ) -> None:
        for token in self._tokens(identifier):
            term_sources.setdefault(token, set()).add(location)
            identifier_sources.setdefault(token, set()).add(location)

    def _add_comment(
        self,
        comment: str | None,
        location: str,
        term_sources: dict[str, set[str]],
    ) -> None:
        if not comment:
            return

        for token in self._tokens(comment):
            term_sources.setdefault(token, set()).add(location)

    @staticmethod
    def _tokens(value: str) -> list[str]:
        with_boundaries = _CAMEL_CASE_BOUNDARY.sub(" ", value)
        return [token.casefold() for token in _WORD.findall(with_boundaries)]

    @staticmethod
    def _common_prefix_length(left: str, right: str) -> int:
        for index, (left_char, right_char) in enumerate(zip(left, right)):
            if left_char != right_char:
                return index
        return min(len(left), len(right))
