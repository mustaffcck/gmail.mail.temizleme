@echo off
rem Gmail Temizleyici - cift tiklayinca menuyu acar
chcp 65001 >nul
cd /d "%~dp0"
title Gmail Temizleyici

where py >nul 2>nul
if %errorlevel%==0 (
    py gmail_temizleyici.py %*
    goto son
)
where python >nul 2>nul
if %errorlevel%==0 (
    python gmail_temizleyici.py %*
    goto son
)
echo Python bulunamadi. https://www.python.org/downloads/ adresinden kurun
echo (kurarken "Add python.exe to PATH" kutusunu isaretleyin).

:son
echo.
pause
