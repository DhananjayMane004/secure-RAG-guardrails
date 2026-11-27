const API_BASE = import.meta.env.VITE_API_BASE_URL || "/api/v1";

export async function ingestDocument(file, accessLevel = "internal") {
  const formData = new FormData();
  formData.append("file", file);
  formData.append("access_level", accessLevel);

  const res = await fetch(`${API_BASE}/ingest`, {
    method: "POST",
    body: formData,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || "Failed to ingest document");
  }
  return res.json();
}

export async function fetchDocuments() {
  const res = await fetch(`${API_BASE}/documents`);
  if (!res.ok) throw new Error("Failed to load documents");
  return res.json();
}

export async function deleteDocument(documentId) {
  const res = await fetch(`${API_BASE}/documents/${documentId}`, {
    method: "DELETE",
  });
  if (!res.ok) throw new Error("Failed to delete document");
  return res.json();
}

export async function fetchGuardrailLogs({ action = "", stage = "" } = {}) {
  const params = new URLSearchParams();
  if (action) params.set("action", action);
  if (stage) params.set("stage", stage);

  const qs = params.toString();
  const res = await fetch(`${API_BASE}/audit/guardrails${qs ? `?${qs}` : ""}`);
  if (!res.ok) throw new Error("Failed to load guardrail audit logs");
  return res.json();
}

export async function fetchEvaluationRuns() {
  const res = await fetch(`${API_BASE}/evaluate`);
  if (!res.ok) throw new Error("Failed to load evaluation runs");
  return res.json();
}

export async function runEvaluation(payload) {
  const res = await fetch(`${API_BASE}/evaluate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error("Failed to run evaluation");
  return res.json();
}

export async function streamQuery(payload, { onMetadata, onToken, onDone }) {
  const res = await fetch(`${API_BASE}/query/stream`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    throw new Error("Query request failed");
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder("utf-8");
  let buffer = "";

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    const events = buffer.split("\n\n");
    buffer = events.pop() || "";

    for (const block of events) {
      const lines = block.split("\n");
      const eventLine = lines.find((l) => l.startsWith("event:"));
      const dataLine = lines.find((l) => l.startsWith("data:"));
      if (!eventLine || !dataLine) continue;

      const eventType = eventLine.replace("event:", "").trim();
      const data = JSON.parse(dataLine.replace("data:", "").trim());

      if (eventType === "metadata" && onMetadata) onMetadata(data);
      if (eventType === "token" && onToken) onToken(data.token);
      if (eventType === "done" && onDone) onDone(data);
    }
  }
}
