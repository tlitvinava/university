# Прогон файловых тестов LR5: сверяет вывод программы с ожидаемым.
#   case*.json  — ожидается exit code 0 и точное совпадение stdout с case*.expected.txt;
#   err*.json   — ожидается exit code 1 и вхождение текста err*.expected.txt в stderr;
#   -Large      — дополнительно прогоняет large.json (см. gen_large.ps1).
param(
    [switch]$Large
)

$ErrorActionPreference = 'Stop'
$testsDir = $PSScriptRoot
$dll = Join-Path $testsDir '..\LR5\bin\Debug\net8.0\LR5.dll'

# Сборка приложения.
dotnet build (Join-Path $testsDir '..\LR5\LR5.csproj') -c Debug --nologo -v q
if ($LASTEXITCODE -ne 0) {
    Write-Host 'Сборка не удалась.' -ForegroundColor Red
    exit 1
}

# Запуск программы на файле: возвращает код возврата, stdout и stderr (UTF-8).
function Invoke-Lr5([string]$jsonPath) {
    $psi = [System.Diagnostics.ProcessStartInfo]::new()
    $psi.FileName = 'dotnet'
    $psi.Arguments = "`"$dll`" `"$jsonPath`""
    $psi.UseShellExecute = $false
    $psi.RedirectStandardOutput = $true
    $psi.RedirectStandardError = $true
    $psi.StandardOutputEncoding = [System.Text.Encoding]::UTF8
    $psi.StandardErrorEncoding = [System.Text.Encoding]::UTF8

    $proc = [System.Diagnostics.Process]::Start($psi)
    $stdout = $proc.StandardOutput.ReadToEnd()
    $stderr = $proc.StandardError.ReadToEnd()
    $proc.WaitForExit()
    return @{ Code = $proc.ExitCode; StdOut = $stdout; Stderr = $stderr }
}

function Read-Utf8([string]$path) {
    return [System.IO.File]::ReadAllText($path, [System.Text.Encoding]::UTF8).TrimEnd("`r", "`n")
}

# Нормализация переводов строк: консоль Windows печатает CRLF, файлы — LF.
function Normalize([string]$s) {
    return ($s -replace "`r`n", "`n").TrimEnd("`n")
}

$passed = 0
$failed = 0

# Тесты на корректный вывод.
$cases = Get-ChildItem $testsDir -Filter 'case*.json' | Sort-Object Name
if ($Large) {
    $largePath = Join-Path $testsDir 'large.json'
    if (Test-Path $largePath) { $cases += Get-Item $largePath }
}

foreach ($case in $cases) {
    $expectedPath = [System.IO.Path]::ChangeExtension($case.FullName, '.expected.txt')
    $expected = Normalize (Read-Utf8 $expectedPath)
    $result = Invoke-Lr5 $case.FullName
    $actual = Normalize $result.StdOut

    if ($result.Code -eq 0 -and $actual -ceq $expected) {
        Write-Host "PASS  $($case.Name)" -ForegroundColor Green
        $passed++
    }
    else {
        Write-Host "FAIL  $($case.Name) (exit = $($result.Code))" -ForegroundColor Red
        Write-Host "--- ожидалось ---"
        Write-Host $expected
        Write-Host "--- получено ---"
        Write-Host $actual
        if ($result.Stderr) { Write-Host "--- stderr ---"; Write-Host $result.Stderr }
        $failed++
    }
}

# Тесты на корректную обработку ошибок.
$errCases = Get-ChildItem $testsDir -Filter 'err*.json' | Sort-Object Name
foreach ($case in $errCases) {
    $expectedPath = [System.IO.Path]::ChangeExtension($case.FullName, '.expected.txt')
    $needle = Read-Utf8 $expectedPath
    $result = Invoke-Lr5 $case.FullName

    if ($result.Code -ne 0 -and $result.Stderr.Contains($needle)) {
        Write-Host "PASS  $($case.Name)" -ForegroundColor Green
        $passed++
    }
    else {
        Write-Host "FAIL  $($case.Name) (exit = $($result.Code))" -ForegroundColor Red
        Write-Host "--- ожидалось в stderr: $needle"
        Write-Host "--- stderr: $($result.Stderr)"
        $failed++
    }
}

Write-Host ''
Write-Host "Итого: passed = $passed, failed = $failed"
if ($failed -gt 0) { exit 1 }
exit 0
