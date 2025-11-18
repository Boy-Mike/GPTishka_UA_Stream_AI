<# ============================
 GPTishka_UA — cleanup_v2.ps1 (fixed)
 Безпечне прибирання кореневої папки проекту.
 DRY-RUN за замовчуванням. Для перенесення додай -DoIt
================================ #>

param([switch]$DoIt)

$ErrorActionPreference = "Stop"
$root = Get-Location

$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$archiveDir = Join-Path $root "archive_$stamp"
if ($DoIt) { New-Item -ItemType Directory -Force -Path $archiveDir | Out-Null }

Write-Host ("MODE: " + ($(if ($DoIt) { "MOVE to $archiveDir" } else { "DRY-RUN (nothing will be moved)" }))) -ForegroundColor Cyan

# --- whitelist: що лишаємо ---
$keep = @(
  ".env", "config.yaml", "requirements.txt", "README.md",
  "launcher_modern.py", "main.py", "youtube_main.py",
  "auth_twitch.py", "voice_test.py", "selfcheck_bot.py",
  "logger_setup.py", "run_popen.py", "project_tidy.py",
  "memory", "logs", ".venv"
)

function Is-Whitelisted($path) {
  $name = Split-Path -Leaf $path
  return $keep -contains $name
}

# --- патерни й конкретика ---
$patterns = @(
  # папки-артефакти
  "oraclejdk-25", "tests", ".vscode", ".venv312", ".mypy_cache", ".ruff_cache", ".pytest_cache",
  # скрипти запуску/патчі
  "*.bat", "*.ps1", "*.reg",
  "Start_*", "fix_*", "apply_patch_*",
  # резервні/збірка
  "backup_*", "*.spec", "build", "dist",
  # старі або разові скрипти
  "main_utf8_fix*.py", "update_dep*.py", "diagnostics_gptishka_stream_ai.py",
  "quick_twitch_*.py", "selfcontrol_bot.py", "selftest_bot.py", "ai_tts.py",
  # приклади
  ".env.example", "config.example.yaml", "client_secret.json",
  # інше
  "tmp", "temp", "cache"
)

$explicit = @(
  "fix_launcher_modem_full.ps1",
  "Start_Launcher.bat", "Start_GPTishka_UA_Fix.bat",
  "Start_GPTishka.bat", "Start_All_GPTishka.bat",
  "Twitch_bot.bat", "YouTube_bot.bat",
  "push_to_github.ps1", "run_in_venv.bat", "add_git_push_button.ps1"
)

# кандидати лише з кореня (без рекурсії)
$candidates = New-Object System.Collections.Generic.List[System.IO.FileSystemInfo]

foreach ($p in $patterns) {
  Get-ChildItem -LiteralPath $root -Force -Recurse:$false -Filter $p | ForEach-Object {
    if (-not (Is-Whitelisted $_.FullName)) { $candidates.Add($_) }
  }
}

foreach ($name in $explicit) {
  $item = Join-Path $root $name
  if ((Test-Path $item) -and (-not (Is-Whitelisted $item))) {
    $info = Get-Item $item -Force
    $candidates.Add($info)
  }
}

$candidates = $candidates | Sort-Object FullName -Unique

if ($candidates.Count -eq 0) {
  Write-Host "Нічого для перенесення не знайдено (в корені)." -ForegroundColor Yellow
  return
}

Write-Host "Знайдені елементи:" -ForegroundColor Cyan
$candidates | ForEach-Object { Write-Host ("  - " + $_.Name) -ForegroundColor DarkGray }

if (-not $DoIt) {
  Write-Host "`nDRY-RUN завершено. Додай -DoIt для фактичного перенесення." -ForegroundColor Green
  return
}

$moved = 0
foreach ($it in $candidates) {
  try {
    $leaf = $it.Name
    $target = Join-Path $archiveDir $leaf
    if (Test-Path $target) {
      $base = [IO.Path]::GetFileNameWithoutExtension($leaf)
      $ext  = [IO.Path]::GetExtension($leaf)
      $target = Join-Path $archiveDir ("{0}_{1}{2}" -f $base, (Get-Random), $ext)
    }
    Move-Item -LiteralPath $it.FullName -Destination $target -Force
    Write-Host ("↪ moved: " + $leaf) -ForegroundColor DarkGray
    $moved++
  } catch {
    Write-Host ("⚠ Не вдалося перенести: {0} — {1}" -f $it.FullName, $_.Exception.Message) -ForegroundColor Yellow
  }
}

Write-Host "`nГотово. Перенесено $moved елемент(ів) у $archiveDir" -ForegroundColor Green
Write-Host "Перевір архів і, якщо все ок — зітри пізніше вручну." -ForegroundColor Cyan
