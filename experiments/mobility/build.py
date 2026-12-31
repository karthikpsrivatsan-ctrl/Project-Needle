from pathlib import Path

Path("Needle.html").write_text(
    Path("interface.html")
    .read_text(encoding="utf8")
    .replace("__MODEL__", Path("model.json").read_text()),
    encoding="utf8",
)
