import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { App } from "./App";
import "./fonts.css";
import "./tokens.css";
import "./styles.css";
import { scrollToHashTarget } from "./hashTarget";
import { notePlace, returnToPlace } from "./returnToPlace";

const root = document.getElementById("root");
if (!root) throw new Error("missing #root");
createRoot(root).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
notePlace();
if (!returnToPlace(root)) scrollToHashTarget(root);
