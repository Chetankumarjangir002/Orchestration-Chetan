@echo off
echo Starting All Vachi.ai APIs...
echo.

start "Accufund Formatter" cmd /k "cd /d D:\path\to\accufund && python accufund_api.py"
start "1099 Tracker" cmd /k "cd /d D:\path\to\tracker && python tracker_api.py"
start "Directory Maker" cmd /k "cd /d D:\path\to\directory && python directory_api.py"
start "GL Comparison" cmd /k "cd /d D:\crew\GL Comparison with AP Aging MongoDB UI && python gl_comparison_api.py"
start "Capital Outlay" cmd /k "cd /d D:\path\to\capital_outlay && python capital_outlay_api.py"

echo.
echo All APIs started!
echo Press any key to stop all services...
pause