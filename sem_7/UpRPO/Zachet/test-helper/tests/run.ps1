param(
  [string]$Chrome = ""
)

$ErrorActionPreference = "Stop"

if (-not $Chrome) {
  $candidates = @(
    "$env:ProgramFiles\Google\Chrome\Application\chrome.exe",
    "${env:ProgramFiles(x86)}\Google\Chrome\Application\chrome.exe",
    "$env:LOCALAPPDATA\Google\Chrome\Application\chrome.exe",
    "$env:ProgramFiles\Microsoft\Edge\Application\msedge.exe",
    "${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe"
  )
  foreach ($c in $candidates) {
    if (Test-Path $c) { $Chrome = $c; break }
  }
}

if (-not $Chrome -or -not (Test-Path $Chrome)) {
  Write-Error "Chrome/Edge не найден. Передай путь: .\run.ps1 -Chrome 'C:\...\chrome.exe'"
  exit 2
}

$runner = Join-Path $PSScriptRoot "runner.html"
if (-not (Test-Path $runner)) {
  Write-Error "Не найден $runner"
  exit 2
}

$uri = ([System.Uri]$runner).AbsoluteUri
$out = Join-Path $env:TEMP "th-extractor-last-run.html"
$profile = Join-Path $env:TEMP ("th-extractor-test-" + [Guid]::NewGuid().ToString("N"))

if (Test-Path $out) { Remove-Item $out -Force }

try {
  $chromeArgs = @(
    "--headless=new",
    "--disable-gpu",
    "--disable-extensions",
    "--no-first-run",
    "--no-default-browser-check",
    "--user-data-dir=$profile",
    "--window-size=1280,2400",
    "--virtual-time-budget=3000",
    "--dump-dom",
    $uri
  )
  $p = Start-Process -FilePath $Chrome -ArgumentList $chromeArgs -Wait -NoNewWindow -PassThru -RedirectStandardOutput $out
  if (-not (Test-Path $out)) {
    Write-Error "Chrome не создал вывод (exit=$($p.ExitCode))"
    exit 2
  }

  $text = [System.IO.File]::ReadAllText($out, [System.Text.Encoding]::UTF8)
  $m = [regex]::Match($text, 'SUMMARY PASS=(\d+) FAIL=(\d+)')
  if (-not $m.Success) {
    Write-Host "Не найден SUMMARY. Chrome exit=$($p.ExitCode). Смотри $out"
    exit 2
  }

  $pass = [int]$m.Groups[1].Value
  $fail = [int]$m.Groups[2].Value
  Write-Host ("SUMMARY PASS={0} FAIL={1}" -f $pass, $fail)
  if ($fail -gt 0) {
    Write-Host "Подробности: $out"
    exit 1
  }
  Remove-Item $out -Force -ErrorAction SilentlyContinue
  Write-Host "OK"
  exit 0
}
finally {
  if (Test-Path $profile) {
    try { Remove-Item $profile -Recurse -Force -ErrorAction SilentlyContinue } catch {}
  }
}
