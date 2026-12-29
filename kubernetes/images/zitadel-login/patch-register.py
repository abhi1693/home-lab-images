import json
from pathlib import Path

path = Path('/src/apps/login/src/lib/actions/register.ts')
source = path.read_text()
start = '  const session = await createSessionForIdpAndUpdateCookie({'
end = '    lifetime: loginSettings?.externalLoginCheckLifetime,\n  });'
assert source.count(start) == 1, 'Upstream IDP session call changed; review patch'
assert source.count(end) == 1, 'Upstream IDP session options changed; review patch'
source = source.replace('"use server";', '"use server";\n\nimport { retryNotFound } from "@/lib/server/retry-not-found";', 1)
assert 'import { retryNotFound }' in source
assert source.index('if (!idpLink)') < source.index(start) < source.index(end)
assert 'userId: addUserResponse.userId' in source[source.index(start):source.index(end)]
source = source.replace(start, '  const session = await retryNotFound(() => createSessionForIdpAndUpdateCookie({', 1)
source = source.replace(end, '    lifetime: loginSettings?.externalLoginCheckLifetime,\n  }));', 1)
path.write_text(source)

# node-forge is used only by the pinned upstream Dockerized CA test fixture.
# This image builds production Login and runs the registration and bounded-retry regressions.
manifest_path = Path('/src/apps/login/package.json')
manifest = json.loads(manifest_path.read_text())
for package, expected in {'node-forge': '^1.4.4', '@types/node-forge': '^1.3.14'}.items():
    assert package not in manifest['dependencies'], f'{package} became a runtime dependency; review patch'
    assert manifest['devDependencies'].get(package) == expected, f'{package} fixture dependency changed; review patch'
    del manifest['devDependencies'][package]
manifest_path.write_text(json.dumps(manifest, indent=2) + '\n')
