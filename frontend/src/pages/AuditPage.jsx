import React, { useEffect, useState } from "react";
import GuardrailBadge from "../components/GuardrailBadge";
import { fetchGuardrailLogs } from "../services/api";

export default function AuditPage() {
  const [logs, setLogs] = useState([]);
  const [actionFilter, setActionFilter] = useState("");
  const [stageFilter, setStageFilter] = useState("");

  async function loadLogs() {
    try {
      const data = await fetchGuardrailLogs({
        action: actionFilter,
        stage: stageFilter,
      });
      setLogs(data.logs || []);
    } catch {
      setLogs([]);
    }
  }

  useEffect(() => {
    loadLogs();
  }, [actionFilter, stageFilter]);

  return (
    <section>
      <header className="page-header">
        <h2>Guardrails Audit Log</h2>
        <p>Inspect prompt injection blocks, PII redactions, and hallucination checks.</p>
      </header>

      <div className="card form-row">
        <select value={actionFilter} onChange={(e) => setActionFilter(e.target.value)}>
          <option value="">All Actions</option>
          <option value="allowed">Allowed</option>
          <option value="redacted">Redacted</option>
          <option value="blocked">Blocked</option>
        </select>
        <select value={stageFilter} onChange={(e) => setStageFilter(e.target.value)}>
          <option value="">All Stages</option>
          <option value="input">Input</option>
          <option value="output">Output</option>
        </select>
        <button type="button" className="btn" onClick={loadLogs}>
          Refresh
        </button>
      </div>

      <div className="card">
        <table className="data-table">
          <thead>
            <tr>
              <th>Stage</th>
              <th>Guardrail</th>
              <th>Action</th>
              <th>Request ID</th>
              <th>Details</th>
            </tr>
          </thead>
          <tbody>
            {logs.map((log) => (
              <tr key={log.id}>
                <td>{log.stage}</td>
                <td>{log.guardrail_type}</td>
                <td>
                  <GuardrailBadge label="" action={log.action_taken} />
                </td>
                <td>{log.request_id.slice(0, 8)}...</td>
                <td style={{ fontSize: "0.8rem", color: "var(--text-secondary)" }}>
                  {JSON.stringify(log.details)}
                </td>
              </tr>
            ))}
            {logs.length === 0 && (
              <tr>
                <td colSpan={5} style={{ color: "var(--text-secondary)" }}>
                  No guardrail audit events recorded.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </section>
  );
}
