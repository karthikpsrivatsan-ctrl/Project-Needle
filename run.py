"""Start the private local Needle database and API. Run from a standard user account."""

import os, secrets, socket, subprocess, threading, time, webbrowser
from pathlib import Path
from database_tools import install
import uvicorn

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
STATE = ROOT / ".needle"
DATA = STATE / "postgres"
BIN = None
PORT = 55439
URL = "http://127.0.0.1:8787/"


def secret(name):
    p = STATE / name
    if not p.exists():
        with p.open("x", encoding="ascii") as f:
            f.write(secrets.token_hex(32) + "\n")
        if os.name != "nt":
            p.chmod(0o600)
    return p.read_text(encoding="ascii").strip()


def pg(tool, *args, check=True):
    exe = BIN / (tool + (".exe" if os.name == "nt" else ""))
    return subprocess.run([str(exe), "-D", str(DATA), *args], check=check).returncode


def open_browser(token):
    for _ in range(80):
        try:
            with socket.create_connection(("127.0.0.1", 8787), timeout=0.25):
                pass
        except OSError:
            time.sleep(0.15)
        else:
            webbrowser.open(URL + "#launch=" + token)
            break


def main():
    global BIN
    STATE.mkdir(mode=0o700, exist_ok=True)
    BIN = install(STATE)
    if (DATA / "PG_VERSION").exists() and not (STATE / "database.key").exists():
        raise SystemExit(
            "Missing .needle/database.key. Restore it from your local backup."
        )
    password = secret("database.key")
    key = secret("api.key")
    os.environ["NEEDLE_API_KEY"] = key
    os.environ["DATABASE_URL"] = (
        f"postgresql://needle:{password}@127.0.0.1:{PORT}/postgres"
    )
    with socket.socket() as s:
        try:
            s.bind(("127.0.0.1", 8787))
        except OSError:
            raise SystemExit(
                "Port 8787 is already in use. Check whether Needle is open."
            )
    if not (DATA / "PG_VERSION").exists():
        print("Creating a private PostgreSQL cluster...", flush=True)
        pg(
            "initdb",
            "-U",
            "needle",
            "--auth=scram-sha-256",
            "--pwfile=" + str(STATE / "database.key"),
            "-E",
            "UTF8",
            "--locale=C",
        )
        with (DATA / "postgresql.conf").open("a", encoding="ascii") as f:
            f.write(
                f"\nlisten_addresses = '127.0.0.1'\nport = {PORT}\nunix_socket_directories = ''\n"
            )
    if pg("pg_ctl", "status", check=False) != 0:
        pg("pg_ctl", "-l", str(STATE / "server.log"), "-w", "start")
    try:
        from seed import seed

        print("Checking reviews. First import may take a minute...", flush=True)
        seed()
        print(
            f"\nOpen {URL}\nPaste this private key into Needle:\n{key}\n\nKeep this window open. Press Ctrl+C to stop.\n",
            flush=True,
        )
        if not os.getenv("NEEDLE_NO_BROWSER"):
            os.environ["NEEDLE_LAUNCH"] = secrets.token_urlsafe(32)
            threading.Thread(
                target=open_browser, args=(os.environ["NEEDLE_LAUNCH"],), daemon=True
            ).start()
        uvicorn.run("api:app", host="127.0.0.1", port=8787, access_log=False)
    finally:
        pg("pg_ctl", "-m", "fast", "-w", "stop", check=False)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
