## 1. 建立可重現的容器映像

- [x] 1.1 在 `Dockerfile` 建立 Python 3.13 映像，使用 `uv.lock` 安裝鎖定的專案相依套件，並提供 `/app/db.sqlite3` 指向 `/data/db.sqlite3` 的連結；以映像建置成功且容器可執行 `python manage.py check` 為驗證。
- [x] 1.2 在 `.dockerignore` 排除 `.venv`、`.uv-cache`、Git 中繼資料、`.env`、SQLite 資料庫與 Python 快取，確保映像建置內容不包含本機密鑰或資料；以建置內容檢查與 `docker build` 成功為驗證。

## 2. 協調測試服務

- [x] 2.1 [after: 1.1] 在 `docker-compose.yml` 定義具健康檢查的 Redis 服務、一次性的 `migrate` 服務，以及共用同一映像的 `web`、`worker`、`beat` 服務；服務須設定開發 Django 設定、固定測試密鑰、Redis 主機名稱與 SQLite named volume，並以 `docker compose config` 驗證設定可解析。
- [x] 2.2 [after: 2.1] 設定啟動相依關係，使 `web`、`worker`、`beat` 只在 Redis 就緒且 `migrate` 成功後啟動，並將主機 8000 連接埠映射至 `web`；以乾淨 Docker 環境執行 `docker compose up --build`，確認 migration 成功、四個長期服務維持運行，以及 `http://localhost:8000` 可回應為驗證。
- [x] 2.3 [after: 2.2] 驗證 `docker compose down` 後重新啟動仍能使用 SQLite named volume 中的資料，而只有 `docker compose down -v` 會移除測試資料；以停止、重啟與明確移除 volume 的手動檢查為驗證。

## 3. 提供測試環境使用說明

- [x] 3.1 [after: 2.2] 在 `README.md` 說明 Docker／Docker Compose 的主機先決條件、`docker compose up --build`、查看 migration 或服務日誌、停止服務與清除資料的指令；明確標示此設定僅供單機測試，不能用於正式環境，並以文件內容審查為驗證。
