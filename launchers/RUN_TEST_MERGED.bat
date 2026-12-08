@echo off
rem Patched E3 build with the merged E3+retail disc (fixes sound init).
rem Put your built ps2run.exe next to this file, or edit the path below.
cd /d "%~dp0"
ps2run.exe --disc disc_merged.iso --window --game-dir game --memcard game\sh4e3.ps2
