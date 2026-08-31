"""
Evaluator-facing entry point for SecondThought.

This class preserves the interface required by the competition evaluator
while delegating retrieval, state management and ranking to separate modules.
"""

from pathlib import Path

from src.catalog_index import CatalogIndex
from src.config import (
    CONSTRAINED_CANDIDATE_LIMIT,
    CONSTRAINT_WEIGHT,
    EARLY_CANDIDATE_LIMIT,
)
from src.conversation_state import ConversationState
from src.ranking import ConstraintRanker


class Agent:
    """Main SecondThought shopping agent."""

    def __init__(self, catalog_path: str | Path = "data/catalog.jsonl") -> None:
        self.catalog = CatalogIndex(catalog_path)

        self.ranker = ConstraintRanker(
            product_text=self.catalog.product_text,
            constraint_weight=CONSTRAINT_WEIGHT,
        )

        self.sessions: dict[str, ConversationState] = {}

    def reset(self, session_id: str, user_profile: dict) -> None:
        """Start a clean conversation state for one shopping session."""
        self.sessions[session_id] = ConversationState(user_profile)

    def respond(
        self,
        session_id: str,
        user_message: str,
        turn: int,
        top_k: int,
    ) -> dict:
        """Update preferences, retrieve candidates and return recommendations."""
        if session_id not in self.sessions:
            raise RuntimeError("reset must be called before respond")

        state = self.sessions[session_id]
        state.update(user_message)

        # Early queries stay narrower for precision. Once the user has
        # revealed enough constraints, retrieval expands to improve recall.
        candidate_limit = (
            CONSTRAINED_CANDIDATE_LIMIT
            if len(state.constraints) >= 2
            else EARLY_CANDIDATE_LIMIT
        )

        candidates = self.catalog.search(
            query_terms=state.active_terms,
            limit=candidate_limit,
        )

        recommendations = self.ranker.rerank(
            candidates=candidates,
            constraints=state.constraints,
            top_k=top_k,
        )

        ask_attribute = state.choose_question()

        if ask_attribute == "other":
            message = (
                "What are the one or two requirements that matter most to you?"
            )
        else:
            message = (
                "Here are the closest matches so far. "
                "One more detail could help narrow the options."
            )

        return {
            "message": message,
            "ask_attribute": ask_attribute,
            "recommendations": recommendations,
            "usage": {
                "prompt_tokens": 0,
                "completion_tokens": 0,
            },
        }