@echo off
setlocal
title 啟動揪命啊

echo 正在開啟 Docker Desktop...
if exist "C:\Program Files\Docker\Docker\Docker Desktop.exe" (
    start "" "C:\Program Files\Docker\Docker\Docker Desktop.exe"
) else (
    echo 找不到 Docker Desktop，請先安裝或手動開啟它。
    pause
    exit /b 1
)

echo 等待 Docker 準備完成...
:wait_for_docker
docker info >nul 2>&1
if errorlevel 1 (
    timeout /t 3 /nobreak >nul
    goto wait_for_docker
)

echo 正在啟動揪命啊服務...
docker compose --env-file .env.production-demo -f docker-compose.production.yml up -d
if errorlevel 1 (
    echo 啟動失敗，請查看上方訊息。
    pause
    exit /b 1
)

echo 網站已啟動，正在開啟瀏覽器...
start "" "https://chillme.party"
echo 完成！這個視窗可以直接關掉。
timeout /t 5 /nobreak >nul
