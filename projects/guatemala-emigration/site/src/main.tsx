import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { App } from "./App";
import "./fonts.css";
import "./tokens.css";
import "./styles.css";
import "./print.css";
import { scrollToHashTarget } from "./hashTarget";
import { keepPlace } from "./keepPlace";
import { notePlace, returnToPlace } from "./returnToPlace";

const root = document.getElementById("root");
if (!root) throw new Error("missing #root");
createRoot(root).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
notePlace();
keepPlace(root);
if (!returnToPlace(root)) scrollToHashTarget(root);
