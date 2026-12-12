#!/usr/bin/env node

const { spawnSync } = require("child_process");
const { delimiter, resolve } = require("path");

const pkgDir = resolve(__dirname, "..");
const srcDir = resolve(pkgDir, "src");
const probe = `
import sys
if sys.version_info < (3, 10):
    sys.exit(1)
from importlib.util import find_spec
modules = ["httpx", "jsonschema", "pydantic", "yaml"]
if sys.version_info < (3, 11):
    modules.append("tomli")
if any(find_spec(name) is None for name in modules):
    sys.exit(2)
`;

function findPython() {
  let missingDeps;
  for (const cmd of ["python3", "python"]) {
    const { status } = spawnSync(cmd, ["-c", probe], { stdio: "ignore" });
    if (status === 0) return cmd;
    if (status === 2 && !missingDeps) missingDeps = cmd;
  }
  if (missingDeps) {
    console.error("Activate a Python 3.10+ virtual environment and install the Prax dependencies:");
    console.error(`  ${missingDeps} -m pip install -r "${resolve(pkgDir, "requirements.txt")}"`);
  } else {
    console.error("Prax requires Python 3.10+ on PATH. See https://www.python.org/downloads/");
  }
  process.exit(1);
}

// Keep the working directory for project discovery without importing a local prax.py.
const launch = `
import sys
if sys.path and sys.path[0] == "":
    sys.path.pop(0)
sys.argv[0] = "prax"
from prax.main import main
main()
`;
const result = spawnSync(findPython(), ["-c", launch, ...process.argv.slice(2)], {
  stdio: "inherit",
  env: {
    ...process.env,
    PYTHONPATH: [srcDir, process.env.PYTHONPATH].filter(Boolean).join(delimiter),
  },
});
if (result.error) console.error(result.error.message);
process.exit(result.status ?? 1);
