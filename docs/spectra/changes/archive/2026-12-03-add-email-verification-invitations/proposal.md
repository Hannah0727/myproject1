## Why

目前帳號註冊後不需要驗證信箱，未驗證的地址也能直接使用帳號；同時，django-allauth 的帳號信件尚未接到既有的 Resend 寄送管道，無法提供一致、可辨識的品牌信件體驗。此變更讓新註冊者先確認可收信的地址，再開始使用揪命啊。

## What Changes

- 導入強制信箱驗證：以密碼註冊的使用者必須點擊驗證連結後，才能登入及使用帳號。
- 讓 django-allauth 產生的帳號信件透過 Resend API 寄出，並使用已設定的寄件者資訊。
- 帳號驗證信採簡單繁體中文純文字內容；將活動報名成功通知改為活潑的「信封邀請函」HTML 與純文字內容，呈現活動詳情。`r`n- 驗證頁保留清楚、簡單的確認流程。
- 在註冊完成後與驗證結果頁提供清楚的中文說明、驗證連結的安全行為與重新寄送入口。
- 將既有活動報名成功通知收斂到相同的 Resend 寄信介面，確保網站對外信件均由 Resend API 寄送。

## Capabilities

### New Capabilities

- `account-email-verification`: 密碼註冊帳號的強制信箱驗證、Resend 寄送與品牌化邀請函信件體驗。

### Modified Capabilities

- 無。

## Impact

- `config/settings/base.py` 的 django-allauth 與郵件設定。
- `apps/accounts/` 的帳號寄信後端、驗證流程與測試。
- `apps/chillme/tasks.py` 的活動報名通知寄送介面。
- `templates/account/` 與新增的帳號信件模板、驗證頁動畫樣式。
- Resend Email API，以及 `.env` 內既有的 `RESEND_API_KEY`、`RESEND_FROM_EMAIL`。



