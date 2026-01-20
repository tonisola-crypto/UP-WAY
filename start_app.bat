@echo off
title SmartSurvey Launcher
echo ============================================
echo   AVVIO SISTEMA SONDAGGI (EXPERT MODE)
echo ============================================
echo.
echo 1. Controllo requisiti...
pip install flask qrcode[pil] > nul

echo.
echo 2. Avvio Server...
echo ------------------------------------------------
echo   IMPORTANTE: Se appare una finestra del FIREWALL,
echo   clicca su "CONSENTI ACCESSO" (Reti Private).
echo ------------------------------------------------
echo.
echo   Il browser si aprira' automaticamente tra poco...
echo.

start "" "http://localhost:5000"
python server.py

pause
