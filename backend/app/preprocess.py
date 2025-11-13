import re

import spacy

# Load lightweight spaCy model for token-aware preprocessing if needed later.
nlp = spacy.load("en_core_web_sm")

# Simple abbreviation expansions for demo purposes.
ABBREV = {"pt": "patient", "dx": "diagnosis"}


def expand_abbrev(text: str) -> str:
    """Expand a few common abbreviations (case-insensitive)."""
    for src, target in ABBREV.items():
        text = re.sub(rf"\b{src}\b", target, text, flags=re.IGNORECASE)
    return text


def preprocess(text: str) -> str:
    """
    Basic preprocessing:
    - trim leading/trailing whitespace
    - collapse repeated whitespace to single spaces
    - keep negations/punctuation
    - optional abbreviation expansion (can be applied by caller)
    """
    cleaned = text.strip()
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned

