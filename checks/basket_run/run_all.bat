@echo off
cd /d "%~dp0"
python run_control.py run EURUSD
if errorlevel 1 exit /b 1
python run_control.py run GBPUSD
if errorlevel 1 exit /b 1
python run_control.py run USDJPY
if errorlevel 1 exit /b 1
python run_control.py run BTCUSD
if errorlevel 1 exit /b 1
python run_control.py run ETHUSD
if errorlevel 1 exit /b 1
python run_control.py run SOLUSD
if errorlevel 1 exit /b 1
