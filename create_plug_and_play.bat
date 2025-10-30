@echo off
setlocal enabledelayedexpansion

REM Create Plug-and-Play package with code, models structure, wheels, and Qdrant binary

set "PNP_DIR=plug and play"
set "SRC_DIR=%~dp0"

echo ==============================================
echo  Building Plug-and-Play package
echo  Target: "%PNP_DIR%"
echo ==============================================

REM 1) Create directory structure
if not exist "%PNP_DIR%" mkdir "%PNP_DIR%"
mkdir "%PNP_DIR%\src" 2>nul
mkdir "%PNP_DIR%\documents" 2>nul
mkdir "%PNP_DIR%\models" 2>nul
mkdir "%PNP_DIR%\qdrant_storage" 2>nul
mkdir "%PNP_DIR%\logs" 2>nul
mkdir "%PNP_DIR%\bin" 2>nul
mkdir "%PNP_DIR%\wheels" 2>nul

REM 2) Copy project code and essentials
echo Copying source code...
robocopy src "%PNP_DIR%\src" /E /NFL /NDL /NJH /NJS /NC /NS >nul

echo Copying documents...
if exist documents robocopy documents "%PNP_DIR%\documents" /E /NFL /NDL /NJH /NJS /NC /NS >nul

echo Copying models directory (contents if any)...
if exist models robocopy models "%PNP_DIR%\models" /E /NFL /NDL /NJH /NJS /NC /NS >nul

echo Copying metadata files...
for %%F in (requirements.txt README.md) do (
  if exist "%%F" copy /Y "%%F" "%PNP_DIR%\" >nul
)

REM Include Linux runner script
if exist scripts\run_plug_and_play.sh (
  copy /Y scripts\run_plug_and_play.sh "%PNP_DIR%\run_linux.sh" >nul
) else (
  echo Error: scripts\run_plug_and_play.sh not found. >&2
  exit /b 1
)

REM 3) Download Qdrant Linux binary into bin\qdrant
set "QDRANT_URL=https://github.com/qdrant/qdrant/releases/download/v1.7.4/qdrant-x86_64-unknown-linux-gnu.tar.gz"
set "TMP_TAR=%TEMP%\qdrant-linux.tar.gz"

echo Downloading Qdrant Linux binary...
powershell -NoProfile -ExecutionPolicy Bypass -Command "try { Invoke-WebRequest -UseBasicParsing -Uri '%QDRANT_URL%' -OutFile '%TMP_TAR%'; exit 0 } catch { exit 1 }"
if errorlevel 1 (
  echo Warning: Failed to download Qdrant. Please download manually to "%PNP_DIR%\bin\qdrant". >&2
) else (
  echo Extracting Qdrant...
  tar -xzf "%TMP_TAR%" -C "%TEMP%" 2>nul
  if exist "%TEMP%\qdrant" (
    move /Y "%TEMP%\qdrant" "%PNP_DIR%\bin\qdrant" >nul
  ) else (
    echo Warning: Could not locate extracted qdrant binary. Please place it at "%PNP_DIR%\bin\qdrant". >&2
  )
  del "%TMP_TAR%" 2>nul
)

REM 4) Attempt to prefetch Linux wheels (best-effort)
echo Fetching Linux wheels (best-effort, may take several minutes)...
where python >nul 2>nul
if errorlevel 1 (
  echo Skipping wheels: Python not found on this Windows machine.
) else (
  REM Attempt to download manylinux2014_x86_64 cp310 wheels for offline install
  python -m pip download -r requirements.txt -d "%PNP_DIR%\wheels" --only-binary=:all: --platform manylinux2014_x86_64 --python-version 310 --abi cp310 1>nul 2>nul
  if errorlevel 1 (
    echo Note: Some packages may not have prebuilt Linux wheels and were skipped.
  ) else (
    echo Wheels cached to "%PNP_DIR%\wheels".
  )
)

echo.
echo ==============================================
echo  Package ready: "%PNP_DIR%"
echo  Next: On Linux, run:  bash "run_linux.sh"
echo ==============================================

endlocal
exit /b 0


