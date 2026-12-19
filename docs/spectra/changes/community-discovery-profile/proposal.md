## Why

揪命啊已具備活動、俱樂部與個人資料的基礎，但使用者需要更容易探索活動、保存有興趣的活動，以及在個人中心回顧自己的參與狀態。俱樂部也需要把近期活動與排行放在同一個可展示的社群頁面。

## What Changes

- 新增活動探索條件：地區群組、國外／線上、興趣標籤、最新／即將開始／熱門排序、每頁十筆與已結束活動檢視。
- 新增通知中心、活動照片回憶，以及可公開展示的 demo 活動資料。
- 擴充俱樂部頁，呈現成員、待審核、近期活動、公告、相簿與月排行。
- 擴充個人中心與個人檔案，支援興趣、活動紀錄、參加次數與收藏活動。
- 新增活動收藏／取消收藏行為。

## Capabilities

### New Capabilities

- `activity-discovery`: 使用者可依地區、興趣與排序探索目前或已結束的活動。
- `event-favorites-and-profile`: 使用者可收藏活動並在個人中心管理興趣、收藏與活動紀錄。
- `club-community-hub`: 俱樂部會員可看到社群摘要、近期活動、月排行與既有互動內容。

### Modified Capabilities

- None.

## Impact

- Affected code: `apps/chillme/models.py`, `apps/chillme/views.py`, `apps/chillme/urls.py`, `apps/chillme/templates/chillme/`, `apps/chillme/static/chillme/js/event-list.js`, `apps/chillme/tests.py`, `apps/chillme/management/commands/seed_demo_events.py`.
- Affected data: 活動地區欄位、通知、活動照片與活動收藏資料表及 demo 資料。
