import "@fontsource/epilogue/latin-800.css";
import "@fontsource/inter/latin-400.css";
import "@fontsource/inter/latin-500.css";
import "@fontsource/inter/latin-600.css";
import "@fontsource/ibm-plex-mono/latin-500.css";
import "@fontsource/ibm-plex-mono/latin-600.css";
import "./styles.css";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { App, CHAPTER_CODE, preloadChapter, routePath } from "./App";
import { fontsLoaded } from "./app/fonts";
import { applyTheme } from "./theme";

applyTheme(document);
const root = document.getElementById("root");
if (!root) throw new Error("index.html has no #root element");
const path = routePath(window.location.pathname);
if (path === "/why" || path === "/try") {
  // Start the chapter's data with its code, not after it renders. Imported lazily, so the engine's loader stays out of
  // the first load. Errors surface where the chapter reads the data.
  import("./data/engineData").then((m) => m.engineData()).catch(() => undefined);
  import("./data/typesData").then((m) => m.typesData()).catch(() => undefined);
}
if (path === "/why") {
  import("./data/personaData").then((m) => m.personaData()).catch(() => undefined);
}
if (path === "/trust") {
  import("./data/evidenceData").then((m) => m.evidenceData()).catch(() => undefined);
}
if (path === "/persona") {
  import("./data/personaData").then((m) => m.personaData()).catch(() => undefined);
  import("./data/typesData").then((m) => m.typesData()).catch(() => undefined);
}
if (CHAPTER_CODE[path]) {
  await Promise.all([preloadChapter(path), fontsLoaded()]);
}
createRoot(root).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
