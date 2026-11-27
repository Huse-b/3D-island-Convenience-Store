@echo off
setlocal
for %%I in ("%~dp0..") do set "SOURCE=%%~fI"
set "TARGET=D:\ChatGPT\Codex\2026-11-20\3d-midjourney-tripo-meshy-3d-pbr"
echo Copying the completed RAIN 24 project.
echo Source: %SOURCE%
echo Target: %TARGET%
echo Existing files with the same names may be updated. No files are deleted.
robocopy "%SOURCE%" "%TARGET%" /E /COPY:DAT /DCOPY:DAT /R:1 /W:1 /XJ
if errorlevel 8 (
    echo.
    echo Copy failed. Please review the robocopy messages above.
    pause
    exit /b 1
)
echo.
echo Completed. Main project folder:
echo %TARGET%
echo Open outputs\Rain24-Viewer.html in the target folder to preview the scene.
pause
exit /b 0
