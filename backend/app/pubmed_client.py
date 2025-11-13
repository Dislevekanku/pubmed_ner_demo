import logging
import os
from typing import Dict, List
from xml.etree import ElementTree

import requests

logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)

EUTILS_BASE = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
ENTREZ_EMAIL = os.getenv("ENTREZ_EMAIL", "your_email@example.com")
DEFAULT_PARAMS = {"db": "pubmed"}


def _with_email(params: Dict) -> Dict:
    if ENTREZ_EMAIL:
        params = {**params, "email": ENTREZ_EMAIL}
    return params


def fetch_pubmed_ids(query: str, max_records: int = 10) -> List[str]:
    """Use Entrez esearch to get PubMed IDs via HTTP requests."""
    esearch_url = f"{EUTILS_BASE}/esearch.fcgi"
    params = _with_email(
        {
            **DEFAULT_PARAMS,
            "term": query,
            "retmax": max_records,
            "retmode": "xml",
        }
    )
    logger.debug("esearch request: url=%s params=%s", esearch_url, params)
    resp = requests.get(esearch_url, params=params, timeout=30)
    resp.raise_for_status()
    root = ElementTree.fromstring(resp.text)
    ids = [elem.text for elem in root.findall(".//Id") if elem.text]
    logger.debug("esearch retrieved %d ids", len(ids))
    return ids


def fetch_abstract_by_pmid(pmid: str) -> str:
    """Use Entrez efetch to return abstract text via HTTP request."""
    efetch_url = f"{EUTILS_BASE}/efetch.fcgi"
    params = _with_email(
        {
            **DEFAULT_PARAMS,
            "id": pmid,
            "rettype": "abstract",
            "retmode": "text",
        }
    )
    logger.debug("efetch request: url=%s params=%s", efetch_url, params)
    resp = requests.get(efetch_url, params=params, timeout=30)
    resp.raise_for_status()
    return resp.text


def fetch_pubmed_abstracts(query: str, max_records: int = 10) -> List[Dict]:
    pmids = fetch_pubmed_ids(query, max_records)
    logger.debug("fetching %d abstracts for query=%s", len(pmids), query)
    abstracts = []
    for pmid in pmids:
        text = fetch_abstract_by_pmid(pmid)
        abstracts.append({"pmid": pmid, "text": text})
        logger.debug("retrieved abstract pmid=%s length=%d", pmid, len(text))
    return abstracts


