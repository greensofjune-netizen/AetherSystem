@echo off
setlocal EnableExtensions

set "ARCHIMEDES_USER=%~1"
if not defined ARCHIMEDES_USER set "ARCHIMEDES_USER=green"
for /f "delims=" %%A in ('powershell.exe -NoProfile -NonInteractive -Command "[Environment]::UserName"') do set "RUNNING_USER=%%A"
echo Configuring Archimedes SSH setup for account: %ARCHIMEDES_USER%
echo Setup is running under: %RUNNING_USER%

net session >nul 2>&1
if errorlevel 1 (
  echo ERROR: Run this file from PowerShell or Command Prompt as Administrator.
  echo Right-click the file and choose "Run as administrator".
  exit /b 5
)

where dism >nul 2>&1
if errorlevel 1 (
  echo ERROR: DISM is unavailable. This setup requires Windows 10 or newer.
  exit /b 6
)

echo.
echo [1/6] Installing Windows OpenSSH Server...
for /f "tokens=*" %%S in ('dism /Online /English /Get-CapabilityInfo /CapabilityName:OpenSSH.Server~~~~0.0.1.0 ^| findstr /I /C:"State : Installed"') do set "SSHD_CAPABILITY=%%S"
if not defined SSHD_CAPABILITY (
  dism /Online /Add-Capability /CapabilityName:OpenSSH.Server~~~~0.0.1.0
  if errorlevel 1 (
    echo ERROR: OpenSSH Server could not be installed.
    exit /b 10
  )
) else (
  echo OpenSSH Server is already installed.
)

echo.
echo [2/6] Creating Archimedes recovery inbox...
if not exist "C:\Users\%ARCHIMEDES_USER%\AetherSystem\DarmaInbox" (
  mkdir "C:\Users\%ARCHIMEDES_USER%\AetherSystem\DarmaInbox"
  if errorlevel 1 (
    echo ERROR: The recovery inbox could not be created.
    exit /b 11
  )
)
echo Inbox: C:\Users\%ARCHIMEDES_USER%\AetherSystem\DarmaInbox

echo.
echo [3/6] Configuring sshd service...
sc.exe config sshd start=auto >nul
if errorlevel 1 (
  echo ERROR: The sshd service could not be configured.
  exit /b 12
)
net start sshd >nul 2>&1
sc.exe query sshd | findstr /I /C:"RUNNING" >nul
if errorlevel 1 (
  echo ERROR: The sshd service is not running.
  exit /b 13
)
echo sshd is running.

echo.
echo [4/6] Configuring TCP port 22 firewall rule...
powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -Command ^
  "$rule = Get-NetFirewallRule -Name 'OpenSSH-Server-In-TCP' -ErrorAction SilentlyContinue; " ^
  "if (-not $rule) { New-NetFirewallRule -Name 'OpenSSH-Server-In-TCP' -DisplayName 'OpenSSH Server (sshd)' -Enabled True -Direction Inbound -Protocol TCP -Action Allow -LocalPort 22 | Out-Null } " ^
  "else { Set-NetFirewallRule -Name 'OpenSSH-Server-In-TCP' -Enabled True -Action Allow | Out-Null }"
if errorlevel 1 (
  echo ERROR: The Windows Firewall rule could not be configured.
  exit /b 14
)
echo Firewall allows inbound TCP port 22 for sshd.

echo.
echo [5/6] Verifying local SSH listener...
set "SSH_LISTENER="
for /f "tokens=*" %%L in ('netstat.exe -ano ^| findstr /R /C:":22 .*LISTENING"') do set "SSH_LISTENER=%%L"
if not defined SSH_LISTENER (
  echo ERROR: No listener is active on TCP port 22.
  exit /b 15
)
echo %SSH_LISTENER%

echo.
echo [6/6] Reporting local addresses and SSH host key fingerprints...
echo IPv4 addresses:
powershell.exe -NoProfile -NonInteractive -Command ^
  "Get-NetIPAddress -AddressFamily IPv4 | Where-Object AddressState -eq 'Preferred' | Select-Object -ExpandProperty IPAddress"
echo.
echo Review these fingerprints out-of-band before trusting the first connection:
if exist "C:\ProgramData\ssh\ssh_host_ed25519_key.pub" (
  ssh-keygen.exe -lf "C:\ProgramData\ssh\ssh_host_ed25519_key.pub" -E sha256
) else (
  echo No ED25519 host public key was found yet.
)
echo.
echo Archimedes SSH setup completed.
echo The encrypted handoff and its key remain separate.
echo No password, private key, backup, or handoff was transferred.
exit /b 0
