import React, { useState } from "react";
import AuditPage from "./pages/AuditPage";
import ChatPage from "./pages/ChatPage";
import DocumentsPage from "./pages/DocumentsPage";
import EvaluationPage from "./pages/EvaluationPage";

const TABS = [
  { id: "chat", label: "Q&A Chat" },
  { id: "documents", label: "Documents" },
  { id: "audit", label: "Guardrails Audit" },
  { id: "eval", label: "RAGAS Metrics" },
];

export default function App() {
  const [activeTab, setActiveTab] = useState("chat");

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <h1>Enterprise RAG</h1>
          <p>Guarded Document Intelligence</p>
        </div>
        <nav className="nav-list">
          {TABS.map((tab) => (
            <button
              key={tab.id}
              type="button"
              className={`nav-btn ${activeTab === tab.id ? "active" : ""}`}
              onClick={() => setActiveTab(tab.id)}
            >
              {tab.label}
            </button>
          ))}
        </nav>
      </aside>
      <main className="main-content">
        {activeTab === "chat" && <ChatPage />}
        {activeTab === "documents" && <DocumentsPage />}
        {activeTab === "audit" && <AuditPage />}
        {activeTab === "eval" && <EvaluationPage />}
      </main>
    </div>
  );
}
