## Context

先前此變更已完成公開活動月曆與外部行事曆匯出，但使用者已明確改為需要「我的揪團」中的私人行程檢視。DashboardView 已提供目前使用者擁有與已報名的 Event 查詢；Event 保有開始時間與所屬使用者關係，可用於建立個人月曆，無需調整資料模型。

## Goals / Non-Goals

**Goals:**

- 已登入者可在「我的揪團」看見月曆及其發起、已報名活動。
- 月曆僅顯示有時間且與目前使用者相關的活動，並可切換月份。
- 不再提供容易誤解為公開探索的月曆入口。

**Non-Goals:**

- 不顯示其他使用者的活動，也不改變報名或主辦規則。
- 不建立提醒、訂閱、外部日曆同步、Google OAuth 或 `.ics` 匯出。
- 不修改 Event 模型或新增個人行程資料表。

## Decisions

### Use server-rendered month navigation

**Supersedes**: add-event-calendar / Use server-rendered month navigation

月曆保留在 DashboardView 的 server-rendered 頁面，以 `year` 和 `month` query parameters 切換。月份資料由「使用者是 owner 或 Registration.user」的條件限制，並使用 `distinct()` 避免使用者同時主辦與報名時重複。替代方案是建立新公開路由；不採用，因為它違反個人行程的需求。

### Show calendar inside my groups

「我的揪團」是登入者行程的唯一入口。月曆顯示在既有清單前，使使用者點擊「我的揪團」後立即看見自己的排程；每個條目連至既有活動詳情。替代方案是另開私人的行事曆頁；不採用，因為會讓使用者在個人中心與行事曆之間多走一步。

### Remove external calendar export

**Supersedes**: add-event-calendar / Export a standards-based iCalendar file

**Supersedes**: add-event-calendar / Pre-fill Google Calendar without account integration

移除公開 `.ics` 和 Google template 行動與其導覽。這些功能不是使用者所要的個人揪團行事曆，且保留會擴大範圍與造成預期混淆。

## Implementation Contract

**Behavior:** 已登入者前往 `chillme:dashboard` 時，頁面 SHALL 顯示 Sunday-first 月曆與「我發起的活動」和「我已報名的活動」清單。月曆 SHALL 僅顯示 `event_at` 落在選定 Asia/Taipei 月份且使用者是 owner 或報名者的 Event；同一活動即使同時符合兩種關係也只能顯示一次。每個月曆活動 SHALL 連至 `chillme:event-detail`。

**Navigation and access:** `year`、`month` 無效時 SHALL 顯示本地當月，且前後月連結 SHALL 保持個人 Dashboard 路由。匿名者前往 Dashboard SHALL 依 LoginRequiredMixin 轉至登入頁。公開 `chillme:event-calendar`、`.ics` 匯出路由、導覽連結與詳情頁外部行事曆操作 SHALL 不存在。

**Failure and fallback:** 沒有個人已排定活動的月份 SHALL 顯示空月曆而非錯誤。沒有活動時間的個人活動 SHALL 不顯示在月曆。

**Acceptance criteria:** Django tests SHALL 驗證 owner、registered、跨月、無時間和同時 owner/registered 的可見性；驗證匿名重導與前後月連結；驗證公開月曆與匯出路由不再可解析，且詳情頁無外部日曆操作。執行 `uv run python manage.py test apps.chillme`。

**Scope boundaries:** 範圍僅含 Dashboard 個人月曆、其查詢與導覽。範圍不含公開活動月曆、外部日曆、提醒、同步、資料模型和報名規則。

## Risks / Trade-offs

- [使用者同時主辦與報名會產生重複月曆項目] → 查詢使用 `distinct()`，並以測試覆蓋。
- [月曆頁面資料量隨使用者活動增加] → 只查詢選定月份與必要關聯，避免載入所有歷史活動。

## Private entries amendment

A `PersonalScheduleEntry` model will hold an owner, title, scheduled time, optional note, and timestamps. Dashboard queries will merge the current user's scheduled group events and private entries by local calendar date. Private entries receive create, edit, and delete POST/GET flows guarded by owner filtering; group Event records remain read-only through this feature. The dashboard header will omit the two homepage-anchor links, and the calendar card will use `我的行事曆` as a separate section label with the month centered alone.
