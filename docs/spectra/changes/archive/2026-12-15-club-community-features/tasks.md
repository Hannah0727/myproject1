## 1. 俱樂部社群

- [x] 1.1 Membership-gated club space SHALL restrict club content and club event registration to approved members and leaders; verify with authorization tests and Django system checks.
- [x] 1.2 Leader reviews joining requests SHALL transition pending members to approved or rejected; verify the approval flow manually.

## 2. 月結獎牌

- [x] 2.1 Monthly podium snapshots SHALL persist previous-month gold, silver, and bronze results; verify the scheduled task and unique award constraint.
- [x] 2.2 Monthly podium awards SHALL create at most three ranked awards per club and month; verify migration and task behavior.

## 3. 個人檔案

- [x] 3.1 Profile community summary SHALL render active clubs and persisted awards; verify profile rendering manually.

## 4. 驗證與月結防呆

- [x] 4.1 Monthly podium awards SHALL remain capped at three persisted ranks for each club and month when the finalization task is run repeatedly; verify with a focused task test that re-runs finalization after ranking data changes.
- [x] 4.2 Membership-gated club space, Leader reviews joining requests, Club-only event access, Monthly podium awards, and Profile community summary SHALL have Django tests covering their specified authorization, approval, snapshot, and rendered-profile scenarios; verify with `uv run python manage.py test`.
