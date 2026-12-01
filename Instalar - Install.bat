@echo off
rem Instala (ou atualiza) o Blacktop Studio. / Installs (or updates) Blacktop Studio.
if not exist "%~dp0runtime\pythonw.exe" (
  echo.
  echo  Extraia o .zip primeiro: botao direito no .zip ^> Extrair tudo. Depois abra este arquivo na pasta extraida.
  echo  Extract the .zip first: right-click the .zip ^> Extract All. Then run this file from the extracted folder.
  echo.
  pause
  exit /b
)
start "" "%~dp0runtime\pythonw.exe" -I "%~dp0tools\installer.py"
