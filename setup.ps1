[CmdletBinding(DefaultParameterSetName = 'Check')]
param(
    [Parameter(ParameterSetName = 'Prepare', Mandatory = $true)]
    [switch]$Prepare,
    [Parameter(ParameterSetName = 'Check')]
    [switch]$Check
)

$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$missing = @()

foreach ($entry in '.claude/skills/setup/SKILL.md', '.agents/skills/setup/SKILL.md') {
    if (-not (Test-Path -LiteralPath $entry -PathType Leaf)) { $missing += $entry }
}
if ($Prepare) {
    foreach ($folder in '06_Projects', '07_Exports/Vertical_9x16', '07_Exports/Horizontal_16x9',
            '02_Assets/Characters', '02_Assets/Backgrounds', '03_Audio/BackgroundMusic', '03_Audio/SoundEffects') {
        New-Item -ItemType Directory -Path $folder -Force | Out-Null
    }
}

foreach ($skill in 'profile', 'video-assets', 'video-qa', 'video-version', 'video-reuse', 'video-workflow', 'video-status', 'video-resume', 'video-brainstorm', 'video-plan', 'video-review', 'video-cook',
        'hyperframes', 'hyperframes-cli', 'hyperframes-registry', 'media-use') {
    $source = Join-Path $PSScriptRoot ".claude/skills/$skill"
    $entry = ".agents/skills/$skill"
    if (-not (Test-Path -LiteralPath "$source/SKILL.md" -PathType Leaf)) {
        $missing += "$source/SKILL.md"
        continue
    }
    $item = Get-Item -LiteralPath $entry -Force -ErrorAction SilentlyContinue
    if (-not $item -and $Prepare) {
        $item = New-Item -ItemType Junction -Path $entry -Target $source
    }
    $target = if ($item) { $item.Target | Select-Object -First 1 }
    if ($target -and -not [System.IO.Path]::IsPathRooted($target)) {
        $target = Join-Path $item.Parent.FullName $target
    }
    if ($target -and [System.IO.Path]::GetFullPath($target) -eq [System.IO.Path]::GetFullPath($source)) {
        continue
    }
    # Windows Git may check out a tracked Unix symlink as text. Claude reads the original.
    if ($item -and -not $item.PSIsContainer -and
        (Get-Content -LiteralPath $entry -Raw).Trim() -eq "../../.claude/skills/$skill") {
        Write-Warning "$entry is a Git symlink placeholder. For Codex on Windows, clone the public release repository."
    } else {
        $missing += "$entry (missing or conflicting Codex link; existing files are preserved)"
    }
}

if (-not $Prepare) {
    $python = $null
    $pythonArgs = @()
    if (Test-Path -LiteralPath '.venv/Scripts/python.exe' -PathType Leaf) {
        $python = Join-Path $PSScriptRoot '.venv/Scripts/python.exe'
    } elseif (Get-Command py.exe -ErrorAction SilentlyContinue) {
        $python = 'py.exe'
        $pythonArgs = @('-3')
    } else {
        $python = Get-Command python.exe -CommandType Application -ErrorAction SilentlyContinue |
            Where-Object { $_.Source -notlike '*\Microsoft\WindowsApps\*' } |
            Select-Object -First 1 -ExpandProperty Source
    }
    if ($python) {
        $previousPreference = $ErrorActionPreference
        try {
            $ErrorActionPreference = 'Continue'
            & $python @pythonArgs -B -c "import sys; print(sys.version.split()[0]); sys.exit(sys.version_info < (3,9))" 2>$null
            $pythonReady = $LASTEXITCODE -eq 0
            if ($pythonReady) {
                & $python @pythonArgs -B -c "import edge_tts" 2>$null
                if ($LASTEXITCODE -ne 0) { $missing += 'Edge TTS (WordBoundary narration)' }
            }
        } finally { $ErrorActionPreference = $previousPreference }
    }
    if (-not $pythonReady) { $missing += 'Python >= 3.9' }

    if ((Get-Command ffmpeg.exe -ErrorAction SilentlyContinue) -and
        (Get-Command ffprobe.exe -ErrorAction SilentlyContinue)) {
        $version = & ffmpeg.exe -version | Select-Object -First 1
        if ($version -notmatch '^ffmpeg version (\d+)' -or [int]$Matches[1] -lt 6) {
            $missing += 'FFmpeg >= 6'
        }
        $filters = (& ffmpeg.exe -hide_banner -filters) -join "`n"
        foreach ($filter in 'ass', 'drawtext', 'loudnorm', 'zoompan', 'lut3d') {
            if ($filters -notmatch "\s$filter\s") { $missing += "FFmpeg filter $filter" }
        }
    } else { $missing += 'FFmpeg and ffprobe' }

    $node = Get-Command node.exe -ErrorAction SilentlyContinue
    $nodeVersion = if ($node) { (& node.exe --version).TrimStart('v') -as [version] }
    if (-not $nodeVersion -or $nodeVersion -lt [version]'22.19') { $missing += 'Node.js >= 22.19 (method C)' }
    foreach ($tool in 'npm.cmd', 'npx.cmd') {
        if (-not (Get-Command $tool -ErrorAction SilentlyContinue)) { $missing += "$tool (method C)" }
    }
    if (-not (Test-Path -LiteralPath '.claude/skills/hyperframes/scripts/plugin-cli.mjs' -PathType Leaf)) {
        $missing += 'HyperFrames launcher'
    }
    # Optional extras are never counted as missing.
    if (-not (Test-Path -Path '.local/three/*/three.module.min.js')) {
        Write-Output 'Optional: three.js for toy-3d films (0.7 MB). See docs/installation.md.'
    }
    if (-not (Test-Path -LiteralPath '.local/vieneu/turbo.ready' -PathType Leaf)) {
        Write-Output 'Optional: the local narration voice Quoc Tuan (650 MB). See docs/voices.md.'
    }
}
if ($missing.Count) {
    foreach ($problem in $missing) { Write-Warning "Missing or unusable: $problem" }
    exit 1
}
if ($Prepare) { Write-Output 'Project folders and skill links are ready.' }
else { Write-Output 'Local checks passed. Online narration and rendering have not been tested.' }
