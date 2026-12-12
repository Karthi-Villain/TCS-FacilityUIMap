import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react";

function normalizeBase(raw?: string): string {
  const cleaned = (raw || "").trim().replace(/^\/+|\/+$/g, "");
  return cleaned ? `/${cleaned}/` : "/";
}

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), "");
  const base = normalizeBase(env.VITE_BASE_PATH);
  const apiPrefix = base === "/" ? "/api" : `${base}api`;

  return {
    base,
    plugins: [react()],
    server: {
      port: 5173,
      proxy: {
        [apiPrefix]: {
          target: "http://127.0.0.1:8000",
          changeOrigin: true,
        },
      },
    },
  };
});
