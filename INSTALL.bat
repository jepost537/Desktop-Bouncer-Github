@echo off
REM Change to the directory where this batch file is located
cd /d "%~dp0"

echo ====================================
echo Desktop Bouncer Installer
echo ====================================
echo.
echo Working directory: %CD%
echo.
echo Checking Python installation...
echo.

REM Check if Python is installed and in PATH
python --version >nul 2>&1
if %errorlevel% equ 0 (
    echo Python is already installed and in PATH!
    python --version
    echo.
    goto :install_bouncer
)

REM Python not in PATH - try to find it
echo Python not found in PATH. Searching for Python installation...
echo.

REM Check common Python installation locations
REM Prefer Python 3.11, 3.12, 3.13 - avoid 3.14+ (not stable yet)
set PYTHON_FOUND=0

REM Check AppData Local - prefer 3.11, then 3.12, then 3.13
for %%v in (311 312 313) do (
    for /d %%i in ("%LOCALAPPDATA%\Programs\Python\Python%%v*") do (
        if exist "%%i\python.exe" (
            echo Found Python 3.%%v at: %%i
            set "PYTHON_PATH=%%i"
            set PYTHON_FOUND=1
            goto :add_to_path
        )
    )
)

REM Check Program Files - prefer 3.11, then 3.12, then 3.13
for %%v in (311 312 313) do (
    for /d %%i in ("%ProgramFiles%\Python%%v*") do (
        if exist "%%i\python.exe" (
            echo Found Python 3.%%v at: %%i
            set "PYTHON_PATH=%%i"
            set PYTHON_FOUND=1
            goto :add_to_path
        )
    )
)

REM Check Program Files (x86) - prefer 3.11, then 3.12, then 3.13
for %%v in (311 312 313) do (
    for /d %%i in ("%ProgramFiles(x86)%\Python%%v*") do (
        if exist "%%i\python.exe" (
            echo Found Python 3.%%v at: %%i
            set "PYTHON_PATH=%%i"
            set PYTHON_FOUND=1
            goto :add_to_path
        )
    )
)

if %PYTHON_FOUND%==0 (
    echo Python is not installed.
    goto :python_not_found
)

:add_to_path
echo.
echo Python found but not in PATH. Adding to PATH...
echo.

REM Add Python to user PATH (temporary for this session)
set "PATH=%PYTHON_PATH%;%PYTHON_PATH%\Scripts;%PATH%"

REM Add to user PATH permanently using PowerShell
powershell -Command "& {$path = [Environment]::GetEnvironmentVariable('Path', 'User'); if ($path -notlike '*%PYTHON_PATH%*') { [Environment]::SetEnvironmentVariable('Path', $path + ';%PYTHON_PATH%;%PYTHON_PATH%\Scripts', 'User') }}"

echo Python has been added to PATH!
echo.

REM Verify it works now
python --version >nul 2>&1
if %errorlevel% equ 0 (
    echo Success! Python is now accessible.
    python --version
    echo.
    goto :install_bouncer
) else (
    echo Warning: Python might require a system restart to work properly.
    echo Trying to continue anyway...
    echo.
    REM Try direct path
    "%PYTHON_PATH%\python.exe" --version
    if %errorlevel% equ 0 (
        REM Create an alias for this session
        doskey python="%PYTHON_PATH%\python.exe" $*
        doskey pip="%PYTHON_PATH%\Scripts\pip.exe" $*
        goto :install_bouncer_direct
    )
)

:python_not_found
echo Python is not installed.
echo.
echo ====================================
echo OPTION 1: Automatic Installation
echo ====================================
echo.
echo The installer can download and install Python automatically.
echo.
echo IMPORTANT: If your antivirus blocks this, choose Option 2 below.
echo.
echo Press 1 for Automatic Installation (may be blocked by antivirus)
echo Press 2 for Manual Installation Instructions (recommended if antivirus blocks)
echo.
choice /c 12 /n /m "Your choice: "

if errorlevel 2 goto :manual_install
if errorlevel 1 goto :auto_install

:auto_install
echo.
echo Attempting automatic installation...
echo.
echo If this fails due to antivirus, please:
echo   1. Close this window
echo   2. Run INSTALL.bat again
echo   3. Choose Option 2 for manual installation
echo.
pause

REM Download Python installer
echo Downloading Python installer...
echo.
set PYTHON_INSTALLER=python-3.11-installer.exe

REM Try to download
powershell -Command "& {try { Invoke-WebRequest -Uri 'https://www.python.org/ftp/python/3.11.7/python-3.11.7-amd64.exe' -OutFile '%PYTHON_INSTALLER%' -UseBasicParsing } catch { exit 1 }}"

if not exist "%PYTHON_INSTALLER%" (
    echo.
    echo ====================================
    echo Download Failed (likely blocked by antivirus)
    echo ====================================
    echo.
    echo Your antivirus has blocked the download.
    echo Please use the manual installation method.
    echo.
    goto :manual_install
)

echo.
echo Installing Python...
echo This will take a few moments...
echo.

REM Install Python with options to add to PATH
start /wait "" "%PYTHON_INSTALLER%" /quiet InstallAllUsers=0 PrependPath=1 Include_test=0

REM Delete installer
del "%PYTHON_INSTALLER%" 2>nul

