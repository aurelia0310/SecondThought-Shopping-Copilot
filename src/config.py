"""
Configuration values for the SecondThought shopping agent.

Keeping these values in one file makes the system easier to understand
and prevents important tuning parameters from being scattered across
multiple modules.
"""

QUESTION_ORDER = [
    "use_case",
    "material",
    "style",
    "feature",
    "color",
    "size",
    "budget",
    "brand",
]

OVERRIDE_MARKERS = [
    "actually",
    "instead",
    "forget",
    "ignore",
    "changed my mind",
    "rather",
    "more important",
]

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "but", "by", "for", "from",
    "i", "in", "is", "it", "me", "my", "of", "on", "or", "please", "some",
    "that", "the", "this", "to", "want", "with", "would", "you", "looking",
    "still", "exploring", "key", "requirement", "requirements", "matters",
    "additional", "preference", "preferences", "use", "judgment", "options",
    "quite", "right", "yet", "ask", "specific", "attribute",
}

# Strength given to explicitly revealed product constraints.
CONSTRAINT_WEIGHT = 7.5

# Keep vague searches relatively narrow for better precision.
EARLY_CANDIDATE_LIMIT = 100

# Once enough preferences are known, search deeper to improve recall.
CONSTRAINED_CANDIDATE_LIMIT = 200