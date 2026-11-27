import React, { useEffect, useState } from "react";
import { deleteDocument, fetchDocuments, ingestDocument } from "../services/api";

export default function DocumentsPage() {
  const [documents, setDocuments] = useState([]);
  const [file, setFile] = useState(null);
  const [accessLevel, setAccessLevel] = useState("internal");
  const [statusMsg, setStatusMsg] = useState("");
  const [uploading, setUploading] = useState(false);

  async function loadDocs() {
    try {
      const data = await fetchDocuments();
      setDocuments(data.documents || []);
    } catch (err) {
      setStatusMsg(err.message);
    }
  }

  useEffect(() => {
    loadDocs();
  }, []);

  async function handleUpload(e) {
    e.preventDefault();
    if (!file || uploading) return;
    setUploading(true);
    setStatusMsg("");
    try {
      const res = await ingestDocument(file, accessLevel);
      setStatusMsg(
        `Ingested ${res.filename} (${res.chunk_count} chunks, ${res.pii_redacted_chunks} PII-redacted).`
      );
      setFile(null);
      e.target.reset();
      await loadDocs();
    } catch (err) {
      setStatusMsg(err.message);
    } finally {
      setUploading(false);
    }
  }

  async function handleDelete(id) {
    try {
      await deleteDocument(id);
      await loadDocs();
    } catch (err) {
      setStatusMsg(err.message);
    }
  }

  return (
    <section>
      <header className="page-header">
        <h2>Document Ingestion &amp; Inventory</h2>
        <p>Upload PDF, DOCX, TXT, Markdown, or CSV files for PII-safe indexing.</p>
      </header>

      <form className="card" onSubmit={handleUpload}>
        <div className="form-row">
          <input
            type="file"
            accept=".pdf,.docx,.txt,.md,.csv"
            onChange={(e) => setFile(e.target.files?.[0] || null)}
          />
          <select value={accessLevel} onChange={(e) => setAccessLevel(e.target.value)}>
            <option value="internal">Internal</option>
            <option value="confidential">Confidential</option>
            <option value="restricted">Restricted</option>
          </select>
          <button type="submit" className="btn" disabled={!file || uploading}>
            {uploading ? "Ingesting..." : "Upload & Index"}
          </button>
        </div>
        {statusMsg && (
          <p style={{ marginTop: "0.75rem", color: "var(--accent)", fontSize: "0.9rem" }}>
            {statusMsg}
          </p>
        )}
      </form>

      <div className="card">
        <table className="data-table">
          <thead>
            <tr>
              <th>Filename</th>
              <th>Type</th>
              <th>Access</th>
              <th>Chunks</th>
              <th>Status</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>
            {documents.map((doc) => (
              <tr key={doc.id}>
                <td>{doc.filename}</td>
                <td>{doc.file_type}</td>
                <td>{doc.access_level}</td>
                <td>{doc.chunk_count}</td>
                <td>{doc.status}</td>
                <td>
                  <button
                    type="button"
                    className="btn btn-danger"
                    onClick={() => handleDelete(doc.id)}
                  >
                    Delete
                  </button>
                </td>
              </tr>
            ))}
            {documents.length === 0 && (
              <tr>
                <td colSpan={6} style={{ color: "var(--text-secondary)" }}>
                  No documents ingested yet.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </section>
  );
}
