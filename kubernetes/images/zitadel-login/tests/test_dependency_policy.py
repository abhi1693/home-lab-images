"""Reject stale vulnerable transitive versions before building Login."""

import copy
import importlib.util
import json
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("dependency_policy", ROOT / "check-dependency-policy.py")
GUARD = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(GUARD)
POLICY = json.loads((ROOT / "dependency-policy.json").read_text())


def fixture(versions=None):
    versions = versions or POLICY["minimumVersions"]
    entries = "".join(f"  '{package}': {value}\n" for package, value in versions.items())
    keys = "".join(f"  '{package}@{value}':\n    resolution: {{integrity: fixture}}\n" for package, value in versions.items())
    workspace = "overrides:\n" + entries
    return workspace, "lockfileVersion: '9.0'\noverrides:\n" + entries + "packages:\n" + keys + "snapshots:\n" + keys


class DependencyPolicyTest(unittest.TestCase):
    def check(self, workspace, lockfile):
        return GUARD.validate(workspace, lockfile, POLICY)

    def test_actual_workspace_and_lockfile_pass(self):
        self.assertEqual(self.check((ROOT / "pnpm-workspace.yaml").read_text(), (ROOT / "pnpm-lock.yaml").read_text()), [])

    def test_removed_selector_parser_stays_absent_until_review(self):
        lockfile = (ROOT / "pnpm-lock.yaml").read_text()
        for section in ("packages", "snapshots"):
            keys = GUARD.package_keys(lockfile, section)
            self.assertFalse(any(key.startswith("postcss-selector-parser@") for key in keys),
                             "Restore the reviewed parser floor before reintroducing this dependency")

    def test_scoped_overrides_preserve_only_reviewed_release_lines(self):
        # Old tools consume the callback API in glob 7 and minimatch 3/5.
        # Do not force those callers onto the current major version.
        allowed = {
            "js-yaml": {3: "3.15.3", 4: "4.3.3"},
            "glob": {7: "7.2.3", 15: "15.0.14"},
            "minimatch": {3: "3.1.5", 5: "5.1.9", 11: "11.0.31"},
            "semver": {5: "5.7.3", 6: "6.3.2", 7: "7.8.6"},
        }
        lockfile = (ROOT / "pnpm-lock.yaml").read_text()
        for section in ("packages", "snapshots"):
            keys = GUARD.package_keys(lockfile, section)
            for package, floors in allowed.items():
                with self.subTest(section=section, package=package):
                    versions = [GUARD.version(key.split("@", 1)[1].split("(", 1)[0])
                                for key in keys if key.startswith(package + "@")]
                    self.assertTrue(versions)
                    for version in versions:
                        self.assertIn(version[0], floors)
                        self.assertGreaterEqual(version, GUARD.version(floors[version[0]]))

    def test_all_reviewed_patch_floors_pass(self):
        self.assertEqual(self.check(*fixture()), [])

    def test_future_coherent_patch_updates_pass(self):
        versions = {package: value.rsplit('.', 1)[0] + '.' + str(int(value.rsplit('.', 1)[1]) + 1)
                    for package, value in POLICY['minimumVersions'].items()}
        self.assertEqual(self.check(*fixture(versions)), [])

    def test_every_old_vulnerable_override_is_rejected(self):
        for package, minimum in POLICY["minimumVersions"].items():
            versions = copy.deepcopy(POLICY["minimumVersions"])
            parts = minimum.split('.');parts[2] = str(int(parts[2]) - 1)
            versions[package] = '.'.join(parts)
            with self.subTest(package=package):
                self.assertTrue(self.check(*fixture(versions)))

    def test_known_affected_versions_remain_rejected_if_policy_is_edited(self):
        affected = {"dompurify": "3.4.16", "ip-address": "10.7.3",
                    "@modelcontextprotocol/sdk": "1.31.0", "follow-redirects": "1.16.1",
                    "@vitest/mocker": "4.1.11", "@hono/node-server": "2.1.5",
                    "ws": "8.23.3", "@isaacs/nonrecursive-glob-match": "1.1.10",
                    "ua-parser-js": "0.7.41"}
        for package, value in affected.items():
            versions = copy.deepcopy(POLICY["minimumVersions"]);versions[package] = value
            with self.subTest(package=package):
                self.assertTrue(self.check(*fixture(versions)))

    def test_caret_override_accepts_a_later_fixed_patch_resolution(self):
        workspace, lockfile = fixture()
        workspace = workspace.replace("'follow-redirects': 1.16.2", "'follow-redirects@<1.16.2': ^1.16.2")
        lockfile = lockfile.replace("'follow-redirects': 1.16.2", "'follow-redirects@<1.16.2': ^1.16.2")
        lockfile = lockfile.replace("follow-redirects@1.16.2", "follow-redirects@1.16.3")
        self.assertEqual(self.check(workspace, lockfile), [])

    def test_old_transitive_resolution_cannot_hide_behind_fixed_override(self):
        workspace, lockfile = fixture()
        for section in ("packages", "snapshots"):
            changed = lockfile.replace(section + ":\n", section + ":\n  'dompurify@3.4.16':\n    resolution: {integrity: fixture}\n", 1)
            with self.subTest(section=section):
                self.assertTrue(self.check(workspace, changed))

    def test_lock_override_drift_is_rejected(self):
        workspace, lockfile = fixture()
        self.assertTrue(self.check(workspace, lockfile.replace("'dompurify': 3.5.0", "'dompurify': 3.4.16")))

    def test_missing_or_empty_blocks_and_duplicate_keys_are_rejected(self):
        workspace, lockfile = fixture()
        for changed in ("", "lockfileVersion: '9.0'\n", lockfile.replace("packages:", "other:"),
                        lockfile.replace("snapshots:\n", "snapshots:\n  'dompurify@3.5.0':\n"),
                        lockfile.replace("'dompurify': 3.5.0", "'dompurify': 3.5.0\n  'dompurify': 3.5.0")):
            with self.subTest(changed=changed[:80]):
                self.assertTrue(self.check(workspace, changed))

    def test_vitest_family_mismatch_and_unreviewed_major_or_prerelease_are_rejected(self):
        for package, value in [("@vitest/mocker", "4.1.13"), ("dompurify", "4.0.0"), ("dompurify", "3.4.18-beta.1")]:
            versions = copy.deepcopy(POLICY["minimumVersions"]);versions[package] = value
            with self.subTest(package=package, value=value):
                self.assertTrue(self.check(*fixture(versions)))

    def test_docker_build_checks_policy_before_frozen_install(self):
        dockerfile = (ROOT / "Dockerfile").read_text()
        guard = "RUN python3 /tmp/check-dependency-policy.py --workspace /src/pnpm-workspace.yaml --lockfile /src/pnpm-lock.yaml --policy /tmp/dependency-policy.json"
        self.assertIn("COPY check-dependency-policy.py dependency-policy.json /tmp/", dockerfile)
        self.assertLess(dockerfile.index(guard), dockerfile.index("RUN pnpm install --frozen-lockfile"))

    def test_pr_native_validation_cannot_publish_an_image(self):
        workflow = (ROOT.parents[2] / ".github/workflows/zitadel-login-image.yml").read_text()
        self.assertIn("  pull_request:\n", workflow)
        self.assertIn("    needs: source-policy\n", workflow)
        self.assertIn("      push: ${{ github.event_name != 'pull_request' && github.ref == 'refs/heads/master' }}\n", workflow)
        self.assertIn("python3 kubernetes/images/zitadel-login/check-dependency-policy.py", workflow)
        self.assertIn("python3 -m unittest discover --start-directory kubernetes/images/zitadel-login/tests -v", workflow)

    def test_native_image_scan_sbom_and_unfixed_coverage_are_explicit(self):
        workflow = (ROOT.parents[2] / ".github/workflows/zitadel-login-image.yml").read_text()
        for line in ("      scan: true\n", "      sbom: true\n",
                     "      scan-ignore-unfixed: false\n", "      provenance: mode=max\n"):
            self.assertIn(line, workflow)


if __name__ == "__main__":
    unittest.main()
