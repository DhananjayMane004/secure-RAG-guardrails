import React, { useEffect, useState } from "react";
import { fetchEvaluationRuns } from "../services/api";

function MetricBar({ label, value }) {
  const pct = Math.round((value ?? 0) * 100);
  return (
    <div style={{ marginBottom: "0.85rem" }}>
      <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.9rem" }}>
        <span>{label}</span>
        <strong>{value != null ? `${pct}%` : "N/A"}</strong>
      </div>
      <div className="metric-bar-bg">
        <div className="metric-bar-fill" style={{ width: `${pct}%` }} />
      </div>
    </div>
  );
}

export default function EvaluationPage() {
  const [runs, setRuns] = useState([]);

  useEffect(() => {
    fetchEvaluationRuns()
      .then((d) => setRuns(d.runs || []))
      .catch(() => setRuns([]));
  }, []);

  const latest = runs[0];

  return (
    <section>
      <header className="page-header">
        <h2>RAGAS Evaluation Dashboard</h2>
        <p>Retrieval precision/recall and answer faithfulness benchmarks.</p>
      </header>

      <div className="card">
        {latest ? (
          <>
            <h3 style={{ marginBottom: "1rem", fontSize: "1rem" }}>
              Latest Run: {latest.dataset_name}
            </h3>
            <MetricBar label="Context Precision" value={latest.context_precision} />
            <MetricBar label="Context Recall" value={latest.context_recall} />
            <MetricBar label="Faithfulness" value={latest.faithfulness} />
            <MetricBar label="Answer Relevancy" value={latest.answer_relevancy} />
          </>
        ) : (
          <p style={{ color: "var(--text-secondary)" }}>
            No RAGAS evaluation runs recorded yet.
          </p>
        )}
      </div>
    </section>
  );
}
