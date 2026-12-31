# ARM64 container images

Build recipes for Jellyfin, the Jellyfin SQLite migrator, NetBox and ZITADEL Login live in `kubernetes/images/`.

Change one recipe in a pull request to test it on a native Linux ARM64 runner. Each workflow watches its own directory and workflow file. A merge to `master` or a manual run on `master` publishes to `ghcr.io/abhi1693/home-lab-images/<directory-name>` using the automatic repository token. Pull requests build without pushing. No deployment credentials are required.

Use only the final versioned tag from a successful run and verify the digest before use. Temporary candidate tags can exist even after a failed scan or smoke test. Package visibility is managed separately from repository visibility.

Keep all inputs public and reproducible. Exclude deployment manifests, private addresses, certificates, credentials, data and database dumps. The migrator includes schema definitions and migration identifiers only. It checks pod state in its own namespace at runtime.

## Jellyfin plugins

Jellyfin 12.4 loads 16 pinned plugins, including Jellyfin Enhanced 12.20.0.0,
JavaScript Injector 4.2.0.0 and IMDb Ratings 1.0.0.25. The IMDb Ratings archive
contains its own nested metadata. Extract just the assembly into the plugin
directory and use the verified metadata from the lock, as for the other plugins.
The native smoke test requires the exact versions and active status. Jellyfin
runs via its own entrypoint. The runtime omits the unused, unpackaged Pebble
binary from the Ubuntu base. Review the build if that binary gains a package
owner.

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

## ZITADEL dependency checks

The dependency-only package manifests describe all eight importers from the
[upstream workspace](https://github.com/zitadel/zitadel/tree/b1aad4be89f27701400946460578f998db486d6e)
after the Login fixture patch. They let Dependabot read the pnpm lockfile
without executing upstream scripts. The Docker build compares them with the
patched source before installing it. The direct Next.js and glob pins must
match the workspace overrides and are applied to the upstream manifests. Keep the manifests, workspace overrides,
lockfile and dependency floors consistent. Use pnpm 10.30.3 with
`install --lockfile-only --ignore-scripts` in the Login directory for updates.

Login builds v4.23.2 with Node.js 26.15.1 and Next.js 16.5.3. Keep
the upstream server action allowlist check in the production build. The
registration patch wraps only session creation after successful linking
in `src/lib/actions/register.ts`. Run the IDP flow and registration tests
alongside the retry regressions. Keep the older glob and minimatch
release lines for tools that require their original APIs. Other callers use
glob 15.0.20 and minimatch 11.0.31. The regression suite checks both lockfile
sections for js-yaml 3.15.3 and 4.3.3, plus semver 5, 6 and 7.
The policy also checks ws, ua-parser-js and @isaacs/nonrecursive-glob-match.

The build workspace pins tar 8.2.3 for node-gyp and pacote. In addition to
[GHSA-q6pp-gp3x-fc7h](https://github.com/advisories/GHSA-q6pp-gp3x-fc7h),
the release includes the fixes for
[GHSA-qxp6-2fh7-hvwj](https://github.com/advisories/GHSA-qxp6-2fh7-hvwj)
and [GHSA-2h56-6pjq-xv8m](https://github.com/advisories/GHSA-2h56-6pjq-xv8m).
Check the build lockfile and the standalone runtime SBOM separately.
