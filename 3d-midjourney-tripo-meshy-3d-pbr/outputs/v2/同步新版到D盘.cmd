@echo off
setlocal
for %%I in ("%~dp0..\..") do set "SOURCE=%%~fI"
set "TARGET=D:\ChatGPT\Codex\2026-11-20\3d-midjourney-tripo-meshy-3d-pbr"
echo Copying the completed RAIN 24 warm version to D drive.
echo Source: %SOURCE%
echo Target: %TARGET%
echo This updates outputs\v2 and work\v2. No files are deleted.
robocopy "%SOURCE%\outputs\v2" "%TARGET%\outputs\v2" /E /COPY:DAT /DCOPY:DAT /R:1 /W:1 /XJ
if errorlevel 8 goto copy_failed
robocopy "%SOURCE%\work\v2" "%TARGET%\work\v2" /E /COPY:DAT /DCOPY:DAT /R:1 /W:1 /XJ
if errorlevel 8 goto copy_failed
echo.
echo Completed. Open the warm version here:
echo %TARGET%\outputs\v2\Rain24-Cozy-Viewer.html
pause
exit /b 0
:copy_failed
echo.
echo Copy failed. Please review the robocopy messages above.
pause
exit /b 1
