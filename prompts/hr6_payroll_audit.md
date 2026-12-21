# HR 6 — Audit of the HR payroll work (state of 17.12.2026, 13:54)

Purpose: compare the **current code** with `prompts/hr5_payroll_fixes_tz.md` and the 15 screenshots of `HR maosh (1) (1).docx`, so the next TZ (`prompts/hr6_complete_payroll_tz.md`) only lists what is still wrong or missing.
Nothing in the repo was changed by this audit. `db.sqlite3` was not written to.

## 1. Sources re-checked today

| File | Result |
|---|---|
| `HR maosh (1) (1).docx` (11.8 MB) | complete: 46 text paragraphs, 15 images. All 15 images are byte-identical (MD5) to `hr5_tz_images/maosh_image1..15.png`; every paragraph is already in `hr4_maosh_extracted.txt`. **No new information in the file since hr5 was written.** |
| `HR maosh.docx` (6.4 MB) | **corrupt**: starts with a valid ZIP header but has no end-of-archive record (`PK 05 06` missing) because the file was cut off. It cannot be unzipped. Per hr5 it only holds the same text and images 1–8 of the complete file. Ignore it. |
| Screenshots viewed again in this audit | image1 (Maosh jami hisobi), image2 (archive), image15 (dashboard), and image3/5/9/10/11/12/13 by a second reader. **Every column and number in hr5 matches the pictures.** The hr5 text itself is reliable, with the one exception in F06 below (a legal-calendar fact, not a picture reading). |

## 2. Headline

**The HR payroll module is currently broken.** Someone rewrote the backend (`hr/payroll_calc.py`, `payroll_views.py`, `payroll_excel.py`, `payroll_archive.py`, `payroll_dashboard.py`, migration `0006`) but never updated the templates. Nothing has changed in `hr/` or `templates/` since 13:30, so the work looks stalled.

| Check | Result |
|---|---|
| `manage.py check` | no issues |
| `makemigrations --check` | no changes (migration matches models) |
| `manage.py test hr` | **48 run, 2 errors** — `ValueError: Need 2 values to unpack in for loop; got 3.` |
| `/app/hr/payroll/` and all 12 sections | crash (500) |
| `/app/hr/payroll/?year=archive` | crash (`NoReverseMatch: hr_payroll_archive_dl`) |
| `/app/hr/dashboard/` | crash (`TemplateDoesNotExist: hr/dashboard.html`) |
| HR5 tests (§11 of hr5) | **0 of 14 groups exist** |

The local dev server on http://127.0.0.1:8000 is serving this broken code. These changes are **uncommitted**, so GitHub and PythonAnywhere still have the older working version. **Do not push or deploy the working tree as it is.**

## 3. What is already correct (do not redo)

Verified by running the pure functions in a scratch script, not by reading only.

| Item | Evidence | Result |
|---|---|---|
| Average daily = monthly ÷ 25.3 | `payroll_calc.py:340-351` | 1 455 000 → 57 509,88; 1 520 000 → 60 079,05; 1 224 000 → 48 379,45 |
| Tabel formulas | `payroll_calc.py:441-456` | 1 365 000 ÷ 26 × 24 = 1 260 000; ishbay qty × rate; kunlik days × rate |
| Leave, VML, trip | `payroll_calc.py:370-499` | 3 × 57 509,88 × 60 % = 103 517,78; trip = max(0, total − avans) |
| Ustama / mukofot | `payroll_calc.py:502-526` | 1 365 000 × 45 % = 614 250 |
| Tax block | `payroll_calc.py:593-624` | JShDS 5 000 000 → 600 000; INPS 5 000 shown, **not subtracted**; YAIT employer-side; jami ushlanma = JShDS + ixtiyoriy |
| Ushlanma base = net after JShDS | `payroll_calc.py:630-651` | 25 % × 4 400 000 = 1 100 000; negative net = hard error |
| Net, balance, debts | `payroll_calc.py:661-690` | 4 400 000 net; paid 4 000 000 → company debt 400 000; closing debt carried to next month |
| JShDS YTD | `payroll_calc.py:694-717` | running sum Jan → month, resets each year |
| Demo data removed | `payroll.py:199` | `ensure_payroll_rows` only creates snapshots (no KV-001, 1 250 000, 500 000, 2022 stubs) |
| Dashboard uses the same calc | `payroll_dashboard.py:151` | in a test DB `build(2026)` total jami = Σ monthly summary rows |
| Excel code | `payroll_excel.py:424-678` | 12 section sheets + hidden `meta`, import matches by JShShIR, one `transaction.atomic()`, approved month blocked, JShDS import refused |
| Archive code | `payroll_archive.py` | real xlsx + zip, no stubs, no CSV |
| Tabs / labels | `_hr_mode_tabs.html`, `core/i18n_labels.py` | 4 tabs present; 12 section buttons use "Tabel" |

