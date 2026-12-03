import "@fontsource/epilogue/latin-800.css";
import "@fontsource/inter/latin-400.css";
import "@fontsource/inter/latin-500.css";
import "@fontsource/inter/latin-600.css";
import "@fontsource/ibm-plex-mono/latin-500.css";
import "@fontsource/ibm-plex-mono/latin-600.css";
import "./styles.css";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { App, preloadChapter, routePath } from "./App";
import { engineData } from "./data/engineData";
import { typesData } from "./data/typesData";
import { applyTheme } from "./theme";

applyTheme(document);
const root = document.getElementById("root");
if (!root) throw new Error("index.html has no #root element");
const path = routePath(window.location.pathname);
if (path === "/why" || path === "/try") {
  // Start the chapter's data with its code, not after it renders. Errors surface where the chapter reads the data.
  engineData().catch(() => undefined);
  typesData().catch(() => undefined);
}
await preloadChapter(path);
createRoot(root).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
