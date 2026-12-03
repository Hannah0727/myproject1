## 1. 帳號驗證與寄信設定

- [x] 1.1 實作「使用 allauth 的強制連結驗證」：在 `config/settings/base.py` 明確要求密碼註冊填寫 email，啟用 mandatory 驗證與適合的確認後導向，讓未驗證帳號無法經密碼登入；以帳號註冊與有效／無效確認連結的整合測試驗證狀態轉換與中文下一步。
- [x] 1.2 實作「以 Resend Django EmailBackend 統一寄送」：新增可處理 Django `EmailMessage` 與 `EmailMultiAlternatives` 的 Resend 後端，從既有環境變數取得 token 與寄件者，並設定為全站帳號寄信介面；以 mock HTTP 測試驗證 `from`、`to`、`subject`、`text` 與 HTML payload，以及缺少設定或非成功回應的失敗行為。
- [x] 1.3 將 `send_registration_confirmation` 遷移至共用郵件介面，使已登入使用者報名活動後仍收到包含活動名稱、時間與地點的 Resend 通知；更新既有 `apps/chillme/tests.py` 的寄信斷言，確認任務不再自行組裝 Resend HTTP 請求。

## 2. 邀請函與驗證流程畫面

- [x] 2.1 實作「邀請函模板覆寫 allauth 驗證信」：新增 allauth 註冊確認信的繁體中文主旨、純文字與 HTML 模板，讓 HTML 信以揪命啊邀請函呈現完成驗證按鈕、可複製確認 URL、失效提醒與相容信箱的內嵌樣式；以模板渲染測試檢查文字與 HTML 都含同一確認 URL。
- [x] 2.2 實作「Verification flow communicates next steps in Traditional Chinese」：覆寫或提供 allauth 註冊完成、確認成功、失效與重寄送所需頁面，讓註冊者知道信件已寄出、如何完成啟用及如何請求新信；以 Django client 測試驗證各頁的繁體中文指引與重寄送入口。

## 3. 完整驗證

- [x] 3.1 實作「保留同步失敗並以測試攔截外部呼叫」的驗證：新增 `apps/accounts/tests.py` 測試，mock Resend API 並確認註冊信、重新寄送信和拒絕回應不會使用真實網路或金鑰；執行 `uv run python manage.py test apps.accounts apps.chillme apps.core` 與 `uv run python manage.py check`，修正本變更造成的失敗。
- [x] 3.2 以已驗證的 Resend 寄件網域進行人工驗收：註冊測試帳號並檢查收件匣中的邀請函 HTML／純文字備援、未驗證登入阻擋、有效連結驗證、無效連結提示與重寄信；記錄結果於實作交接或 PR 說明。

## 4. 信封邀請函互動

- [x] 4.1 在驗證 email 中呈現相容 Gmail 的信封邀請卡，並在驗證目的頁提供 CSS 開封動畫與不偏好動畫時的靜態備援；以模板渲染測試與瀏覽器人工檢查驗證按鈕和確認連結仍可使用。


## 5. 已取消的舊方向

- 先前的「停用帳號信箱驗證」已取消；以第 6 組的保留驗證信方案取代。

## 6. 最終信件分工

- [x] 6.1 保留帳號驗證連結但讓驗證信只提供簡單繁體中文文字，並將活動報名成功通知改為活潑的信封邀請函 HTML 與純文字備援；以 mock Resend payload 驗證兩類信件內容與收件者。



## 7. 寄件收件者完整性

- [x] 7.1 讓共用 Resend EmailBackend 保留 Django EmailMessage 的 CC 與 BCC 收件者，避免交易信副本遺失；以 mock Resend payload 測試驗證 	o、cc、cc 都正確傳送。

