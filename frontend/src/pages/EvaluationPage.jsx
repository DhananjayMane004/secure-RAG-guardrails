import React, { useEffect, useState } from "react";
import { fetchEvaluationRuns, runEvaluation } from "../services/api";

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
  const [question, setQuestion] = useState("");
  const [groundTruth, setGroundTruth] = useState("");
  const [running, setRunning] = useState(false);
  const [error, setError] = useState("");

  async function loadRuns() {
    try {
      const d = await fetchEvaluationRuns();
      setRuns(d.runs || []);
    } catch {
      setRuns([]);
    }
  }

  useEffect(() => {
    loadRuns();
  }, []);

  async function handleRunEval(e) {
    e.preventDefault();
    if (!question.trim() || !groundTruth.trim() || running) return;
    setRunning(true);
    setError("");
    try {
      await runEvaluation({
        dataset_name: "ui_benchmark",
        samples: [{ question: question.trim(), ground_truth: groundTruth.trim() }],
      });
      setQuestion("");
      setGroundTruth("");
      await loadRuns();
    } catch (err) {
      setError(err.message);
    } finally {
      setRunning(false);
    }
  }

  const latest = runs[0];

  return (
    <section>
      <header className="page-header">
        <h2>RAGAS Evaluation Dashboard</h2>
        <p>Retrieval precision/recall and answer faithfulness benchmarks.</p>
      </header>

      <form className="card" onSubmit={handleRunEval}>
        <div className="form-row">
          <input
            type="text"
            className="query-input"
            placeholder="Evaluation question..."
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
          />
          <input
            type="text"
            className="query-input"
            placeholder="Expected ground truth answer..."
            value={groundTruth}
            onChange={(e) => setGroundTruth(e.target.value)}
          />
          <button type="submit" className="btn" disabled={running}>
            {running ? "Evaluating..." : "Run RAGAS"}
          </button>
        </div>
        {error && (
          <p style={{ marginTop: "0.6rem", color: "var(--danger)", fontSize: "0.88rem" }}>
            {error}
          </p>
        )}
      </form>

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
