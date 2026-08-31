"""
Second-stage product ranking.

Products are rewarded for matching explicit user requirements. Requirements
that are uncommon among the retrieved candidates receive more weight because
they are more useful for distinguishing the intended product.
"""

import math

from .text_utils import extract_terms


class ConstraintRanker:
    """Rerank BM25 candidates using rarity-aware preference matching."""

    def __init__(self, product_text: dict[str, str], constraint_weight: float):
        self.product_text = product_text
        self.constraint_weight = constraint_weight

    def _match_strength(self, asin: str, constraint: str) -> float:
        """Measure how strongly a product matches one user constraint."""
        product_text = self.product_text.get(asin, "")
        normalized = constraint.lower().strip()

        if not normalized:
            return 0.0

        # Exact phrase matches provide the strongest evidence.
        if normalized in product_text:
            return 1.0

        constraint_terms = extract_terms(normalized)

        if not constraint_terms:
            return 0.0

        matched = sum(term in product_text for term in constraint_terms)
        coverage = matched / len(constraint_terms)

        return 0.35 * coverage

    def _constraint_weights(
        self,
        candidates: list[str],
        constraints: list[str],
    ) -> dict[str, float]:
        """
        Give more importance to constraints that match fewer candidates.

        This is similar to inverse-document-frequency weighting: a rare
        requirement tells us more about the intended product than a common one.
        """
        if not candidates or not constraints:
            return {}

        candidate_count = len(candidates)
        weights = {}

        for constraint in constraints:
            matching_documents = sum(
                self._match_strength(asin, constraint) >= 0.35
                for asin in candidates
            )

            rarity = math.log(
                (candidate_count + 1) / (matching_documents + 1)
            )

            weights[constraint] = 1.0 + rarity

        return weights

    def rerank(
        self,
        candidates: list[str],
        constraints: list[str],
        top_k: int,
    ) -> list[dict]:
        """Return the highest-scoring products after constraint reranking."""
        if not candidates:
            return []

        weights = self._constraint_weights(candidates, constraints)
        scored = []

        for rank, asin in enumerate(candidates, start=1):
            retrieval_score = 1.0 / rank

            constraint_score = sum(
                self._match_strength(asin, constraint)
                * weights.get(constraint, 1.0)
                for constraint in constraints
            )

            final_score = (
                retrieval_score
                + self.constraint_weight * constraint_score
            )

            scored.append((final_score, rank, asin))

        scored.sort(key=lambda item: (-item[0], item[1]))

        return [
            {"parent_asin": asin}
            for _, _, asin in scored[:top_k]
        ]