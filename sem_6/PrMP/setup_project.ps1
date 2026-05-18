# Скрипт для загрузки и настройки проекта PrMP
# Запусти в PowerShell от имени администратора

$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

# Пути
$projectDir = "C:\Users\tlitv\source\university_labs\sem_6\PrMP"
$repoUrl = "https://github.com/Vediz-antonova/PrMP_Labs.git"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Загрузка проекта PrMP" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

# 1. Удаляем старую папку
if (Test-Path $projectDir) {
    Write-Host "[1/5] Удаление старой папки проекта..." -ForegroundColor Yellow
    Remove-Item -Path "$projectDir\*" -Recurse -Force -ErrorAction SilentlyContinue
    Remove-Item -Path "$projectDir\.*" -Recurse -Force -ErrorAction SilentlyContinue
}

# 2. Клонируем репозиторий
Write-Host "[2/5] Клонирование репозитория..." -ForegroundColor Yellow
try {
    git clone $repoUrl $projectDir --depth 1 2>&1 | Out-Null
    if ($LASTEXITCODE -ne 0) {
        throw "Git clone failed"
    }
    Write-Host "Репозиторий склонирован" -ForegroundColor Green
} catch {
    Write-Host "Ошибка: Не удалось клонировать репозиторий" -ForegroundColor Red
    Write-Host "Возможно нет доступа к интернету. Попробуй скачать вручную." -ForegroundColor Red
    exit 1
}

# 3. Заменяем vedizL на tlitv
Write-Host "[3/5] Замена vedizL -> tlitv..." -ForegroundColor Yellow
Get-ChildItem -Path $projectDir -Recurse -Include *.kt,*.xml,*.json,*.gradle.kts,*.properties |
    ForEach-Object {
        $content = Get-Content $_.FullName -Raw -Encoding UTF8
        if ($content -match "vedizL") {
            $newContent = $content -replace "vedizL", "tlitv"
            Set-Content -Path $_.FullName -Value $newContent -Encoding UTF8 -NoNewline
        }
    }
Write-Host "Замена завершена" -ForegroundColor Green

# 4. Настраиваем JDK 8
Write-Host "[4/5] Настройка JDK 8..." -ForegroundColor Yellow
$jdkPath = "C:\Program Files\Java\jdk1.8.0_191"

# Обновляем build.gradle.kts
$buildGradle = Get-Content "$projectDir\app\build.gradle.kts" -Raw -Encoding UTF8
$buildGradle = $buildGradle -replace 'VERSION_17', 'VERSION_1_8'
$buildGradle = $buildGradle -replace 'jvmTarget = "17"', 'jvmTarget = "1.8"'
Set-Content -Path "$projectDir\app\build.gradle.kts" -Value $buildGradle -Encoding UTF8 -NoNewline

# Обновляем local.properties
$localProps = "sdk.dir=C\:\\Users\\tlitv\\AppData\\Local\\Android\\Sdk`n"
Set-Content -Path "$projectDir\local.properties" -Value $localProps -Encoding UTF8 -NoNewline

Write-Host "JDK 8 настроен" -ForegroundColor Green

# 5. Добавляем Firebase Storage
Write-Host "[5/5] Добавление Firebase Storage..." -ForegroundColor Yellow
$appBuildGradle = Get-Content "$projectDir\app\build.gradle.kts" -Raw -Encoding UTF8
if ($appBuildGradle -notmatch "firebase-storage-ktx") {
    $appBuildGradle = $appBuildGradle -replace (
        'implementation\("com\.google\.firebase:firebase-auth-ktx"\)',
        'implementation("com.google.firebase:firebase-auth-ktx")' + "`n" + '    implementation("com.google.firebase:firebase-storage-ktx")'
    )
    Set-Content -Path "$projectDir\app\build.gradle.kts" -Value $appBuildGradle -Encoding UTF8 -NoNewline
}
Write-Host "Firebase Storage добавлен" -ForegroundColor Green

Write-Host ""
Write-Host "========================================" -ForegroundColor Green
Write-Host "Проект готов!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Открой проект в IntelliJ IDEA / Android Studio:" -ForegroundColor White
Write-Host "  File -> Open -> $projectDir" -ForegroundColor White
Write-Host ""
Write-Host "При запуске выбери:" -ForegroundColor White
Write-Host "  - Gradle JVM: $jdkPath" -ForegroundColor White
Write-Host ""
