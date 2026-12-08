@echo off
rem Same as RUN_TEST_MERGED.bat, but forces the Vulkan renderer.
cd /d "%~dp0"
set PS2_GPU_BACKEND=vulkan
ps2run.exe --disc disc_merged.iso --window --game-dir game --memcard game\sh4e3.ps2
