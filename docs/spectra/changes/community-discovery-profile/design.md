## Context

這是對既有 Django 專案的回溯整理：功能已在測試站上運行，現在把活動探索、社群與個人資料的可觀察行為記錄為可驗證變更。系統以 Django ORM、模板與少量前端 JavaScript 實作。

## Goals / Non-Goals

**Goals:**

- 讓活動探索條件在 API、網址與畫面間一致。
- 將收藏、興趣及活動紀錄集中至個人資料流程。
- 將俱樂部呈現為具有活動、排行與互動內容的會員頁面。

**Non-Goals:**

- 不新增付款、即時聊天推播、推薦演算法或地圖服務。
- 不變更既有帳號登入或公開／俱樂部專屬活動權限。

## Decisions

### Use persisted event metadata and user-event relations

活動地區、照片、通知與收藏以 Django 關聯模型保存，避免將個人狀態放在瀏覽器。收藏使用使用者與活動的唯一關係，以避免同一活動重複收藏。

### Keep discovery filters in query parameters

地區、興趣、排序與過去活動狀態由列表 API 讀取，前端同步至 URL，因此重新整理、分享連結與上一頁／下一頁仍保留條件。

### Keep club interactions behind membership authorization

俱樂部專屬活動、貼文、訊息與照片仍依現有會員資格限制；俱樂部頁只整理呈現，不擴大非會員可存取資料。

## Implementation Contract

**Behavior:** 使用者可在活動列表依地區、興趣與排序找活動，並獨立檢視已結束活動。登入使用者可收藏或取消收藏活動，在個人頁設定興趣並檢視收藏與活動紀錄。會員可在俱樂部頁看到成員、近期活動、排行榜、公告、訊息與相簿。

**Data shape:** `Event` 保存地區型別、縣市與行政區；`EventFavorite` 對 `(user, event)` 唯一；`Notification` 與 `EventPhoto` 關聯使用者和活動。

**Failure modes:** 不符合地區條件會顯示空結果；台灣活動的無效縣市會拒絕建立；非會員不能存取或報名俱樂部專屬活動；非授權者不能上傳活動照片。

**Acceptance criteria:** Django 測試通過；公開測試站的活動列表、個人中心、活動收藏與俱樂部頁可手動驗證。

**Scope boundaries:** 包含既有活動、俱樂部與個人資料頁的行為及資料庫 migration；不包含新外部服務或改變部署架構。

## Risks / Trade-offs

- [列表快取忽略篩選條件] → 快取鍵納入篩選、排序、頁數和使用者範圍。
- [使用者輸入台灣縣市名稱不一致] → 後端正規化常見別名並拒絕未知縣市。
- [Demo 資料被誤認為真實資料] → 使用 `DEMO` 代碼建立可重複執行的展示資料。
