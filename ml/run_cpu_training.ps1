param(
    [switch]$SkipDownload
)

$ErrorActionPreference = "Stop"
$root = $PSScriptRoot
$python = Join-Path $root ".venv\Scripts\python.exe"
$keyFile = Join-Path $root ".roboflow-key"
$rawDataset = Join-Path $root "datasets\roboflow_compact_raw"
$preparedDataset = Join-Path $root "datasets\road_hazards"
$weights = Join-Path $root "runs\detect\road_hazards_yolov8n_cpu\weights\best.pt"
$backendWeights = Join-Path $root "..\backend\app\infrastructure\ai\weights"

if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
    throw "ML environment is missing. Create ml\.venv and install the requirements first."
}

$previousLocation = Get-Location
try {
    Set-Location $root

    if (-not $SkipDownload -and -not (Test-Path -LiteralPath $rawDataset -PathType Container)) {
        if ([string]::IsNullOrWhiteSpace($env:ROBOFLOW_API_KEY) -and (Test-Path -LiteralPath $keyFile -PathType Leaf)) {
            $env:ROBOFLOW_API_KEY = (Get-Content -LiteralPath $keyFile -Raw).Trim()
        }
        if ([string]::IsNullOrWhiteSpace($env:ROBOFLOW_API_KEY)) {
            throw "ROBOFLOW_API_KEY or the temporary ml/.roboflow-key file is required for the first download."
        }
        & $python "scripts\download_compact_dataset.py"
        if ($LASTEXITCODE -ne 0) { throw "Dataset download failed." }
        if (Test-Path -LiteralPath $keyFile -PathType Leaf) {
            Remove-Item -LiteralPath $keyFile -Force
        }
        $env:ROBOFLOW_API_KEY = $null
    }

    if (-not (Test-Path -LiteralPath $rawDataset -PathType Container)) {
        throw "Raw dataset not found at $rawDataset"
    }

    & $python "scripts\prepare_compact_dataset.py" $rawDataset $preparedDataset
    if ($LASTEXITCODE -ne 0) { throw "Dataset preparation failed." }

    & $python "scripts\validate_dataset.py" $preparedDataset
    if ($LASTEXITCODE -ne 0) { throw "Dataset validation failed." }

    & $python "scripts\train.py" --config "configs\train_cpu_fast.yaml"
    if ($LASTEXITCODE -ne 0) { throw "YOLO training failed." }

    & $python "scripts\evaluate.py" --weights $weights
    if ($LASTEXITCODE -ne 0) { throw "Test-set evaluation failed." }

    New-Item -ItemType Directory -Path $backendWeights -Force | Out-Null
    Copy-Item -LiteralPath $weights -Destination (Join-Path $backendWeights "best.pt") -Force
    Write-Host "Training complete. Runtime weights installed at backend/app/infrastructure/ai/weights/best.pt"
}
finally {
    Set-Location $previousLocation
}
