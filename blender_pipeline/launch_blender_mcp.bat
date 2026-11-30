@echo off
setlocal EnableDelayedExpansion
set "AUTOSTART_PY=%~dp0tools\autostart_mcp.py"
set "DEFAULT_BLEND=%~dp0output\demo_pbr_cutaway.blend"

set "FOUND_BLENDER="
if defined BLENDER_EXE (
    if exist "%BLENDER_EXE%" set "FOUND_BLENDER=%BLENDER_EXE%"
)
if not defined FOUND_BLENDER (
    if exist "D:\Tools\blender-4.2.16-windows-x64\blender.exe" set "FOUND_BLENDER=D:\Tools\blender-4.2.16-windows-x64\blender.exe"
)
if not defined FOUND_BLENDER (
    if exist "C:\Program Files\Blender Foundation\Blender 4.2\blender.exe" set "FOUND_BLENDER=C:\Program Files\Blender Foundation\Blender 4.2\blender.exe"
)
if not defined FOUND_BLENDER (
    for /f "delims=" %%D in ('dir /b /ad /o-n "C:\Program Files\Blender Foundation\Blender*" 2^>nul') do (
        if not defined FOUND_BLENDER (
            if exist "C:\Program Files\Blender Foundation\%%D\blender.exe" (
                set "FOUND_BLENDER=C:\Program Files\Blender Foundation\%%D\blender.exe"
            )
        )
    )
)
if not defined FOUND_BLENDER (
    for /f "delims=" %%P in ('where blender 2^>nul') do (
        if not defined FOUND_BLENDER set "FOUND_BLENDER=%%P"
    )
)

if not defined FOUND_BLENDER (
    echo [JPD] ERROR: blender.exe tidak ditemukan. Install Blender 4.2 LTS atau set variabel BLENDER_EXE.
    pause
    exit /b 1
)

set "TARGET_BLEND=%~1"
if "%TARGET_BLEND%"=="" (
    if exist "%DEFAULT_BLEND%" set "TARGET_BLEND=%DEFAULT_BLEND%"
)

echo [JPD] Membuka "%FOUND_BLENDER%" dengan MCP Server (localhost:9876)...
if "%TARGET_BLEND%"=="" (
    start "" "%FOUND_BLENDER%" --python "%AUTOSTART_PY%"
) else (
    start "" "%FOUND_BLENDER%" "%TARGET_BLEND%" --python "%AUTOSTART_PY%"
)
