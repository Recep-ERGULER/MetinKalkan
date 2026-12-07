@echo off
REM Betigin konumuna gec; cift tiklama veya farkli calisma dizini yollari bozmasin.
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
 echo Once KURULUM.md dosyasindaki kurulum adimlarini tamamlayin.
 pause
 exit /b 1
)
REM Projeye ait yorumlayiciyi kullan; sistemdeki baska Python kurulumlarini secme.
".venv\Scripts\python.exe" -m streamlit run src\metinkalkan\app.py
pause
