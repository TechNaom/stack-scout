# Stack Scout installer for Windows (PowerShell 5.1 or 7), for any Claude Code surface (terminal, VS Code, desktop)
# where `/plugin install` is not available. Copies the skill and the /stack-scout command into your Claude config
# folder. No hooks, no settings.json change.
#
#   .\install.ps1               install, or update to this copy (safe to run again)
#   .\install.ps1 --uninstall   remove exactly what it added
#
# Config folder: $env:CLAUDE_CONFIG_DIR if set, else ~\.claude. Needs Python 3.10 or newer (the skill's scripts).
# Nothing is changed unless every check passes first.

# No param block: Windows PowerShell 5.1 does not bind "--uninstall" to a named parameter, it lands in $args.
$Mode = if (($args -contains "--uninstall") -or ($args -contains "-Uninstall")) { "--uninstall" } else { "install" }
$ErrorActionPreference = "Stop"

$src = $PSScriptRoot
$cfg = if ($env:CLAUDE_CONFIG_DIR) { $env:CLAUDE_CONFIG_DIR } else { Join-Path $HOME ".claude" }
$skill = Join-Path (Join-Path $cfg "skills") "stack-scout"
$command = Join-Path (Join-Path $cfg "commands") "stack-scout.md"
$marker = Join-Path $skill ".stack-scout"
$version = (Get-Content -Raw -Encoding UTF8 (Join-Path (Join-Path $src ".claude-plugin") "plugin.json") | ConvertFrom-Json).version

function Stop-Install([string]$Message) { [Console]::Error.WriteLine("Stopped: $Message; nothing was changed."); exit 1 }
# .NET directly, not Get-FileHash: Windows PowerShell 5.1 started from PowerShell 7 can fail to load that cmdlet.
function Get-Hash([string]$Path) {
    $sha = [System.Security.Cryptography.SHA256]::Create()
    try { $bytes = $sha.ComputeHash([System.IO.File]::ReadAllBytes($Path)) } finally { $sha.Dispose() }
    return (($bytes | ForEach-Object { $_.ToString("x2") }) -join "")
}
function Get-MarkedHash {
    if (-not (Test-Path -LiteralPath $marker)) { return "" }
    foreach ($line in (Get-Content -LiteralPath $marker -Encoding UTF8)) {
        if ($line -like "command-sha256: *") { return $line.Substring(16).Trim() }
    }
    return ""
}
function Test-OurCommand { (Test-Path -LiteralPath $marker) -and ((Get-Hash $command) -eq (Get-MarkedHash)) }

if ($Mode -eq "--uninstall") {
    if ((Test-Path -LiteralPath $skill) -and -not (Test-Path -LiteralPath $marker)) { Stop-Install "$skill is not ours (no $marker)" }
    if (Test-Path -LiteralPath $command) {
        if (Test-OurCommand) { Remove-Item -LiteralPath $command -Force; Write-Output "removed $command" }
        else { Write-Output "left in place: $command (changed since install, or not ours)" }
    }
    if (Test-Path -LiteralPath $skill) { Remove-Item -LiteralPath $skill -Recurse -Force; Write-Output "removed $skill" }
    Write-Output "Removed Stack Scout"
    exit 0
}

# Every check before any change.
$py = $null
$ErrorActionPreference = "Continue"   # the Microsoft Store "python3" stub writes to stderr; a probe must not stop
foreach ($c in @("python3", "python", "py")) {
    if (Get-Command $c -ErrorAction SilentlyContinue) {
        try { & $c -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" 2>&1 | Out-Null } catch { }
        if ($LASTEXITCODE -eq 0) { $py = $c; break }
    }
}
$ErrorActionPreference = "Stop"
if (-not $py) { Stop-Install "Python 3.10 or newer is needed for the skill's scripts. Install it first" }
if ((Test-Path -LiteralPath $skill) -and -not (Test-Path -LiteralPath $marker)) { Stop-Install "$skill exists and is not ours" }
if ((Test-Path -LiteralPath $command) -and -not (Test-OurCommand)) { Stop-Install "$command exists and is not ours" }

New-Item -ItemType Directory -Force -Path (Join-Path $cfg "skills"), (Join-Path $cfg "commands") | Out-Null
if (Test-Path -LiteralPath $skill) { Remove-Item -LiteralPath $skill -Recurse -Force }
Copy-Item -LiteralPath (Join-Path (Join-Path $src "skills") "stack-scout") -Destination $skill -Recurse
Get-ChildItem -LiteralPath $skill -Recurse -Directory -Filter "__pycache__" | Remove-Item -Recurse -Force
Write-Output "copied the skill to $skill"
Copy-Item -LiteralPath (Join-Path (Join-Path $src "commands") "stack-scout.md") -Destination $command -Force
Write-Output "copied the command to $command"
$text = "Installed by Stack Scout $version. Remove with install.ps1 --uninstall.`ncommand-sha256: $(Get-Hash $command)`n"
[System.IO.File]::WriteAllText($marker, $text, (New-Object System.Text.UTF8Encoding($false)))
Write-Output "Installed Stack Scout $version"
