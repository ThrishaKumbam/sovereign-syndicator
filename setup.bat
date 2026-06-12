@echo off
echo =======================================================
echo    Sovereign Syndicator - Automated Setup Script
echo =======================================================
echo.

:: 1. Check for Python
python --version >nul 2>&1
IF %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Python is not installed or not in the system PATH.
    echo Please install Python 3.10 or higher and try again.
    pause
    exit /b
)

:: 2. Create Virtual Environment
echo [1/4] Creating virtual environment (.venv)...
python -m venv .venv
IF %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Failed to create virtual environment. 
    pause
    exit /b
)

:: 3. Upgrade pip and Install Requirements
echo [2/4] Installing dependencies from requirements.txt...
call .venv\Scripts\python.exe -m pip install --upgrade pip -q
call .venv\Scripts\pip install -r requirements.txt -q
IF %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Failed to install dependencies.
    pause
    exit /b
)

:: 4. Setup .env file
echo [3/4] Preparing environment variables...
IF NOT EXIST ".env" (
    copy .env.example .env >nul
    echo   Created .env file from template.
) ELSE (
    echo   .env file already exists, skipping.
)

:: 5. Completion
echo.
echo =======================================================
echo [4/4] SETUP COMPLETE!
echo =======================================================
echo Next Steps:
echo 1. Open the ".env" file in a text editor.
echo 2. Add your OPENAI_API_KEY and TAVILY_API_KEY.
echo 3. Run the dashboard using the following command:
echo.
echo    .venv\Scripts\python.exe -m streamlit run app.py
echo.
echo =======================================================
pause