## 4. Findings (IDs are used by the TZ)

### P0 — blockers (pages do not work / data at risk)

| ID | Finding | Evidence |
|---|---|---|
| F01 | `_chrome.html` unpacks 2 values, the view now sends 3-tuples `(m, name, status)`; **every payroll page crashes** | `templates/hr/payroll/_chrome.html:22` vs `hr/payroll_views.py:131`; the 2 failing tests |
| F02 | **11 of 12 section templates are the old HR 3 screens.** They read `item.v.*` / `item.row.pk` and post `row_<pk>_…`; the view now gives `item = {id, r, snap, lines, n}` and `payroll_forms.py` parses `e<emp>__key` / `e<emp>__group__i__field`. Result: blank cells, and **saving silently stores nothing** | `payroll_views.py:162-173`, `payroll_forms.py:15-16`, all of `templates/hr/payroll/*.html` (mtime 07.12) |
| F03 | Archive template uses removed URL name `hr_payroll_archive_dl`; new names are `hr_payroll_archive_zip` / `hr_payroll_archive_month`. Also hard-codes "2024-yildan oldingi davrlar" and says "Arxiv fayllari yo'q." | `templates/hr/payroll/archive.html:9,12,15,22`, `hr/urls.py:31-32` |
| F04 | Dashboard view renders `hr/dashboard.html` and `hr/_dashboard_body.html`; **neither exists**. The 4th tab is a 500 | `hr/dashboard_views.py:68`, `templates/hr/` |
| F05 | Migration `0006` runs `PayrollRow.objects.all().delete()` and `EmployeeMonthSnapshot.objects.all().delete()`, irreversible, **on every database including production**. Real payroll entered after the first deploy would be lost | `hr/migrations/0006_…py:5-19` |

### P1 — wrong behaviour in logic / data

| ID | Finding | Evidence |
|---|---|---|
| **F06** | **Calendar rule is wrong and hard-coded.** The code treats "31 December" as the extra rest day of *every* December and ignores 8 December. Official 2026 calendar (Decree UP-257 of 24.12.2025): 8 Dec = Constitution Day (day off for all); **12 Dec (Sat) is a working day**; 31 Dec = day off moved from 12 Dec (5-day week) / extra day off (6-day week). Correct Dec 2026: **5-day = 22 work days (9 off), 6-day = 25 work days (6 off)**. Code gives 22 / **26**. The mock and hr5 also say 26. Also: once a December row exists with no days chosen, the code returns **23 / 27** (the default only applies when no row exists) | `hr/payroll.py:93-131`; sources: president.uz/uz/lists/view/8832, tezkun.uz/en/prazdniki/2026, qalampir.uz (02.12.2026) |
| F07 | Month snapshot stores `avg_monthly = salary` and `avg_daily = 0` and is never recalculated, so any screen reading the snapshot shows wrong averages (hr5 §3.2 wants 12-month average ÷ 25.3) | `payroll_calc.py:206-207`, `models.py:399-400` |
| F08 | Average fallback: ishbay with no history gets 0 instead of "belgilangan maosh" (hr5 §6) | `payroll_calc.py:346-351` |
| F09 | Dashboard raises `KeyError 'jami'` when the scope has no months (employee scope with nobody picked; "Faqat tasdiqlangan" with nothing approved) | `payroll_dashboard.py:117-132` |
| F10 | Dashboard starts its debt chain at `max(first, (years[0],1))`; the summary screen starts at `first_data_month(max_back=35)`. They match by coincidence today and **will give different opening debts from January 2027** | `payroll_dashboard.py:136-140` vs `payroll_calc.py` |
| F11 | Every save/page view recomputes up to **35 months of history** (`compute_month`). Slow with real data; no persisted closing balances | `payroll_calc.py` (`compute_series`), `payroll_views.py:206,247,397` |
| F12 | Excel gaps: **no "Excelga eksport qilish" button on Maosh jami hisobi** (only JShDS shows export); "faqat to'g'ri qatorlarni import" has no form field; tabel-number conflicts are logged but the other rows still commit (not all-or-nothing); `import_section` does not check `meta.section`, year or month | `_table_head.html:10-24`, `payroll_views.py:360,377`, `payroll_excel.py:590,650-659` |
| F13 | **No access check on payroll/dashboard reads.** Guests (and anyone with a session) can open salaries; `guest_stop` only guards writes. hr5 §5.5 requires roles | `hr/access.py` (only `is_guest`, `guest_stop`), `dashboard_views.py` |
| F14 | `ensure_hr_seed()` creates demo departments and 4–5 demo employees in the **real** database on every HR page, including the dashboard | `hr/models.py:519+`, `dashboard_views.py:25`, `payroll_views.py:186,534` |
| F15 | `seed_hr_demo` command (hr5 G8) does not exist (no `hr/management/`); `PayrollSettings` (rates, staj table, aid limits) has no admin or screen; `PayrollArchiveFile` model is unused | `hr/models.py:506`, repo tree |

