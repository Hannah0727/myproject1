# myproject1

使用 Django 建置的網站專案。

## 本機開發

```powershell
uv run python manage.py runserver
```

## Docker 測試環境

這套 Docker Compose 設定只供單機測試。它會啟動 Django 開發伺服器、Redis、Celery Worker 與 Celery Beat，並自動執行資料庫 migration；它不是正式部署設定，請不要用於公開網站或多副本服務。

### 先決條件

- Docker Desktop（包含 Docker Compose）已啟動。
- 主機的 8000 連接埠尚未被其他程式使用。

### 啟動

在專案根目錄執行：

```powershell
docker compose up --build
```

首次執行會下載映像、建立 SQLite 測試資料庫並套用 migration。完成後可開啟 <http://localhost:8000>。

若要在背景執行，加入 `--detach`：

```powershell
docker compose up --build --detach
```

本機已有 `.env` 且其中含有 `$` 字元時，Docker Compose 可能會顯示變數展開警告。這個測試設定不需要 `.env`；可在目前 PowerShell 工作階段先停用其自動讀取：

```powershell
$env:COMPOSE_DISABLE_ENV_FILE = "1"
docker compose up --build
```

### 查看服務與 migration

```powershell
docker compose ps
docker compose logs migrate
docker compose logs --follow web worker beat
```

### 停止與清除資料

停止服務但保留 SQLite 測試資料：

```powershell
docker compose down
```

如要連同 SQLite 測試資料一起完全清除，執行：

```powershell
docker compose down --volumes
```

固定的 Docker 測試密鑰只存在於 `docker-compose.yml`，不可複製到正式環境；正式環境仍應使用 `config.settings.prod` 與真正的環境變數。

## 正式展示用多容器環境

這是課堂展示用的正式風格設定，與上方的教學版 Compose 分開。它使用 PostgreSQL、Redis、Gunicorn、Celery Worker、單一 Celery Beat 和 Cloudflare Tunnel；PostgreSQL 與 Redis 沒有主機連接埠，不能從外網直接連線。

### 第一次設定與 SQLite 匯入

先由現有 `.env` 安全地建立展示專用環境檔。此指令不會覆寫 `.env`，也不會在畫面輸出密碼或 token：

```powershell
.\scripts\initialize-production-demo.ps1
```

它會使用目前的 `db.sqlite3` 作為匯入來源。以下指令先啟動 PostgreSQL、Redis 與 migration／static 初始化，再將 SQLite 資料匯入 PostgreSQL；目標資料庫會先備份到私有 Docker volume，且偵測到既有應用資料時會拒絕重複匯入。

```powershell
docker compose --env-file .env.production-demo -f docker-compose.production.yml up --build -d postgres redis init-web
docker compose --env-file .env.production-demo -f docker-compose.production.yml --profile import run --rm import-sqlite
```

### 啟動與狀態

```powershell
docker compose --env-file .env.production-demo -f docker-compose.production.yml up -d
docker compose --env-file .env.production-demo -f docker-compose.production.yml ps
docker compose --env-file .env.production-demo -f docker-compose.production.yml logs -f web worker beat cloudflared
```

正常順序是 PostgreSQL／Redis 健康、`init-web` 成功、Gunicorn 健康，最後才啟動 Worker、唯一的 Beat 與 Tunnel。`migrate` 或 `collectstatic` 失敗時，後續服務不會啟動。

Cloudflare Zero Trust 後台必須把 public hostname 設為 `test.chillme.party`，服務指向 `http://web:8000`。目前 token 若仍綁定舊路由，請先在後台完成此設定後才啟動 `cloudflared`。

### 停止與資料

```powershell
docker compose --env-file .env.production-demo -f docker-compose.production.yml down
```

一般 `down` 會保留 PostgreSQL、Redis、靜態檔、備份與私有 CSV volume。只有明確執行以下指令才會刪除這些展示資料：

```powershell
docker compose --env-file .env.production-demo -f docker-compose.production.yml down --volumes
```

R2 圖片仍由既有 bucket 管理；SQLite 匯入只搬移資料庫紀錄，不會搬移 R2 實體物件。網站與 Worker 共用私有 CSV volume，但本專案目前沒有 CSV 產生或授權下載功能，因此該流程無法驗證。Google OAuth 完整登入、R2 實際上傳與外網 HTTPS 需有效的外部帳號與 Cloudflare 後台設定，不能在本機單獨宣稱已通過。
