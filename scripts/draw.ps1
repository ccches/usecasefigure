<#
    draw.ps1 - one-shot wrapper for Windows PowerShell.

    Wraps interpreter discovery and encoding boilerplate so you only need one
    command. Exits non-zero when the generator self-check fails.

    Usage (arguments are forwarded verbatim to gen_use_case.py):
      .\draw.ps1 .\examples\case1-library-three-column\spec.json -o .\out\uc1.svg
      .\draw.ps1 .\examples\case2-community-both-sides\spec.json -o .\out\uc2.svg

    Recognised wrapper switches (consumed here, not forwarded):
      -NoPng        skip PNG rendering
      -Python <exe> use a specific interpreter (otherwise auto-detected)

    NOTE: this file MUST be stored as UTF-8 WITH BOM. PowerShell 5.1 reads
    BOM-less UTF-8 as GBK and mangles non-ASCII bytes. All content here is
    ASCII for that reason.
    NOTE: uses the automatic $args variable rather than a param() block with
    ValueFromRemainingArguments, which does not bind reliably in PowerShell 5.1.
#>
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path

if ($args.Count -eq 0) {
    Write-Output 'usage: .\draw.ps1 <gen_use_case.py args> [-NoPng] [-Python <exe>]'
    Write-Output 'example: .\draw.ps1 .\examples\case1-library-three-column\spec.json -o .\out\uc1.svg'
    exit 1
}

# ---- split wrapper switches from arguments destined for the generator ----
$noPng = $false
$pyHint = $null
$rest = @()
for ($i = 0; $i -lt $args.Count; $i++) {
    $a = [string]$args[$i]
    if ($a -eq '-NoPng') { $noPng = $true; continue }
    if ($a -eq '-Python') { $i++; $pyHint = [string]$args[$i]; continue }
    $rest += $a
}

# ---- locate a Python interpreter (no hardcoded absolute paths) ----
$cands = @()
if ($pyHint) { $cands += $pyHint }
if ($env:PYTHON) { $cands += $env:PYTHON }
$cands += @('python', 'python3', 'py')

$py = $null
foreach ($c in $cands) {
    $cmd = Get-Command $c -ErrorAction SilentlyContinue
    if ($cmd -and $cmd.Source) { $py = $cmd.Source; break }
}
if (-not $py) {
    Write-Output 'error: no Python interpreter found. Install Python 3.8+, or use -Python "<exe>", or set $env:PYTHON.'
    exit 2
}
$env:PYTHONIOENCODING = 'utf-8'

# Windows PowerShell 5.1 renders UTF-8 stdout as GBK, so the generator's Chinese
# log lines come out mangled. Force the console to UTF-8 before spawning it.
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch {}
try { $OutputEncoding = [System.Text.Encoding]::UTF8 } catch {}

Write-Output "python: $py"
Write-Output '== generate SVG =='

# With $ErrorActionPreference='Stop', ANY stderr written by a native command is
# treated as a terminating error and kills this script - including harmless
# warnings. Temporarily relax it around every spawned process, then restore.
$pref = $ErrorActionPreference
$ErrorActionPreference = 'Continue'
& $py (Join-Path $here 'gen_use_case.py') @rest
$code = $LASTEXITCODE
$ErrorActionPreference = $pref

if ($code -ne 0) {
    Write-Output "FAILED: self-check did not pass (exit $code)"
    exit $code
}

# ---- optional PNG (needs node + @resvg/resvg-js; the SVG alone is fine) ----
if (-not $noPng) {
    $node = Get-Command node -ErrorAction SilentlyContinue
    $out = $null
    for ($i = 0; $i -lt $rest.Count - 1; $i++) {
        if ([string]$rest[$i] -eq '-o') { $out = $rest[$i + 1] }
    }
    if ($node -and $out) {
        Write-Output '== render PNG (optional) =='
        # resvg is usually installed in the managed WorkBuddy node workspace.
        # Honour an existing NODE_PATH; otherwise probe that location so PNG
        # rendering works out of the box instead of silently skipping.
        if (-not $env:NODE_PATH) {
            $managed = Join-Path $env:USERPROFILE '.workbuddy\binaries\node\workspace\node_modules'
            if (Test-Path -LiteralPath $managed) { $env:NODE_PATH = $managed }
        }
        $pref2 = $ErrorActionPreference
        $ErrorActionPreference = 'Continue'
        & $node.Source (Join-Path $here 'render_svg2png.js') $out 2>&1 |
            ForEach-Object { Write-Output "$_" }
        $ErrorActionPreference = $pref2
    } elseif (-not $node) {
        Write-Output 'note: node not found, PNG skipped (SVG is enough)'
    }
}

Write-Output 'done'
