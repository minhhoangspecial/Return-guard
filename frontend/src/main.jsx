import React from "react";
import { createRoot } from "react-dom/client";
import App from "./App.jsx";
import { LegalPage } from "./components/legal/LegalPage.jsx";
import { HolidayReturnsPage } from "./components/stores/HolidayReturnsPage.jsx";
import { StoreGuidePage } from "./components/stores/StoreGuidePage.jsx";
import { StoresDirectoryPage } from "./components/stores/StoresDirectoryPage.jsx";
import "./index.css";

const LEGAL_ROUTE_MAP = {
  "/disclaimer": "disclaimer",
  "/privacy": "privacy",
  "/terms": "terms",
};

function Root() {
  const pathname = window.location.pathname.replace(/\/+$/, "") || "/";
  const legalKind = LEGAL_ROUTE_MAP[pathname];
  if (legalKind) return <LegalPage kind={legalKind} />;
  if (pathname === "/stores") return <StoresDirectoryPage />;
  if (pathname === "/holiday-returns-2026") return <HolidayReturnsPage />;
  if (pathname.startsWith("/stores/")) {
    const slug = decodeURIComponent(pathname.slice("/stores/".length));
    return <StoreGuidePage slug={slug} />;
  }
  return <App />;
}

createRoot(document.getElementById("root")).render(<Root />);
