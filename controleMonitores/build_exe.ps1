$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $projectRoot

# Tenta resolver o executavel do Python sem cair no alias da Microsoft Store.
$pythonExe = $null
$pythonPrefixArgs = @()

function Get-PythonFromRegistry {
    param(
        [string[]]$Roots
    )

    foreach ($root in $Roots) {
        if (-not (Test-Path $root)) {
            continue
        }

        foreach ($key in Get-ChildItem $root -ErrorAction SilentlyContinue) {
            $installPath = (Get-ItemProperty -Path $key.PSPath -Name InstallPath -ErrorAction SilentlyContinue).InstallPath
            if ([string]::IsNullOrWhiteSpace($installPath)) {
                continue
            }

            $candidate = Join-Path $installPath "python.exe"
            if (Test-Path $candidate) {
                return $candidate
            }
        }
    }

    return $null
}

$pyCommand = Get-Command py -ErrorAction SilentlyContinue
if ($pyCommand -and $pyCommand.CommandType -eq 'Application') {
    $pythonExe = "py"
    $pythonPrefixArgs = @("-3")
} else {
    $pythonExe = Get-PythonFromRegistry @(
        'HKCU:\Software\Python\PythonCore',
        'HKLM:\Software\Python\PythonCore',
        'HKLM:\Software\WOW6432Node\Python\PythonCore'
    )

    if (-not $pythonExe) {
        $commonPaths = @(
            (Join-Path $env:LocalAppData 'Programs\Python'),
            'C:\Python312',
            'C:\Python311',
            'C:\Python310',
            'C:\Python39',
            'C:\Python38'
        )

        foreach ($basePath in $commonPaths) {
            if (-not (Test-Path $basePath)) {
                continue
            }

            $candidate = Get-ChildItem $basePath -Directory -ErrorAction SilentlyContinue |
                ForEach-Object { Join-Path $_.FullName 'python.exe' } |
                Where-Object { Test-Path $_ } |
                Select-Object -First 1

            if ($candidate) {
                $pythonExe = $candidate
                break
            }
        }
    }
}

if (-not $pythonExe) {
    Write-Error "Python nao encontrado. Instale Python 3 em python.org ou habilite o launcher py, depois execute novamente."
    exit 1
}

Write-Host "[1/3] Instalando dependencias de build..."
& $pythonExe @pythonPrefixArgs -m pip install -r requirements-build.txt
if ($LASTEXITCODE -ne 0) {
    Write-Error "Falha ao instalar dependencias de build."
}

Write-Host "[2/3] Limpando pasta dist/build antiga..."
if (Test-Path dist) { Remove-Item -Recurse -Force dist }
if (Test-Path build) { Remove-Item -Recurse -Force build }
if (Test-Path monitor_input_gui.spec) { Remove-Item -Force monitor_input_gui.spec }

Write-Host "[3/3] Gerando executavel..."
& $pythonExe @pythonPrefixArgs -m PyInstaller --noconfirm --onefile --windowed --name ControleMonitores monitor_input_gui.py
if ($LASTEXITCODE -ne 0) {
    Write-Error "Falha na execucao do PyInstaller."
}

if (-not (Test-Path "dist\\ControleMonitores.exe")) {
    Write-Error "Build finalizada sem gerar o executavel em dist\\ControleMonitores.exe"
}

Write-Host "Concluido. Executavel em: dist\ControleMonitores.exe"
