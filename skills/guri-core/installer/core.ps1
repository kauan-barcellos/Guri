#Requires -Version 5.1
# Guri Installer - Core (contexto dinamico, log JSONL, escrita atomica, mutex, checkpoint)

function Get-GuriUserContext {
    param([string]$ConfigDir = "")
    $user = if (Test-Path Env:USERNAME) { [string]$env:USERNAME } else { [Environment]::UserName }
    $homeDir = if ($HOME) { [string]$HOME } else { [Environment]::GetFolderPath("UserProfile") }
    $localApp = if (Test-Path Env:LOCALAPPDATA) { [string]$env:LOCALAPPDATA } else { Join-Path $homeDir "AppData\Local" }
    $appData = if (Test-Path Env:APPDATA) { [string]$env:APPDATA } else { Join-Path $homeDir "AppData\Roaming" }
    $comp = if (Test-Path Env:COMPUTERNAME) { [string]$env:COMPUTERNAME } else { [Environment]::MachineName }
    $cfgDir = if ($ConfigDir) { $ConfigDir } else { Join-Path $homeDir ".gemini\config" }
    $vaultDir = if (Test-Path Env:SEGUNDO_CEREBRO_DIR) { [string]$env:SEGUNDO_CEREBRO_DIR } else { Join-Path $homeDir "Segundo_Cerebro" }
    $logDir = Join-Path $homeDir ".gemini\logs"
    $isAdmin = $false
    $isSystem = $false
    try {
        $id = [Security.Principal.WindowsIdentity]::GetCurrent()
        $isSystem = ($id.User.Value -eq "S-1-5-18")
        $pr = New-Object Security.Principal.WindowsPrincipal($id)
        $isAdmin = $pr.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
    } catch { $m = if ($_.Exception) { $_.Exception.Message } else { "$_" }; Write-Verbose "WindowsIdentity: $m" }
    $driveRoot = ([System.IO.Path]::GetPathRoot($homeDir)).TrimEnd('\', ':')
    $freeGb = $null
    if ($driveRoot) {
        try {
            $d = Get-PSDrive -Name $driveRoot -ErrorAction SilentlyContinue
            if ($d -and $null -ne $d.Free) { $freeGb = [Math]::Round($d.Free / 1GB, 1) }
        } catch { $m = if ($_.Exception) { $_.Exception.Message } else { "$_" }; Write-Verbose "Get-PSDrive: $m" }
    }
    $commit = "local"
    if ((Test-Path (Join-Path $cfgDir ".git")) -and (Get-Command git -ErrorAction SilentlyContinue)) {
        try {
            $c = (& git -C $cfgDir rev-parse --short HEAD 2>$null | Select-Object -First 1)
            if ($c) { $commit = [string]$c.Trim() }
        } catch { $m = if ($_.Exception) { $_.Exception.Message } else { "$_" }; Write-Verbose "git rev-parse: $m" }
    }
    return [PSCustomObject]@{
        UserName     = $user
        DisplayName  = $user
        ComputerName = $comp
        HomeDir      = $homeDir
        LocalAppData = $localApp
        AppData      = $appData
        ConfigDir    = $cfgDir
        VaultDir     = $vaultDir
        LogDir       = $logDir
        IsAdmin      = $isAdmin
        IsSystem     = $isSystem
        PsVersion    = $PSVersionTable.PSVersion.ToString()
        OsVersion    = [Environment]::OSVersion.VersionString
        DriveRoot    = $driveRoot
        FreeGb       = $freeGb
        RepoCommit   = $commit
    }
}

function Write-Utf8NoBom {
    param([string]$Path, [string]$Content)
    $dir = Split-Path -Parent $Path
    if ($dir -and -not (Test-Path -LiteralPath $dir)) {
        New-Item -ItemType Directory -Path $dir -Force | Out-Null
    }
    $utf8NoBom = New-Object System.Text.UTF8Encoding($false)
    [System.IO.File]::WriteAllText($Path, $Content, $utf8NoBom)
}

function Backup-FileOnce {
    param([string]$FilePath, [int]$KeepLast = 5)
    if (-not (Test-Path -LiteralPath $FilePath)) { return }
    if ((Get-Item -LiteralPath $FilePath).Length -eq 0) { return }
    $stamp = Get-Date -Format "yyyyMMdd_HHmmss"
    $bakPath = "$FilePath.bak.$stamp"
    Copy-Item -LiteralPath $FilePath -Destination $bakPath -Force
    $dir = Split-Path -Parent $FilePath
    $base = Split-Path -Leaf $FilePath
    $olds = @(Get-ChildItem -Path $dir -Filter "$base.bak.*" -ErrorAction SilentlyContinue |
        Sort-Object LastWriteTime -Descending | Select-Object -Skip $KeepLast)
    if ($olds.Count -gt 0) { $olds | Remove-Item -Force -ErrorAction SilentlyContinue }
}

function Write-FileAtomic {
    param(
        [Parameter(Mandatory = $true)][string]$Path,
        [Parameter(Mandatory = $true)][string]$Content,
        [switch]$ValidateJson,
        [switch]$ValidateAst,
        [switch]$NoBackup,
        [int]$KeepBackups = 5
    )
    $dir = Split-Path -Parent $Path
    if ($dir -and -not (Test-Path -LiteralPath $dir)) {
        New-Item -ItemType Directory -Path $dir -Force | Out-Null
    }
    $tmpPath = "$Path.tmp." + [Guid]::NewGuid().ToString("N")
    try {
        Write-Utf8NoBom -Path $tmpPath -Content $Content
        if ($ValidateJson) {
            $null = Get-Content -LiteralPath $tmpPath -Raw -Encoding UTF8 | ConvertFrom-Json
        }
        if ($ValidateAst) {
            $tokens = $null
            $errors = $null
            $null = [System.Management.Automation.Language.Parser]::ParseFile($tmpPath, [ref]$tokens, [ref]$errors)
            if ($errors -and $errors.Count -gt 0) {
                throw "AST invalido antes da gravacao atomica: $($errors[0].Message)"
            }
        }
        if (-not $NoBackup) {
            Backup-FileOnce -FilePath $Path -KeepLast $KeepBackups
        }
        Move-Item -LiteralPath $tmpPath -Destination $Path -Force
    } catch {
        Remove-Item -LiteralPath $tmpPath -Force -ErrorAction SilentlyContinue
        throw
    }
}

function Invoke-GuriLogRotation {
    param(
        [Parameter(Mandatory = $true)][string]$LogDir,
        [int]$KeepPairs = 14,
        [string[]]$ExcludePaths = @()
    )
    if (-not (Test-Path -LiteralPath $LogDir)) { return }
    try {
        $excludeBases = New-Object 'System.Collections.Generic.HashSet[string]' ([StringComparer]::OrdinalIgnoreCase)
        foreach ($ep in $ExcludePaths) {
            if (-not [string]::IsNullOrWhiteSpace($ep)) {
                $null = $excludeBases.Add([System.IO.Path]::GetFileNameWithoutExtension($ep))
            }
        }
        $files = @(Get-ChildItem -LiteralPath $LogDir -File -ErrorAction SilentlyContinue | Where-Object {
            ($_.Name -like "install_*.log" -or $_.Name -like "install_*.jsonl") -and
            (-not $excludeBases.Contains($_.BaseName))
        })
        $groups = @($files | Group-Object BaseName | Sort-Object -Property @{
            Expression = { ($_.Group | Measure-Object -Property LastWriteTimeUtc -Maximum).Maximum }; Descending = $true
        }, @{
            Expression = { $_.Name }; Descending = $true
        })
        if ($groups.Count -gt $KeepPairs) {
            foreach ($g in ($groups | Select-Object -Skip $KeepPairs)) {
                foreach ($f in $g.Group) {
                    Remove-Item -LiteralPath $f.FullName -Force -ErrorAction SilentlyContinue
                }
            }
        }
    } catch {
        $m = if ($_.Exception) { $_.Exception.Message } else { "$_" }
        Write-Verbose "Rotacao de logs: $m"
    }
}

function Start-GuriLogging {
    param([string]$LogDir, [switch]$SkipTranscript, [int]$KeepPairs = 15)
    $script:GuriTranscriptStarted = $false
    $script:GuriTranscriptPath = $null
    $script:GuriJsonlPath = $null
    if ($SkipTranscript) { return }
    try {
        if (-not (Test-Path -LiteralPath $LogDir)) {
            New-Item -ItemType Directory -Path $LogDir -Force | Out-Null
        }
        $stamp = Get-Date -Format "yyyyMMdd_HHmmss"
        $script:GuriTranscriptPath = Join-Path $LogDir "install_$stamp.log"
        $script:GuriJsonlPath = Join-Path $LogDir "install_$stamp.jsonl"
        $keepBefore = [Math]::Max(0, $KeepPairs - 1)
        Invoke-GuriLogRotation -LogDir $LogDir -KeepPairs $keepBefore -ExcludePaths @($script:GuriTranscriptPath, $script:GuriJsonlPath)
        Start-Transcript -Path $script:GuriTranscriptPath -Append | Out-Null
        $script:GuriTranscriptStarted = $true
    } catch {
        $m = if ($_.Exception) { $_.Exception.Message } else { "$_" }
        Write-Verbose "Start-GuriLogging: $m"
    }
}

function Stop-GuriLogging {
    if ((Get-Variable -Name GuriTranscriptStarted -Scope Script -ErrorAction SilentlyContinue) -and $script:GuriTranscriptStarted) {
        try { Stop-Transcript | Out-Null } catch {
            $m = if ($_.Exception) { $_.Exception.Message } else { "$_" }
            Write-Verbose "Stop-GuriLogging: $m"
        }
        $script:GuriTranscriptStarted = $false
    }
}

function Write-GuriEvent {
    param(
        [string]$Step,
        [string]$Status,
        [string]$Detail = "",
        [int]$ExitCode = 0,
        [string]$Remediation = ""
    )
    $jp = (Get-Variable -Name GuriJsonlPath -Scope Script -ValueOnly -ErrorAction SilentlyContinue)
    if (-not $jp) { return }
    try {
        $ev = [PSCustomObject]@{
            ts          = (Get-Date).ToString("o")
            step        = $Step
            status      = $Status
            detail      = $Detail
            exitCode    = $ExitCode
            remediation = $Remediation
        }
        $line = ($ev | ConvertTo-Json -Compress) + "`n"
        $utf8NoBom = New-Object System.Text.UTF8Encoding($false)
        [System.IO.File]::AppendAllText($jp, $line, $utf8NoBom)
    } catch {
        $m = if ($_.Exception) { $_.Exception.Message } else { "$_" }
        Write-Verbose "Write-GuriEvent: $m"
    }
}

function Add-SummaryEntry {
    param(
        [string]$Item,
        [string]$Status,
        [string]$Detail = "",
        [string]$Remediation = ""
    )
    if (-not (Get-Variable -Name InstallLog -Scope Script -ErrorAction SilentlyContinue)) {
        $script:InstallLog = @()
    }
    $script:InstallLog += [PSCustomObject]@{
        Item        = $Item
        Status      = $Status
        Detail      = $Detail
        Remediation = $Remediation
    }
    Write-GuriEvent -Step $Item -Status $Status -Detail $Detail -Remediation $Remediation
}

function Acquire-GuriLock {
    param([string]$Name = "Local\GuriInstallerMutex")
    $createdNew = $false
    try {
        $m = New-Object System.Threading.Mutex($false, $Name, [ref]$createdNew)
        if (-not $m.WaitOne(0)) {
            $m.Dispose()
            return $null
        }
        return $m
    } catch {
        return $null
    }
}

function Release-GuriLock {
    param($Mutex)
    if ($null -ne $Mutex) {
        try { $Mutex.ReleaseMutex() } catch {
            $m = if ($_.Exception) { $_.Exception.Message } else { "$_" }
            Write-Verbose "ReleaseMutex: $m"
        }
        try { $Mutex.Dispose() } catch {
            $m = if ($_.Exception) { $_.Exception.Message } else { "$_" }
            Write-Verbose "DisposeMutex: $m"
        }
    }
}

function Get-GuriCheckpointPath {
    param([string]$LogDir)
    return (Join-Path $LogDir "install_state.json")
}

function Get-GuriCheckpoint {
    param([string]$LogDir)
    $cp = Get-GuriCheckpointPath -LogDir $LogDir
    if (-not (Test-Path -LiteralPath $cp)) { return @{} }
    try {
        $raw = Get-Content -LiteralPath $cp -Raw -Encoding UTF8 | ConvertFrom-Json
        $map = @{}
        if ($raw) {
            foreach ($p in $raw.PSObject.Properties) { $map[$p.Name] = [string]$p.Value }
        }
        return $map
    } catch {
        return @{}
    }
}

function Save-GuriCheckpoint {
    param([string]$LogDir, [string]$StepKey, [string]$Status)
    $cp = Get-GuriCheckpointPath -LogDir $LogDir
    $map = Get-GuriCheckpoint -LogDir $LogDir
    $map[$StepKey] = $Status
    $obj = [PSCustomObject]$map
    Write-FileAtomic -Path $cp -Content (($obj | ConvertTo-Json -Depth 5) + "`n") -ValidateJson -NoBackup
}

function Clear-GuriCheckpoint {
    param([string]$LogDir)
    $cp = Get-GuriCheckpointPath -LogDir $LogDir
    if (Test-Path -LiteralPath $cp) {
        Remove-Item -LiteralPath $cp -Force -ErrorAction SilentlyContinue
    }
}
