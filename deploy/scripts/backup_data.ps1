<#
.SYNOPSIS
《云间城记》城池与平台持久化数据备份脚本（Windows / PowerShell 7+）
归档 data/ 目录（含城池 JSON、profiles.json、workshop.json/puzzles.json、pay_orders.json、trade_orders.json），
生成 .sha256 校验文件、校验归档可读完整性，并清理超过 RetentionDays 天的历史备份。
#>
param(
    [string]$DataDir = $(if ($env:DATA_DIR) { $env:DATA_DIR } else { "server/go/city_node/data" }),
    [string]$BackupDir = $(if ($env:BACKUP_DIR) { $env:BACKUP_DIR } else { "deploy/backups" }),
    [int]$RetentionDays = $(if ($env:RETENTION_DAYS) { [int]$env:RETENTION_DAYS } else { 14 })
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

if (-not (Test-Path -LiteralPath $DataDir -PathType Container)) {
    throw "Data directory not found: $DataDir"
}
if ($RetentionDays -lt 0) {
    throw "RetentionDays must be >= 0, got: $RetentionDays"
}

$resolvedDataDir = (Resolve-Path -LiteralPath $DataDir).Path
New-Item -ItemType Directory -Path $BackupDir -Force | Out-Null
$resolvedBackupDir = (Resolve-Path -LiteralPath $BackupDir).Path

Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem

$timestamp = (Get-Date).ToUniversalTime().ToString("yyyyMMdd-HHmmss")
$archiveName = "yunjian-data-$timestamp.zip"
$archivePath = Join-Path $resolvedBackupDir $archiveName
$checksumPath = "$archivePath.sha256"
$stageDir = Join-Path ([System.IO.Path]::GetTempPath()) ("yunjian-backup-" + [System.Guid]::NewGuid().ToString("N"))

try {
    New-Item -ItemType Directory -Path $stageDir -Force | Out-Null
    Copy-Item -Path (Join-Path $resolvedDataDir "*") -Destination $stageDir -Recurse -Force

    $stagedFiles = @(Get-ChildItem -LiteralPath $stageDir -Recurse -File)
    if ($stagedFiles.Count -eq 0) {
        throw "No files found under data directory: $resolvedDataDir"
    }

    if (Test-Path -LiteralPath $archivePath) {
        Remove-Item -LiteralPath $archivePath -Force
    }
    [System.IO.Compression.ZipFile]::CreateFromDirectory(
        $stageDir,
        $archivePath,
        [System.IO.Compression.CompressionLevel]::Optimal,
        $false
    )

    # 校验 ZIP 归档完整性（逐条目解压缩校验 CRC）
    $entryCount = 0
    $zip = [System.IO.Compression.ZipFile]::OpenRead($archivePath)
    try {
        $buffer = New-Object byte[] 8192
        foreach ($entry in $zip.Entries) {
            if ($entry.FullName.EndsWith("/")) { continue }
            $stream = $entry.Open()
            try {
                while ($stream.Read($buffer, 0, $buffer.Length) -gt 0) {}
            } finally {
                $stream.Dispose()
            }
            $entryCount++
        }
    } finally {
        $zip.Dispose()
    }
    if ($entryCount -ne $stagedFiles.Count) {
        throw "Archive entry count mismatch: expected $($stagedFiles.Count), got $entryCount"
    }

    # 生成并回验 SHA-256（兼容 sha256sum 格式）
    $hash = (Get-FileHash -LiteralPath $archivePath -Algorithm SHA256).Hash.ToLowerInvariant()
    $checksumLine = "$hash  $archiveName"
    [System.IO.File]::WriteAllText($checksumPath, "$checksumLine`n", (New-Object System.Text.UTF8Encoding($false)))

    $recordedHash = ((Get-Content -LiteralPath $checksumPath -TotalCount 1) -split '\s+')[0].ToLowerInvariant()
    $recomputedHash = (Get-FileHash -LiteralPath $archivePath -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($recordedHash -ne $recomputedHash) {
        throw "SHA-256 verification failed for $archivePath"
    }

    # 清理超过保留天数的旧备份
    $cutoffUtc = (Get-Date).ToUniversalTime().AddDays(-$RetentionDays)
    $oldFiles = @(Get-ChildItem -LiteralPath $resolvedBackupDir -File | Where-Object {
        ($_.Name -like "yunjian-data-*.zip" -or $_.Name -like "yunjian-data-*.zip.sha256") -and
        $_.LastWriteTimeUtc -lt $cutoffUtc
    })
    foreach ($f in $oldFiles) {
        Remove-Item -LiteralPath $f.FullName -Force
    }

    Write-Output "backup_data: OK archive=$archivePath files=$entryCount sha256=$hash pruned=$($oldFiles.Count)"
} finally {
    if (Test-Path -LiteralPath $stageDir) {
        Remove-Item -LiteralPath $stageDir -Recurse -Force -ErrorAction SilentlyContinue
    }
}
