@echo off
rem Launch the Aether Command Center (Matrix Aristotle) as a native window.
rem Loopback-only with a per-session token: private to this machine.
cd /d "%~dp0"
start "Aether Command Center" ".venv\Scripts\pythonw.exe" -m aether_engine.aristotle_desktop
