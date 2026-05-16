#!/usr/bin/env node
/**
 * Restore frozen buggy snapshot (ShadowPM demo target).
 * Runs automatically before `npm run dev` via predev.
 */
import fs from "fs";
import path from "path";
import { fileURLToPath } from "url";

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), "..");
const snapRoot = path.join(root, "snapshots", "buggy");
const manifestPath = path.join(snapRoot, "manifest.json");

if (!fs.existsSync(manifestPath)) {
  console.error("Missing snapshots/buggy/manifest.json");
  process.exit(1);
}

const manifest = JSON.parse(fs.readFileSync(manifestPath, "utf8"));

for (const rel of manifest.files) {
  const from = path.join(snapRoot, rel);
  const to = path.join(root, rel);
  if (!fs.existsSync(from)) {
    console.error("Snapshot file missing:", from);
    process.exit(1);
  }
  fs.mkdirSync(path.dirname(to), { recursive: true });
  fs.copyFileSync(from, to);
  console.log("reset-to-buggy:", rel);
}

console.log(manifest.description ?? "Buggy snapshot restored.");
