@echo off
setlocal
cd /d "%~dp0"
set SQLALCHEMY_DISABLE_CYEXTENSION=1

if not exist ".venv\Scripts\python.exe" (
    echo [ContestCV] Tao moi truong ao Python .venv ...
    python -m venv .venv
    if errorlevel 1 (
        echo [ContestCV] Khong tim thay Python 3.11+. Vui long cai Python truoc.
        exit /b 1
    )
)

echo [ContestCV] Kiem tra va cai dat thu vien...
".venv\Scripts\python.exe" -m pip install -q -r requirements.txt
if errorlevel 1 (
    echo [ContestCV] Loi cai dat requirements.txt.
    exit /b 1
)

if not exist "data" mkdir data

if not exist "data\app.db" (
    if exist "scripts\seed.py" (
        echo [ContestCV] Khoi tao du lieu mau tu scripts/seed.py ...
        ".venv\Scripts\python.exe" -m scripts.seed
        if errorlevel 1 exit /b 1
    )
)

echo [ContestCV] Dang khoi dong server tai http://127.0.0.1:8000 ...
".venv\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8000
