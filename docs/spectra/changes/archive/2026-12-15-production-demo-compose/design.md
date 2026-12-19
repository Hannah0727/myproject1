## Context

專案已有 SQLite 開發資料庫、`config.settings.prod`、R2 上傳儲存設定、Redis／Celery 設定與一份僅供教學的 `docker-compose.yml`。正式展示必須使用 PostgreSQL、Gunicorn、Cloudflare Tunnel 與真實環境變數，同時不得覆蓋目前 `.env` 或教學 Compose。`.env` 已有 R2、Resend、Tunnel token 的變數名稱，但 Tunnel token 名稱是既有的 `claudeflare_tunnels_token`；初始化工具須相容讀取它而不顯示其值。

目前程式沒有 CSV 產生任務、儲存介面或授權下載路由。使用者已明確決定不新增此功能。

## Goals / Non-Goals

範圍內是可在本機展示的正式風格多容器服務：私有 PostgreSQL／Redis、一次性安全初始化、Gunicorn、單一 Worker／Beat、Cloudflare Tunnel、SQLite 資料匯入、R2 照片設定與私有 CSV volume。既有 SQLite 與教學容器流程須保留。

不建立 CSV 匯出或下載功能、不發布 PostgreSQL／Redis、不將秘密提交或列印、不保證或宣稱 Google OAuth、R2 或 Cloudflare 外網驗證成功。能力層級的可觀察網站行為保持不變。

## Decisions

- 新增 `docker-compose.production.yml` 而不覆寫既有 `docker-compose.yml`；新增專用 production Dockerfile／啟動腳本，使教學流程與展示流程可並存。
- 使用 `postgres:16-alpine` named volume 與 `redis:8-alpine` named volume。兩者只存在於 Compose 內部網路，不設定 `ports`；各自使用 `pg_isready` 與帶密碼的 `redis-cli ping` 健康檢查。
- 生產映像加入 Gunicorn，網站以 `gunicorn config.wsgi:application` 執行。`config.settings.prod` 增加 Cloudflare 代理 HTTPS 設定，Compose 透過環境變數設定固定網域的 `DJANGO_ALLOWED_HOSTS` 與 `DJANGO_CSRF_TRUSTED_ORIGINS`。
- `init-web` 是一次性服務：等待 PostgreSQL 與 Redis 健康後，執行 `migrate`、`collectstatic --noinput`，並在共享初始化 volume 寫入完成標記。`web` 只在 `init-web` 成功後啟動，並以 Gunicorn 健康檢查確認可接受固定 Host 與 HTTPS 代理標頭的請求。Worker、唯一 Beat 實例與 Tunnel 只依賴健康的 `web`；任何前置服務失敗均不會放行後續服務。
- SQLite 匯入是明確的一次性服務／腳本：唯讀掛載 `db.sqlite3`，先對目標 PostgreSQL 執行 `pg_dump` 到私有備份 volume，再以 Django fixture 流程匯出／載入資料，驗證 migrations、Django Site 與可選 Google SocialApp 資料。匯入腳本遇到非空目標或來源不可讀時須停止，不能覆寫資料；正常啟動不得反覆匯入。
- `.env.production-demo` 為 Git 忽略的正式展示環境檔；初始化工具建立它時只填補缺少值，使用密碼產生器生成 Django、PostgreSQL、Redis 秘密，並從既有 `.env` 複製或引用現有 R2、Resend 與既有 Tunnel token。絕不修改 `.env` 或取代已存在 `.env.production-demo` 值。
- 使用 named volume 提供 `/var/app/private-exports` 給網站與 Worker，但不發布至主機或外網。由於無 CSV 功能，這只保證儲存空間共用，沒有可驗證的產生或授權下載行為。
- Tunnel 使用 Cloudflare 管理的 token 與固定路由；Cloudflare Zero Trust 後台需將 public hostname `ntpu-majon.majon-dog.com` 指向服務 `http://web:8000`。Django 信任 `X-Forwarded-Proto: https`，因此瀏覽器端維持 HTTPS cookie 與 CSRF 保護。

## Implementation Contract

新設定必須可用 `docker compose --env-file .env.production-demo -f docker-compose.production.yml config` 解析，且 Compose 檔、Dockerfile、README 均不含秘密值。`down` 需保留 PostgreSQL、Redis、靜態檔與私有匯出 volume；只有使用者明確加上 `--volumes` 才可移除。

在 Docker 可用且所有環境設定完整時，正常啟動順序必須是：PostgreSQL／Redis 健康 → `init-web` 成功 → Gunicorn 網站健康 → Worker、唯一 Beat、Tunnel。必須能從服務狀態和日誌識別被阻擋的階段。PostgreSQL 資料庫、Redis 與私有 volume 不得出現主機連接埠映射。

資料匯入只在使用者選定的 `db.sqlite3` 執行，保留來源，且先備份目標。Google SocialApp 缺失時，登入頁須是可用的 Django／allauth 頁面而非 500；完整 Google OAuth 流程屬外部驗證。R2 圖片資料與 SQLite 資料庫紀錄分開說明；既有 R2 物件不由資料匯入搬動。

## Risks / Trade-offs

- [既有 `.env` 可能含舊的 DATABASE_URL] -> 專用環境檔以 Compose 環境覆蓋 Django 進程中的 DATABASE_URL，且不修改 `.env`。
- [SQLite fixture 匯入無法搬移 R2 實體物件] -> 保留資料庫中的 R2 參照，文件明確要求另行確認 R2 bucket 物件。
- [Cloudflare token 或後台路由未完成] -> Tunnel 服務拒絕啟動，其他內部服務仍可用 Compose 狀態／日誌驗證；不宣稱外網 HTTPS 已通過。
- [Google SocialApp 缺失] -> 初始化檢查紀錄狀態，登入頁健康檢查不以完整 OAuth 成功為前提。
- [Redis／PostgreSQL 密碼遺失] -> 初始化工具只建立缺少值且不覆蓋已存在檔案；遺失時需使用保留的環境檔或重建展示資料。

## Migration Plan

1. 建立不含秘密的 production Compose、映像、初始化與資料匯入工具，以及 Git 忽略規則與範本。
2. 以既有 `.env` 生成或補齊 `.env.production-demo`，確認既有檔案未被改寫。
3. 啟動 PostgreSQL／Redis，執行目標備份與一次性 SQLite 匯入，檢查 Site／SocialApp 資料。
4. 啟動完整服務並檢查內部健康、首頁、登入頁、靜態檔、資料持久性與失敗阻擋行為。
5. 在 Cloudflare Zero Trust 設定 public hostname 後，再由使用者確認外網 HTTPS；停止時使用 `down` 保留資料。
6. 回復時停用 production Compose；只在明確要丟棄展示資料時使用 `down --volumes`。

## Open Questions

無。使用者已選定從 `db.sqlite3` 匯入 PostgreSQL，並決定不新增 CSV 產生或授權下載功能。