### P2 — spec parity (UI) and hygiene

| ID | Finding |
|---|---|
| F16 | Computed but **not rendered anywhere**: month status colours + legend, Tasdiqlash button/modal/errors, locked-month banner and disabled inputs, "Ish bo'lmadi" checkbox + banner, audit list. No `position: sticky` for T/R + Xodim nomi, no ⓘ tooltips, no `[+]` / "+ yana N ta" (Ushlanmalar, Soliq). |
| F17 | About **150 payroll strings are Uzbek-only** (RU/EN show Uzbek): the `HR_TEXT` middleware only translates exact whole text nodes and the payroll strings are not in it. Includes all 12 section labels, 4 status labels, month names, every column header, "Yil", "Arxivdan fayl yuklash". |
| F18 | Section column gaps — see §5. |
| F19 | `hr/tests.py` last changed 07.12: no test for any hr5 rule. |
| F20 | Stray files: `hr/_qa_excel_once.py`, `_qa_live_http.py`, `_qa_walkthrough.py` (write to the **real** DB, hard-code old labels), `_extract_hr2.py`, `hr3_image_vision_notes.md`, `hr4_*_extracted.txt`, `hr4_tz_images/`, `hr5_tz_images/` (not in `.gitignore`), dead `templates/hr/payroll.html` ("Maosh hisoblash / tabel" placeholder). |
| F21 | Data-model deviations from hr5 §10 (acceptable if decided): sick/trip/aid/advance/deduction lines and tax privileges live as JSON in `PayrollRow.values` instead of `SickLine`, `TripLine`, `AidLine`, `AdvanceLine`, `DeductionLine`, `TaxPrivilege`; `prior_insurance_months` is the old `insurance_tenure_months`; `PayrollPeriod` has `approved` boolean, no `status`; `PayrollAudit` has year/month, no FK. |
| F22 | Archive starts at the earliest hire date (seed: June 2022) although hr5 says the company's first data month is April 2022; old `PayrollArchiveFile` rows remain. |

## 5. Section-by-section UI status (templates vs hr5 §3 and screenshots)

Status: **OLD** = still the HR 3 screen; **PARTIAL** = right idea, columns/labels/fields differ; **MATCH** = ok.