echo.
echo Python installation complete!
echo.
echo IMPORTANT: Please close this window and run INSTALL.bat again
echo to complete the Desktop Bouncer installation.
echo.
pause
exit /b 0

:manual_install
echo.
echo ====================================
echo Manual Installation Instructions
echo ====================================
echo.
echo Please follow these steps:
echo.
echo 1. Open this link in your browser:
echo    https://www.python.org/downloads/
echo.
echo 2. Click "Download Python 3.11" (RECOMMENDED - most stable)
echo.
echo 3. Run the downloaded installer
echo.
echo 4. IMPORTANT: Check the box "Add Python to PATH"
echo    (at the bottom of the first installer screen)
echo.
echo 5. Click "Install Now"
echo.
echo 6. After installation completes, run INSTALL.bat again
echo.
echo ====================================
echo.
echo Press any key to open the Python download page...
pause >nul
start https://www.python.org/downloads/
echo.
echo After installing Python, run INSTALL.bat again.
echo.
pause
exit /b 0

:install_bouncer
echo Installing Desktop Bouncer...
echo.

REM Verify setup.py exists
if not exist "setup.py" (
    echo.
    echo ====================================
    echo ERROR: setup.py not found!
    echo ====================================
    echo.
    echo Current directory: %CD%
    echo.
    echo Files in current directory:
    dir /b
    echo.
    echo Please make sure you extracted all files from the zip.
    echo The installer must be run from the Desktop-Bouncer folder.
    echo.
    pause
    exit /b 1
)

REM Check if pip is available
pip --version >nul 2>&1
if %errorlevel% equ 0 (
    echo pip is available!
    goto :run_setup
)

REM pip not found - try python -m pip
echo pip command not found, trying 'python -m pip'...
python -m pip --version >nul 2>&1
if %errorlevel% equ 0 (
    echo pip is available via 'python -m pip'!
    goto :run_setup_module
)

REM pip still not found - try to install it
echo pip not found. Installing pip...
echo.
python -m ensurepip --default-pip >nul 2>&1
if %errorlevel% equ 0 (
    echo pip has been installed!
    goto :run_setup_module
)

REM Last resort - try to bootstrap pip
echo Bootstrapping pip...
python -c "import sys; import urllib.request; exec(urllib.request.urlopen('https://bootstrap.pypa.io/get-pip.py').read())" >nul 2>&1
if %errorlevel% equ 0 (
    echo pip has been bootstrapped!
    goto :run_setup_module
)

REM If all else fails
echo.
echo ====================================
echo Error: Could not install pip
echo ====================================
echo.
echo pip is required but could not be installed automatically.
echo.
echo Please try:
echo   1. Reinstall Python from https://www.python.org/downloads/
echo   2. Make sure to check "pip" in the optional features
echo   3. Run INSTALL.bat again
echo.
pause
exit /b 1

:run_setup
REM Run the Python setup script using pip command
python setup.py
goto :install_complete

:run_setup_module
REM Run the Python setup script using python -m pip
python setup.py
goto :install_complete

:install_bouncer_direct
echo Installing Desktop Bouncer...
echo.

REM Use direct path to Python and pip
"%PYTHON_PATH%\Scripts\pip.exe" --version >nul 2>&1
if %errorlevel% equ 0 (
    echo pip is available!
    goto :run_setup_direct
)

REM Try python -m pip with direct path
"%PYTHON_PATH%\python.exe" -m pip --version >nul 2>&1
if %errorlevel% equ 0 (
    echo pip is available via 'python -m pip'!
    goto :run_setup_direct
)

REM Try to install pip using ensurepip
echo pip not found. Installing pip...
"%PYTHON_PATH%\python.exe" -m ensurepip --default-pip >nul 2>&1
if %errorlevel% equ 0 (
    echo pip has been installed!
    goto :run_setup_direct
)

REM Try to bootstrap pip
echo Bootstrapping pip...
"%PYTHON_PATH%\python.exe" -c "import sys; import urllib.request; exec(urllib.request.urlopen('https://bootstrap.pypa.io/get-pip.py').read())" >nul 2>&1
if %errorlevel% equ 0 (
    echo pip has been bootstrapped!
    goto :run_setup_direct
)

echo.
echo Error: Could not install pip.
echo Please reinstall Python with pip enabled.
echo.
pause
exit /b 1

:run_setup_direct
REM Run setup with direct path
"%PYTHON_PATH%\python.exe" setup.py

:install_complete

if %errorlevel% neq 0 (
    echo.
    echo ====================================
    echo Installation had some issues
    echo ====================================
    echo.
    echo Some packages may have failed to install.
    echo This could be due to:
    echo   - Antivirus blocking pip
    echo   - Network connection issues
    echo   - Missing permissions
    echo.
    echo Try temporarily disabling your antivirus and run INSTALL.bat again.
    echo.
    pause
    exit /b 1
)

echo.
echo ====================================
echo Installation Complete!
echo ====================================
echo.
echo Desktop Bouncer has been installed successfully!
echo.
echo You can now:
echo   - Find "Desktop Bouncer" shortcut on your desktop
echo   - Double-click it to launch
echo.
echo If the shortcut doesn't work, you can run:
echo   python desktop_bouncer.py
echo.
pause
