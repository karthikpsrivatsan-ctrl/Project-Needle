"""Install only standalone PostgreSQL binaries. No bundled Python modules are imported."""

from pathlib import Path
import hashlib, os, shutil, tempfile, urllib.request, zipfile

FILES = {
    "linux": (
        "https://files.pythonhosted.org/packages/cf/f1/c9d717f66d2e4a27801577e1ae233c25aa88db875c586ac3ebe7d73b6b75/pgserver-0.1.4-cp312-cp312-manylinux_2_17_x86_64.manylinux2014_x86_64.whl",
        "1a5d07c61d51f2abfef4ef61e2ef5cd014b994f7e09de8d3c140d2cf370e84a8",
    ),
    "windows": (
        "https://files.pythonhosted.org/packages/85/80/f6304274c1740c283bc7317ababceb3c23c8275ce4995f7379e17b49bc6d/pgserver-0.1.4-cp312-cp312-win_amd64.whl",
        "406e9355334e40754160a33d93f18a848720a38cd0b68da50be2ea272c89ed2d",
    ),
}


def install(state):
    target = state / "pg-runtime-v1"
    if (target / "ready").is_file():
        return target / "pgserver" / "pginstall" / "bin"
    print("Preparing local PostgreSQL tools...", flush=True)
    url, checksum = FILES["windows" if os.name == "nt" else "linux"]
    with tempfile.TemporaryDirectory(dir=state) as tmp:
        wheel = Path(tmp) / "tools.zip"
        with urllib.request.urlopen(url, timeout=120) as resp, wheel.open("wb") as dest:
            shutil.copyfileobj(resp, dest)
        if hashlib.sha256(wheel.read_bytes()).hexdigest() != checksum:
            raise RuntimeError(
                "Database tools failed integrity check. Retry with a stable internet connection."
            )
        with zipfile.ZipFile(wheel) as z:
            for name in z.namelist():
                if name.startswith(("pgserver/pginstall/", "pgserver.libs/")):
                    z.extract(name, Path(tmp) / "runtime")
        base = Path(tmp) / "runtime" / "pgserver" / "pginstall"
        if os.name != "nt":
            for f in (base / "bin").iterdir():
                f.chmod(0o755)
        for name in ["postgres", "pg_ctl", "initdb"]:
            if not (
                base / "bin" / (name + (".exe" if os.name == "nt" else ""))
            ).is_file():
                raise RuntimeError("Incomplete database tool archive")
        (Path(tmp) / "runtime" / "ready").touch()
        (Path(tmp) / "runtime").rename(target)
    return target / "pgserver" / "pginstall" / "bin"
