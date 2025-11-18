# push_to_github.ps1 — безпечний пуш у GitHub з консольним логом
param(
  [string]$DefaultBranch = "main",
  [string]$RemoteName = "origin",
  [string]$RemoteFile = ".gitremote"  # якщо origin не налаштовано — прочитаємо URL звідси
)
$ErrorActionPreference = "Stop"

function msg($t,$c="Gray"){ Write-Host $t -ForegroundColor $c }
function trygit([string]$args){
  $psi = New-Object System.Diagnostics.ProcessStartInfo
  $psi.FileName = "git"
  $psi.Arguments = $args
  $psi.RedirectStandardOutput = $true
  $psi.RedirectStandardError = $true
  $psi.UseShellExecute = $false
  $p = [System.Diagnostics.Process]::Start($psi)
  $out = $p.StandardOutput.ReadToEnd()
  $err = $p.StandardError.ReadToEnd()
  $p.WaitForExit()
  return @{ code=$p.ExitCode; out=$out; err=$err }
}

# 0) git є?
try {
  $v = (trygit "--version")
  if ($v.code -ne 0) { throw "Git not found in PATH." }
  msg "Git: $($v.out.Trim())" "Cyan"
} catch {
  msg "❌ Git не знайдено. Встанови Git for Windows і додай до PATH: https://git-scm.com/download/win" "Red"
  exit 2
}

# 1) repo?
if (-not (Test-Path ".git")) {
  msg "Ініціалізація репозиторію..." "Yellow"
  (trygit "init") | Out-Null
}

# 2) гілка main
(trygit "symbolic-ref HEAD refs/heads/$DefaultBranch") | Out-Null

# 3) remote origin
$hasOrigin = (trygit "remote get-url $RemoteName")
if ($hasOrigin.code -ne 0) {
  if (Test-Path $RemoteFile) {
    $url = (Get-Content $RemoteFile -Raw).Trim()
    if ($url) {
      msg "Додаю remote '$RemoteName' → $url" "Yellow"
      (trygit "remote add $RemoteName $url") | Out-Null
    } else {
      msg "❌ Файл $RemoteFile порожній. Додай рядок з URL репозиторію GitHub." "Red"
      exit 3
    }
  } else {
    msg "❌ Remote '$RemoteName' не налаштовано. Створи файл $RemoteFile з URL або налаштуй вручну:" "Red"
    msg "   git remote add origin https://github.com/<user>/<repo>.git" "DarkGray"
    exit 3
  }
}

# 4) add/commit
(trygit "add -A") | Out-Null
$status = (trygit "status --porcelain")
$ts = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
if ($status.out.Trim()) {
  $msg = "auto(push): $ts"
  $c = (trygit "commit -m `"$msg`"")
  if ($c.code -ne 0) { msg $c.err "Yellow" }
  else { msg "Коміт: $msg" "Green" }
} else {
  msg "Немає змін для коміту — пропускаю commit" "Yellow"
}

# 5) push
(trygit "branch -M $DefaultBranch") | Out-Null
$p = (trygit "push -u $RemoteName $DefaultBranch")
if ($p.code -ne 0) {
  msg "❌ Push failed:" "Red"
  msg ($p.out + $p.err) "Red"
  exit 4
}
msg "✅ Push OK → $RemoteName/$DefaultBranch" "Green"
