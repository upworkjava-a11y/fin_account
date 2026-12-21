# TZ — FinAccount HR 6: finish the payroll module (templates, calendar, access, Excel, dashboard, tests)

Status: DRAFT for owner review. Nothing in this TZ is implemented yet.
Based on: `prompts/hr6_payroll_audit.md` (read it first — finding IDs F01–F22 and N1–N4 are used below), the spec `prompts/hr5_payroll_fixes_tz.md`, and the 15 screenshots in `hr5_tz_images/maosh_image1..15.png`.
Relation to hr5: **hr5 stays the specification of columns, formulas and Excel/dashboard behaviour. This file lists only what is still wrong or missing in the code and changes two hr5 decisions (calendar, access).** Where this file and hr5 disagree, this file wins (list in §0.2).
Copy everything below the first `---` into an agent chat after the open questions in §9 are answered (or accept the stated defaults).

---

You are a senior Django developer in the existing FinAccount.uz repository (Django 5.2, templates, SQLite, HR module, payroll in `hr/payroll*.py`, `templates/hr/payroll/`). A previous run rewrote the payroll **backend** for hr5 but left the **templates** untouched, so the payroll pages, the archive page and the dashboard currently crash. Finish the job. Do not rebuild what already works (see §1).

SOURCE OF TRUTH (in this order):
1. Screenshots `hr5_tz_images/maosh_image1..15.png` (crops in `hr5_tz_images/crops/`).
2. `prompts/hr5_payroll_fixes_tz.md` §3 (columns), §4 (Excel/archive), §5 (dashboard), §6 (formulas).
3. This TZ.
4. Existing code. The calc layer in `hr/payroll_calc.py` is the single source of numbers; templates and Excel never calculate.

UI language: Uzbek Latin labels as in the screenshots; UZ | RU | EN switching must work (§WP9). Money: `Decimal`, 2 decimals, `ROUND_HALF_UP`. No live my.mehnat.uz / my.soliq.uz / bank APIs.

Hard rules while working:
- Never write to `db.sqlite3` from scripts or tests (Django test DB only).
- Do not commit scratch files. Do not push or deploy; the owner does that.
- After each work package run `python manage.py check` and `python manage.py test hr`.

============================================================
0. READ FIRST
============================================================

### 0.1 Current state in one paragraph
Backend (calc, views, forms, Excel, archive, dashboard calc, migration 0006) is mostly done and numerically right (hr6 audit §3). Frontend is not: 11 of 12 section templates are the old HR 3 screens, the month strip crashes every payroll page (F01), the archive template points to removed URLs (F03), the dashboard templates do not exist (F04). Two tests fail because of F01.

### 0.2 Decisions in hr5 that this TZ changes
| hr5 | Now |
|---|---|
| §3.3 / §7 M1: "Dec 2026 → 5-day 22, 6-day 26; 31-Dec is the extra rest day" | **5-day 22, 6-day 25.** Use a real production calendar (WP3). 31 Dec is *not* a rule for every December. |
| §5.5 "only roles allowed to see payroll" (roles do not exist in the app) | Concrete rule in WP8 (guest / registered / admin). |
| §10 separate line models | JSON lines in `PayrollRow.values` are **accepted** (F21) provided they are validated and versioned (WP4-d); owner may veto in §9 Q5. |
| §0.3 / M18 and others | unchanged. |

============================================================
1. DO NOT REDO (already verified correct)
============================================================
`avg_daily = avg_monthly / 25.3`; Tabel formulas; leave / VML / trip formulas; ustama and mukofot = base × Σ%; JShDS 12 % with INPS 0,1 % informational (not subtracted) and YAIT employer-side; ushlanma base = net after JShDS; net / balance / debt carry-over; JShDS YTD; Excel workbook builder and importer core; archive builder; dashboard KPI/series calc; the 4 tabs; the "Tabel" label. Only touch these to fix the defects listed below.

============================================================
WORK PACKAGES (do in this order)
============================================================

