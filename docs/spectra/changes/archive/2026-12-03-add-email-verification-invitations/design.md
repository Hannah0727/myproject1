## Context

目前專案以 django-allauth 提供密碼註冊與 Google 登入，註冊頁使用 `ProfileSignupForm` 另外收集顯示名稱；`ACCOUNT_EMAIL_VERIFICATION` 設為 `"none"`，因此新帳號不會被要求確認信箱。Resend 的 API 金鑰與寄件者已由環境變數提供，活動報名成功通知則在 Celery 任務中以 `requests.post()` 直接呼叫 Resend。

這次變更跨越帳號設定、郵件傳送、模板與既有活動通知。註冊驗證必須保持 allauth 管理的確認 token、有效期限與重新寄送流程，不能自行建立另一套驗證資料模型。

## Goals / Non-Goals

**Goals:**

- 讓以密碼註冊的新使用者必須透過信件中的連結驗證信箱，才能登入。
- 讓 allauth 與活動報名通知共用一個以 Resend Email API 為唯一外送管道的 Django 郵件介面。
- 提供繁體中文、邀請函視覺的 HTML 驗證信，以及內容等價的純文字備援。
- 讓註冊後、驗證成功、驗證失敗或過期、重新寄送的畫面有可理解的中文提示。

**Non-Goals:**

- 不改變 Google OAuth 的登入流程或回溯要求既有帳號重新驗證。
- 不新增 SMS、一次性驗證碼、行銷訂閱、寄件佇列儀表板或資料庫寄信紀錄。
- 不在本變更設計新的視覺品牌系統；邀請函沿用網站既有的粉色、圓角與溫暖邀約語氣。

## Decisions

### 使用 allauth 的強制連結驗證

設定 allauth 為強制信箱驗證，並明確將 email 設為必填的註冊欄位。allauth 繼續負責建立確認紀錄、簽發驗證 URL、判定過期與限制重新寄送；使用者完成驗證前不能登入。

替代方案是可選驗證或自行實作驗證碼。可選驗證無法達成「註冊時驗證」的信任門檻；自行實作驗證碼會重複 allauth 已有的安全與重送機制，也提高維護成本。

### 以 Resend Django EmailBackend 統一寄送

新增專案內的 Django `EmailBackend`，將 `EmailMessage` 與 `EmailMultiAlternatives` 轉成 Resend API payload：純文字進入 `text`，HTML alternative 進入 `html`，收件者、主旨與寄件者保留 Django 的郵件語意。設定 `EMAIL_BACKEND` 與 `DEFAULT_FROM_EMAIL` 使 allauth 全部帳號信件自動經由此後端寄送；活動報名通知改用相同介面，移除其個別的 Resend HTTP 組裝。

替代方案是為 allauth 覆寫 adapter 並直接呼叫 Resend。這只涵蓋 allauth，會讓活動通知維持第二條寄信實作；共用 EmailBackend 能涵蓋兩者與未來 Django 寄信呼叫者。

### 邀請函模板覆寫 allauth 驗證信

以 allauth 的 `account/email/email_confirmation_signup` 模板名稱新增主旨、純文字與 HTML 模板。HTML 信件使用獨立、相容 email client 的內嵌樣式，呈現一封「完成啟用的邀請函」：品牌名稱、簡短說明、明顯的完成驗證按鈕、失效提示與可複製連結。不得依賴網站的 Tailwind CDN 或瀏覽器 CSS。

替代方案是沿用 allauth 預設模板或共用網站頁面基底。預設模板不符合品牌；網頁基底載入外部 CSS 與導覽列，對 email client 不可靠且不適合信件版面。

### 保留同步失敗並以測試攔截外部呼叫

後端在 `fail_silently=False` 時遇到缺少 Resend 設定、非成功回應或網路逾時，必須回報 Django 郵件傳送失敗；`fail_silently=True` 時可略過失敗訊息。測試以 mock 攔截 Resend HTTP 請求，不使用真實 API 金鑰或寄信。

替代方案是所有失敗都靜默略過。靜默略過會讓新使用者看見「已寄出」卻永遠收不到驗證信，難以診斷。

## Implementation Contract

**行為：** 以密碼註冊的訪客送出有效表單後，會收到由 `RESEND_FROM_EMAIL` 寄出的繁體中文邀請函驗證信。驗證信同時含 HTML 與純文字內容，主要按鈕與備援連結指向 allauth 產生的確認 URL。未驗證帳號登入時會被 allauth 拒絕；點擊有效連結後，帳號的主要信箱標示為已驗證並導向登入頁或明確成功頁。使用者可從 allauth 的既有流程重新寄送，且新信同樣使用 Resend。

**寄信介面：** 共用後端接受 Django `EmailMessage`／`EmailMultiAlternatives`；對每一則可寄送訊息向 `https://api.resend.com/emails` 發送授權 Bearer token 的 JSON 請求。payload 至少包含 `from`、`to`、`subject`、`text`，有 HTML alternative 時包含 `html`。既有活動報名任務透過這個介面寄送，保有目前的收件者、活動名稱、時間與地點資訊。

**失敗模式：** 空白 API 金鑰或寄件者、Resend 非 2xx 回應及連線逾時，於非靜默寄送時明確失敗，且不得把信標示為已寄出。純文字內容必須始終存在；不支援 HTML 的收件匣仍可完成驗證。

**驗收：** 自動化測試確認必填 email 與強制驗證設定、Resend payload 的寄件者／收件者／主旨／文字／HTML、註冊驗證信模板內容，以及活動報名通知使用共用後端。以 mock 驗證 Resend 呼叫；手動測試以已驗證 Resend 網域寄送至測試信箱，確認未驗證帳號無法登入、連結可驗證、過期或失效連結會顯示可理解訊息、重寄信可到達。

**範圍邊界：** 範圍包括密碼註冊、allauth 帳號信件與既有活動報名通知。Google OAuth、既有帳號的驗證狀態、其他交易信的新增、批次寄信與背景寄件佇列不在範圍內。

## Risks / Trade-offs

- [Resend 網域或寄件者尚未驗證，信件會被 API 拒絕] → 在部署前以實際測試信箱確認 `RESEND_FROM_EMAIL` 對應的寄件網域已在 Resend 驗證。
- [同步 API 請求增加註冊回應時間] → 設定有限逾時並先採同步寄送以確保註冊者立即知道寄送是否失敗；若實測延遲影響體驗，另立變更評估可靠的背景寄送與重試。
- [Email client 不支援外部樣式或複雜 CSS] → 模板只用語意 HTML 與內嵌 CSS，並提供完整純文字版與可複製 URL。
- [強制驗證會讓未完成驗證的註冊者無法立即登入] → 註冊完成頁清楚說明下一步並提供 allauth 的重新寄送流程。

### 信封卡片與瀏覽器開封動畫

Email 使用 table 與內嵌 CSS 呈現靜態信封、蠟封與邀請卡，避免 JavaScript 與外部 CSS 被 Gmail 封鎖。驗證連結目的頁使用網站 CSS 的純 CSS 動畫呈現信封翻蓋和邀請卡升起，並保留無動畫偏好與可直接操作的驗證按鈕。

