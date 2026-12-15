## Why

課堂展示需要接近正式部署的多容器架構，但現有 `docker-compose.yml` 是以 SQLite 與 Django 開發伺服器為目的的單機教學流程。新增一套獨立的正式展示 Compose 設定，可在不覆寫既有教學環境、既有 `.env` 或 SQLite 原始資料的前提下，展示 PostgreSQL、Redis、Gunicorn、Celery 與 Cloudflare Tunnel 的服務依賴。

## What Changes

- 新增獨立的 `docker-compose.production.yml` 與正式映像設定，保留既有 `docker-compose.yml`、Dockerfile 與無關的未提交變更。
- 以 PostgreSQL named volume 與 Redis 密碼驗證提供私有資料服務；資料庫與 Redis 不發布主機連接埠。
- 以具健康檢查的 PostgreSQL、Redis、一次性 migration／collectstatic 初始化服務、Gunicorn 網站、單一 Celery Worker、單一 Celery Beat 和 Cloudflare Tunnel 協調啟動順序。
- 使用 `config.settings.prod`，補足 Cloudflare Tunnel 反向代理下的 HTTPS、允許網域與 CSRF 設定，並提供 Cloudflare Zero Trust 後台路由指引。
- 新增安全的環境初始化工具：保留既有 `.env` 與既有密鑰，僅在正式展示專用且被 Git 忽略的環境檔缺少值時產生 Django、PostgreSQL、Redis 密鑰，並沿用現有 R2、Resend 與 Tunnel 設定。
- 從既有 `db.sqlite3` 匯入資料至 PostgreSQL：先檢查來源與目標、備份目標資料庫、匯出 Django 資料、匯入新資料庫並驗證 Django Site 與 Google OAuth 資料；初始化失敗時不允許網站、Worker、Beat 或 Tunnel 啟動。
- 為網站與 Worker 提供共用的私有 CSV 匯出檔案 volume；圖片仍透過現有 R2 設定存取，並在文件區分資料庫紀錄、R2 圖片與本機 CSV。
- 擴充 README，記錄首次設定、啟動、狀態、停止、資料保存／刪除、驗證範圍與不能在此主機完整驗證的外部服務。

## Non-Goals (optional)

- 不修改或刪除既有 SQLite 原始檔、既有 PostgreSQL volume、既有 `.env` 值、既有單容器教學流程或其他未提交變更。
- 不把密碼、token、R2 金鑰、Resend 金鑰或 Cloudflare Tunnel token 寫入 Git、Dockerfile、Compose 檔或對話輸出。
- 不宣稱已驗證 Google OAuth 完整登入、R2 實際上傳或 Cloudflare 外網 HTTPS，除非可在使用者授權的已設定帳號與網路下成功執行。
- 不將 PostgreSQL 或 Redis 發布到主機或外網。

## Impact

- Affected specs: none
- Affected code:
  - New: `docker-compose.production.yml`、正式容器啟動／初始化腳本、Git 忽略的正式展示環境檔範本、資料匯入腳本
  - Modified: `config/settings/prod.py`、`.gitignore`、`README.md`、相依套件設定（若 Gunicorn 尚未列入）
  - Removed: (none)
- Compatibility: no capability-level observable behavior changes
