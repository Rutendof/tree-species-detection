import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react";

/** Production builds get a Content-Security-Policy: scripts only from this site, no inline
 *  script, no plugins, and network access only to this site, the API and the map tiles. */
function csp(apiOrigin) {
  return {
    name: "tsd-csp",
    apply: "build",
    transformIndexHtml(html) {
      const policy = [
        "default-src 'self'",
        "script-src 'self'",
        "style-src 'self' 'unsafe-inline'", // MapLibre positions markers with inline style attributes
        "img-src 'self' data: blob: https://tile.openstreetmap.org https://*.tile.openstreetmap.org",
        `connect-src 'self' ${apiOrigin} https://tile.openstreetmap.org https://*.tile.openstreetmap.org`,
        "worker-src 'self' blob:",
        "child-src blob:",
        "font-src 'self'",
        "manifest-src 'self'",
        "object-src 'none'",
        "base-uri 'self'",
        "form-action 'none'",
      ].join("; ");
      return html.replace("<head>", `<head>\n    <meta http-equiv="Content-Security-Policy" content="${policy}" />`);
    },
  };
}

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), "");
  const api = new URL(env.VITE_API_URL || "http://localhost:8000").origin;
  return {
    plugins: [react(), csp(api)],
    test: { environment: "jsdom", setupFiles: "./src/setup.js", globals: true },
  };
});
