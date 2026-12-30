@echo off
chcp 65001 >nul
cd /d "%~dp0"
if exist "dist\Bunny-eShop-Trainer-v1.0.0.exe" (
    start "" "dist\Bunny-eShop-Trainer-v1.0.0.exe"
) else (
    python trainer.py
)
