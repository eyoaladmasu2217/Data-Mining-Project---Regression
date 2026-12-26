import test from "node:test";
import assert from "node:assert/strict";
import { createServer } from "vite";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";

test("the regression demo renders a complete initial estimate", async () => {
  const server = await createServer({
    configFile: false, esbuild: { jsx: "automatic" },
    server: { middlewareMode: true, hmr: false, watch: null },
    optimizeDeps: { noDiscovery: true }, appType: "custom",
  });
  try {
    const { default: App } = await server.ssrLoadModule("/src/App.jsx");
    const html = renderToStaticMarkup(createElement(App));
    assert.match(html, /2,004 Jiji apartment listings/);
    assert.match(html, /Fitted asking price/);
    assert.match(html, /December 2026/);
    assert.doesNotMatch(html, /NaN|undefined|Infinity/);
  } finally {
    await server.close();
  }
});