## WP0 — Stabilise (F01, F05, F20)  — first, small, mandatory
1. `templates/hr/payroll/_chrome.html`: loop over 3-tuples `{% for m, name, status in months %}` and render the status class (`ms-approved`, `ms-overdue`, `ms-pending`, `ms-future`). Add CSS for the 4 colours (green / red / yellow / blue) and the dark outline of the selected month in `static/css/finaccount.css`.
2. Fix `hr/tests.py::test_payroll_tab_opens_summary` and `Hr3PayrollAndArchiveTests::test_payroll_sections_and_archive_year_mode` only if they assert old behaviour; they must pass for the right reason, not by deleting asserts.
3. **Migration 0006 safety (F05):** replace the unconditional `PayrollRow.objects.all().delete()` / `EmployeeMonthSnapshot.objects.all().delete()` by a delete of **demo-looking rows only** (rows whose `values` contain the old seed fingerprints: `KV-001`, aliment `1250000`, opening debt `500000`, `paid == to_pay` with no approval) and keep everything else. Mark it `elidable`. Document in the migration docstring and in `README.md` (PythonAnywhere section): **back up `db.sqlite3` before `migrate`**.
4. Delete `hr/_qa_excel_once.py`, `hr/_qa_live_http.py`, `hr/_qa_walkthrough.py` (they write to the real DB and assert old labels). Move any check worth keeping into `hr/tests.py`. Delete dead `templates/hr/payroll.html`. Add to `.gitignore`: `hr4_tz_images/`, `hr5_tz_images/`, `hr4_*_extracted.txt`, `hr3_image_vision_notes.md`, `_extract_hr2.py`. Do not delete `core/dev_login.py` (owner's, untracked, unrelated) — leave it alone.
Done when: all payroll pages return 200 for the guest and admin sessions; `manage.py test hr` is green.

## WP1 — Rewrite the 11 section templates (F02, F18)
Contract (read `hr/payroll_views.py::_item` and `hr/payroll_forms.py` and **follow them**, do not change the parser unless a bug is found):
- `item = {id, r, snap, lines, n}`; automatic values come from `item.r.*` (the calc result), employee identity from `item.snap.*`, multi-line sections from `item.lines`.
- Input names: `e<employee_id>__<key>` and `e<employee_id>__<group>__<i>__<field>` for line groups. Add a hidden `auto_actual` where the form expects it.
- Use `{% load hr_extras %}` and the `mny`, `qty`, `pct` filters for numbers (space thousands, comma decimals).
- Grey cell = automatic, outlined input = manual; pencil icon in the header of a manual column; legend under every table; "Jami: N ta xodim".
- When the month is locked (`locked` in context) render no inputs, only values, plus the banner "Oy tasdiqlangan".

Build each section exactly as hr5 §3.x and the screenshot, with the deltas below (audit §5 has the evidence):

| Template | Must do |
|---|---|
| `summary.html` (image1/14) | Replace the 21 old columns by the 25 in hr5 §3.1: group **Oy boshiga** (Korxona qarzi, Xodim qarzi), the 9 income columns, Jami hisoblangan daromad, Daromad solig'i stavkasi (%) + summasi, INPS summasi (grey, "JShDS tarkibida"), Maoshdan ushlanmalar, **Xodim qo'liga hisoblangan maosh**, group **Oy oxiriga** (Korxona qarzi, Xodim qarzi), **To'langan summa (only manual column)**, YAIT stavkasi + summasi (visually separated, info). Buttons **Excelga eksport qilish** and **Excel faylni import qilish**. Bold "Jami" row. Bottom: "Jami: N ta xodim", **Tasdiqlash** (right), legend "Maosh statusi (oylar)" with the 4 colours. Sticky T/R + Xodim nomi. Tasdiqlash opens the modal of WP2. |
| `employee.html` (image3) | Add **Tabel raqami** (editable, uniqueness error shown), tooltips ⓘ with the code tables, "Sug'urta staji (oy)". O'rtacha oylik / kunlik are **automatic** (grey), not inputs. "Haftasiga ish kuni" disabled with "–" unless Ish turi = Vaqtbay. Show `staj_note` and the note "Ma'lumotlar tanlangan oy holatida saqlanadi". Filter label "Bo'lim:". Standard column prefix (G5). |
| `calendar.html` (image4) | Add checkbox **"Korxonada shu oyda ish bo'lmadi"** + helper text "Belgilansa, tanlangan oyda barcha xodimlarning tabeldagi ishlangan kun va soatlari 0 bo'ladi." + banner on Tabel and Maosh jami hisobi when set. Titles "5 kunlik ish haftasi" / "6 kunlik ish haftasi" with the full headers of hr5 §3.3. Legal days come from WP3 and are shown as non-editable chips with the holiday name. |
| `tabel.html` (image5) | Header group **"Vaqtbaylar uchun"**; label **"Haq to'lanmaydigan ishlamagan kunlar"** (not "Ishlanmagan (boshqa)", not "to'lanadigan"); exactly 2 manual columns; ishbay/kunlik rows show disabled "—" in the vaqtbay-only cells; pencil icons; field names per contract. |
| `leave.html` (image6) | "Qo'shimcha koeffitsiyent summasi" is **manual**; field names `priv_days`, `priv_name`, `coeff_sum`; header "Bo'lim nomi". |
| `sick.html` (image7) | **Imtiyozli toifa = dropdown** (preselected from the employee card); several sick sheets per employee per month ("+ qator"); date-picker inputs; add **"Yil boshidan jami kasallik kunlari"**; ⓘ on staj; full headers; PDF attach/download/view per line. |
| `trip.html` (image8) | **Safar kunlari automatic** (end − start + 1); several trips per employee per month; buyruq raqami and buyruq sanasi as two fields; PDF per trip; footer "Summalar so'mda." |
| `bonus.html` (image9) | Rebuild with the column set of hr5 §3.8: Haqiqatda hisoblangan oklad + O'rtacha oylik (grey); group **Ustamalar** (Ustama hisoblash tartibi dropdown, Qo'shimcha yuklatilgan ish %, Ish hajmi %, Malaka %, Noqulay sharoit (iqlim) %, Zararli / og'ir mehnat %, KPI %, Boshqa %, **Miqdori: Foizda / So'mda**); **Mukofot hisoblash tartibi** dropdown; group **Mukofotlar** (Alohida topshiriq, Yil yakuni, Chorak uchun, Bayram mukofoti, Moddiy rag'batlantirish, Mehnatdagi yutuqlar, Boshqa — all **%**, **Foizda / So'mda**); **Jami ustama va mukofot (so'm)**. Remove "Staj %". |
| `aid.html` (image10) | Add "Oldingi bo'naklar bo'yicha xodim qarzi", "Shundan: Soliqdan ozod qismi / Soliqqa tortiladigan qismi" each with the orange ⓘ "Soliq imtiyozi: tekshirish talab etiladi" until the limits table is configured; several aid lines and several bo'nak lines per employee; "Hisoblash usuli" and "Foiz yoki koeffitsiyent" disabled "—" when base = Aniq summa; footer text exactly "Soliq imtiyozi: tekshirish talab etiladi". |
| `tax.html` (image11) | Three groups with headers: **Daromad solig'i** (Jami stavka %, Imtiyoz Raqami + Stavka with **[+]**, Soliqqa tortiladigan stavka, Hisoblangan soliq), **Yagona ijtimoiy to'lov** (same block), **INPS** (Majburiy badal: Stavka 0,1 % + Summa; Ixtiyoriy badal so'm), **Jami ushlanma**. Footer: "Ijtimoiy soliq ish beruvchi hisobidan. Majburiy INPS JShDS tarkibida — qayta qo'shilmaydi." Remove the old single imtiyoz-name field and "YIT". |
| `deduct.html` (image12) | Two groups **Majburiy ushlanmalar [+]** and **Xodim arizasiga asosan ushlanmalar [+]**, each Turi (dropdown from catalogue) / Asosi (hujjat raqami va sanasi) / Foizi (%) / Summasi; `[+]` adds one more visible column set for all rows; "+ yana N ta" opens a popover listing and editing every line of that employee; **Jami ushlanma**; footer "+ tugmasi yangi ushlanmalar ustunlarini qo'shadi." **Delete the text "(keyingi iteratsiya)".** |
| `jshds.html` (image13) | Add Bo'lim nomi, YTD **Jami soliqqa tortilmaydigan** and **Shundan hisobot davrida**, group headers "Jismoniy shaxslardan olinadigan daromad solig'i" and "Soliq imtiyozlari", and the **growing imtiyoz block** (Raqami / Jami / Shundan repeated up to the max over the filtered employees; fewer → "–"). Footers: "Jami — yil boshidan; hisobot davri — tanlangan oy." and "Ma'lumotlar tegishli bo'limlardan avtomatik olinadi." Buttons: Excel shablonni yuklash + **Excelga eksport**; no import. |
Acceptance: for each section a test renders the page and asserts the header texts above, and a POST of one manual value changes the calc result on the next GET.

## WP2 — Global chrome and approval UI (F16)
- Month strip with status colours + legend (hr5 G3) on **every** section page.
- **Tasdiqlash** modal on Maosh jami hisobi: totals (jami daromad, JShDS, ushlanma, qo'lga, to'langan, qarzlar), the list of hard errors and warnings (`confirm_errors`, `confirm_totals` already in the context), a reason field for **Tasdiqlashni bekor qilish** (admin only), audit list `PayrollAudit` under the table. Disabled for future months.
- Locked month: every input disabled, import and calendar edits hidden, banner "Oy tasdiqlangan".
- "Ish bo'lmadi" banner (WP1 Kalendar).
- `position: sticky` for T/R and Xodim nomi on all wide tables; horizontal scroll container.
- ⓘ tooltip component (pure CSS/JS, no CDN) reused by Xodim ma'lumoti, VML, Moddiy yordam.
- `[+]` and "+ yana N ta" components (small vanilla JS file in `static/js/`).
Acceptance: UI test that a locked month renders no `<input>` in the table; screenshot of Maosh jami hisobi equals the layout of image1.

## WP3 — Production calendar (F06, N1)  — **new, owner must confirm §9 Q1**
Problem: `hr/payroll.py::_default_extra_days / calendar_stats` hard-codes "31 December is the extra rest day of every December" and ignores public holidays. For December 2026 this gives 5-day 22 (right by luck: the 8-Dec holiday and the worked 12-Dec Saturday cancel out) and 6-day **26 (wrong; official 25)**. Once a December row is saved without chosen days it returns **23 / 27**.
Required:
1. New model `ProductionCalendarDay(date, kind ['holiday','extra_off','moved_off','worked_weekend'], applies_to ['all','5','6'], name_uz, source)` + a data migration that seeds **2026** from Decree UP-257 of 24.12.2025 (list in Appendix A). Years without data: no automatic days, banner "Rasmiy ishlab chiqarish kalendari kiritilmagan", manual "Qo'shimcha dam olish" still works. Admin page to add next year's days.
2. `calendar_stats(year, month, week_type)`: work days = calendar days − weekly rest days that are **not** worked weekends − holidays / extra / moved days off for that week type (a day off that falls on a weekly rest day is not counted twice) − manual qo'shimcha days.
3. Remove every special case for `month == 12` and for "cal is None". A saved calendar row without chosen days must give the same result as no row.
4. Calendar screen shows legal days as chips (holiday name) that the user cannot toggle; manual days stay togglable.
5. Fix the comment in `payroll.py` and the hr5 test text: the correct expectation is below.
Acceptance (tests): Nov 2026 → 5-day **21**, 6-day **25**; Dec 2026 → 5-day **22**, 6-day **25**; Jan 2026 → 5-day **20** (31 days − 9 Sat/Sun − 1 Jan − 2 Jan; 3 Jan is a Saturday already counted) / 6-day **24** (31 − 4 Sundays − 1, 2, 3 Jan); saving a December row with no days chosen does not change the numbers; a year without data uses only weekends + manual days. The mock's 26 is "namunaviy" and is documented in the test docstring as a known source error.

## WP4 — Calc and data defects (F07, F08, F10, F11, F21)
a. **Snapshot averages (F07):** `EmployeeMonthSnapshot.avg_monthly/avg_daily` must hold the real values (12-month mean of `jami_daromad`, ÷ 25.3) computed by `payroll_calc`, refreshed whenever the month is recalculated and **frozen when the month is approved**. The Xodim ma'lumoti screen shows these as grey automatic cells.
b. **Fallback (F08):** no history → belgilangan maosh for vaqtbay **and** ishbay (use the last month's actual ishbay earnings if any, else the price × planned quantity if present, else the salary field); kunlik → rate × work days.
c. **One chain start (F10):** extract `calc.chain_start(year, month)` and use it in summary, dashboard, Excel and archive. Test: opening debts of January 2027 are identical on every screen.
d. **JSON lines (F21):** add `LINES_SCHEMA_VERSION`, a validator per group (types, required keys, Decimal strings) and a migration-safe reader that ignores unknown keys. Provide `calc.lines(row, group)` as the only reader. Keep the field name `insurance_tenure_months` but label it "Ishga kirgunga qadar sug'urta staji (oy)" everywhere (do not rename the column).
e. **Performance (F11):** `compute_series` must not walk 35 months per request. Persist a month result (closing company/employee debt, JShDS YTD) when a month is **approved**, and start the chain at the last approved month; unapproved months are recomputed from there. Cache the result per request. Add a test with 24 months of data that asserts ≤ N queries (set N from the first green run).
f. `PayrollPeriod.status` property derived from `approved`, today and the deadline setting (4 colours); `PayrollAudit` gets an FK to the period when the period row exists.

## WP5 — Excel gaps (F12)
1. Add the **Excelga eksport qilish** button on Maosh jami hisobi (calls the existing `export` action: one workbook, 12 sheets + hidden `meta`).
2. Import form: add the checkbox **"Faqat to'g'ri qatorlarni import qilish"** (`only_valid`); default off = all-or-nothing.
3. All-or-nothing really: tabel-number conflicts and any other row error found while writing must **roll back the whole transaction** unless `only_valid` is on, in which case only the failing rows are skipped and reported.
4. `import_section` must read `meta`, check `section`, `year`, `month` against the page and reject on mismatch or missing/non-numeric values (same message style as the full import).
5. The import report lists errors per sheet/row and the number of rows written.
Acceptance: round-trip test (export → change 3 manual cells in 3 sheets → import → values changed everywhere, one transaction); wrong month rejected; approved month rejected; conflicting tabel number leaves the DB unchanged.

## WP6 — Archive page (F03, F22)
- `templates/hr/payroll/archive.html`: use `hr_payroll_archive_zip` (year) and `hr_payroll_archive_month` (year, month); accordion per year as in image2: `[+]/[–]  2023   FinAccount_2023.zip  [Yillik ZIPni yuklab olish]`, expanded: 12 rows `Oy | FinAccount_2023_<Oy>.xlsx | [Yuklab olish]`.
- Subtitle from `archive_before` ("{year}-yildan oldingi davrlar"), empty state exactly **"Arxivda fayl yo'q"**.
- First data month = settings field `PayrollSettings.first_data_month` (default = earliest hire date; owner sets April 2022 if that is the real start). Months before it are not listed.
- Remove the unused `PayrollArchiveFile` model in a migration (data is only stubs).

## WP7 — Dashboard (F04, F09, F10)
1. Create `templates/hr/dashboard.html` and `templates/hr/_dashboard_body.html` from image15 and hr5 §5: title + 4 tabs, scope buttons **Korxona | Bo'linma | Bo'lim | Xodim**, filters **Yil** and **Taqqoslash** ("2024–2026" / "Faqat tanlangan yil") and **Excelga eksport qilish**, info bar "Tanlangan kesimga qarab ma'lumotlar yangilanadi.", heading "Korxona kesimida · 2026-yil", the 12 KPI cards in two rows, extra KPI row (VML nafaqa, Xizmat safari to'lovlari, Qarzlar, Jami ish beruvchi xarajati), SVG line chart "Ish haqi dinamikasi" (3 years, gaps not zeros), "Xizmat safari" panel with the 3 small KPIs and the bar chart "Safar xarajatlari taqqoslash (2024–2026)", child-unit table for Bo'linma/Bo'lim, employee table + whole-year 12-month panel for Xodim. No CDN. No "Namunaviy ma'lumotlar" text.
2. `partial=1` returns `_dashboard_body.html` only; the filters refresh the body with `fetch` (progressive: normal GET works without JS).
3. **F09:** `_year_totals` must work for an empty `months` dict (zeros for every key); empty scope shows "Ma'lumot yo'q" instead of crashing; unit-test employee scope with nobody chosen and "Faqat tasdiqlangan oylar" with nothing approved.
4. Use `calc.chain_start` (WP4-c).
5. Dashboard totals = Σ monthly Maosh jami hisobi rows (test, all four scopes; Bo'linma includes descendants, Bo'lim own employees only).
6. Access: WP8.

## WP8 — Access, demo data, settings (F13, F14, F15)
**Access (default, §9 Q2):** the app has three session kinds: guest, registered (ERI) and admin.
- Registered and admin: full read/write on payroll and dashboard.
- Guest: may open payroll screens and the dashboard **read-only on demo data only** (the product rule "guest can browse the UI"), but cannot save, import, approve, export or download archive files. Every write view calls `guest_stop`; export/download views too. A guest never sees data of a registered company.
- Add `hr/access.py::payroll_access(request)` returning `'write' | 'read' | 'none'` and use it in every payroll and dashboard view and in the Excel/archive download views. Anonymous sessions (neither guest nor ERI nor admin) → redirect to the landing page.
**Demo data (F14, hr5 G8):** `ensure_hr_seed()` must **only** run for guest sessions (demo company) and for the explicit management command, never for registered or admin sessions on the real company. Add `python manage.py seed_hr_demo [--reset]` that creates the demo departments, employees and the 4-person demo payroll of the mock-ups (one consistent person set, M7). Real months start empty.
**Settings (F15):** register `PayrollSettings` in Django admin and add a simple screen `/app/hr/payroll/settings/` (admin only) for: JShDS %, INPS %, YAIT %, divisor 25.3, VML staj → % table with boundary rule, employer days N, moddiy yordam tax-free limits per type, ushlanma type catalogues, ushlanma cap (default 50 %), approval deadline, `first_data_month`. Defaults as in hr5 §9.

## WP9 — Translations (F17)
Every string the payroll and dashboard templates, views and Excel headers show must exist in UZ, RU and EN. Preferred: move the payroll labels into `core/i18n_hr.py`/`i18n_labels.py` (`t.<key>`) and use them in templates; the existing `HR_TEXT` middleware stays only for legacy pages. Cover: 12 section labels, 4 statuses, month names, every column header, buttons, banners, errors, tooltips, legend, dashboard labels. Test: render each payroll page with `?lang=ru` and `?lang=en` and assert that none of a list of ~40 Uzbek marker strings ("Xodim nomi", "Jami hisoblangan daromad", "Tasdiqlash", "Yuklab olish", …) is present.

## WP10 — Tests (F19)  — the 14 groups of hr5 §11 + the new rules
Add to `hr/tests.py` (or `hr/tests_payroll.py`):
1. Calendar (WP3 numbers: Nov 21/25, Dec 22/25, Jan, no-data year, "ish bo'lmadi" zero + restore).
2. Averages ÷ 25.3 (57 509,88 etc.), 12-month mean, roster by hire/dismissal dates, snapshot frozen on approval.
3. Tabel: 1 365 000 ÷ 26 × 24 = 1 260 000; 450 × 3 500 = 1 575 000; 8 × 250 000 = 2 000 000; live leave/VML links.
4. Ustama / mukofot: 614 250 + 136 500 = 750 750; base dropdown switching.
5. Moddiy yordam: 500 000 + 1 000 000 − 300 000 = 1 200 000; enabling rules; several lines; YTD.
6. Soliq: 600 000 / INPS 5 000 not subtracted / imtiyoz [+] lowers the rate / YAIT not deducted / Jami ushlanma = JShDS + ixtiyoriy.
7. Ushlanmalar: base = net (25 % × 4 400 000 = 1 100 000), several lines, "+ yana N ta" data, negative-net error.
8. Summary: net 4 400 000, paid 4 000 000 → company debt 400 000, carry-over to next month, totals row, same opening debts on summary / dashboard / Excel.
9. JShDS: YTD = Jan → month of real values, imtiyoz range grows.
10. Approval: colours, Tasdiqlash errors, locked month (no inputs, no import), cancel with reason + audit.
11. Excel round-trip and per-section import (WP5), wrong `meta`, no import on JShDS.
12. Archive: real xlsx/zip, starts at `first_data_month`, empty state, no stubs, no old URL names.
13. Dashboard: totals = Σ monthly, 4 scopes, descendants, empty scope, partial refresh, access.
14. No demo data in a real company's fresh month; `seed_hr_demo` only on demand; `ensure_hr_seed` not run for registered sessions.
15. Access matrix (guest / registered / admin / anonymous) × (read, save, import, export, approve, download).
16. Migration 0006 keeps non-demo rows (create rows, run the data function, assert).
17. i18n marker test (WP9).
Done when: `manage.py check` clean; `manage.py test hr` and `manage.py test` green; no template under `templates/hr/payroll/` still uses `item.v`, `item.row`, `row_<pk>_`; no string "keyingi iteratsiya"; no hard-coded `month == 12`; screenshots of Maosh jami hisobi, Ustamalar, Soliq, Ushlanmalar, JShDS, Kalendar (Dec 2026) and the Dashboard (all 4 scopes) attached.

OUT OF SCOPE: live government APIs; Kadrlar kartochkasi defects (hr4 part A); other modules (EHF, TMZ, Bank); redesign of the shell.

============================================================
9. OPEN QUESTIONS (default is implemented if unanswered)
============================================================
1. **Dec 2026 6-day week: 25 (official, default) or 26 (as drawn in the mock)?** The official calendar is the law and payroll must follow it; the mock figure is "namunaviy".
2. Guest access to payroll/dashboard: read-only on demo data (default) or fully blocked?
3. Migration 0006: delete only demo-looking rows (default) or all payroll rows?
4. First tab label: image1/4/9/14/15 all show **"Arxiv kadrlar kartochkasi"** next to "Arxiv kartochkalar". Default: "Kadrlar kartochkasi" (treated as a typo, as in hr5 §9-1). Confirm.
5. Keep line data as validated JSON (default) or create the 6 line models of hr5 §10?
6. Company first data month: earliest hire date (default) or April 2022?
7. Who may approve / cancel a month: registered user approves, admin cancels with a reason (default).

============================================================
APPENDIX A — Uzbekistan 2026 production calendar to seed (WP3)
============================================================
Source: Presidential Decree UP-257 of 24.12.2025 (president.uz/uz/lists/view/8832); cross-checked with tezkun.uz/en/prazdniki/2026 and qalampir.uz (02.12.2026). **Verify each date against Lex.uz before releasing; the decree is valid until 1 Jan 2027.**

| Date (2026) | Day | Kind | Applies to |
|---|---|---|---|
| 1 Jan | Thu | holiday (Yangi yil) | all |
| 2 Jan | Fri | extra_off | all |
| 3 Jan | Sat | extra_off | 6-day only |
| 8 Mar | Sun | holiday (Xotin-qizlar kuni) → rest moved to Mon 9 Mar | all |
| 9 Mar | Mon | moved_off (from 8 Mar) | all |
| 20 Mar | Fri | holiday (Ramazon hayiti) | all |
| 21 Mar | Sat | holiday (Navro'z) → Mon 23 Mar for 5-day | all (rest day moved for 5-day) |
| 23 Mar | Mon | moved_off (from 21 Mar) | 5-day only |
| 9 May | Sat | holiday (Xotira va qadrlash kuni) → Mon 11 May for 5-day | all (rest day moved for 5-day) |
| 11 May | Mon | moved_off (from 9 May) | 5-day only |
| 27 May | Wed | holiday (Qurbon hayiti) | all |
| 28 May | Thu | extra_off | all |
| 29 May | Fri | extra_off | all |
| 30 May | Sat | extra_off | 6-day only |
| 31 Aug | Mon | extra_off | all |
| 1 Sep | Tue | holiday (Mustaqillik kuni) | all |
| 1 Oct | Thu | holiday (O'qituvchi va murabbiylar kuni) | all |
| 8 Dec | Tue | holiday (Konstitutsiya kuni) | all |
| 12 Dec | Sat | **worked_weekend** (rest day moved to 31 Dec) | all |
| 31 Dec | Thu | moved_off (5-day, from 12 Dec) / extra_off (6-day) | all |

Resulting Dec 2026: 5-day → rest 5, 6, 13, 19, 20, 26, 27 + 8 + 31 = 9 days, **22 work days**; 6-day → rest 6, 13, 20, 27 + 8 + 31 = 6 days, **25 work days**. Nov 2026: no legal days → 21 / 25.
Shortened pre-holiday days (an hour less) are not part of the work-day count and are out of scope.
