## Why

首頁已從原始規劃演變為視覺導覽與功能展示頁，但 Spectra 文件仍描述舊的搜尋導向版本，導致已實作的內容沒有可追蹤紀錄。

## What Changes

- 首頁以淺藍、粉色與動態 CSS 情境呈現揪團價值。
- 呈現行事曆、俱樂部、通知與活動回憶等功能摘要。
- 以三步引導與模擬操作畫面說明使用流程。
- 保留興趣標籤入口與最新活動卡片，使用既有 Django 資料和路由。

## Capabilities

### New Capabilities

- `homepage-product-story`: 首頁以響應式、可讀的方式介紹產品流程與既有功能入口。

### Modified Capabilities

- `homepage-discovery`: 首頁從以搜尋與主要探索按鈕為核心的規格，調整為功能導覽和興趣入口。

## Impact

- Affected code: `apps/core/templates/core/home.html`, `apps/core/static/myproject1/css/site.css`, `apps/core/templates/core/includes/navbar.html`, `apps/core/tests.py`.
