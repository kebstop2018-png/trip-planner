$ErrorActionPreference = 'Stop'
Push-Location (Split-Path -Parent $PSScriptRoot)
try {
    # BuildKit writes into a local directory. Refuse stale modules from earlier builds.
    $out = Join-Path (Get-Location) 'build/obfuscated'
    if (Test-Path -LiteralPath $out) {
        $existing = Get-ChildItem -LiteralPath $out -File -Recurse -Force
        foreach ($file in $existing) {
            $name = $file.FullName.Substring($out.Length + 1).Replace('\', '/')
            if ($name -match '^app/.+\.py$' -and (Test-Path -LiteralPath $name -PathType Leaf)) {
                continue
            }
            if ($name -notin @('pyarmor_runtime_000000/__init__.py', 'pyarmor_runtime_000000/pyarmor_runtime.so')) {
                throw "Unexpected build artifact: $name. Use an empty build/obfuscated folder."
            }
        }
    }

    docker build --progress plain -f Dockerfile.pyarmor --output type=local,dest=build/obfuscated .
    if ($LASTEXITCODE -ne 0) { throw 'PyArmor build failed' }
    docker compose -f compose.obfuscated.yml build api tests
    if ($LASTEXITCODE -ne 0) { throw 'Docker image build failed' }
}
finally {
    Pop-Location
}
