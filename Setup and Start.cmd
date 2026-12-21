@echo off
setlocal
set "APP_ROOT=%~dp0"
cd /d "%SystemRoot%\System32"
set "PYTHONUTF8=1"
set "PYTHON_ARGS="
set "PYTHON_EXE=%LOCALAPPDATA%\Programs\Python\Python313\python.exe"
if exist "%PYTHON_EXE%" goto runtime
py -3 -c "import sys; sys.exit(sys.version_info < (3,12))" >nul 2>&1
if not errorlevel 1 goto use_py
where python.exe 2>nul | findstr /i /v "WindowsApps" >nul
if errorlevel 1 goto install_python
python -c "import sys; sys.exit(sys.version_info < (3,12))" >nul 2>&1
if errorlevel 1 goto install_python
set "PYTHON_EXE=python"
goto runtime

:use_py
set "PYTHON_EXE=py"
set "PYTHON_ARGS=-3"
goto runtime

:install_python
echo Installing Python for the current user with WinGet...
winget install --id Python.Python.3.13 --exact --source winget --scope user --architecture x64
if not exist "%PYTHON_EXE%" goto failed

:runtime
if not exist "%SystemRoot%\System32\msvcp140.dll" goto install_runtime
if not exist "%SystemRoot%\System32\vcruntime140_1.dll" goto install_runtime
goto start

:install_runtime
echo Installing Microsoft Visual C++ x64 runtime with WinGet...
winget install --id Microsoft.VCRedist.2015+.x64 --exact --source winget
if errorlevel 1 goto failed

:start
"%PYTHON_EXE%" %PYTHON_ARGS% "%APP_ROOT%setup.py" %*
if not errorlevel 1 exit /b 0
:failed
echo Setup stopped. See docs\windows.md in the extracted folder for help.
if not defined CI pause
exit /b 1
