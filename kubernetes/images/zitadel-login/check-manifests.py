"""Compare the dependency-only manifests with the patched upstream source."""
import json
import sys
from pathlib import Path

source = Path(sys.argv[1])
root = Path(__file__).resolve().parent
overrides = (root / "pnpm-workspace.yaml").read_text().splitlines()


def effective_pin(selector, value):
    if f"  {selector}: {value}" not in overrides:
        sys.exit(f"{selector} must match its workspace override")
    return value


projects = (".", "apps/docs", "apps/login", "console", "deploy/compose",
            "packages/zitadel-client", "packages/zitadel-proto", "tests/functional-ui")
for project in projects:
    path = Path(project) / "package.json"
    expected = json.loads((source / path).read_text())
    actual = json.loads((root / path).read_text())
    # Expose the effective direct pins to scanners that ignore workspace overrides.
    if project in ("apps/docs", "apps/login"):
        if expected["dependencies"]["next"] != "16.3.6":
            sys.exit(f"{path} upstream Next.js pin changed")
        expected["dependencies"]["next"] = effective_pin("next", actual["dependencies"]["next"])
    if project == "apps/docs":
        if expected["devDependencies"]["glob"] != "^13.0.6":
            sys.exit(f"{path} upstream glob range changed")
        expected["devDependencies"]["glob"] = effective_pin("glob@>=13 <14", actual["devDependencies"]["glob"])
    for key in ("name", "dependencies", "devDependencies", "optionalDependencies", "peerDependencies"):
        if actual.get(key) != expected.get(key):
            sys.exit(f"{path} {key} differs from patched upstream")
    (source / path).write_text(json.dumps(expected, indent=2) + "\n")
