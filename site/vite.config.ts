import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// Static site: no server. The manifest lets CI measure the entry chunk (M3 plan, section 6).
export default defineConfig({
  plugins: [react()],
  build: { target: "es2023", manifest: true, sourcemap: false, chunkSizeWarningLimit: 600 },
});
