import re
from typing import Dict, List


def clean_text(text: str) -> str:
    # basic cleaning: collapse whitespace, remove weird control chars
    if not text:
        return ""
    text = re.sub(r"\s+", " ", text)
    # keep common punctuation; remove non-printable characters
    text = re.sub(r"[^A-Za-z0-9.,;:!?()\-\'%/\s]", "", text)
    return text.strip()


def clean_abstract_records(records: List[Dict]) -> List[Dict]:
    cleaned = []
    for rec in records:
        cleaned.append({"pmid": rec.get("pmid"), "text": clean_text(rec.get("text", ""))})
    return cleaned

