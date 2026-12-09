import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react()],
  // Vite reads env vars from the repo root, so a single `.env` configures
  // both the backend and the frontend.
  envDir: "../../",
  server: {
    port: 5173,
  },
});
