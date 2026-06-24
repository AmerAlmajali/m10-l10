import { useState } from "react";
import { useRouter } from "next/router";
import { RAGResponse } from "../lib/types";
import { authFetch } from "../lib/api";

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
  const router = useRouter();
  const [question, setQuestion] = useState("");
  const [result, setResult] = useState<RAGResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function submit() {
    setError(null);
    setResult(null);
    setLoading(true);
    try {
      const res = await authFetch("/rag/answer", {
        method: "POST",
        body: JSON.stringify({ question, k: 4 }),
      });
      if (res.status === 401) {
        router.push("/login");
        return;
      }
      if (res.status === 403) {
        setError("Insufficient scope — your credentials do not allow access to this resource.");
        return;
      }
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