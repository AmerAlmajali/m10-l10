import { useState } from "react";
import { useRouter } from "next/router";
import { KGResponse } from "../lib/types";
import { authFetch } from "../lib/api";

export default function KgPage() {
  const router = useRouter();
  const [question, setQuestion] = useState("");
  const [result, setResult] = useState<KGResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function submit() {
    setError(null);
    setResult(null);
    try {
      const res = await authFetch("/kg/query", {
        method: "POST",
        body: JSON.stringify({ question }),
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
        const detail = data.detail;
        if (detail?.reason === "unsupported_question") {
          setError(
            `Unsupported question. Supported patterns:\n${detail.supported_patterns.join("\n")}`
          );
        } else {
          setError(`Validation error: ${JSON.stringify(detail)}`);
        }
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
      const data: KGResponse = await res.json();
      setResult(data);
    } catch {
      setError("Could not reach the backend.");
    }
  }

  const columnKeys = result?.rows.length
    ? Object.keys(result.rows[0])
    : [];

  return (
    <main>
      <h1>Knowledge Graph — Recipe Query</h1>
      <input
        value={question}
        onChange={(e) => setQuestion(e.target.value)}
        placeholder="e.g. Find Sichuan recipes"
        style={{ width: "400px" }}
      />
      <button onClick={submit} disabled={!question}>Ask</button>

      {error && <pre style={{ color: "red" }}>{error}</pre>}

      {result && (
        <div>
          <h2>Cypher</h2>
          <pre style={{ background: "#f4f4f4", padding: "8px" }}>
            {result.cypher}
          </pre>
          <h2>Results ({result.count})</h2>
          {result.rows.length === 0 ? (
            <p>No results found.</p>
          ) : (
            <table border={1} cellPadding={6}>
              <thead>
                <tr>
                  {columnKeys.map((k) => <th key={k}>{k}</th>)}
                </tr>
              </thead>
              <tbody>
                {result.rows.map((row, i) => (
                  <tr key={i} data-testid="kg-row">
                    {columnKeys.map((k) => (
                      <td key={k}>{String(row[k])}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}
    </main>
  );
}