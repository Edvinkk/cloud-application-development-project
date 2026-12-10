import { defineConfig } from "vite"
import react from "@vitejs/plugin-react"

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      // Send API requests to the local FastAPI server
      "/api": "http://127.0.0.1:8000",
    },
  },
})