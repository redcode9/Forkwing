"""Check public propagation against a successful tag workflow from the release checkout."""
import argparse
import json
import re
import subprocess
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic
from zipfile import ZipFile

from bench.package_skill import release_version

REPO = "redcode9/Forkwing"
HOSTS = {"codex": ".agents", "claude-code": ".claude", "opencode": ".opencode"}


def verify(*, version, latest, revision, tag, build, tested, github, registry):
    if latest != version:
        raise ValueError("npm latest has not reached the release")
    if not re.fullmatch("[0-9a-f]{40}(?:[0-9a-f]{24})?", revision) or revision != tag or revision != build:
        raise ValueError("release revision mismatch")
    for channel, archive in (("GitHub", github), ("npm", registry)):
        if sha256(archive).hexdigest() != tested:
            raise ValueError(f"{channel} archive differs from CI")


def fetch(url):
    return subprocess.check_output(["curl", "-q", "-fsSL", "--proto", "=https",
                                    "--max-time", "60", url])


def install(root, package, archive):
    with ZipFile(archive) as source:
        expected = {name.removeprefix("forkwing/"): source.read(name)
                    for name in source.namelist()}
    if not expected.get("SKILL.md"):
        raise ValueError("missing skill")
    times = {}
    for host, folder in HOSTS.items():
        project = root / host
        project.mkdir()
        start = monotonic()
        subprocess.run(["npx", "--offline", "--yes", "--ignore-scripts",
                        f"--cache={root / (host + '-cache')}", f"--package={package}",
                        "--", "forkwing", "install", "--agent", host],
                       cwd=project, check=True, capture_output=True, timeout=60)
        skill = project / folder / "skills/forkwing"
        actual = {p.relative_to(skill).as_posix(): p.read_bytes()
                  for p in skill.rglob("*") if p.is_file()}
        if actual != expected:
            raise ValueError(f"{host} installation differs from CI ZIP")
        times[host] = round(monotonic() - start, 3)
    return times


def check(root, revision, run):
    version = release_version()
    tag = "v" + version
    metadata = json.loads(subprocess.check_output([
        "gh", "run", "view", str(run), "-R", REPO,
        "--json", "headBranch,headSha,conclusion,workflowName,event"]))
    if (metadata["headBranch"], metadata["conclusion"], metadata["workflowName"],
            metadata["event"]) != (tag, "success", "offline", "push"):
        raise ValueError("expected successful offline tag CI")
    ref = subprocess.check_output(["git", "ls-remote", "--exit-code",
                                   f"https://github.com/{REPO}.git", f"refs/tags/{tag}^{{}}"],
                                  text=True).split()[0]
    subprocess.run(["gh", "run", "download", str(run), "-R", REPO,
                    "-n", f"forkwing-{tag}", "-D", root], check=True)
    package = root / f"forkwing-{version}.tgz"
    archive = root / f"forkwing-{tag}.zip"
    base = f"https://github.com/{REPO}/releases/download/{tag}/"
    registry = "https://registry.npmjs.org/forkwing"
    info = json.loads(fetch(registry))
    digest = sha256(package.read_bytes()).hexdigest()
    verify(version=version, latest=info["dist-tags"]["latest"], revision=revision,
           tag=ref, build=metadata["headSha"], tested=digest,
           github=fetch(base + package.name), registry=fetch(registry + "/-/" + package.name))
    if fetch(base + archive.name) != archive.read_bytes():
        raise ValueError("GitHub ZIP differs from CI")
    observed = datetime.now(timezone.utc)
    published = datetime.fromisoformat(info["time"][version])
    return dict(version=version, revision=revision, run=run, sha256=digest,
                zip_sha256=sha256(archive.read_bytes()).hexdigest(),
                observed=observed.isoformat(),
                availability_upper_seconds=(observed - published).total_seconds(),
                install_seconds=install(root, package, archive))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("revision")
    parser.add_argument("run", type=int)
    args = parser.parse_args()
    with TemporaryDirectory() as directory:
        print(json.dumps(check(Path(directory), args.revision, args.run), indent=2))
