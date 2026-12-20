import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// Static site: no server. The manifest lets CI measure the entry chunk (SITE.md §5).
export default defineConfig({
  plugins: [react()],
  build: { target: "es2023", manifest: true, sourcemap: false, chunkSizeWarningLimit: 600 },
});
