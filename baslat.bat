@echo off
REM MetinKalkan arayuzunu baslatir. Ilk kurulum icin docs\kurulum.md dosyasina bakin.
REM Betigin konumuna gec; cift tiklama veya farkli calisma dizini yollari bozmasin.
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
 echo Sanal ortam bulunamadi. Once docs\kurulum.md dosyasindaki kurulum adimlarini tamamlayin.
 pause
 exit /b 1
)
REM Paket kurulu degilse (pip install -e .) anlasilir bir mesaj ver.
".venv\Scripts\python.exe" -c "import metinkalkan" 2>nul
if errorlevel 1 (
 echo MetinKalkan paketi kurulu degil. Su komutu bir kez calistirin:
 echo     .venv\Scripts\python.exe -m pip install -e .
 pause
 exit /b 1
)
REM Projeye ait yorumlayiciyi kullan; sistemdeki baska Python kurulumlarini secme.
".venv\Scripts\python.exe" -m metinkalkan
pause
