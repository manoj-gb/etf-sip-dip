import { execFileSync } from "node:child_process";
import { mkdirSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = dirname(fileURLToPath(import.meta.url));
const appRoot = resolve(__dirname, "..");
const repoRoot = resolve(appRoot, "../..");
const outDir = resolve(appRoot, "src/api/generated");

const CONTRACTS = [
  ["foundation", "specs/001-foundation/contracts/openapi.yaml"],
  ["screener", "specs/002-etf-universe-screener/contracts/openapi.yaml"],
  ["sip", "specs/003-sip-dip-engine-paper-ledger/contracts/openapi.yaml"],
  ["ml", "specs/004-ml-model-lab/contracts/openapi.yaml"],
  ["backtest", "specs/005-backtest-projection/contracts/openapi.yaml"],
  ["shell", "specs/006-ui-design-system/contracts/openapi.yaml"],
];

mkdirSync(outDir, { recursive: true });

const bin = resolve(
  appRoot,
  "node_modules/.bin",
  process.platform === "win32" ? "openapi-typescript.cmd" : "openapi-typescript",
);

for (const [name, relSpec] of CONTRACTS) {
  const specPath = resolve(repoRoot, relSpec);
  const outPath = resolve(outDir, `${name}.d.ts`);
  execFileSync(bin, [specPath, "-o", outPath], {
    cwd: appRoot,
    stdio: "inherit",
    shell: process.platform === "win32",
  });
}
