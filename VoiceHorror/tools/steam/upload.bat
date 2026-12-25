@echo off
rem Usage: upload.bat full YOUR_STEAM_LOGIN   (or: demo)
rem Needs steamcmd.exe on PATH. Steam asks for the password itself; never write it in a file here.
rem The build is uploaded but NOT released: choose its branch in Steamworks.
if "%~2"=="" (echo Usage: upload.bat full^|demo LOGIN & exit /b 1)
findstr /c:"APPID_" "%~dp0app_build_%~1.vdf" >nul && (echo Put your AppID and DepotID in app_build_%~1.vdf first. & exit /b 1)
steamcmd +login %2 +run_app_build "%~dp0app_build_%~1.vdf" +quit
