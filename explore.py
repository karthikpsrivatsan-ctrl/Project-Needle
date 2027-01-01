"""Open the bundled PostgreSQL shell, defaulting to read-only transactions."""

from pathlib import Path
import os, subprocess, sys

state = Path(__file__).resolve().parent / ".needle"
exe = (
    state
    / "pg-runtime-v1"
    / "pgserver"
    / "pginstall"
    / "bin"
    / ("psql.exe" if os.name == "nt" else "psql")
)
if not exe.exists() or not (state / "database.key").exists():
    raise SystemExit("Start Needle first. Leave the server window open.")
env = dict(
    os.environ,
    PGPASSWORD=(state / "database.key").read_text().strip(),
    PGOPTIONS="-c default_transaction_read_only=on -c statement_timeout=15000",
    PGCLIENTENCODING="UTF8",
)
print(
    "Needle SQL · read-only by default. Enter \\dt for tables or \\q to quit.",
    flush=True,
)
sys.exit(
    subprocess.call(
        [
            str(exe),
            "-X",
            "-P",
            "pager=off",
            "-h",
            "127.0.0.1",
            "-p",
            "55439",
            "-U",
            "needle",
            "-d",
            "postgres",
            *sys.argv[1:],
        ],
        env=env,
    )
)
