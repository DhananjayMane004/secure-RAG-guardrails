import React, { useState } from "react";
import CitationList from "../components/CitationList";
import GuardrailBadge from "../components/GuardrailBadge";
import { streamQuery } from "../services/api";

export default function ChatPage() {
  const [query, setQuery] = useState("");
  const [accessLevel, setAccessLevel] = useState("internal");
  const [useRewrite, setUseRewrite] = useState(true);
  const [useReranker, setUseReranker] = useState(true);
  const [loading, setLoading] = useState(false);
  const [messages, setMessages] = useState([]);

  async function handleSubmit(e) {
    e.preventDefault();
    if (!query.trim() || loading) return;

    const userText = query.trim();
    setQuery("");
    setLoading(true);

    const entryId = Date.now();
    setMessages((prev) => [
      ...prev,
      {
        id: entryId,
        query: userText,
        answer: "",
        status: "streaming",
        inputAction: "allowed",
        outputAction: "allowed",
        citations: [],
      },
    ]);

    try {
      await streamQuery(
        {
          query: userText,
          access_levels: accessLevel === "all" ? null : [accessLevel],
          use_query_rewrite: useRewrite,
          use_reranker: useReranker,
        },
        {
          onMetadata: (meta) => {
            setMessages((prev) =>
              prev.map((m) =>
                m.id === entryId
                  ? {
                      ...m,
                      status: meta.status,
                      inputAction: meta.input_guardrail_action,
                      outputAction: meta.output_guardrail_action,
                      citations: meta.citations || [],
                    }
                  : m
              )
            );
          },
          onToken: (token) => {
            setMessages((prev) =>
              prev.map((m) =>
                m.id === entryId ? { ...m, answer: m.answer + token } : m
              )
            );
          },
        }
      );
    } catch (err) {
      setMessages((prev) =>
        prev.map((m) =>
          m.id === entryId ? { ...m, status: "error", answer: err.message } : m
        )
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <section>
      <header className="page-header">
        <h2>Secure Enterprise Q&amp;A</h2>
        <p>Hybrid BM25 + vector retrieval with input/output LLM guardrails.</p>
      </header>

      <div className="chat-log">
        {messages.map((m) => (
          <article key={m.id} className="message-card">
            <div className="message-meta">
              <strong>Query:</strong> {m.query}
              <GuardrailBadge label="Input" action={m.inputAction} />
              <GuardrailBadge label="Output" action={m.outputAction} />
            </div>
            <p style={{ whiteSpace: "pre-wrap" }}>{m.answer || "..."}</p>
            <CitationList citations={m.citations} />
          </article>
        ))}
      </div>

      <form className="card" onSubmit={handleSubmit}>
        <div className="form-row">
          <input
            type="text"
            className="query-input"
            placeholder="Ask a question across enterprise documents..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
          <select value={accessLevel} onChange={(e) => setAccessLevel(e.target.value)}>
            <option value="internal">Access: Internal</option>
            <option value="confidential">Access: Confidential</option>
            <option value="all">Access: All</option>
          </select>
          <button type="submit" className="btn" disabled={loading}>
            {loading ? "Running..." : "Ask"}
          </button>
        </div>
        <div className="form-row" style={{ marginTop: "0.75rem", fontSize: "0.85rem" }}>
          <label>
            <input
              type="checkbox"
              checked={useRewrite}
              onChange={(e) => setUseRewrite(e.target.checked)}
            />{" "}
            Query Rewriting
          </label>
          <label>
            <input
              type="checkbox"
              checked={useReranker}
              onChange={(e) => setUseReranker(e.target.checked)}
            />{" "}
            Cross-Encoder Reranking
          </label>
        </div>
      </form>
    </section>
  );
}
