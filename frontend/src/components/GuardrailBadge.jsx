import React from "react";

export default function GuardrailBadge({ label, action }) {
  const normalized = action || "allowed";
  return (
    <span className={`badge badge-${normalized}`}>
      {label}: {normalized}
    </span>
  );
}
