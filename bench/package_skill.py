"""Build a reproducible local skill archive. No publishing or global installer."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/forkwing"


def build():
    out = ROOT / "out"
    out.mkdir(exist_ok=True)
    target = out / "forkwing-1.0.0-rc.1.zip"
    with ZipFile(target, "w") as archive:
        for name in ("NOTICE", "LICENSE"):
            if (ROOT / name).is_file():
                archive.writestr(ZipInfo("forkwing/" + name), (ROOT / name).read_bytes())
        for path in sorted(SKILL.rglob("*")):
            if path.is_symlink():
                raise ValueError("unexpected link")
            if path.is_file() and path.suffix in {".md", ".py", ".json"}:
                archive.writestr(ZipInfo(path.relative_to(SKILL.parent).as_posix()), path.read_bytes())
    checksum = sha256(target.read_bytes()).hexdigest()
    target.with_suffix(".sha256").write_text(f"{checksum}  {target.name}\n")
    print(target.name, checksum)


if __name__ == "__main__":
    build()
