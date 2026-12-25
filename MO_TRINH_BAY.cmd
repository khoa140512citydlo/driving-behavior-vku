@echo off
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
if not exist "website\serve24.py" goto fallback
if not exist "website\dist24\index.html" goto fallback

set "runner=.\.venv\Scripts\python.exe"
if exist "%runner%" (
    %runner% -I -c "import sys; sys.exit(sys.version_info < (3, 9))" >nul 2>&1
    if not errorlevel 1 goto serve
)
set "runner=py -3"
%runner% -I -c "import sys; sys.exit(sys.version_info < (3, 9))" >nul 2>&1
if not errorlevel 1 goto serve
set "runner=python.exe"
%runner% -I -c "import sys; sys.exit(sys.version_info < (3, 9))" >nul 2>&1
if errorlevel 1 goto fallback

:serve
echo Giu cua so nay trong luc trinh bay. Nhan Ctrl+C de dung.
%runner% -I -B "website\serve24.py" --open
if not errorlevel 1 goto done

:fallback
echo Khong mo duoc may chu Python. Dang mo ban trinh bay HTML du phong.
if exist "TRINH_BAY_V24.html" (
    start "" "TRINH_BAY_V24.html"
    if not errorlevel 1 goto done
)
echo Hay giai nen toan bo goi ZIP va mo TRINH_BAY_V24.html trong trinh duyet.
pause
popd
exit /b 1

:done
popd
exit /b 0
