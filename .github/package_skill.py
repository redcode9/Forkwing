"""Build a reproducible local skill archive. No publishing or global installer."""
import json
import os
import re
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/forkwing"
_STABLE_SEMVER = re.compile(r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\Z")


def release_version(package_json=None, ref_type=None, ref_name=None):
    """Return package version after validating the optional GitHub tag context."""
    package_json = Path(package_json) if package_json else ROOT / "package.json"
    with package_json.open(encoding="utf-8") as source:
        version = json.load(source).get("version")
    if not isinstance(version, str) or not _STABLE_SEMVER.fullmatch(version):
        raise ValueError("package.json version must be canonical stable X.Y.Z semver")
    if ref_type is None:
        ref_type = os.environ.get("GITHUB_REF_TYPE")
    if ref_name is None:
        ref_name = os.environ.get("GITHUB_REF_NAME")
    if ref_type == "tag" and ref_name != f"v{version}":
        raise ValueError(f"GitHub tag must be v{version}")
    return version


def build():
    version = release_version()
    out = ROOT / "out"
    out.mkdir(exist_ok=True)
    target = out / f"forkwing-v{version}.zip"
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
    target.with_suffix(".zip.sha256").write_text(f"{checksum}  {target.name}\n", encoding="ascii")
    print(target.name, checksum)
    return target


if __name__ == "__main__":
    build()
