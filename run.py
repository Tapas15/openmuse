#!/usr/bin/env python3
import json
import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PID_FILE = ROOT / ".dev-pids.json"
LOG_DIR = ROOT / ".dev-logs"


def pnpm_cmd(*args):
    pnpm = shutil.which("pnpm") or shutil.which("pnpm.cmd") or "pnpm"
    if os.name == "nt" and pnpm.lower().endswith((".cmd", ".bat", ".ps1")):
        return [pnpm, *args]
    return [pnpm, *args]


def base_env():
    env = os.environ.copy()
    # Let .env drive model/computer settings; stale shell env would override .env in server config.
    for k in (
        "COMPUTER_ENABLED",
        "COMPUTER_IMAGE",
        "COMPUTER_PROVIDER",
        "MODEL",
        "OPENAI_BASE_URL",
        "OPENAI_API_KEY",
        "OPENAI_CHAT_COMPLETIONS",
        "AGENT_BACKEND",
        "BROWSER_WORKER_URL",
    ):
        env.pop(k, None)
    return env


def run_install():
    print("+", " ".join(pnpm_cmd("install", "--frozen-lockfile")), flush=True)
    env = base_env()
    env["CI"] = "true"  # non-interactive install
    subprocess.run(pnpm_cmd("install", "--frozen-lockfile"), cwd=ROOT, env=env, check=True, shell=(os.name == "nt"))


def start_bg(name, script, env=None):
    LOG_DIR.mkdir(exist_ok=True)
    out = open(LOG_DIR / f"{name}.out.log", "a", encoding="utf-8", buffering=1)
    err = open(LOG_DIR / f"{name}.err.log", "a", encoding="utf-8", buffering=1)
    run_env = base_env() if env is None else env
    run_env.setdefault("CI", "true")
    cmd = pnpm_cmd(script)
    kwargs = {"cwd": ROOT, "env": run_env, "stdout": out, "stderr": err}
    if os.name == "nt":
        kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP  # type: ignore[attr-defined]
        kwargs["shell"] = True
    else:
        kwargs["start_new_session"] = True
    p = subprocess.Popen(cmd, **kwargs)
    print(f"started {name} pid={p.pid}", flush=True)
    return {"name": name, "pid": p.pid, "cmd": cmd, "proc": p}


def start_api():
    return start_bg("api", "dev")


def start_browser():
    env = base_env()
    # dev:browser loads .env via --env-file=.env; keep env minimal here.
    env.pop("CI", None)
    return start_bg("browser", "dev:browser", env=env)


def stop_proc(entry):
    if not entry:
        return
    proc = entry.get("proc")
    pid = entry.get("pid") or (proc.pid if proc else None)
    try:
        if os.name == "nt" and pid:
            subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True)
        elif proc:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except Exception:
                proc.kill()
        elif pid:
            os.kill(pid, 15)
    except Exception:
        pass


def stop_all(entries):
    for key in ("web", "browser", "api"):
        stop_proc(entries.get(key))
    try:
        if PID_FILE.exists():
            PID_FILE.unlink()
    except Exception:
        pass


def main():
    if PID_FILE.exists():
        print(f"{PID_FILE.name} exists; run 'python stop.py' first if servers are already running.", flush=True)

    print("Installing dependencies (frontend + backend workspace)...", flush=True)
    run_install()

    # Clear PGlite/embedded data dir on request to recover from local DB corruption (dev only).
    if os.environ.get("RESET_LOCAL_DB", "").lower() in ("1", "true", "yes"):
        db_dir = ROOT / ".openmuse" / "postgres"
        if db_dir.exists():
            backup = ROOT / ".openmuse" / f"postgres.bak-reset-{int(time.time())}"
            try:
                db_dir.rename(backup)
                print(f"Moved local DB to {backup}", flush=True)
            except Exception as e:
                print(f"Could not reset local DB: {e}", file=sys.stderr)

    procs = {}
    procs["api"] = start_api()
    procs["browser"] = start_browser()

    PID_FILE.write_text(
        json.dumps({k: {"name": v["name"], "pid": v["pid"], "cmd": v["cmd"]} for k, v in procs.items()}, indent=2),
        encoding="utf-8",
    )

    print("", flush=True)
    print("Dev servers starting (backend + browser worker + web).", flush=True)
    print("  API:     http://127.0.0.1:8787  (health: /api/health)", flush=True)
    print("  Browser: http://127.0.0.1:8790  (health: /health)", flush=True)
    print("  Web:     http://127.0.0.1:8081  (foreground: pnpm dev:web)", flush=True)
    print(f"  Logs:    {LOG_DIR}", flush=True)
    print("  Stop:    Ctrl+C or run 'python stop.py'", flush=True)
    print("Tip: if API crashes with PGlite/DB errors, stop and run with RESET_LOCAL_DB=1 (uses DATABASE_URL in .env if set).", flush=True)

    web_env = base_env()
    web_env.pop("CI", None)  # keep Expo watch/reload behavior
    web_cmd = pnpm_cmd("dev:web")
    print("+", " ".join(web_cmd), flush=True)

    def cleanup(*_):
        stop_all(procs)

    signal.signal(signal.SIGINT, lambda s, f: (cleanup(), sys.exit(130)))
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, lambda s, f: (cleanup(), sys.exit(143)))

    try:
        rc = subprocess.run(web_cmd, cwd=ROOT, env=web_env, shell=(os.name == "nt")).returncode
        cleanup()
        sys.exit(rc)
    except KeyboardInterrupt:
        cleanup()
        sys.exit(130)
    finally:
        cleanup()


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as e:
        print(f"Command failed with exit code {e.returncode}", file=sys.stderr)
        sys.exit(e.returncode)
