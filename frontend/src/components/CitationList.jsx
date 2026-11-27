import React from "react";

export default function CitationList({ citations }) {
  if (!citations || citations.length === 0) return null;

  return (
    <div className="citations-grid">
      {citations.map((c) => (
        <div key={c.chunk_id} className="citation-item">
          <strong>
            {c.filename || "Document"} (p.{c.page_number})
          </strong>
          <div style={{ color: "var(--text-secondary)", margin: "0.2rem 0" }}>
            Score: {c.score}
          </div>
          <p>{c.snippet}</p>
        </div>
      ))}
    </div>
  );
}
