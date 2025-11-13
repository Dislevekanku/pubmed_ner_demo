import os
import sys
from pathlib import Path

current_path = Path(__file__).resolve()
backend_dir = current_path.parents[1]
repo_root = current_path.parents[3]

sys.path.extend({str(backend_dir), str(repo_root)})

from app.pubmed_client import fetch_pubmed_abstracts
from app.utils import clean_abstract_records
from app.ner_pipeline import extract_entities_batch
from snowflake_connection import write_entities_to_snowflake


def run_pipeline(query: str, max_records: int = 1) -> None:
    print(f"Fetching abstracts for query: {query}")
    raw_records = fetch_pubmed_abstracts(query, max_records=max_records)
    print(f"Fetched {len(raw_records)} record(s)")

    cleaned_records = clean_abstract_records(raw_records)
    print("Cleaned abstracts.")

    entity_results = extract_entities_batch(cleaned_records)
    print("Extracted entities.")

    for record, entity_info in zip(cleaned_records, entity_results):
        note_id = record["pmid"]
        entities = entity_info["entities"]
        print(f"Writing {len(entities)} entities for PMID {note_id}...")
        success, rows = write_entities_to_snowflake(
            note_id=note_id,
            entities=entities,
            source_text=record["text"],
        )
        print({"note_id": note_id, "success": success, "rows": rows})


if __name__ == "__main__":
    query = os.environ.get("PIPELINE_QUERY", "breast cancer trastuzumab")
    max_records = int(os.environ.get("PIPELINE_MAX_RECORDS", "1"))
    run_pipeline(query, max_records=max_records)

