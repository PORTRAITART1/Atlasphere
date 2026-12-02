// vite.config.ts
import { defineConfig } from "file:///workspace/app/frontend/node_modules/.pnpm/vite@5.4.21_@types+node@22.19.15_terser@5.46.1/node_modules/vite/dist/node/index.js";
import react from "file:///workspace/app/frontend/node_modules/.pnpm/@vitejs+plugin-react-swc@3.11.0_vite@5.4.21_@types+node@22.19.15_terser@5.46.1_/node_modules/@vitejs/plugin-react-swc/index.js";
import path4 from "path";
import fs3 from "fs";
import { viteSourceLocator } from "file:///workspace/app/frontend/node_modules/.pnpm/@metagptx+vite-plugin-source-locator@0.0.16_rollup@4.60.1_vite@5.4.21_@types+node@22.19.15_terser@5.46.1_/node_modules/@metagptx/vite-plugin-source-locator/dist/index.mjs";
import { vitePrerenderPlugin } from "file:///workspace/app/frontend/node_modules/.pnpm/vite-prerender-plugin@0.5.13_vite@5.4.21_@types+node@22.19.15_terser@5.46.1_/node_modules/vite-prerender-plugin/src/index.js";
import Sitemap from "file:///workspace/app/frontend/node_modules/.pnpm/vite-plugin-sitemap@0.8.2/node_modules/vite-plugin-sitemap/dist/index.js";

// prerender/blog-routes.js
import path2 from "node:path";

// prerender/utils.js
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
var __vite_injected_original_import_meta_url = "file:///workspace/app/frontend/prerender/utils.js";
var currentFile = fileURLToPath(__vite_injected_original_import_meta_url);
var __dirname2 = path.dirname(currentFile);
var projectRoot = path.resolve(__dirname2, "..");
var seoContentDir = path.resolve(projectRoot, "seo", "content");
function normalizeRouteFromMarkdown(relativePath) {
  const normalized = relativePath.replace(/\\/g, "/").replace(/\/index\.md$/, "").replace(/\.md$/, "");
  return normalized ? `/blog/${normalized}/` : "/blog/";
}
function collectMarkdownFiles(dir, bucket = []) {
  if (!fs.existsSync(dir)) {
    return bucket;
  }
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    if (entry.name.startsWith(".")) {
      continue;
    }
    const fullPath = path.join(dir, entry.name);
    if (entry.isDirectory()) {
      collectMarkdownFiles(fullPath, bucket);
      continue;
    }
    if (entry.isFile() && entry.name.endsWith(".md")) {
      bucket.push(fullPath);
    }
  }
  return bucket;
}

// prerender/blog-routes.js
function getBlogRoutes() {
  const routes = /* @__PURE__ */ new Set(["/blog/"]);
  for (const filePath of collectMarkdownFiles(seoContentDir)) {
    const relativePath = path2.relative(seoContentDir, filePath);
    routes.add(normalizeRouteFromMarkdown(relativePath));
  }
  return Array.from(routes).sort();
}

// prerender/blog-sitemap.js
import fs2 from "node:fs";
import path3 from "node:path";
function collectMarkdownLastmod(dir) {
  const bucket = {};
  for (const fullPath of collectMarkdownFiles(dir)) {
    const relativePath = path3.relative(seoContentDir, fullPath);
    const route = normalizeRouteFromMarkdown(relativePath);
    bucket[route] = fs2.statSync(fullPath).mtime;
  }
  return bucket;
}
function getLatestContentMtime(lastmodMap) {
  const dates = Object.values(lastmodMap).filter((value) => value instanceof Date);
  if (dates.length === 0) {
    return void 0;
  }
  return new Date(Math.max(...dates.map((date) => date.getTime())));
}
function getSitemapLastmod() {
  const contentLastmod = collectMarkdownLastmod(seoContentDir);
  const latestContentMtime = getLatestContentMtime(contentLastmod);
  return {
    ...latestContentMtime ? { "/blog/": latestContentMtime } : {},
    ...contentLastmod
  };
}

