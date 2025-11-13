import { useState } from "react";

const API_BASE_URL =
  import.meta.env.VITE_BACKEND_URL ?? "http://127.0.0.1:8000";

const PubmedAssistant = () => {
  const [query, setQuery] = useState("trastuzumab metastatic breast cancer");
  const [question, setQuestion] = useState(
    "How is trastuzumab used for metastatic breast cancer?"
  );
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const [context, setContext] = useState([]);
  const [entities, setEntities] = useState([]);
  const [answer, setAnswer] = useState(null);

  const fetchContext = async () => {
    setLoading(true);
    setError(null);
    setAnswer(null);
    setEntities([]);
    try {
      const resp = await fetch(
        `${API_BASE_URL}/fetch_pubmed?q=${encodeURIComponent(
          query
        )}&max_records=2`
      );
      if (!resp.ok) {
        throw new Error(`Fetch failed: ${resp.statusText}`);
      }
      const data = await resp.json();
      setContext(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const runEntityExtraction = async () => {
    if (context.length === 0) return;
    setLoading(true);
    setError(null);
    try {
      const resp = await fetch(`${API_BASE_URL}/extract_entities`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(context),
      });
      if (!resp.ok) {
        throw new Error(`NER failed: ${resp.statusText}`);
      }
      const data = await resp.json();
      setEntities(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const askQuestion = async () => {
    if (context.length === 0) return;
    setLoading(true);
    setError(null);
    setAnswer(null);
    try {
      const resp = await fetch(`${API_BASE_URL}/qa`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question, results: context }),
      });
      if (!resp.ok) {
        throw new Error(`QA failed: ${resp.statusText}`);
      }
      const data = await resp.json();
      setAnswer(data.answer);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ maxWidth: 960, margin: "0 auto", padding: "2rem" }}>
      <h1>PubMed Retrieval &amp; QA</h1>
      <p>
        Fetch abstracts, extract entities, and get a citation-backed answer
        using the backend pipeline.
      </p>

      <section style={{ marginBottom: "1.5rem" }}>
        <label style={{ display: "block", marginBottom: "0.5rem" }}>
          PubMed query
        </label>
        <textarea
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          rows={2}
          style={{ width: "100%", marginBottom: "0.75rem" }}
        />
        <button onClick={fetchContext} disabled={loading}>
          {loading ? "Fetching..." : "Fetch abstracts"}
        </button>
      </section>

      {context.length > 0 && (
        <>
          <section style={{ marginBottom: "1.5rem" }}>
            <h2>Context ({context.length})</h2>
            {context.map((record) => (
              <article
                key={record.pmid}
                style={{
                  border: "1px solid #e5e7eb",
                  borderRadius: 8,
                  padding: "1rem",
                  marginBottom: "1rem",
                }}
              >
                <strong>PMID {record.pmid}</strong>
                <p style={{ whiteSpace: "pre-line", marginTop: "0.5rem" }}>
                  {record.text}
                </p>
              </article>
            ))}
          </section>

          <section style={{ marginBottom: "1.5rem" }}>
            <label style={{ display: "block", marginBottom: "0.5rem" }}>
              Question
            </label>
            <textarea
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              rows={2}
              style={{ width: "100%", marginBottom: "0.75rem" }}
            />
            <div style={{ display: "flex", gap: "1rem" }}>
              <button onClick={runEntityExtraction} disabled={loading}>
                {loading ? "Running NER..." : "Extract entities"}
              </button>
              <button onClick={askQuestion} disabled={loading}>
                {loading ? "Generating answer..." : "Ask question"}
              </button>
            </div>
          </section>
        </>
      )}

      {entities.length > 0 && (
        <section style={{ marginBottom: "1.5rem" }}>
          <h2>Entities</h2>
          {entities.map((result) => (
            <div key={result.pmid} style={{ marginBottom: "1rem" }}>
              <strong>PMID {result.pmid}</strong>
              <ul>
                {result.entities.map((entity, idx) => (
                  <li key={`${result.pmid}-${idx}`}>
                    <code>{entity.label}</code>: {entity.text}{" "}
                    <small>
                      ({entity.start}-{entity.end})
                    </small>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </section>
      )}

      {answer && (
        <section style={{ marginBottom: "1rem" }}>
          <h2>Answer</h2>
          <pre
            style={{
              whiteSpace: "pre-wrap",
              background: "#f3f4f6",
              padding: "1rem",
              borderRadius: 8,
            }}
          >
            {answer}
          </pre>
        </section>
      )}

      {error && (
        <div style={{ color: "#b91c1c", marginTop: "1rem" }}>
          <strong>Error:</strong> {error}
        </div>
      )}
    </div>
  );
};

export default PubmedAssistant;

