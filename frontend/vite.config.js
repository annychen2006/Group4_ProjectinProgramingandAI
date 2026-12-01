import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// In development the page is served by Vite (port 5173) and the API by Flask
// (port 5000, see app.py), so /api requests are passed on to Flask.
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: { "/api": "http://127.0.0.1:5000" },
  },
});