// vite.config.ts
var __vite_injected_original_dirname = "/workspace/app/frontend";
function piValidationKeyPlugin() {
  return {
    name: "pi-validation-key",
    configureServer(server) {
      server.middlewares.use((req, res, next) => {
        const url = req.url?.split("?")[0];
        if (url === "/validation-key.txt") {
          const filePath = path4.resolve(__vite_injected_original_dirname, "public/validation-key.txt");
          try {
            const content = fs3.readFileSync(filePath, "utf-8");
            res.setHeader("Content-Type", "text/plain; charset=utf-8");
            res.setHeader("Cache-Control", "no-cache, no-store, must-revalidate");
            res.setHeader("X-Content-Type-Options", "nosniff");
            res.setHeader("Access-Control-Allow-Origin", "*");
            res.statusCode = 200;
            res.end(content);
            return;
          } catch (e) {
            next();
            return;
          }
        }
        next();
      });
    }
  };
}
function escapeHtmlAttr(str) {
  return str.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#39;");
}
process.env.VITE_APP_TITLE ??= "Atlasphere";
process.env.VITE_APP_DESCRIPTION ??= "Gouvernance d\xE9centralis\xE9e pour Pi Network. Votez, financez et construisez l'avenir de votre communaut\xE9.";
process.env.VITE_APP_TITLE = escapeHtmlAttr(process.env.VITE_APP_TITLE);
process.env.VITE_APP_DESCRIPTION = escapeHtmlAttr(process.env.VITE_APP_DESCRIPTION);
process.env.VITE_APP_LOGO_URL ??= process.env.OVERVIEW_LOGO_URL ?? "/icons/icon-192.png";
var vite_config_default = defineConfig(({ command }) => {
  const blogPrerenderRoutes = command === "build" ? getBlogRoutes() : [];
  return {
    plugins: [
      piValidationKeyPlugin(),
      viteSourceLocator({
        prefix: "mgx"
        // Prefix used to identify source locations; do not change.
      }),
      react(),
      Sitemap({
        hostname: process.env.VITE_SITE_URL || "https://atlasphere.com",
        lastmod: getSitemapLastmod(),
        readable: true,
        generateRobotsTxt: true
      }),
      ...blogPrerenderRoutes.length > 0 ? vitePrerenderPlugin({
        renderTarget: "#root",
        prerenderScript: path4.resolve(__vite_injected_original_dirname, "prerender/blog.js"),
        additionalPrerenderRoutes: blogPrerenderRoutes
      }) : []
    ],
    resolve: {
      alias: {
        "@": path4.resolve(__vite_injected_original_dirname, "./src")
      }
    },
    server: {
      host: "0.0.0.0",
      // Listen on all network interfaces.
      port: parseInt(process.env.VITE_PORT || "3000"),
      proxy: {
        "/api": {
          target: `http://localhost:8000`,
          changeOrigin: true
        },
        "/validation-key.txt": {
          target: `http://localhost:8000`,
          changeOrigin: true,
          rewrite: () => "/validation-key.txt"
        }
      },
      watch: { usePolling: true, interval: 600 }
    },
    build: {
      rollupOptions: {
        output: {
          manualChunks: {
            // Vendor chunks
            "react-vendor": ["react", "react-dom"],
            "router-vendor": ["react-router-dom"],
            "ui-vendor": [
              "@radix-ui/react-accordion",
              "@radix-ui/react-alert-dialog",
              "@radix-ui/react-aspect-ratio",
              "@radix-ui/react-avatar",
              "@radix-ui/react-checkbox",
              "@radix-ui/react-collapsible",
              "@radix-ui/react-context-menu",
              "@radix-ui/react-dialog",
              "@radix-ui/react-dropdown-menu",
              "@radix-ui/react-hover-card",
              "@radix-ui/react-label",
              "@radix-ui/react-menubar",
              "@radix-ui/react-navigation-menu",
              "@radix-ui/react-popover",
              "@radix-ui/react-progress",
              "@radix-ui/react-radio-group",
              "@radix-ui/react-scroll-area",
              "@radix-ui/react-select",
              "@radix-ui/react-separator",
              "@radix-ui/react-slider",
              "@radix-ui/react-slot",
              "@radix-ui/react-switch",
              "@radix-ui/react-tabs",
              "@radix-ui/react-toast",
              "@radix-ui/react-toggle",
              "@radix-ui/react-toggle-group",
              "@radix-ui/react-tooltip"
            ],
            "form-vendor": ["react-hook-form", "@hookform/resolvers", "zod"],
            "utils-vendor": [
              "axios",
              "clsx",
              "tailwind-merge",
              "class-variance-authority",
              "date-fns",
              "lucide-react"
            ],
            "query-vendor": ["@tanstack/react-query"]
          }
        }
      },
      chunkSizeWarningLimit: 1e3
    }
  };
});
export {
  vite_config_default as default
};
//# sourceMappingURL=data:application/json;base64,ewogICJ2ZXJzaW9uIjogMywKICAic291cmNlcyI6IFsidml0ZS5jb25maWcudHMiLCAicHJlcmVuZGVyL2Jsb2ctcm91dGVzLmpzIiwgInByZXJlbmRlci91dGlscy5qcyIsICJwcmVyZW5kZXIvYmxvZy1zaXRlbWFwLmpzIl0sCiAgInNvdXJjZXNDb250ZW50IjogWyJjb25zdCBfX3ZpdGVfaW5qZWN0ZWRfb3JpZ2luYWxfZGlybmFtZSA9IFwiL3dvcmtzcGFjZS9hcHAvZnJvbnRlbmRcIjtjb25zdCBfX3ZpdGVfaW5qZWN0ZWRfb3JpZ2luYWxfZmlsZW5hbWUgPSBcIi93b3Jrc3BhY2UvYXBwL2Zyb250ZW5kL3ZpdGUuY29uZmlnLnRzXCI7Y29uc3QgX192aXRlX2luamVjdGVkX29yaWdpbmFsX2ltcG9ydF9tZXRhX3VybCA9IFwiZmlsZTovLy93b3Jrc3BhY2UvYXBwL2Zyb250ZW5kL3ZpdGUuY29uZmlnLnRzXCI7aW1wb3J0IHsgZGVmaW5lQ29uZmlnIH0gZnJvbSAndml0ZSc7XG5pbXBvcnQgcmVhY3QgZnJvbSAnQHZpdGVqcy9wbHVnaW4tcmVhY3Qtc3djJztcbmltcG9ydCBwYXRoIGZyb20gJ3BhdGgnO1xuaW1wb3J0IGZzIGZyb20gJ2ZzJztcbmltcG9ydCB7IHZpdGVTb3VyY2VMb2NhdG9yIH0gZnJvbSAnQG1ldGFncHR4L3ZpdGUtcGx1Z2luLXNvdXJjZS1sb2NhdG9yJztcbmltcG9ydCB7IHZpdGVQcmVyZW5kZXJQbHVnaW4gfSBmcm9tICd2aXRlLXByZXJlbmRlci1wbHVnaW4nO1xuaW1wb3J0IFNpdGVtYXAgZnJvbSAndml0ZS1wbHVnaW4tc2l0ZW1hcCc7XG5pbXBvcnQgeyBnZXRCbG9nUm91dGVzIH0gZnJvbSAnLi9wcmVyZW5kZXIvYmxvZy1yb3V0ZXMuanMnO1xuaW1wb3J0IHsgZ2V0U2l0ZW1hcExhc3Rtb2QgfSBmcm9tICcuL3ByZXJlbmRlci9ibG9nLXNpdGVtYXAuanMnO1xuXG4vKipcbiAqIFBsdWdpbiBWaXRlIHBvdXIgc2VydmlyIHZhbGlkYXRpb24ta2V5LnR4dCBlbiB0ZXh0ZSBicnV0LFxuICogYXZhbnQgdG91dCBtaWRkbGV3YXJlIFNQQSBvdSBwcmVyZW5kZXIuXG4gKiBDZWxhIGdhcmFudGl0IHF1ZSBQaSBOZXR3b3JrIHBldXQgdmFsaWRlciBsZSBkb21haW5lLlxuICovXG5mdW5jdGlvbiBwaVZhbGlkYXRpb25LZXlQbHVnaW4oKSB7XG4gIHJldHVybiB7XG4gICAgbmFtZTogJ3BpLXZhbGlkYXRpb24ta2V5JyxcbiAgICBjb25maWd1cmVTZXJ2ZXIoc2VydmVyOiBhbnkpIHtcbiAgICAgIC8vIFVzZSBzZXJ2ZXIubWlkZGxld2FyZXMudXNlIHRvIGFkZCBtaWRkbGV3YXJlIEJFRk9SRSBWaXRlJ3MgYnVpbHQtaW4gbWlkZGxld2FyZVxuICAgICAgc2VydmVyLm1pZGRsZXdhcmVzLnVzZSgocmVxOiBhbnksIHJlczogYW55LCBuZXh0OiBhbnkpID0+IHtcbiAgICAgICAgLy8gTWF0Y2ggZXhhY3QgcGF0aCAvdmFsaWRhdGlvbi1rZXkudHh0IChpZ25vcmUgcXVlcnkgc3RyaW5ncylcbiAgICAgICAgY29uc3QgdXJsID0gcmVxLnVybD8uc3BsaXQoJz8nKVswXTtcbiAgICAgICAgaWYgKHVybCA9PT0gJy92YWxpZGF0aW9uLWtleS50eHQnKSB7XG4gICAgICAgICAgY29uc3QgZmlsZVBhdGggPSBwYXRoLnJlc29sdmUoX19kaXJuYW1lLCAncHVibGljL3ZhbGlkYXRpb24ta2V5LnR4dCcpO1xuICAgICAgICAgIHRyeSB7XG4gICAgICAgICAgICBjb25zdCBjb250ZW50ID0gZnMucmVhZEZpbGVTeW5jKGZpbGVQYXRoLCAndXRmLTgnKTtcbiAgICAgICAgICAgIHJlcy5zZXRIZWFkZXIoJ0NvbnRlbnQtVHlwZScsICd0ZXh0L3BsYWluOyBjaGFyc2V0PXV0Zi04Jyk7XG4gICAgICAgICAgICByZXMuc2V0SGVhZGVyKCdDYWNoZS1Db250cm9sJywgJ25vLWNhY2hlLCBuby1zdG9yZSwgbXVzdC1yZXZhbGlkYXRlJyk7XG4gICAgICAgICAgICByZXMuc2V0SGVhZGVyKCdYLUNvbnRlbnQtVHlwZS1PcHRpb25zJywgJ25vc25pZmYnKTtcbiAgICAgICAgICAgIHJlcy5zZXRIZWFkZXIoJ0FjY2Vzcy1Db250cm9sLUFsbG93LU9yaWdpbicsICcqJyk7XG4gICAgICAgICAgICByZXMuc3RhdHVzQ29kZSA9IDIwMDtcbiAgICAgICAgICAgIHJlcy5lbmQoY29udGVudCk7XG4gICAgICAgICAgICByZXR1cm47XG4gICAgICAgICAgfSBjYXRjaCAoZSkge1xuICAgICAgICAgICAgLy8gSWYgZmlsZSBub3QgZm91bmQsIGxldCBpdCBmYWxsIHRocm91Z2hcbiAgICAgICAgICAgIG5leHQoKTtcbiAgICAgICAgICAgIHJldHVybjtcbiAgICAgICAgICB9XG4gICAgICAgIH1cbiAgICAgICAgbmV4dCgpO1xuICAgICAgfSk7XG4gICAgfSxcbiAgfTtcbn1cblxuZnVuY3Rpb24gZXNjYXBlSHRtbEF0dHIoc3RyOiBzdHJpbmcpOiBzdHJpbmcge1xuICByZXR1cm4gc3RyXG4gICAgLnJlcGxhY2UoLyYvZywgJyZhbXA7JylcbiAgICAucmVwbGFjZSgvPC9nLCAnJmx0OycpXG4gICAgLnJlcGxhY2UoLz4vZywgJyZndDsnKVxuICAgIC5yZXBsYWNlKC9cIi9nLCAnJnF1b3Q7JylcbiAgICAucmVwbGFjZSgvJy9nLCAnJiMzOTsnKTtcbn1cblxucHJvY2Vzcy5lbnYuVklURV9BUFBfVElUTEUgPz89ICdBdGxhc3BoZXJlJztcbnByb2Nlc3MuZW52LlZJVEVfQVBQX0RFU0NSSVBUSU9OID8/PSAnR291dmVybmFuY2UgZFx1MDBFOWNlbnRyYWxpc1x1MDBFOWUgcG91ciBQaSBOZXR3b3JrLiBWb3RleiwgZmluYW5jZXogZXQgY29uc3RydWlzZXogbFxcJ2F2ZW5pciBkZSB2b3RyZSBjb21tdW5hdXRcdTAwRTkuJztcbnByb2Nlc3MuZW52LlZJVEVfQVBQX1RJVExFID0gZXNjYXBlSHRtbEF0dHIocHJvY2Vzcy5lbnYuVklURV9BUFBfVElUTEUpO1xucHJvY2Vzcy5lbnYuVklURV9BUFBfREVTQ1JJUFRJT04gPSBlc2NhcGVIdG1sQXR0cihwcm9jZXNzLmVudi5WSVRFX0FQUF9ERVNDUklQVElPTik7XG5wcm9jZXNzLmVudi5WSVRFX0FQUF9MT0dPX1VSTCA/Pz0gcHJvY2Vzcy5lbnYuT1ZFUlZJRVdfTE9HT19VUkwgPz8gJy9pY29ucy9pY29uLTE5Mi5wbmcnO1xuXG4vLyBodHRwczovL3ZpdGVqcy5kZXYvY29uZmlnL1xuZXhwb3J0IGRlZmF1bHQgZGVmaW5lQ29uZmlnKCh7IGNvbW1hbmQgfSkgPT4ge1xuICBjb25zdCBibG9nUHJlcmVuZGVyUm91dGVzID0gY29tbWFuZCA9PT0gJ2J1aWxkJyA/IGdldEJsb2dSb3V0ZXMoKSA6IFtdO1xuXG4gIHJldHVybiB7XG4gICAgcGx1Z2luczogW1xuICAgICAgcGlWYWxpZGF0aW9uS2V5UGx1Z2luKCksXG4gICAgICB2aXRlU291cmNlTG9jYXRvcih7XG4gICAgICAgIHByZWZpeDogJ21neCcsIC8vIFByZWZpeCB1c2VkIHRvIGlkZW50aWZ5IHNvdXJjZSBsb2NhdGlvbnM7IGRvIG5vdCBjaGFuZ2UuXG4gICAgICB9KSxcbiAgICAgIHJlYWN0KCksXG4gICAgICBTaXRlbWFwKHtcbiAgICAgICAgaG9zdG5hbWU6IHByb2Nlc3MuZW52LlZJVEVfU0lURV9VUkwgfHwgJ2h0dHBzOi8vYXRsYXNwaGVyZS5jb20nLFxuICAgICAgICBsYXN0bW9kOiBnZXRTaXRlbWFwTGFzdG1vZCgpLFxuICAgICAgICByZWFkYWJsZTogdHJ1ZSxcbiAgICAgICAgZ2VuZXJhdGVSb2JvdHNUeHQ6IHRydWUsXG4gICAgICB9KSxcbiAgICAgIC4uLihibG9nUHJlcmVuZGVyUm91dGVzLmxlbmd0aCA+IDBcbiAgICAgICAgPyB2aXRlUHJlcmVuZGVyUGx1Z2luKHtcbiAgICAgICAgICAgIHJlbmRlclRhcmdldDogJyNyb290JyxcbiAgICAgICAgICAgIHByZXJlbmRlclNjcmlwdDogcGF0aC5yZXNvbHZlKF9fZGlybmFtZSwgJ3ByZXJlbmRlci9ibG9nLmpzJyksXG4gICAgICAgICAgICBhZGRpdGlvbmFsUHJlcmVuZGVyUm91dGVzOiBibG9nUHJlcmVuZGVyUm91dGVzLFxuICAgICAgICAgIH0pXG4gICAgICAgIDogW10pLFxuICAgIF0sXG4gICAgcmVzb2x2ZToge1xuICAgICAgYWxpYXM6IHtcbiAgICAgICAgJ0AnOiBwYXRoLnJlc29sdmUoX19kaXJuYW1lLCAnLi9zcmMnKSxcbiAgICAgIH0sXG4gICAgfSxcbiAgICBzZXJ2ZXI6IHtcbiAgICAgIGhvc3Q6ICcwLjAuMC4wJywgLy8gTGlzdGVuIG9uIGFsbCBuZXR3b3JrIGludGVyZmFjZXMuXG4gICAgICBwb3J0OiBwYXJzZUludChwcm9jZXNzLmVudi5WSVRFX1BPUlQgfHwgJzMwMDAnKSxcbiAgICAgIHByb3h5OiB7XG4gICAgICAgICcvYXBpJzoge1xuICAgICAgICAgIHRhcmdldDogYGh0dHA6Ly9sb2NhbGhvc3Q6ODAwMGAsXG4gICAgICAgICAgY2hhbmdlT3JpZ2luOiB0cnVlLFxuICAgICAgICB9LFxuICAgICAgICAnL3ZhbGlkYXRpb24ta2V5LnR4dCc6IHtcbiAgICAgICAgICB0YXJnZXQ6IGBodHRwOi8vbG9jYWxob3N0OjgwMDBgLFxuICAgICAgICAgIGNoYW5nZU9yaWdpbjogdHJ1ZSxcbiAgICAgICAgICByZXdyaXRlOiAoKSA9PiAnL3ZhbGlkYXRpb24ta2V5LnR4dCcsXG4gICAgICAgIH0sXG4gICAgICB9LFxuICAgICAgd2F0Y2g6IHsgdXNlUG9sbGluZzogdHJ1ZSwgaW50ZXJ2YWw6IDYwMCB9LFxuICAgIH0sXG4gICAgYnVpbGQ6IHtcbiAgICAgIHJvbGx1cE9wdGlvbnM6IHtcbiAgICAgICAgb3V0cHV0OiB7XG4gICAgICAgICAgbWFudWFsQ2h1bmtzOiB7XG4gICAgICAgICAgICAvLyBWZW5kb3IgY2h1bmtzXG4gICAgICAgICAgICAncmVhY3QtdmVuZG9yJzogWydyZWFjdCcsICdyZWFjdC1kb20nXSxcbiAgICAgICAgICAgICdyb3V0ZXItdmVuZG9yJzogWydyZWFjdC1yb3V0ZXItZG9tJ10sXG4gICAgICAgICAgICAndWktdmVuZG9yJzogW1xuICAgICAgICAgICAgICAnQHJhZGl4LXVpL3JlYWN0LWFjY29yZGlvbicsXG4gICAgICAgICAgICAgICdAcmFkaXgtdWkvcmVhY3QtYWxlcnQtZGlhbG9nJyxcbiAgICAgICAgICAgICAgJ0ByYWRpeC11aS9yZWFjdC1hc3BlY3QtcmF0aW8nLFxuICAgICAgICAgICAgICAnQHJhZGl4LXVpL3JlYWN0LWF2YXRhcicsXG4gICAgICAgICAgICAgICdAcmFkaXgtdWkvcmVhY3QtY2hlY2tib3gnLFxuICAgICAgICAgICAgICAnQHJhZGl4LXVpL3JlYWN0LWNvbGxhcHNpYmxlJyxcbiAgICAgICAgICAgICAgJ0ByYWRpeC11aS9yZWFjdC1jb250ZXh0LW1lbnUnLFxuICAgICAgICAgICAgICAnQHJhZGl4LXVpL3JlYWN0LWRpYWxvZycsXG4gICAgICAgICAgICAgICdAcmFkaXgtdWkvcmVhY3QtZHJvcGRvd24tbWVudScsXG4gICAgICAgICAgICAgICdAcmFkaXgtdWkvcmVhY3QtaG92ZXItY2FyZCcsXG4gICAgICAgICAgICAgICdAcmFkaXgtdWkvcmVhY3QtbGFiZWwnLFxuICAgICAgICAgICAgICAnQHJhZGl4LXVpL3JlYWN0LW1lbnViYXInLFxuICAgICAgICAgICAgICAnQHJhZGl4LXVpL3JlYWN0LW5hdmlnYXRpb24tbWVudScsXG4gICAgICAgICAgICAgICdAcmFkaXgtdWkvcmVhY3QtcG9wb3ZlcicsXG4gICAgICAgICAgICAgICdAcmFkaXgtdWkvcmVhY3QtcHJvZ3Jlc3MnLFxuICAgICAgICAgICAgICAnQHJhZGl4LXVpL3JlYWN0LXJhZGlvLWdyb3VwJyxcbiAgICAgICAgICAgICAgJ0ByYWRpeC11aS9yZWFjdC1zY3JvbGwtYXJlYScsXG4gICAgICAgICAgICAgICdAcmFkaXgtdWkvcmVhY3Qtc2VsZWN0JyxcbiAgICAgICAgICAgICAgJ0ByYWRpeC11aS9yZWFjdC1zZXBhcmF0b3InLFxuICAgICAgICAgICAgICAnQHJhZGl4LXVpL3JlYWN0LXNsaWRlcicsXG4gICAgICAgICAgICAgICdAcmFkaXgtdWkvcmVhY3Qtc2xvdCcsXG4gICAgICAgICAgICAgICdAcmFkaXgtdWkvcmVhY3Qtc3dpdGNoJyxcbiAgICAgICAgICAgICAgJ0ByYWRpeC11aS9yZWFjdC10YWJzJyxcbiAgICAgICAgICAgICAgJ0ByYWRpeC11aS9yZWFjdC10b2FzdCcsXG4gICAgICAgICAgICAgICdAcmFkaXgtdWkvcmVhY3QtdG9nZ2xlJyxcbiAgICAgICAgICAgICAgJ0ByYWRpeC11aS9yZWFjdC10b2dnbGUtZ3JvdXAnLFxuICAgICAgICAgICAgICAnQHJhZGl4LXVpL3JlYWN0LXRvb2x0aXAnLFxuICAgICAgICAgICAgXSxcbiAgICAgICAgICAgICdmb3JtLXZlbmRvcic6IFsncmVhY3QtaG9vay1mb3JtJywgJ0Bob29rZm9ybS9yZXNvbHZlcnMnLCAnem9kJ10sXG4gICAgICAgICAgICAndXRpbHMtdmVuZG9yJzogW1xuICAgICAgICAgICAgICAnYXhpb3MnLFxuICAgICAgICAgICAgICAnY2xzeCcsXG4gICAgICAgICAgICAgICd0YWlsd2luZC1tZXJnZScsXG4gICAgICAgICAgICAgICdjbGFzcy12YXJpYW5jZS1hdXRob3JpdHknLFxuICAgICAgICAgICAgICAnZGF0ZS1mbnMnLFxuICAgICAgICAgICAgICAnbHVjaWRlLXJlYWN0JyxcbiAgICAgICAgICAgIF0sXG4gICAgICAgICAgICAncXVlcnktdmVuZG9yJzogWydAdGFuc3RhY2svcmVhY3QtcXVlcnknXSxcbiAgICAgICAgICB9LFxuICAgICAgICB9LFxuICAgICAgfSxcbiAgICAgIGNodW5rU2l6ZVdhcm5pbmdMaW1pdDogMTAwMCxcbiAgICB9LFxuICB9O1xufSk7XG4iLCAiY29uc3QgX192aXRlX2luamVjdGVkX29yaWdpbmFsX2Rpcm5hbWUgPSBcIi93b3Jrc3BhY2UvYXBwL2Zyb250ZW5kL3ByZXJlbmRlclwiO2NvbnN0IF9fdml0ZV9pbmplY3RlZF9vcmlnaW5hbF9maWxlbmFtZSA9IFwiL3dvcmtzcGFjZS9hcHAvZnJvbnRlbmQvcHJlcmVuZGVyL2Jsb2ctcm91dGVzLmpzXCI7Y29uc3QgX192aXRlX2luamVjdGVkX29yaWdpbmFsX2ltcG9ydF9tZXRhX3VybCA9IFwiZmlsZTovLy93b3Jrc3BhY2UvYXBwL2Zyb250ZW5kL3ByZXJlbmRlci9ibG9nLXJvdXRlcy5qc1wiO2ltcG9ydCBwYXRoIGZyb20gJ25vZGU6cGF0aCc7XG5pbXBvcnQgeyBzZW9Db250ZW50RGlyLCBub3JtYWxpemVSb3V0ZUZyb21NYXJrZG93biwgY29sbGVjdE1hcmtkb3duRmlsZXMgfSBmcm9tICcuL3V0aWxzLmpzJztcblxuZXhwb3J0IGZ1bmN0aW9uIGdldEJsb2dSb3V0ZXMoKSB7XG4gIGNvbnN0IHJvdXRlcyA9IG5ldyBTZXQoWycvYmxvZy8nXSk7XG5cbiAgZm9yIChjb25zdCBmaWxlUGF0aCBvZiBjb2xsZWN0TWFya2Rvd25GaWxlcyhzZW9Db250ZW50RGlyKSkge1xuICAgIGNvbnN0IHJlbGF0aXZlUGF0aCA9IHBhdGgucmVsYXRpdmUoc2VvQ29udGVudERpciwgZmlsZVBhdGgpO1xuICAgIHJvdXRlcy5hZGQobm9ybWFsaXplUm91dGVGcm9tTWFya2Rvd24ocmVsYXRpdmVQYXRoKSk7XG4gIH1cblxuICByZXR1cm4gQXJyYXkuZnJvbShyb3V0ZXMpLnNvcnQoKTtcbn1cbiIsICJjb25zdCBfX3ZpdGVfaW5qZWN0ZWRfb3JpZ2luYWxfZGlybmFtZSA9IFwiL3dvcmtzcGFjZS9hcHAvZnJvbnRlbmQvcHJlcmVuZGVyXCI7Y29uc3QgX192aXRlX2luamVjdGVkX29yaWdpbmFsX2ZpbGVuYW1lID0gXCIvd29ya3NwYWNlL2FwcC9mcm9udGVuZC9wcmVyZW5kZXIvdXRpbHMuanNcIjtjb25zdCBfX3ZpdGVfaW5qZWN0ZWRfb3JpZ2luYWxfaW1wb3J0X21ldGFfdXJsID0gXCJmaWxlOi8vL3dvcmtzcGFjZS9hcHAvZnJvbnRlbmQvcHJlcmVuZGVyL3V0aWxzLmpzXCI7aW1wb3J0IGZzIGZyb20gJ25vZGU6ZnMnO1xuaW1wb3J0IHBhdGggZnJvbSAnbm9kZTpwYXRoJztcbmltcG9ydCB7IGZpbGVVUkxUb1BhdGggfSBmcm9tICdub2RlOnVybCc7XG5cbmNvbnN0IGN1cnJlbnRGaWxlID0gZmlsZVVSTFRvUGF0aChpbXBvcnQubWV0YS51cmwpO1xuY29uc3QgX19kaXJuYW1lID0gcGF0aC5kaXJuYW1lKGN1cnJlbnRGaWxlKTtcbmNvbnN0IHByb2plY3RSb290ID0gcGF0aC5yZXNvbHZlKF9fZGlybmFtZSwgJy4uJyk7XG5cbmV4cG9ydCBjb25zdCBzZW9Db250ZW50RGlyID0gcGF0aC5yZXNvbHZlKHByb2plY3RSb290LCAnc2VvJywgJ2NvbnRlbnQnKTtcblxuZXhwb3J0IGZ1bmN0aW9uIG5vcm1hbGl6ZVJvdXRlRnJvbU1hcmtkb3duKHJlbGF0aXZlUGF0aCkge1xuICBjb25zdCBub3JtYWxpemVkID0gcmVsYXRpdmVQYXRoXG4gICAgLnJlcGxhY2UoL1xcXFwvZywgJy8nKVxuICAgIC5yZXBsYWNlKC9cXC9pbmRleFxcLm1kJC8sICcnKVxuICAgIC5yZXBsYWNlKC9cXC5tZCQvLCAnJyk7XG5cbiAgcmV0dXJuIG5vcm1hbGl6ZWQgPyBgL2Jsb2cvJHtub3JtYWxpemVkfS9gIDogJy9ibG9nLyc7XG59XG5cbmV4cG9ydCBmdW5jdGlvbiBjb2xsZWN0TWFya2Rvd25GaWxlcyhkaXIsIGJ1Y2tldCA9IFtdKSB7XG4gIGlmICghZnMuZXhpc3RzU3luYyhkaXIpKSB7XG4gICAgcmV0dXJuIGJ1Y2tldDtcbiAgfVxuXG4gIGZvciAoY29uc3QgZW50cnkgb2YgZnMucmVhZGRpclN5bmMoZGlyLCB7IHdpdGhGaWxlVHlwZXM6IHRydWUgfSkpIHtcbiAgICBpZiAoZW50cnkubmFtZS5zdGFydHNXaXRoKCcuJykpIHtcbiAgICAgIGNvbnRpbnVlO1xuICAgIH1cblxuICAgIGNvbnN0IGZ1bGxQYXRoID0gcGF0aC5qb2luKGRpciwgZW50cnkubmFtZSk7XG4gICAgaWYgKGVudHJ5LmlzRGlyZWN0b3J5KCkpIHtcbiAgICAgIGNvbGxlY3RNYXJrZG93bkZpbGVzKGZ1bGxQYXRoLCBidWNrZXQpO1xuICAgICAgY29udGludWU7XG4gICAgfVxuXG4gICAgaWYgKGVudHJ5LmlzRmlsZSgpICYmIGVudHJ5Lm5hbWUuZW5kc1dpdGgoJy5tZCcpKSB7XG4gICAgICBidWNrZXQucHVzaChmdWxsUGF0aCk7XG4gICAgfVxuICB9XG5cbiAgcmV0dXJuIGJ1Y2tldDtcbn1cbiIsICJjb25zdCBfX3ZpdGVfaW5qZWN0ZWRfb3JpZ2luYWxfZGlybmFtZSA9IFwiL3dvcmtzcGFjZS9hcHAvZnJvbnRlbmQvcHJlcmVuZGVyXCI7Y29uc3QgX192aXRlX2luamVjdGVkX29yaWdpbmFsX2ZpbGVuYW1lID0gXCIvd29ya3NwYWNlL2FwcC9mcm9udGVuZC9wcmVyZW5kZXIvYmxvZy1zaXRlbWFwLmpzXCI7Y29uc3QgX192aXRlX2luamVjdGVkX29yaWdpbmFsX2ltcG9ydF9tZXRhX3VybCA9IFwiZmlsZTovLy93b3Jrc3BhY2UvYXBwL2Zyb250ZW5kL3ByZXJlbmRlci9ibG9nLXNpdGVtYXAuanNcIjtpbXBvcnQgZnMgZnJvbSAnbm9kZTpmcyc7XG5pbXBvcnQgcGF0aCBmcm9tICdub2RlOnBhdGgnO1xuaW1wb3J0IHsgc2VvQ29udGVudERpciwgbm9ybWFsaXplUm91dGVGcm9tTWFya2Rvd24sIGNvbGxlY3RNYXJrZG93bkZpbGVzIH0gZnJvbSAnLi91dGlscy5qcyc7XG5cbmZ1bmN0aW9uIGNvbGxlY3RNYXJrZG93bkxhc3Rtb2QoZGlyKSB7XG4gIGNvbnN0IGJ1Y2tldCA9IHt9O1xuXG4gIGZvciAoY29uc3QgZnVsbFBhdGggb2YgY29sbGVjdE1hcmtkb3duRmlsZXMoZGlyKSkge1xuICAgIGNvbnN0IHJlbGF0aXZlUGF0aCA9IHBhdGgucmVsYXRpdmUoc2VvQ29udGVudERpciwgZnVsbFBhdGgpO1xuICAgIGNvbnN0IHJvdXRlID0gbm9ybWFsaXplUm91dGVGcm9tTWFya2Rvd24ocmVsYXRpdmVQYXRoKTtcbiAgICBidWNrZXRbcm91dGVdID0gZnMuc3RhdFN5bmMoZnVsbFBhdGgpLm10aW1lO1xuICB9XG5cbiAgcmV0dXJuIGJ1Y2tldDtcbn1cblxuZnVuY3Rpb24gZ2V0TGF0ZXN0Q29udGVudE10aW1lKGxhc3Rtb2RNYXApIHtcbiAgY29uc3QgZGF0ZXMgPSBPYmplY3QudmFsdWVzKGxhc3Rtb2RNYXApLmZpbHRlcigodmFsdWUpID0+IHZhbHVlIGluc3RhbmNlb2YgRGF0ZSk7XG5cbiAgaWYgKGRhdGVzLmxlbmd0aCA9PT0gMCkge1xuICAgIHJldHVybiB1bmRlZmluZWQ7XG4gIH1cblxuICByZXR1cm4gbmV3IERhdGUoTWF0aC5tYXgoLi4uZGF0ZXMubWFwKChkYXRlKSA9PiBkYXRlLmdldFRpbWUoKSkpKTtcbn1cblxuZXhwb3J0IGZ1bmN0aW9uIGdldFNpdGVtYXBMYXN0bW9kKCkge1xuICBjb25zdCBjb250ZW50TGFzdG1vZCA9IGNvbGxlY3RNYXJrZG93bkxhc3Rtb2Qoc2VvQ29udGVudERpcik7XG4gIGNvbnN0IGxhdGVzdENvbnRlbnRNdGltZSA9IGdldExhdGVzdENvbnRlbnRNdGltZShjb250ZW50TGFzdG1vZCk7XG5cbiAgcmV0dXJuIHtcbiAgICAuLi4obGF0ZXN0Q29udGVudE10aW1lID8geyAnL2Jsb2cvJzogbGF0ZXN0Q29udGVudE10aW1lIH0gOiB7fSksXG4gICAgLi4uY29udGVudExhc3Rtb2QsXG4gIH07XG59XG4iXSwKICAibWFwcGluZ3MiOiAiO0FBQXVQLFNBQVMsb0JBQW9CO0FBQ3BSLE9BQU8sV0FBVztBQUNsQixPQUFPQSxXQUFVO0FBQ2pCLE9BQU9DLFNBQVE7QUFDZixTQUFTLHlCQUF5QjtBQUNsQyxTQUFTLDJCQUEyQjtBQUNwQyxPQUFPLGFBQWE7OztBQ05pUSxPQUFPQyxXQUFVOzs7QUNBN0IsT0FBTyxRQUFRO0FBQ3hSLE9BQU8sVUFBVTtBQUNqQixTQUFTLHFCQUFxQjtBQUZzSSxJQUFNLDJDQUEyQztBQUlyTixJQUFNLGNBQWMsY0FBYyx3Q0FBZTtBQUNqRCxJQUFNQyxhQUFZLEtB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QW9CLFNBQVMsSUFDN0Isb0JBQW9CO0FBQUEsUUFDbEIsY0FBYztBQUFBLFFBQ2QsaUJBQWlCRCxNQUFLLFFBQVEsa0NBQVcsbUJBQW1CO0FBQUEsUUFDNUQsMkJBQTJCO0FBQUEsTUFDN0IsQ0FBQyxJQUNELENBQUM7QUFBQSxJQUNQO0FBQUEsSUFDQSxTQUFTO0FBQUEsTUFDUCxPQUFPO0FBQUEsUUFDTCxLQUFLQSxNQUFLLFFBQVEsa0NBQVcsT0FBTztBQUFBLE1BQ3RDO0FBQUEsSUFDRjtBQUFBLElBQ0EsUUFBUTtBQUFBLE1BQ04sTUFBTTtBQUFBO0FBQUEsTUFDTixNQUFNLFNBQVMsUUFBUSxJQUFJLGFBQWEsTUFBTTtBQUFBLE1BQzlDLE9BQU87QUFBQSxRQUNMLFFBQVE7QUFBQSxVQUNOLFFBQVE7QUFBQSxVQUNSLGNBQWM7QUFBQSxRQUNoQjtBQUFBLFFBQ0EsdUJBQXVCO0FBQUEsVUFDckIsUUFBUTtBQUFBLFVBQ1IsY0FBYztBQUFBLFVBQ2QsU0FBUyxNQUFNO0FBQUEsUUFDakI7QUFBQSxNQUNGO0FBQUEsTUFDQSxPQUFPLEVBQUUsWUFBWSxNQUFNLFVBQVUsSUFBSTtBQUFBLElBQzNDO0FBQUEsSUFDQSxPQUFPO0FBQUEsTUFDTCxlQUFlO0FBQUEsUUFDYixRQUFRO0FBQUEsVUFDTixjQUFjO0FBQUE7QUFBQSxZQUVaLGdCQUFnQixDQUFDLFNBQVMsV0FBVztBQUFBLFlBQ3JDLGlCQUFpQixDQUFDLGtCQUFrQjtBQUFBLFlBQ3BDLGFBQWE7QUFBQSxjQUNYO0FBQUEsY0FDQTtBQUFBLGNBQ0E7QUFBQSxjQUNBO0FBQUEsY0FDQTtBQUFBLGNBQ0E7QUFBQSxjQUNBO0FBQUEsY0FDQTtBQUFBLGNBQ0E7QUFBQSxjQUNBO0FBQUEsY0FDQTtBQUFBLGNBQ0E7QUFBQSxjQUNBO0FBQUEsY0FDQTtBQUFBLGNBQ0E7QUFBQSxjQUNBO0FBQUEsY0FDQTtBQUFBLGNBQ0E7QUFBQSxjQUNBO0FBQUEsY0FDQTtBQUFBLGNBQ0E7QUFBQSxjQUNBO0FBQUEsY0FDQTtBQUFBLGNBQ0E7QUFBQSxjQUNBO0FBQUEsY0FDQTtBQUFBLGNBQ0E7QUFBQSxZQUNGO0FBQUEsWUFDQSxlQUFlLENBQUMsbUJBQW1CLHVCQUF1QixLQUFLO0FBQUEsWUFDL0QsZ0JBQWdCO0FBQUEsY0FDZDtBQUFBLGNBQ0E7QUFBQSxjQUNBO0FBQUEsY0FDQTtBQUFBLGNBQ0E7QUFBQSxjQUNBO0FBQUEsWUFDRjtBQUFBLFlBQ0EsZ0JBQWdCLENBQUMsdUJBQXVCO0FBQUEsVUFDMUM7QUFBQSxRQUNGO0FBQUEsTUFDRjtBQUFBLE1BQ0EsdUJBQXVCO0FBQUEsSUFDekI7QUFBQSxFQUNGO0FBQ0YsQ0FBQzsiLAogICJuYW1lcyI6IFsicGF0aCIsICJmcyIsICJwYXRoIiwgIl9fZGlybmFtZSIsICJwYXRoIiwgImZzIiwgInBhdGgiLCAicGF0aCIsICJmcyIsICJwYXRoIiwgImZzIl0KfQo=
