import { spawn } from "node:child_process";
import { createWorkerServer } from "./server.ts";

async function ensureDisplay() {
  if ((process.env.BROWSER_HEADLESS ?? "true") !== "false") return;
  if (!process.env.DISPLAY) {
    const display = ":99";
    const proc = spawn(
      "Xvfb",
      [display, "-screen", "0", "1280x800x24", "-ac", "-nolisten", "tcp"],
      { stdio: "ignore", detached: true },
    );
    proc.unref();
    process.env.DISPLAY = display;
    await new Promise((r) => setTimeout(r, 500));
  }
  // xvfb-run sets DISPLAY only in its child; ensure it's usable for headed Chromium.
  // (pid 1 env won't have it, but process.env does after spawn above / inherit in dev.)
}

await ensureDisplay();
const token = process.env.WORKER_TOKEN ?? "";
const worker = await createWorkerServer({
  token,
  dataDir: process.env.WORKER_DATA_DIR ?? ".openmuse/browser-profiles",
  maxSessions: 3,
  idleTimeoutMs: 30 * 60_000,
});
worker.server.listen(8790, process.env.WORKER_HOST ?? "127.0.0.1", () => {
  console.log("OpenMuse browser worker listening on port 8790");
});
let stopping = false;
async function stop() {
  if (stopping) return;
  stopping = true;
  const deadline = setTimeout(() => process.exit(1), 30_000);
  deadline.unref();
  await worker.close();
  process.exit(0);
}
process.on("SIGTERM", () => {
  void stop();
});
process.on("SIGINT", () => {
  void stop();
});
