// Before anything that validates with zod (IR-823).
import "./lib/zodConfig";
import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App";
// Fonts are self-hosted (IR-356), so no request leaves for a font CDN.
import "@fontsource-variable/inter";
import "@fontsource/eb-garamond/latin-600.css";
import "./index.css";

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);
