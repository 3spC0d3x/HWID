@echo off
cd /d "%~dp0"
where pyw >nul 2>nul && (start "" pyw -3 serial_checker_gui.py %*) || (start "" pythonw serial_checker_gui.py %*)
