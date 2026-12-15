## 1. 活動探索與展示資料

- [x] 1.1 完成 `Filter activities by area and type`，讓地區、國外與線上條件正確篩選活動；以 EventListDataViewTests 與公開站篩選驗證。
- [x] 1.2 完成 `Filter and order activities by interest` 與 `Separate ended activities`，讓標籤、排序、十筆分頁與過去活動獨立運作；以 EventListDataViewTests 驗證。
- [x] 1.3 依 `Keep discovery filters in query parameters` 建立可重複的 demo 活動資料；以 seed_demo_events 與公開站清單驗證。

## 2. 收藏與個人資料

- [x] 2.1 依 `Use persisted event metadata and user-event relations` 建立 EventFavorite 唯一關聯及 migration；以 migrate 與模型限制驗證。
- [x] 2.2 完成 `Favorite an activity` 與 `Manage interests and activity history`，讓收藏、興趣、活動紀錄與參加數顯示在個人頁；以 Django 測試與手動流程驗證。

## 3. 通知、回憶與俱樂部

- [x] 3.1 建立報名通知與活動照片回憶，並驗證授權者可上傳、非授權者遭拒絕；以 apps.chillme 測試驗證。
- [x] 3.2 完成 `Present club community summary`，會員看到近期活動、排行、公告、訊息、相簿與審核摘要；以會員俱樂部頁手動檢查驗證。
- [x] 3.3 完成 `Protect member-only club content` 與 `Keep club interactions behind membership authorization`，避免非會員存取俱樂部專屬活動與互動；以 Django 測試驗證。

## 4. 整體驗證

- [x] 4.1 執行完整 Django 測試與 production Compose 健康檢查；以 `uv run python manage.py test` 與 docker compose config/ps 輸出驗證。
