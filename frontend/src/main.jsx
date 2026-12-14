import React from "react";
import { createRoot } from "react-dom/client";
import App from "./App.jsx";
import { LegalPage } from "./components/legal/LegalPage.jsx";
import "./index.css";

const LEGAL_ROUTE_MAP = {
  "/disclaimer": "disclaimer",
  "/privacy": "privacy",
  "/terms": "terms",
};

function Root() {
  const pathname = window.location.pathname.replace(/\/+$/, "") || "/";
  const legalKind = LEGAL_ROUTE_MAP[pathname];
  return legalKind ? <LegalPage kind={legalKind} /> : <App />;
}

createRoot(document.getElementById("root")).render(<Root />);
