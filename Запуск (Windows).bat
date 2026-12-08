@echo off
chcp 65001 >nul
rem Запуск на Windows: двойной клик. Первый раз сам поставит Python и библиотеки.
cd /d "%~dp0"

set "UV="
where uv >nul 2>nul && set "UV=uv"
if not defined UV if exist "%USERPROFILE%\.local\bin\uv.exe" set "UV=%USERPROFILE%\.local\bin\uv.exe"
if not defined UV (
  echo Первый запуск: ставлю uv — он сам скачает Python и нужные библиотеки, пара минут...
  powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://astral.sh/uv/install.ps1 | iex" >nul
  if exist "%USERPROFILE%\.local\bin\uv.exe" set "UV=%USERPROFILE%\.local\bin\uv.exe"
)

if defined UV goto run_uv

rem Запасной путь: уже установленный Python
where python >nul 2>nul
if errorlevel 1 goto no_python
if not exist .venv python -m venv .venv
.venv\Scripts\python -m pip install -q --disable-pip-version-check -r requirements.txt
.venv\Scripts\python -m insights %*
goto end

:run_uv
"%UV%" run --no-project --quiet --python 3.12 --with-requirements requirements.txt python -m insights %*
goto end

:no_python
echo Не получилось поставить Python автоматически.
echo Поставь Python 3.12 с https://www.python.org/downloads/ - при установке отметь "Add python.exe to PATH" - и запусти снова.

:end
echo.
pause
