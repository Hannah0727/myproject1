## 1. 資料與取消紀錄

- [x] 1.1 實作「保留報名生命週期而非刪除取消紀錄」與 `Cancellations retain an auditable participation record`：為 `Registration` 和必要的信用紀錄建立狀態、取消時間、出席與一次性評價關聯，將取消改為可保留且不占名額的狀態轉換；以遷移測試及 `python manage.py test apps.chillme` 驗證既有有效報名維持可用、取消後名額釋出且不能重複建立報名。
- [x] 1.2 [after: 1.1] 將活動詳情的報名數、滿額判定與取消者顯示改為只採計有效報名，使取消者無法進入後續信用流程；以活動詳情與名額邊界的 view 測試驗證。

## 2. 出席與互評流程

- [x] 2.1 [after: 1.1] 實作「以主辦對參加者的出席確認作為出席事實」與 `Organizers confirm participant attendance after the event begins`：主辦僅能在活動開始後七天內對有效、已登入報名者寫入已出席或未出席結果；以時間、角色、取消報名與 no-show 的 Django view 測試驗證拒絕與成功路徑。
- [x] 2.2 [after: 2.1] 實作「使用角色限定的結構化互評與七天揭露期限」與 `Eligible event counterparts exchange one structured evaluation`：提供主辦與已出席參加者各一次的二元欄位提交，並用資料庫限制及 view 驗證阻止未授權、過期、no-show 和覆寫提交；以相對方向各一筆、第二次提交失敗的測試驗證。
- [x] 2.3 [after: 2.2] 實作 `Counterpart evaluations remain private until the reveal condition`：活動詳情在雙方完成前只呈現狀態、到期或雙方提交後才向對方揭露內容，評價者仍可檢視自己的提交；以時間凍結的 view 測試驗證單方、雙方與期限屆滿情境。
- [x] 2.4 [after: 2.3] 在活動詳情呈現主辦的出席確認與雙方互評操作、期限與已提交／等待揭露狀態，確保不符合資格的使用者看不到可執行操作；以已登入主辦、已出席者、no-show、取消者與訪客的模板／view 測試及手動瀏覽驗證。

## 3. 公開信用摘要

- [x] 3.1 [after: 1.1] 實作「公開呈現可解釋的摘要而不是「放鳥率」標籤」與 `Public activity credit summary uses explainable bounded metrics`：建立可重用的摘要查詢，依規格計算完成參與數、出席率、近 90 天取消率與已開始的歷史開團數，將零分母顯示為無足夠資料；以固定時間的單元測試驗證 24 小時與 90 天邊界、no-show、及時取消及空資料。
- [x] 3.2 [after: 3.1] 在活動詳情的使用者身分連結提供公開活動信用摘要，並展示每個數字的採計定義而不顯示單筆評價；以 view／模板測試與手動驗證確認他人可讀、數字與無資料文字正確。

## 4. 完整驗證

- [x] 4.1 [after: 2.4, 3.2] 執行 `python manage.py test apps.chillme`，確認取消留存、出席確認、互評揭露與公開摘要在既有活動、報名與行事曆功能下均通過；修正本變更造成的回歸失敗。

## 5. 驗證修正

- [x] 5.1 [after: 4.1] 修正已更名為「我要報名」的活動詳情測試，並補上活動信用的跨路徑驗證：非主辦、期限外與已取消報名不能確認出席；no-show 不能互評；重複互評不覆寫既有資料；信用摘要在零分母、24 小時及 90 天邊界均符合定義。以 `uv run python manage.py test apps.chillme` 與 `uv run python manage.py check` 驗證全數通過。

## 6. Review 修正

- [x] 6.1 [after: 5.1] 修正報名與信用流程的 review 發現：主辦核准報名時以交易鎖定名額避免超收；待審核報名可取消且不再顯示不適用的出席／互評操作；通知寄送失敗會寫入紀錄並在當次流程顯示可理解提示。以 Django view/template 測試覆蓋名額滿時的核准、待審核取消、郵件失敗提示與待審核者按鈕可見性，並執行 `uv run python manage.py test apps.chillme`。

## 7. 活動人數一致性

- [x] 7.1 [after: 6.1] 將活動列表 API 與個人中心的「目前報名人數」統一為只採計 `active` 正式參加者，排除待審核、已取消、已出席與未出席紀錄；以列表資料與個人中心 view 測試驗證各狀態不會造成數字不一致，並執行 `uv run python manage.py test apps.chillme`。
