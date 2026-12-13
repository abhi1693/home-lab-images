"""Compare the dependency-only manifests with the patched upstream source."""
import json
import sys
from pathlib import Path

source = Path(sys.argv[1])
root = Path(__file__).resolve().parent
projects = (".", "apps/docs", "apps/login", "console", "deploy/compose",
            "packages/zitadel-client", "packages/zitadel-proto", "tests/functional-ui")
for project in projects:
    path = Path(project) / "package.json"
    expected = json.loads((source / path).read_text())
    actual = json.loads((root / path).read_text())
    for key in ("name", "dependencies", "devDependencies", "optionalDependencies", "peerDependencies"):
        if actual.get(key) != expected.get(key):
            sys.exit(f"{path} {key} differs from patched upstream")
