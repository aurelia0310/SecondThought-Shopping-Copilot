"""
Conversation-state management for SecondThought.

The state tracks active preferences, explicit requirements and preferences
that have been revoked after the shopper changes their mind.
"""

import re

from .config import OVERRIDE_MARKERS, QUESTION_ORDER
from .text_utils import extract_terms


class ConversationState:
    """Mutable shopping preferences for one conversation."""

    def __init__(self, user_profile: dict):
        self.active_terms: list[str] = []
        self.revoked_terms: set[str] = set()
        self.constraints: list[str] = []

        self.asked_attributes: set[str] = set()
        self.no_preference_attributes: set[str] = set()
        self.broad_questions_asked = 0

        self.user_profile = user_profile
        self.history: list[str] = []

    def update(self, user_message: str) -> None:
        """Update remembered preferences using the latest user message."""
        lowered = user_message.lower()
        self.history.append(user_message)

        no_preference = re.search(
            r"don't have (?:an additional |a )?preference for ([a-z_]+)",
            lowered,
        )

        if no_preference:
            self.no_preference_attributes.add(no_preference.group(1))

        new_constraints = self._extract_constraints(user_message)
        new_terms = extract_terms(user_message)

        is_override = any(marker in lowered for marker in OVERRIDE_MARKERS)

        if is_override:
            self._apply_override(lowered, new_terms)
            self.constraints = list(new_constraints)
        else:
            for constraint in new_constraints:
                if constraint not in self.constraints:
                    self.constraints.append(constraint)

            for term in new_terms:
                if term not in self.active_terms and term not in self.revoked_terms:
                    self.active_terms.append(term)

        # Keep state compact instead of allowing conversation history to grow forever.
        self.active_terms = self.active_terms[-40:]
        self.constraints = self.constraints[-6:]

    def _extract_constraints(self, message: str) -> list[str]:
        """Extract explicit requirements revealed by evaluator responses."""
        lowered = message.lower()

        prefixes = [
            "a key requirement is:",
            "for that, what matters is:",
            "what i need is:",
        ]

        for prefix in prefixes:
            position = lowered.find(prefix)

            if position == -1:
                continue

            payload = message[position + len(prefix):].strip().rstrip(" .")

            return [
                value.strip(" .")
                for value in payload.split(";")
                if value.strip(" .")
            ]

        return []

    def _apply_override(self, message_lower: str, new_terms: list[str]) -> None:
        """
        Remove outdated preferences when the shopper changes their mind.

        This is the controlled-forgetting mechanism behind SecondThought.
        """
        patterns = [
            r"forget ([a-z0-9\- ]+?)(?:[,.]|$)",
            r"ignore (?:my earlier preference for )?([a-z0-9\- ]+?)(?:[,.]|$)",
            r"don't want ([a-z0-9\- ]+?)(?:[,.]|$)",
            r"do not want ([a-z0-9\- ]+?)(?:[,.]|$)",
            r"not looking for ([a-z0-9\- ]+?)(?:[,.]|$)",
            r"avoid ([a-z0-9\- ]+?)(?:[,.]|$)",
        ]

        removed_terms = set()

        for pattern in patterns:
            match = re.search(pattern, message_lower)

            if match:
                removed_terms.update(extract_terms(match.group(1)))

        # If the user clearly overrides their intent but does not explicitly
        # name what should be forgotten, softly decay the oldest preferences.
        if not removed_terms and self.active_terms:
            decay_count = max(1, len(self.active_terms) // 3)
            removed_terms.update(self.active_terms[:decay_count])

        for term in removed_terms:
            if term in self.active_terms:
                self.active_terms.remove(term)

            self.revoked_terms.add(term)

        for term in new_terms:
            if term not in removed_terms and term not in self.active_terms:
                self.active_terms.append(term)

    def choose_question(self) -> str | None:
        """
        Choose the next clarification question.

        Two broad 'other' questions were found experimentally to provide a
        strong amount of information early in the conversation.
        """
        unavailable = self.asked_attributes | self.no_preference_attributes

        if (
            "other" not in self.no_preference_attributes
            and self.broad_questions_asked < 2
        ):
            self.broad_questions_asked += 1
            return "other"

        for attribute in QUESTION_ORDER:
            if attribute not in unavailable:
                self.asked_attributes.add(attribute)
                return attribute

        return None