## 已取代的已完成工作

原本的公開月曆與外部行事曆工作已完成並保留紀錄；以下新任務會將其替換為使用者指定的 Dashboard 個人行事曆。

## 1. 月曆探索

- [x] 1.1 依「Use server-rendered month navigation」決策實作「Visitors can browse scheduled events by month」：公開月曆以 Sunday-first 網格呈現指定 Asia/Taipei 年月內有 `event_at` 的活動、事件連至詳情、並提供相鄰月份連結；以 Django 測試確認活動出現在正確日期、跨月活動不會出現、無時間活動不會出現，以及手動確認上下月導覽。
- [x] 1.2 在主要導覽加入活動行事曆入口，使訪客可從所有既有頁面到達月曆；以手動瀏覽確認連結導向 `chillme:event-calendar`。

## 2. 外部行事曆匯出

- [x] 2.1 依「Export a standards-based iCalendar file」決策實作「Visitors can export a scheduled event as iCalendar」：已排定活動的 `.ics` 路由回傳具穩定 UID、UTC DTSTART/DTEND（兩小時）、名稱、地點、說明和 `text/calendar; charset=utf-8` 附件；未排定活動回傳 HTTP 400；以 Django 測試檢查回應類型、VEVENT 欄位與錯誤狀態。
- [x] 2.2 依「Pre-fill Google Calendar without account integration」決策實作「Scheduled event details offer external calendar actions」：活動詳情僅在有時間時顯示包含名稱、當地開始與兩小時結束、地點、說明的 Google Calendar 預填連結，以及 `.ics` 下載連結；以模板回應測試與瀏覽器手動確認有時間及無時間兩種狀態。

## 3. 整合驗證

- [x] 3.1 執行 `uv run python manage.py test apps.chillme`，確認月曆、匯出與既有活動流程共同通過；執行 `spectra validate add-event-calendar`，確認提案產物可用於後續實作。

## 4. 個人揪團行事曆

- [x] 4.1 [after: 3.1] 依「Use server-rendered month navigation」與「Show calendar inside my groups」決策實作「Authenticated users can view their group schedule in the dashboard」：DashboardView 以選定年月查詢 owner 或 registrant 的已排定活動、去除重複、建立 Sunday-first 月曆資料，並在「我的揪團」清單前顯示可點進詳情的個人活動；以 Django 測試驗證 owner、registered、無關活動、無時間活動、跨月和重複關係。
- [x] 4.2 [after: 4.1] 實作「Dashboard calendar supports private month navigation」：Dashboard 的相鄰月份連結保留 Dashboard 路由，無效年月回到本地當月，匿名使用者仍由 LoginRequiredMixin 導向登入；以 Django 測試驗證月份切換、無效參數與匿名重導。
- [x] 4.3 [after: 4.2] 依「Remove external calendar export」決策實作「Personal calendar replaces public and external calendar actions」：移除公開月曆路由與導覽、`.ics` 匯出、詳情頁 Google/.ics 操作及不再需要的模板；以 Django 測試驗證舊路由不解析，且詳情頁不顯示外部行事曆操作。
- [x] 4.4 [after: 4.3] 執行 `uv run python manage.py test apps.chillme`、`spectra analyze add-event-calendar --json` 與 `spectra validate add-event-calendar`，確認個人月曆與既有揪團流程共同通過。

## 5. 私人安排與版面調整

- [x] 5.1 [after: 4.4] 實作「Users can manage private calendar entries」：建立私人安排資料模型與 migration，讓登入者擁有標題、時間與可選備註的個人行程；以 migration 與模型測試驗證資料持久化及 owner 關聯。
- [x] 5.2 [after: 5.1] 在 Dashboard 提供新增、編輯、刪除私人安排的受保護流程，並將其與使用者的揪團活動共同顯示在所選月份；以 Django 測試驗證 CRUD、跨使用者拒絕及月曆顯示。
- [x] 5.3 [after: 5.2] 實作「Dashboard navigation and calendar heading are simplified」：移除主要導覽的「怎麼開始／探索類別」，並把「我的行事曆」移為月曆外的獨立標題、月份列只保留月份與切換；以模板測試與手動檢視確認。
- [x] 5.4 [after: 5.3] 執行 `uv run python manage.py test apps.chillme`、`spectra analyze add-event-calendar --json` 與 `spectra validate add-event-calendar`。


## 6. 檢閱修正

- [x] 6.1 修正私人安排編輯表單的 `datetime-local` 預填格式，確保已存時間以 `YYYY-MM-DDTHH:MM` 顯示；以模板回應測試驗證格式。
- [x] 6.2 補上私人安排新增、編輯、刪除與跨使用者存取拒絕測試；執行 `uv run python manage.py test apps.chillme` 驗證。
