import { useState } from "react";
import { RAGResponse } from "../lib/types";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

function renderAnswerWithCitations(answer: string) {
  const parts = answer.split(/(\[\d+\])/g);
  return parts.map((part, i) => {
    if (/^\[\d+\]$/.test(part)) {
      return (
        <span
          key={i}
          data-testid="citation-marker"
          style={{
            color: "#0070f3",
            fontWeight: "bold",
            cursor: "pointer",
          }}
        >
          {part}
        </span>
      );
    }
    return <span key={i}>{part}</span>;
  });
}

export default function RagPage() {
  const [question, setQuestion] = useState("");
  const [result, setResult] = useState<RAGResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function submit() {
    setError(null);
    setResult(null);
    setLoading(true);
    try {
      const res = await fetch(`${API_URL}/rag/answer`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question, k: 4 }),
      });
      if (res.status === 422) {
        const data = await res.json();
        setError(`Validation error: ${JSON.stringify(data.detail)}`);
        return;
      }
      if (res.status === 503) {
        setError("The backend is starting up — please try again in a moment.");
        return;
      }
      if (!res.ok) {
        setError("Could not reach the backend.");
        return;
      }
      const data: RAGResponse = await res.json();
      setResult(data);
    } catch {
      setError("Could not reach the backend.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main>
      <h1>RAG — Cited Answer</h1>
      <input
        value={question}
        onChange={(e) => setQuestion(e.target.value)}
        placeholder="Ask a recipe question..."
        style={{ width: "400px" }}
      />
      <button onClick={submit} disabled={!question || loading}>
        {loading ? "Thinking..." : "Ask"}
      </button>

      {error && <p style={{ color: "red" }}>{error}</p>}

      {result && (
        <div>
          <h2>Answer</h2>
          <p>{renderAnswerWithCitations(result.answer)}</p>
          <h2>Citations ({result.citations.length})</h2>
          <ul>
            {result.citations.map((c, i) => (
              <li key={i}>
                Chunk {c.chunk_id} — score: {c.score.toFixed(3)}
              </li>
            ))}
          </ul>
          <p>
            <strong>Confidence:</strong> {result.confidence.toFixed(3)}
          </p>
        </div>
      )}
    </main>
  );
}