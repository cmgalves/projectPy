param(
    [switch]$WhatIfOnly
)

$roots = @("e:\bkp", "c:\bkp")
$pattern = '^\d{8}_\d{6}$'

foreach ($root in $roots) {
    if (-not (Test-Path -LiteralPath $root)) {
        Write-Host "[INFO] Pasta nao encontrada: $root"
        continue
    }

    Write-Host "[INFO] Verificando: $root"
    $targets = Get-ChildItem -LiteralPath $root -Directory | Where-Object { $_.Name -match $pattern }

    if (-not $targets) {
        Write-Host "[INFO] Nenhuma pasta com timestamp em $root"
        continue
    }

    foreach ($folder in $targets) {
        if ($WhatIfOnly) {
            Write-Host "[DRY-RUN] Removeria: $($folder.FullName)"
        } else {
            Remove-Item -LiteralPath $folder.FullName -Recurse -Force
            Write-Host "[OK] Removido: $($folder.FullName)"
        }
    }
}

Write-Host "[INFO] Processo concluido."
