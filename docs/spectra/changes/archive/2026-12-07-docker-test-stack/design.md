## Context

此專案以 Python 3.13、Django 6、`uv.lock`、Redis 與 Celery 組成；`config/settings/dev.py` 將資料庫固定為專案根目錄的 `db.sqlite3`，而 `config/settings/prod.py` 要求外部 `DATABASE_URL`。本變更只建立可重現的單機測試工具鏈，且不改變網站能力或既有應用程式設定。

## Goals / Non-Goals

目標是讓 `docker compose up --build` 在不依賴 `.env` 的前提下，啟動 Redis、執行一次 migration，然後啟動 Django、Celery Worker 與 Celery Beat；停止後 SQLite 資料仍保留在 Docker named volume。

不包含正式部署、PostgreSQL、Gunicorn、HTTPS、R2、Resend 真實憑證、熱重載掛載或多機／多副本支援。能力層級的可觀察網站行為保持不變。

## Decisions

- 映像使用 Python 3.13，從 `pyproject.toml` 與鎖定檔透過 `uv` 安裝相依套件，避免每次建置重新解析版本。
- Compose 建立 `redis`、`migrate`、`web`、`worker`、`beat` 五個服務。`redis` 提供健康檢查；其餘服務等待 Redis 就緒；`web`、`worker`、`beat` 還必須等待 `migrate` 成功結束，避免 Beat 或 Worker 在資料表尚未建立時存取資料庫。
- Compose 固定設定 `DJANGO_SETTINGS_MODULE=config.settings.dev`、測試用 `DJANGO_SECRET_KEY`、`REDIS_HOST=redis` 與相符的 Redis 連接埠／資料庫編號。這些值僅限本機測試，絕不可用於公開部署。
- Dockerfile 將 `/app/db.sqlite3` 建為指向 `/data/db.sqlite3` 的符號連結，Compose 將 named volume 掛載到 `/data`。這在不修改現有 SQLite 設定的前提下持久化資料庫，並讓所有 Python 服務使用同一個檔案。
- Django 容器以 `python manage.py runserver 0.0.0.0:8000` 啟動；Worker 使用 `celery -A config worker`，Beat 使用 `celery -A config beat`，migration 使用 `python manage.py migrate --noinput`。
- 不執行 `collectstatic`，因為此環境以 Django 開發伺服器測試，靜態檔案直接由原始檔提供。

## Implementation Contract

範圍內的檔案為 `Dockerfile`、`docker-compose.yml`、`.dockerignore` 與 `README.md`。Compose 檔須提供 `web` 對主機的 8000 連接埠映射、Redis 健康檢查、SQLite named volume 與上述相依順序。

在 Docker 可用時，從專案根目錄執行 `docker compose up --build` 後，`migrate` 成功完成，`web` 可在 `http://localhost:8000` 回應，且 `worker`、`beat` 均維持運行。`docker compose down` 不得移除 SQLite named volume；使用者明確執行 `docker compose down -v` 才可移除測試資料。缺少 Docker 或 Docker Compose 時，文件必須指明這是主機先決條件；容器不得以真實雲端憑證為啟動前提。

此變更不改變能力層級的可觀察行為。

## Risks / Trade-offs

- [SQLite 不適合多程序高併發寫入] -> 限定為單機測試，文件明確排除正式部署與多副本使用。
- [固定測試密鑰可能被錯誤帶往公開環境] -> 在 Compose 與 README 標示僅供測試，正式設定仍使用現有 `prod.py` 的環境變數。
- [migration 失敗會阻止所有應用服務啟動] -> 以獨立 `migrate` 服務輸出錯誤，使用者可由 `docker compose logs migrate` 定位問題。
- [Celery 服務可能在 Redis 未就緒時連線失敗] -> Redis 提供健康檢查，依賴服務以其健康狀態作為啟動門檻。

## Migration Plan

1. 加入容器檔案與 README 指令。
2. 在乾淨的 Docker 環境執行 `docker compose up --build`，確認 migration 完成且四個長期服務狀態正常。
3. 以 `docker compose down` 停止服務並重新啟動，確認 SQLite volume 保留資料。
4. 若需要回復，刪除新容器檔案並停止／移除 Compose 資源；測試資料僅在使用者明確執行 `docker compose down -v` 時移除。

## Open Questions

無。使用者已確認本變更只用於測試、採 SQLite、使用 Django 開發伺服器、自動 migration，且接受固定測試用密鑰。
