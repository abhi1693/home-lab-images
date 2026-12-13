# ARM64 container images

Build recipes for Jellyfin, the Jellyfin SQLite migrator, NetBox and ZITADEL Login live in `kubernetes/images/`.

Change one recipe in a pull request to test it on a native Linux ARM64 runner. Each workflow watches its own directory and workflow file. A merge to `master` or a manual run on `master` publishes to `ghcr.io/abhi1693/home-lab-images/<directory-name>` using the automatic repository token. Pull requests build without pushing. No deployment credentials are required.

Use only the final versioned tag from a successful run and verify the digest before use. Temporary candidate tags can exist even after a failed scan or smoke test. Package visibility is managed separately from repository visibility.

Keep all inputs public and reproducible. Exclude deployment manifests, private addresses, certificates, credentials, data and database dumps. The migrator includes schema definitions and migration identifiers only. It checks pod state in its own namespace at runtime.

## Local checks

Run from the repository root with Python 3, actionlint and Trivy installed.

```sh
actionlint
trivy fs --scanners secret --exit-code 1 .
python3 kubernetes/images/zitadel-login/check-dependency-policy.py
python3 -m unittest discover -s kubernetes/images/zitadel-login/tests
python3 -m unittest discover -s kubernetes/images/netbox/tests
python3 -m unittest discover -s kubernetes/images/jellyfin-sqlite-migrator
```
