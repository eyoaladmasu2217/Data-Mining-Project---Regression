// Copies the model exported by 04_platform_application.ipynb into the app.
// Runs automatically before `npm run dev` and `npm run build`.
import { copyFileSync, existsSync } from "node:fs";
import { fileURLToPath } from "node:url";

const src = fileURLToPath(new URL("../../results/pricing_model.json", import.meta.url));
const dest = fileURLToPath(new URL("../src/pricing_model.json", import.meta.url));

if (existsSync(src)) {
  copyFileSync(src, dest);
  console.log("Model synced from results/pricing_model.json");
} else if (existsSync(dest)) {
  console.warn("results/pricing_model.json not found; using the copy already in src/");
} else {
  console.error("No model found. Run 04_platform_application.ipynb first.");
  process.exit(1);
}
