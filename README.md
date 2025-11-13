# PubMed NER Demo

This project provides a minimal FastAPI backend that fetches and cleans PubMed abstracts. It is intended as a building block for ingesting public clinical text.

## Project Layout

```
pubmed-ner-demo/
├─ backend/
│  ├─ app/
│  │  ├─ main.py
│  │  ├─ pubmed_client.py
│  │  └─ utils.py
│  ├─ requirements.txt
│  └─ Dockerfile
└─ README.md
```

## Quickstart

1. **Create and activate a virtual environment**

   ```bash
   cd backend
   python -m venv .venv
   # Windows PowerShell
   .\\.venv\\Scripts\\Activate.ps1
   # macOS/Linux
   source .venv/bin/activate
   ```

2. **Install dependencies**

   ```bash
   pip install -r requirements.txt
   ```

3. **Configure Entrez email**

   Update `backend/.env` with your email (NCBI requires this):

   ```
   ENTREZ_EMAIL=you@example.com
   ```

   Load the environment variable in your shell before running the server:

   ```bash
   # PowerShell
   setx ENTREZ_EMAIL "you@example.com"
   # macOS/Linux
   export ENTREZ_EMAIL=you@example.com
   ```

4. **Run the FastAPI server**

   ```bash
   uvicorn app.main:app --reload --port 8000
   ```

5. **Test the endpoint**

   - Browser: `http://127.0.0.1:8000/fetch_pubmed?q=lung+cancer+EGFR&max_records=3`
   - curl:

     ```bash
     curl "http://127.0.0.1:8000/fetch_pubmed?q=breast+cancer+treatment&max_records=2"
     ```

## Example Queries

- `lung cancer EGFR`
- `breast cancer trastuzumab`
- `melanoma immunotherapy PD-1`

Use `max_records=3` to keep responses concise while testing.

## Monitoring & Metrics

For production readiness, monitor the pipeline across service health, NLP quality, and data quality:

- **FastAPI service health**
  - Collect request counts, latency (p50/p90), and error rates per endpoint via middleware (e.g., Prometheus/Grafana or StatsD).
  - Emit structured logs that include request ID, endpoint, status code, and duration; alert when error or latency thresholds are crossed.

- **NER accuracy & drift**
  - Track basic stats such as average entities per abstract (per 100 abstracts) and distribution of labels (`DRUG`, `GENE`, `DISEASE`). Sudden shifts can indicate content changes.
  - Keep a periodic audit set or compare against a higher fidelity model to catch regressions.
  - Persist entity counts to Snowflake so you can run month-over-month analyses.

- **Data quality**
  - Log counts of empty abstracts, parse failures, or external API errors; alert if the rate spikes.
  - Record Snowflake load outcomes (`success`, `rows`) to measure ingestion success rate.
  - Watch for data anomalies (e.g., missing PMIDs, duplicate abstracts).

Route these metrics into your monitoring stack (Snowflake analytics, Grafana dashboards, CloudWatch alerts, etc.) for visibility and fast incident response.

