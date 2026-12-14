@echo off
title Etunes Offer Portal

cd /d "C:\Etunes\Etunes_Online_Offer_Portal"

start "Etunes Portal Server" cmd /k "cd /d C:\Etunes\Etunes_Online_Offer_Portal && .venv\Scripts\python.exe app.py"

timeout /t 4 /nobreak >nul

start "" http://127.0.0.1:5000

exit