## Why

目前專案只能依賴本機 Python、Redis 與手動啟動多個 Celery 程序進行測試，讓首次啟動與測試環境重現變得困難。建立一套單機測試用容器設定，讓開發者以單一 Compose 指令啟動一致的 Django、Redis、Celery Worker 與 Celery Beat 環境。

## What Changes

- 新增以專案現有 `uv.lock` 安裝 Python 3.13 相依套件的 Dockerfile，並以 Django 開發伺服器作為網站容器的預設命令。
- 新增 Docker Compose 設定，協調網站、Redis、Celery Worker、Celery Beat 與一次性的資料庫 migration 服務。
- 將 SQLite 資料庫檔案放在命名 volume，讓四個 Python 服務在單機測試時共用資料與 migration 結果。
- 在 Compose 內提供固定、僅限測試的 Django 密鑰與 Redis 容器連線設定；不讀取 `.env` 才能啟動基本測試環境。
- 新增 Docker 建置忽略規則，排除虛擬環境、快取、Git 中繼資料、SQLite 資料庫與敏感本機設定，縮小建置內容並避免將本機資料帶入映像。
- 加入可驗證的使用說明，包含啟動、停止、查看服務狀態，以及首次啟動自動套用 migration 的預期結果。

## Non-Goals (optional)

- 不建立正式環境部署設定，不使用 Gunicorn、HTTPS、反向代理或多副本部署。
- 不建立 PostgreSQL 服務；SQLite 僅供單機測試，不能視為多容器正式資料庫方案。
- 不將 R2 憑證、Resend API 金鑰或使用者的真實密鑰寫入容器設定。
- 不修改 Django 的業務功能、資料模型、URL 或既有 Spectra 規格。

## Impact

- Affected specs: none
- Affected code:
  - New: `Dockerfile`、`docker-compose.yml`、`.dockerignore`
  - Modified: `README.md`
  - Removed: (none)
- Compatibility: no capability-level observable behavior changes
