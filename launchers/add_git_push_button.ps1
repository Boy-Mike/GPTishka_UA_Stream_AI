$launcher = ".\launcher_modern.py"
$backup = ".\backup_launcher_before_git_button_" + (Get-Date -Format "yyyyMMdd_HHmmss") + ".py"

Copy-Item $launcher $backup
Write-Host "✅ Backup saved to $backup" -ForegroundColor Yellow

# === Insert GitPush button ===

(Get-Content $launcher) -replace '(# Розділ «Скрипти бота»)', "`$1`n        self.mkbtn(left, '⬆️ push to git', lambda: run_popen(['powershell','-ExecutionPolicy','Bypass','-File','push_to_github.ps1'], 'GitPush'), COL_PANEL).pack(padx=10, pady=4, fill='x')" | Set-Content $launcher

Write-Host "✅ Git PUSH button added to launcher_modern.py" -ForegroundColor Green
