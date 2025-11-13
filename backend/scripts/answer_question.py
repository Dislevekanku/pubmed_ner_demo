import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

current_path = Path(__file__).resolve()
backend_dir = current_path.parents[1]
repo_root = current_path.parents[3]

sys.path.extend({str(backend_dir), str(repo_root)})

from app.pubmed_client import fetch_pubmed_abstracts  # noqa: E402
from app.utils import clean_abstract_records  # noqa: E402

load_dotenv()


def retrieve_context(query: str, max_records: int = 3) -> list[dict]:
    raw = fetch_pubmed_abstracts(query, max_records=max_records)
    return clean_abstract_records(raw)


def answer_question(question: str, context_snippets: list[dict]) -> str:
    client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])

    context_text = "\n\n".join(
        f"PMID {rec['pmid']}: {rec['text']}" for rec in context_snippets
    )

    prompt = (
        "You are a clinical reviewer.\n"
        "Context:\n"
        f"{context_text}\n\n"
        f"Question: {question}\n\n"
        "Provide a concise answer using only the information above. Cite PMIDs when relevant."
    )

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "You answer biomedical questions with citations."},
            {"role": "user", "content": prompt},
        ],
        temperature=0.2,
    )
    return response.choices[0].message.content


if __name__ == "__main__":
    question = os.environ.get(
        "QUESTION", "How is trastuzumab used for metastatic breast cancer?"
    )
    query = os.environ.get(
        "PIPELINE_QUERY", "trastuzumab metastatic breast cancer"
    )
    max_records = int(os.environ.get("PIPELINE_MAX_RECORDS", "2"))

    context = retrieve_context(query, max_records=max_records)
    answer = answer_question(question, context)

    print("Context PMIDs:", [rec["pmid"] for rec in context])
    print("\nAnswer:\n")
    print(answer)

