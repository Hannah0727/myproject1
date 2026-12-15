## 1. 建立正式 Django 執行映像與設定

- [x] 1.1 在 `pyproject.toml`、`uv.lock` 與新的 production Dockerfile 加入並鎖定 Gunicorn，讓映像以 Python 3.13 安裝鎖定相依套件、非開發模式執行 Django；以 `docker build` 與容器內 `gunicorn --version` 為驗證。
- [x] 1.2 在 `config/settings/prod.py` 補齊 Cloudflare 反向代理 HTTPS 信任、固定網域的環境式 `ALLOWED_HOSTS`／`CSRF_TRUSTED_ORIGINS` 與 production health-check 所需設定，讓 HTTPS cookie 與 CSRF 保護維持有效；以 Django production settings check 與具 Host／`X-Forwarded-Proto` 標頭的健康請求為驗證。

## 2. 安全管理展示環境設定

- [x] 2.1 在 `.gitignore`、正式展示環境範本與初始化工具中建立 Git 忽略的 `.env.production-demo`，只為缺少的 Django、PostgreSQL、Redis 秘密產生安全值，且保留既有 `.env` 與既有 `.env.production-demo` 值；以重複執行後雜湊不變及 `git check-ignore` 為驗證。
- [x] 2.2 讓初始化工具不輸出秘密值，並沿用既有 `.env` 的 R2、Resend 與 `claudeflare_tunnels_token` 作為 Cloudflare Tunnel 設定來源；缺少必要值時必須列出變數名稱並停止，以無值／缺值測試為驗證。

## 3. 組合正式展示服務

- [x] 3.1 新增 `docker-compose.production.yml`，定義沒有主機連接埠映射且具有健康檢查的 PostgreSQL 與 Redis，以及使用密碼驗證的內部 Django／Celery 連線；以 `docker compose --env-file .env.production-demo -f docker-compose.production.yml config` 與 `docker compose ps` 為驗證。
- [x] 3.2 [after: 1.1] 在 production Compose 加入一次性的 `init-web`、Gunicorn `web`、單一 `worker`、單一 `beat`、`cloudflared` 與共享靜態、初始化、私有匯出 volume；以 Compose 相依條件驗證 PostgreSQL／Redis 健康 → 初始化成功 → 網站健康 → 依賴服務的順序，並確認只有一個 Beat。
- [x] 3.3 [after: 3.2] 設定 `init-web` 先執行 `migrate` 與 `collectstatic --noinput`，其中任一失敗會阻止 Gunicorn、Worker、Beat 與 Tunnel；以刻意的 migration／collectstatic 失敗環境與 `docker compose ps`／日誌證明阻擋行為為驗證。

## 4. 安全匯入展示資料

- [x] 4.1 建立從唯讀 `db.sqlite3` 匯出並載入 PostgreSQL 的一次性匯入工具，開始前檢查來源、檢查目標、將目標 PostgreSQL 備份至私有 volume，且遇到不可讀來源或非預期目標狀態時停止而不覆寫資料；以全新 PostgreSQL 匯入、備份檔存在與重複執行保護為驗證。
- [x] 4.2 [after: 4.1] 在匯入後檢查 Django migrations、`django_site` 和 Google `SocialApp` 記錄；Google 設定缺失時，登入頁仍須以正常頁面或可診斷結果回應而非 500，以 Django shell／HTTP 請求為驗證。

## 5. 撰寫操作與驗證文件

- [x] 5.1 在 `README.md` 記錄 production Compose 的首次設定、匯入、啟動、狀態、日誌、停止與資料清除指令，明確區分 `down` 保留 volume 與 `down --volumes` 刪除資料，並說明 Cloudflare Zero Trust 的 `ntpu-majon.majon-dog.com` → `http://web:8000` public hostname 路由；以文件內容審查為驗證。
- [x] 5.2 [after: 3.3] 文件化且執行可用的本機驗證：首頁、登入頁、靜態檔、PostgreSQL、Redis、Worker、唯一 Beat、資料重啟持久性與私有 CSV volume；明確將 CSV 產生／授權下載、Google OAuth 完整登入、R2 上傳與 Cloudflare 外網 HTTPS 標示為未實作或需外部帳號／網路才可驗證。
