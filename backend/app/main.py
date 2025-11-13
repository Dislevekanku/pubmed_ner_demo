import os
from typing import List, Optional

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import JSONResponse, Response
from openai import OpenAI
from pydantic import BaseModel

from .ner_pipeline import extract_entities_batch
from .pubmed_client import fetch_pubmed_abstracts
from .utils import clean_abstract_records

load_dotenv()

app = FastAPI(title="PubMed Ingest Demo")

ALLOWED_ORIGINS = {
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:5174",
    "http://127.0.0.1:5174",
    "http://localhost:5175",
    "http://127.0.0.1:5175",
}


@app.middleware("http")
async def custom_cors(request, call_next):
    origin = request.headers.get("origin")
    allowed_origin = origin if origin in ALLOWED_ORIGINS else None

    if request.method == "OPTIONS":
        headers = {
            "Access-Control-Allow-Origin": allowed_origin or "*",
            "Access-Control-Allow-Methods": "GET,POST,PUT,DELETE,OPTIONS",
            "Access-Control-Allow-Headers": request.headers.get(
                "access-control-request-headers", "*"
            ),
            "Access-Control-Allow-Credentials": "true",
        }
        return Response(status_code=204, headers=headers)

    response = await call_next(request)
    response.headers["Access-Control-Allow-Origin"] = allowed_origin or "*"
    response.headers["Access-Control-Allow-Methods"] = "GET,POST,PUT,DELETE,OPTIONS"
    response.headers["Access-Control-Allow-Headers"] = request.headers.get(
        "access-control-request-headers", "*"
    )
    response.headers["Access-Control-Allow-Credentials"] = "true"
    return response


def _json_response(content):
    return JSONResponse(content=content)


def _get_openai_client() -> OpenAI:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise HTTPException(
            status_code=500, detail="OPENAI_API_KEY not configured."
        )
    return OpenAI(api_key=api_key)


class FetchResponseItem(BaseModel):
    pmid: str
    text: str


class EntityItem(BaseModel):
    text: str
    label: str
    start: int
    end: int


class EntityResult(BaseModel):
    pmid: str
    entities: List[EntityItem]


class QARequest(BaseModel):
    question: str
    results: Optional[List[FetchResponseItem]] = None
    query: Optional[str] = None
    max_records: Optional[int] = 3


class QAResponse(BaseModel):
    answer: str
    context_pmids: List[str]


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/fetch_pubmed", response_model=List[FetchResponseItem])
def fetch_pubmed(q: str = Query(..., description="PubMed query"), max_records: int = Query(5, ge=1, le=100)):
    """
    Fetch abstracts from PubMed for the provided query.
    Example: /fetch_pubmed?q=lung+cancer+EGFR&max_records=5
    """
    try:
        raw = fetch_pubmed_abstracts(q, max_records)
        cleaned = clean_abstract_records(raw)
        print("fetch_pubmed returning", len(cleaned), "records")
        return _json_response(cleaned)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/extract_entities", response_model=List[EntityResult])
def extract_entities(payload: List[FetchResponseItem]):
    """
    POST a list of abstracts (each {pmid, text}) and return extracted biomedical entities.
    """
    try:
        results = extract_entities_batch([p.dict() for p in payload])
        return _json_response(results)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


def _retrieve_context(query: str, max_records: int) -> List[FetchResponseItem]:
    raw = fetch_pubmed_abstracts(query, max_records)
    cleaned = clean_abstract_records(raw)
    return [FetchResponseItem(**item) for item in cleaned]


@app.post("/qa", response_model=QAResponse)
def ask_question(request: QARequest):
    try:
        context: List[FetchResponseItem]
        if request.results:
            context = request.results
        elif request.query:
            context = _retrieve_context(request.query, request.max_records or 3)
        else:
            raise HTTPException(
                status_code=400,
                detail="Provide either 'results' or 'query' in the request body.",
            )

        client = _get_openai_client()
        context_text = "\n\n".join(
            f"PMID {item.pmid}: {item.text}" for item in context
        )
        prompt = (
            "You are a clinical reviewer.\n"
            "Context:\n"
            f"{context_text}\n\n"
            f"Question: {request.question}\n\n"
            "Provide a concise answer using only the information above. "
            "Cite PMIDs when relevant."
        )

        completion = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": "You answer biomedical questions with citations.",
                },
                {"role": "user", "content": prompt},
            ],
            temperature=0.2,
        )

        answer_text = completion.choices[0].message.content
        pmids = [item.pmid for item in context]
        return _json_response({"answer": answer_text, "context_pmids": pmids})
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


