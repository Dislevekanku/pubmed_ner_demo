from typing import Dict, List

import spacy
from spacy.matcher import PhraseMatcher

# Load the lightweight English spaCy model available by default.
nlp = spacy.load("en_core_web_sm")

# Simple domain-specific phrase matcher for demo purposes.
matcher = PhraseMatcher(nlp.vocab, attr="LOWER")

DRUG_TERMS = ["trastuzumab", "alpelisib", "tamoxifen", "docetaxel", "pertuzumab"]
GENE_TERMS = ["PIK3CA", "HER2", "BRCA1", "TP53"]
DISEASE_TERMS = ["breast cancer", "metastatic breast cancer", "melanoma"]

matcher.add("DRUG", [nlp.make_doc(term) for term in DRUG_TERMS])
matcher.add("GENE", [nlp.make_doc(term) for term in GENE_TERMS])
matcher.add("DISEASE", [nlp.make_doc(term) for term in DISEASE_TERMS])


def _entity_to_dict(span) -> Dict:
    return {
        "text": span.text,
        "label": span.label_ if hasattr(span, "label_") else span.label,
        "start": span.start_char,
        "end": span.end_char,
    }


def extract_entities_from_text(text: str) -> List[Dict]:
    doc = nlp(text)

    entities: Dict[tuple, Dict] = {}

    # Native spaCy entities.
    for ent in doc.ents:
        key = (ent.text.lower(), ent.label_)
        entities[key] = _entity_to_dict(ent)

    # Phrase matcher entities for demo vocabulary.
    for match_id, start, end in matcher(doc):
        span = doc[start:end]
        label = nlp.vocab.strings[match_id]
        key = (span.text.lower(), label)
        entities[key] = {
            "text": span.text,
            "label": label,
            "start": span.start_char,
            "end": span.end_char,
        }

    return list(entities.values())


def extract_entities_batch(records: List[Dict]) -> List[Dict]:
    """
    records: [{pmid, text}]
    returns: [{pmid, entities:[{text,label,start,end}, ...]}]
    """
    results: List[Dict] = []
    for rec in records:
        entities = extract_entities_from_text(rec["text"])
        results.append({"pmid": rec["pmid"], "entities": entities})
    return results