| Section | Status | What is missing or wrong (template line) |
|---|---|---|
| Maosh jami hisobi (image1/14) | OLD | 21 old columns (`summary.html:19-23`: "Boshlang'ich qarz", "To'lovga", "Oy oxiri qarz"). Missing: Oy boshiga / Oy oxiriga groups with Korxona qarzi + Xodim qarzi, Daromad solig'i stavkasi/summasi, YAIT stavkasi/summasi, "Xodim qo'liga hisoblangan maosh", **Excelga eksport qilish**, Tasdiqlash + modal, status legend, lock banner. Buttons read "Excel shablonni yuklash". |
| Xodim ma'lumoti (image3) | PARTIAL | No **Tabel raqami** column (view already saves `snap_tabel`); no ⓘ; headers "Kod / Holat / Shartnoma / Stavka"; "O'rtacha oylik/kunlik" rendered as **inputs** (`employee.html:52-53`) but must be automatic; week dropdown not disabled for non-Vaqtbay; `staj_note` never shown; screenshot's note "Ma'lumotlar tanlangan oy holatida saqlanadi" missing. |
| Kalendar (image4) | PARTIAL | Grid and stats are right. Missing: checkbox **"Korxonada shu oyda ish bo'lmadi"** + helper text, the titles "5 kunlik / 6 kunlik ish haftasi", full header wording, banner. |
| Tabel (image5) | PARTIAL | 13 columns but labels differ: "Ishlanmagan (boshqa)" must be **"Haq to'lanmaydigan ishlamagan kunlar"**; no "Vaqtbaylar uchun" group; no pencil icons; ishbay/kunlik rows must show "—"; input names `row_pk_…` instead of `e<emp>__unpaid_days` / `actual`; no `auto_actual` hidden field. |
| Mehnat ta'tili (image6) | PARTIAL | "Qo'shimcha koeffitsiyent summasi" must be **manual**; field names `privilege_days/name` vs form `priv_days/priv_name`; header "Bo'lim nomi". |
| VML (image7) | PARTIAL | "Imtiyozli toifa" must be a dropdown (preselected); no multi-line ("+ qator"); date inputs are plain text; missing "Yil boshidan jami kasallik kunlari"; no ⓘ on staj; headers shortened. |
| Xizmat safari (image8) | PARTIAL | "Safar kunlari" is an input — must be automatic (end − start + 1); single trip per employee; no buyruq raqami + sanasi split; no "Summalar so'mda". |
| Ustamalar va mukofotlar (image9) | OLD | 18 old columns incl. "Staj %". Missing: "Qo'shimcha yuklatilgan ish (%)", "Ish hajmi (%)", all **7 mukofot columns in %**, group headers "Ustamalar" / "Mukofotlar", "Miqdori: Foizda / So'mda", mukofot base dropdown, final "Jami ustama va mukofot". |
| Moddiy yordam va bo'naklar (image10) | PARTIAL | Two-row header exists. Missing: "Oldingi bo'naklar bo'yicha xodim qarzi", "Shundan: soliqdan ozod / soliqqa tortiladigan" with orange ⓘ, multi-line aid and bo'nak, disabling "usul/foiz" when base = Aniq summa. Footer must read "Soliq imtiyozi: tekshirish talab etiladi". |
| Soliq hisob-kitoblari (image11) | OLD | Flat 14 columns. Missing: group headers (Daromad solig'i / Yagona ijtimoiy to'lov / INPS), imtiyoz **Raqami + Stavka** with **[+]**, "Soliqqa tortiladigan stavka", full YAIT block, INPS "Majburiy badal: Stavka / Summa", footer "Majburiy INPS JShDS tarkibida — qayta qo'shilmaydi". |
| Maoshdan ushlanmalar (image12) | OLD | Two fixed lines; no "Majburiy ushlanmalar" / "Xodim arizasiga asosan" groups, no `[+]`, no "+ yana N ta", Turi is text not dropdown; `deduct.html:45` still says "(keyingi iteratsiya)". |
| JShDS forma (image13) | PARTIAL | Missing: Bo'lim nomi, "Jami soliqqa tortilmaydigan daromadlar (YTD)", "Shundan hisobot davrida…", group headers, the growing "Raqami / Jami / Shundan" imtiyoz block (cells computed, never rendered), footer "Ma'lumotlar tegishli bo'limlardan avtomatik olinadi". Export and hidden import are done. |
| Archive (image2) | broken | F03. |
| Dashboard (image15) | no template | F04. |

Global gaps (G1–G8 of hr5): G1 tabs present; **G3 colours, G5 uniform column prefix (employee.html and jshds.html differ), G7 lock UI, sticky columns, ⓘ tooltips, legend on every table: not done.** G4 labels and G6 roster by dates are done in code. G8 demo data: done for payroll rows, **not** for `ensure_hr_seed` (F14).

## 6. Mistakes inside the source documents (new, not in hr5 §7)

| # | Where | Mistake | Decision |
|---|---|---|---|
| N1 | image5 / image4 / hr5 §3.3 | Dec 2026 6-day week = 26 work days. The official calendar gives 25 (8 Dec is a holiday; 31 Dec is a day off for both week types; 12 Dec is worked). 5-day = 22 is right, but for a different reason than hr5 states ("31 Dec extra rest") | F06 — implement a real production calendar; mock number 26 is "namunaviy" |
| N2 | image1, 4, 9, 14, 15 | First tab reads "Arxiv kadrlar kartochkasi" in **five** screenshots, always next to "Arxiv kartochkalar". hr5 called it a typo; it is repeated, so it must be confirmed | hr6 §9 Q4 |
| N3 | image3 vs others | Filter label "Bo'linma:" (others "Bo'lim:"); column order Lavozimi before Bo'linma nomi; footer note "Ma'lumotlar tanlangan oy holatida saqlanadi" present on image3 only | use "Bo'lim:", standard prefix, keep the note on Xodim ma'lumoti |
| N4 | docx vs image13 | docx says JShDS is fully automatic, mock has an import button | already decided in hr5 (hide import) |

## 7. How this audit was done

Three read-only code audits (calc/models, UI/templates, Excel/archive/dashboard/tests) plus my own checks: re-extraction and MD5 comparison of the two Word files, `manage.py test hr`, direct reads of `payroll.py`, `payroll_calc.py`, migration `0006`, `payroll_dashboard.py`, and a web check of the official Uzbek 2026 production calendar. Screenshots were re-read as listed in §1.
