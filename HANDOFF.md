# SwedPos Cloud: session handoff

Paste everything below the line into a new Claude Code chat to continue with full context. Keep it up to date when the project state changes.

Last updated: 2026-12-05 · `main` (deployed); branch `feature/money-flows` waiting for deploy

---

I'm continuing work on **SwedPos Cloud**, the owner website for my restaurant POS **SwedPos** (the desktop app lives in `C:\Users\odijo\Desktop\swedpos_restaurants`, separate repo). Stack: **Django 5.2 + PostgreSQL**, Python 3.12, hosted on my **Django Europe** plan. Read this whole message first, then `docs/PROJECT_MAP.md`.

### Hard rules
1. **Every Django command runs as** `PYTHONUTF8=1 ./.venv/Scripts/python.exe manage.py <cmd>` (Windows cp1252 crashes on Cyrillic otherwise). VS Code tasks already do this.
2. **I run the dev server myself** in VS Code at `127.0.0.1:8100` (F5 or `python manage.py runserver`). Check port 8100 before starting one; stop yours when done.
3. **Never modify my other projects** `erp_wms`, `homnet`, `ind_ref_pro` (reading for reference is fine; this project is set up like `erp_wms`: settings split, `.env`, gunicorn init script, WhiteNoise).
4. **Passwords/tokens:** never ask me to paste database passwords, GitHub tokens or account files in chat; do not open `djangoeurope_account.txt` or the `*_gittoken.txt` files on my Desktop.
5. **Numbers must equal the restaurant's.** `apps/analytics/services.py` is a port of the desktop's `AnalyticsService.cs`; `apps/analytics/tests/test_golden.py` compares every page with the desktop's own output. When the desktop's analytics or `CloudSync.cs` change: regenerate the fixtures with `tools/CloudFixtures` (desktop repo), copy them here, run tests. Rounding is C#'s (halves to even).
6. **Texts** come from the desktop's `Loc.cs` (`tools/make_texts.py`, then `tools/compile_messages.py`; `.mo` files are committed, the server has no gettext). Do not edit `django.po` by hand.
7. **Sync keys** are shown once and stored only as a SHA-256 hash; PINs never reach this site. HTTPS only in production.
8. **Design:** same as the desktop: graphite and brass, sharp corners, flat, phone-friendly. Check pages in a browser (screenshots) before showing.
9. Git: small commits on `main` are fine for docs; features on a branch; commit trailer `Co-Authored-By: Claude <model> <noreply@anthropic.com>`.

### State
Login with phone + password (owners/managers; SwedPos staff = superusers in `/admin/`), restaurants with sync keys, `/api/sync` receiver (idempotent), 10 report pages (overview, sales, payments, waiters, payroll, tables, dishes/ABC, customers, control, stock) with SVG charts, sortable tables, waiter drill-down, Excel export, UZ/RU, no demo content, Django Europe deploy guide. 22 tests (`apps/restaurants/tests/test_admin_flow.py` walks the new-restaurant steps).
**Live** at `https://swedpos.django.group` since 2026-11-14 (server `fastfreezing@s20.wservices.ch`: code `~/swedpos`, venv `~/venv_swedpos`, port 63503, start/stop `~/init/swedpos`, secrets `~/swedpos/.env`). Update: `deploy/DJANGOEUROPE_SETUP.md` step 12.
**Branches (2026-11-17):** one owner login can have several restaurants (`Restaurant.users`, `Restaurant.address`): the page shows a **Filial** switcher (`details.branches` in `templates/reports/page.html`, links built by `_branches` in `apps/reports/views.py` keep the period and drop hall/waiter; the last branch is remembered in the session). Add a branch in `/admin/` exactly like the first restaurant, same owner, own key. 27 tests.
**Backups (2026-11-17):** `apps/backups`: /admin/ > Backups > Database backup = frequency (off/daily/weekly/monthly/yearly, default weekly), how many to keep (default 8), **Back up now**, list + download. A daily cron (`manage.py backup_db --if-due`) makes the backup only when due; pg_dump to `~/backups`. 39 tests. Cron line is in the deploy guide, step 13.
Restaurants on the site: the owner's test PC (rename to "TEST - Zafar PC"); the real Maroqand is created at the restaurant (desktop repo `SwedPos_USB` guide, section 11). Never paste old terminal output back into the SSH window: it re-runs the commands (it emptied `.env` once).

**Purchases and warehouses (2026-11-23, branch `feature/desktop-1.4.14-sync`, not deployed):** the stock page now also shows purchases of the period (tile), value by warehouse, purchases by supplier and by item, and how many dishes have no tech card (`Analytics.purchases` = port of the desktop's `ReportService.PurchasesAsync`; `builder.py` `stock`). New synced data: warehouses, suppliers, stock balances (reference, sent whole), arrivals with lines (`Receipts`, only posted/cancelled, sent again when cancelled), `StockMovement.warehouse_sid/receipt_sid`, `Dish.is_combo`, `Ingredient.is_active/kind`; hidden items are not listed. Migration `sync/0002`: **run `migrate` when deploying**. Golden fixtures regenerated (they now include `purchases`). Needs desktop 1.4.15+ to send arrivals. 40 tests.

**Debt, deposits, refunds (2026-12-05, not deployed):** branch `feature/debt-payments` adds payment methods Debt (4) and Deposit (5) (migrations `sync/0003`, `0004`); branch `feature/money-flows` (built on it) adds the money besides the bills: models `Refund`, `DebtRepayment`, `BookingMoney`, `StockMovementType.REFUND`, order counters `reopen_count` / `payment_edit_count` / `bill_cancel_count` / `reopen_note` (migration `sync/0005`); the analytics port has refunds and net sales on the overview, a refunds column in the sales tables, the "money besides the bills" block on payments, refunds and edited paid orders on control, profit = sales − refunds − (cost − cost returned to stock) + kept booking deposits (only without a hall/waiter/type filter, like the desktop 1.4.39), and the shift "expected cash" now counts debt repaid in cash, cash refunds and cash deposits exactly like the desktop's shift report. Needs desktop **1.4.38+** to send refunds/repayments/booking money. Golden fixtures regenerated (the week now has refunds, a debt, a banquet deposit and a reopened order). **Deploy `feature/money-flows` (it contains `feature/debt-payments`) and run `migrate` before restaurants use debt or bookings.** 40 tests.

**Service charge (2026-12-22, branch `feature/service-charge`, not deployed):** orders carry `service_percent` (migration `sync/0006`); the analytics port adds `service_of` (halves away from zero) to `OrderFact.total` and to the shift "sales"; golden week revenue is now 1 910 750 (33 orders). Needs desktop **1.4.40+** to send the percent; **deploy and run `migrate` before a restaurant uses a service charge**. 40 tests.

### Next
1. Set the daily check in the panel Cron (step 13), then Back up now once. Connect the real Maroqand restaurant at the opening.
2. Admin page for restaurants/accounts instead of Django admin; password reset (SMS via Eskiz.uz).
3. Version 2: change settings online (menu prices, waiter percent) through a command queue the desktop pulls.
4. Owner mobile view/notifications (shift closed), multi-restaurant comparison.
