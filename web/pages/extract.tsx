import { useState } from "react";
import { useRouter } from "next/router";
import { ExtractResponse } from "../lib/types";
import { authFetch } from "../lib/api";

export default function ExtractPage() {
  const router = useRouter();
  const [text, setText] = useState("");
  const [result, setResult] = useState<ExtractResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function submit() {
    setError(null);
    setResult(null);
    try {
      const res = await authFetch("/extract", {
        method: "POST",
        body: JSON.stringify({ text }),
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
      const data: ExtractResponse = await res.json();
      setResult(data);
    } catch {
      setError("Could not reach the backend.");
    }
  }

  return (
    <main>
      <h1>Extract — Named Entity Recognition</h1>
      <textarea
        value={text}
        onChange={(e) => setText(e.target.value)}
        rows={5}
        cols={60}
        placeholder="Enter text to extract entities..."
      />
      <br />
      <button onClick={submit} disabled={!text}>Extract</button>

      {error && <p style={{ color: "red" }}>{error}</p>}

      {result && (
        <div>
          <h2>Entities ({result.entities.length})</h2>
          <div>
            {result.entities.map((ent, i) => (
              <span
                key={i}
                data-testid="entity-span"
                style={{
                  display: "inline-block",
                  margin: "4px",
                  padding: "2px 6px",
                  background: "#e0f0ff",
                  borderRadius: "4px",
                  fontSize: "0.9rem",
                }}
              >
                <strong>{ent.text}</strong>{" "}
                <em style={{ color: "#555" }}>[{ent.label}]</em>{" "}
                <small>({ent.start}–{ent.end})</small>
              </span>
            ))}
          </div>
        </div>
      )}
    </main>
  );
}