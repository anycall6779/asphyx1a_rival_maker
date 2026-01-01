@echo off
chcp 65001 > nul
cd /d "%~dp0"
title SDVX VOLFORCE Tool Launcher

:MENU
cls
echo ========================================================
echo        SDVX VOLFORCE Tool Launcher
echo ========================================================
echo.
echo  [1] 1단계: 계정 생성 실행 (make_account_VOLFORCE.py)
echo  [2] 2단계: 점수 주입 실행 (input_score_VOLFORCE.py)
echo  [3] 3단계: 계정/기록 삭제 (rollback.py)
echo  [4] 필요한 라이브러리 설치 (최초 1회 실행)
echo  [5] 종료
echo.
echo ========================================================
set /p choice=>> 실행할 번호를 입력하세요: 

if "%choice%"=="1" goto RUN_MAKE
if "%choice%"=="2" goto RUN_INPUT
if "%choice%"=="3" goto RUN_ROLLBACK
if "%choice%"=="4" goto INSTALL_LIB
if "%choice%"=="5" goto EXIT
goto MENU

:RUN_MAKE
cls
echo [*] 계정 생성 스크립트를 실행합니다...
echo --------------------------------------------------------
python make_account_VOLFORCE.py
echo.
echo --------------------------------------------------------
echo 실행이 완료되었습니다. 아무 키나 누르면 메뉴로 돌아갑니다.
pause > nul
goto MENU

:RUN_INPUT
cls
echo [*] 점수 주입 스크립트를 실행합니다...
echo --------------------------------------------------------
python input_score_VOLFORCE.py
echo.
echo --------------------------------------------------------
echo 실행이 완료되었습니다. 아무 키나 누르면 메뉴로 돌아갑니다.
pause > nul
goto MENU

:RUN_ROLLBACK
cls
echo [*] 데이터 삭제/롤백 도구를 실행합니다...
echo --------------------------------------------------------
python rollback.py
echo.
echo --------------------------------------------------------
echo 실행이 완료되었습니다. 아무 키나 누르면 메뉴로 돌아갑니다.
pause > nul
goto MENU

:INSTALL_LIB
cls
echo [*] 필수 라이브러리(requests, beautifulsoup4)를 설치합니다...
pip install requests beautifulsoup4
python -m pip install requests beautifulsoup4
echo.
echo 설치 작업이 끝났습니다. 아무 키나 누르면 메뉴로 돌아갑니다.
pause > nul
goto MENU

:EXIT
exit