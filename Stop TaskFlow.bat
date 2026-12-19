@echo off
cd /d "%~dp0"
docker compose down
echo TaskFlow is stopped. Your tasks are kept for next time.
pause
