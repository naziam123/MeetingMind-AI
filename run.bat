@echo off
echo ===================================================
echo  Starting AI Meeting Summary & Action Tracker
echo  Project Code: B06 - FAIR-AI-06
echo ===================================================
echo.
echo Installing dependencies if needed...
pip install -r requirements.txt
echo.
echo Launching Flask server on http://localhost:5000 ...
python app.py
pause
