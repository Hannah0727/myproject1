## Context

首頁目前使用 Django 模板輸出興趣、最新活動與登入狀態。此變更以原生 CSS 動畫和模板結構完成，不增加圖片依賴或新的後端 API。

## Goals / Non-Goals

**Goals:**

- 讓第一次進站的訪客快速理解揪團、俱樂部、通知、回憶與個人中心。
- 在窄螢幕與桌面都保有可讀的內容和既有導覽入口。

**Non-Goals:**

- 不在首頁重建活動列表、報名、收藏或俱樂部後端流程。
- 不使用外部真人照片或新增影像服務。

## Decisions

### Use CSS animated group scenes

以 SVG 人物、卡片與 CSS 動畫取代單張宣傳圖片，讓首頁表達揪團過程且不依賴外部素材。

### Explain product functions before navigation

首頁先以功能卡、三步說明與模擬操作畫面建立理解，再交由既有導覽列進入活動、俱樂部和帳號流程。

### Reuse live template data for interests and latest activities

興趣標籤與最新活動使用既有 view context，避免宣稱靜態範例是即時資料。

## Implementation Contract

首頁 SHALL 顯示動態揪團情境、功能摘要、三步流程、操作示意、興趣標籤與最新活動。當 CSS 動畫未執行時，文字內容與既有連結仍可使用。首頁 SHALL 不新增資料模型或修改活動權限。

以 `apps.core` Django 測試和桌面／窄螢幕手動檢查驗證。

## Risks / Trade-offs

- [動畫造成閱讀干擾] → 使用短循環與靜態可讀文案，並保留純 HTML 內容。
- [首頁內容過多] → 以不同背景區塊與明確標題拆分功能說明。
