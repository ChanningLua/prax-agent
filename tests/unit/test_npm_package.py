"""Release checks for the npm launcher. No package downloads or model calls."""

import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys

import pytest

from prax import __version__

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib

ROOT = Path(__file__).resolve().parents[2]
NODE = shutil.which("node")


def test_npm_runtime_metadata():
    package = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    dependencies = (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines()
    assert package["version"] == project["version"] == __version__
    assert [line for line in dependencies if line and not line.startswith("#")] == project["dependencies"]
    assert "requirements.txt" in package["files"]
    assert "src/prax/" in package["files"]


@pytest.mark.skipif(os.name != "posix" or not NODE, reason="Requires Node.js and POSIX")
def test_npm_launcher_uses_bundled_source_and_falls_back_to_python(tmp_path):
    (tmp_path / "prax.py").write_text("raise AssertionError('shadowed CLI')\n")
    (tmp_path / "python3").write_text("#!/bin/sh\nexit 1\n")
    (tmp_path / "python3").chmod(0o755)
    (tmp_path / "python").write_text(f'#!/bin/sh\nexec {shlex.quote(sys.executable)} "$@"\n')
    (tmp_path / "python").chmod(0o755)
    env = {**os.environ, "PATH": str(tmp_path), "PYTHONPATH": ""}
    result = subprocess.run(
        [NODE, str(ROOT / "bin/prax.js"), "--version"],
        cwd=tmp_path, env=env, capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == f"prax {__version__}"
