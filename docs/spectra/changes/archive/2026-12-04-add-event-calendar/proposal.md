## Why

使用者要在「我的揪團」內按日期掌握自己的安排，而不是查看所有人的公開活動。行事曆必須只呈現使用者發起或已報名的活動，讓它成為個人行程入口。

## What Changes

- **BREAKING** 將月曆從公開 `chillme:event-calendar` 改為登入後在「我的揪團」頁面顯示的個人月曆。
- 月曆只顯示目前使用者發起或已報名、且具有活動時間的活動；活動可連至詳情。
- **BREAKING** 移除公開月曆導航、Google Calendar 預填與 `.ics` 匯出，聚焦個人揪團行程。
- 保留月份切換與相鄰月份導航，但它們只查詢目前使用者自己的活動。

## Capabilities

### New Capabilities

- `event-calendar`: 讓登入者在「我的揪團」中按月份查看自己發起與已報名的活動。

### Modified Capabilities

- 無。

## Impact

- 修改 `apps/chillme/views.py`、`apps/chillme/urls.py`、`apps/chillme/templates/chillme/dashboard.html` 與 `apps/core/templates/core/includes/navbar.html`。
- 移除不再需要的公開月曆模板、詳情頁外部行事曆操作與匯出路由。
- 更新 `apps/chillme/tests.py`；不新增資料表、第三方套件或外部帳號授權。

## Private-entry amendment

Personal calendars also need user-owned private entries for non-group plans. The dashboard will provide controls to create, edit, and delete only the current user's private entries, and the navigation/calendar heading will be simplified as requested.
