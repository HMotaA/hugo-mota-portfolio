import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// Static site: no server. No build manifest: it would be served with the site, and nothing reads it.
export default defineConfig({
  plugins: [react()],
  build: { target: "es2023", sourcemap: false, chunkSizeWarningLimit: 600 },
});
