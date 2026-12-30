@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto deps
py -3 -m venv .venv || python -m venv .venv || goto fail
:deps
".venv\Scripts\python.exe" -c "import pypdf, openpyxl, psycopg" 2>nul || ".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto fail
".venv\Scripts\python.exe" app.py --open
goto end
:fail
echo Check Python 3.12 and internet access. See LEXO-FILLIMISHT.md.
:end
pause
