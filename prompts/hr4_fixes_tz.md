# TZ — FinAccount HR 4: defect fixes (Kadrlar kartochkasi) + payroll update (Maosh / Tabel / Dashboard)

> **UPDATE 17.12.2026:** the complete `HR maosh (1) (1).docx` (all 15 screenshots) is now analysed. Parts B, C, D, E, F of this file (payroll / dashboard / calculation / open questions) are **superseded by `prompts/hr5_payroll_fixes_tz.md`** — notably the net-pay/INPS rule (INPS is inside JShDS, not subtracted). Part A (Kadrlar kartochkasi A1–A11) is still valid.

Status: DRAFT for owner review. Nothing in this TZ has been implemented yet.
Prepared from: `HR kartochka kamchiligi (1).docx` (5 screenshots) and `HR maosh.docx` (15 screenshots referenced, see §0.2),
cross-checked against the current code in `hr/` and `templates/hr/`.
Copy everything below the line into an agent chat to implement it, after the open questions in §F are answered (or accept the stated defaults).

---

You are a senior Django developer in the existing FinAccount.uz repository (Django 5.2, templates, SQLite, HR module from HR 2 + HR 3 already built).
Implement this TZ. Do not rebuild what already works. Reuse the existing shell, models, wizard, PDF generator and payroll tables. Every change below says what is wrong today and what must be true afterwards.

SOURCE OF TRUTH (in this order):
1. Screenshots: `hr4_tz_images/kartochka_image1..5.png`, `hr4_tz_images/maosh_image1..8.png`, `maosh_image9_PARTIAL.png` (details in the Appendix).
2. Docx prose, extracted in `hr4_kartochka_extracted.txt` and `hr4_maosh_extracted.txt`.
3. This TZ (it also fixes mistakes found inside the source docs, §E).
4. Older HR 3 TZ: `prompts/hr3_module_prompt.md`, `hr3_image_vision_notes.md`, `hr3_tz_images/`. Use these ONLY for the sections whose new screenshots are missing (§0.2).

UI language: Uzbek Latin labels as in the mock-ups; keep UZ | RU | EN switching; every new string must exist in all three languages (the screenshot `kartochka_image2` shows a mixed Russian/Uzbek screen — that is a defect, see A1).
The Cyrillic screens in `kartochka_image3/4/5` are reference screens from my.mehnat.uz. Copy their structure (tree, dropdown, step header), not their Cyrillic strings.
Do not call live my.mehnat.uz / my.soliq.uz / bank APIs.

============================================================
0. READ FIRST — source-file health and scope
============================================================

### 0.1 What was analysed
| File | Content | Health |
|---|---|---|
| `HR kartochka kamchiligi (1).docx` | 11 defect/requirement bullets + 5 screenshots | OK, complete |
| `HR maosh.docx` | 12 sub-section descriptions + dashboard + 15 screenshots | **TRUNCATED** — the .docx is cut off (6 448 906 bytes, no zip end-of-file record; same in `Downloads\`). Text and `image1–8` are intact, `image9` is cut mid-table, `image10–15` are missing |

### 0.2 Consequence of the truncated file (must be resolved with the owner)
Screenshots that are missing, and what this TZ does about each:

| Missing screenshot | Section | What this TZ uses instead |
|---|---|---|
| image9 (rest of it) | Ustamalar va mukofotlar | visible header of the partial image + HR3 `image12` notes (B9) |
| image10 | Moddiy yordam va bo'naklar | HR3 `image13` notes; text unchanged (B10) |
| image11 | Soliq hisob-kitoblari | HR3 `image14` notes; text unchanged (B10) |
| image12 | Maoshdan ushlanmalar | HR3 `image15` notes (B10) |
| image13 | JShDS forma | HR3 `image16` notes (B10) |
| image14 | Maosh jami hisobi | the readable `maosh_image1` already shows the new summary (B3) |
| image15 | **Dashboard** | text only — layout below is a proposal (§C) |

Action for the owner: re-save `HR maosh.docx` from Word (or send the 6 PNGs) so images 10–15 can be checked. Items marked **[CONFIRM-IMG]** below must be re-verified against them. Do not block the rest of the work.

============================================================
A. KADRLAR KARTOCHKASI — DEFECTS (from HR kartochka kamchiligi)
============================================================

Source bullets in order: design; cannot delete empty departments; cannot delete vacant seats; seat count; bo'linma/bo'lim hierarchy; vacancy data not carried to next steps; contract/order numbering; order template; paper-contract order + PDF; duplicate-person detection; "all employees" list.

### A1. Page design (kartochka_image1) — "ma'lumot sig'mayapti, bo'sh joylar qolgan"
Today (`templates/hr/personnel_card.html`): search form is 6 fields in 2 rows above the work area; left department table and right seat table are both inside `hr-table-scroll`; the seat table has 8 columns (№, Lavozim, JShShIR, Familiya-ism, Otasining ismi, Stavka, Maosh, Amallar). On a laptop the right table is clipped (the Amallar column with the eye/edit/trash buttons is cut off — see `kartochka_image2`), while a large empty area remains below both tables.
Required:
- Two-pane layout that uses the full height: left "Bo'limlar" tree 340–420 px wide (own vertical scroll, sticky header), right pane takes the remaining width. Both panes have equal height (`min-height: calc(100vh - header)`), so no large blank area; empty states are centred inside the pane.
- No horizontal scroll at ≥ 1280 px wide. Merge "Familiya-ism" + "Otasining ismi" into one column "F.I.Sh."; show Stavka and Maosh in compact form; keep **Amallar always visible** (fixed width, sticky right) with 3 icon buttons: ko'rish, tahrirlash, o'chirish.
- Search block becomes one compact row (collapsible "Izlash" bar, collapsed by default when the page opens, expanded when a filter is active). Search results replace the right table content and show the department of each hit.
- Button text must not be truncated ("Xodimni rasmiylashtirish" may become "Rasmiylashtirish" with a tooltip). Status badges "Vakant" / "Band" consistent.
- One language per screen: no mixed RU/UZ headers (`kartochka_image2` shows "Отделы / Создать отдел / Число сотрудников" next to Uzbek data). Add the missing translations.
Acceptance: screenshots at 1366×768, 1440×900, 1920×1080 show no clipped column and no empty block taller than ~25 % of the pane; the three action buttons are visible on every row at 1366×768.

### A2. Departments with no employees must be deletable (kartochka_image2)
**Root cause (found by reading the code, not yet reproduced by a test — write the failing test first):** `ensure_hr_seed()` is called on every HR page load (`_seed(request)` in `personnel_card`, `department_form`, `workplace_*`, `hire_*`, payroll and wizard views). It re-creates the demo departments (Kasanachilik, Doktorlar bo'limi, Hamshiralar, Tish doktorlar, Buxgalteriya, Boshqaruv, Ombor, Texnik bo'lim) and their demo seats with `get_or_create` by name. So when an empty demo department is deleted, `department_close` redirects to `hr_employees`, the seed runs, and **the department comes back** — "o'chirish imkoni yo'q". Required fix: demo data must be created only by an explicit seed step (management command / first-run flag stored in the DB), never on page load; and a user-deleted seeded object must stay deleted. Keep a one-time marker so existing databases are not re-seeded.
Secondary causes: `department_close` refuses when `employee_count` > 0 or when children exist, and the X button is simply **not rendered** when `can_close` is false (see the tree: X appears only on 0-count rows), so the user sees no way/reason. Vacant seats are counted nowhere in `can_close`.
Required rule: a department can be deleted when **it and all its descendants have zero active employees** (occupied seats). Then:
- Confirmation dialog lists what will be removed: "N ta vakant ish o'rni, M ta ichki bo'lim".
- On confirm, vacant seats and empty child departments are removed together with it.
- If any descendant has an active employee: block, and the message names the blocking department ("«Hamshiralar» bo'limida 3 ta xodim bor").
- The delete button is always rendered for non-root rows; when not allowed it is disabled with a tooltip stating the reason (never hidden).
- Root "Bo'linma mavjud emas": cannot be removed (system placeholder); its button is disabled with tooltip. It is always the top node.
- **Data-safety (important):** `Employee.workplace` is `on_delete=CASCADE`. Deleting a seat or department that ever had a dismissed employee would silently delete the archived card, contracts and orders. Add soft-close: if a seat/department has any history (dismissed employees, contracts, orders, documents) set `closed_at` and hide it from lists; hard-delete only when it has no history. Archived cards keep a text snapshot of department/position so they still display correctly.
- Flash messages (success/error) must be visible after redirect.
Acceptance tests: delete empty root-level dept; delete dept with 2 vacant seats; delete dept whose child has an employee (blocked + named); delete a dept that earlier had a dismissed employee (archive card still opens, still shows department/position).

### A3. Vacant seats must be deletable (kartochka_image2)
Today: `workplace_delete` exists for vacant seats, but (1) the same page-load re-seeding as in A2 re-creates the demo vacant seats (e.g. "Bosh mikrobiolog", "Bosh hamshira", "Buxgalter", "Dasturchi", "Uy ishchisi") right after they are deleted, (2) in the UI the trash button is clipped out of view by the layout (A1), and (3) a seat with a saved draft/history is not handled.
Required: trash button visible on every vacant row (after A1), confirm dialog; if the seat has a saved hire draft, the dialog says the draft will be discarded; seat with history → soft-close (see A2); occupied seat → button disabled with tooltip "Avval xodimni ishdan bo'shating".

### A4. Seat count (kartochka_image2) — "1 ishchi + 1 vakant = 2 ta ish o'rni, bittamas"
Today: `Department.employee_count` counts only occupied seats; the badge and the column "Xodimlar soni" show 1 for Buxgalteriya although the right pane lists 2 rows (1 band + 1 vakant). Same on `kartochka_image1`: Doktorlar bo'limi shows 2 while 4 seats are listed.
Required:
- Rename the column to **"Ish o'rinlari soni"** = occupied + vacant seats of that node; show the split as small text "1 band · 1 vakant". Badge next to the name = the same number.
- Parent nodes: badge = seats of the node **and all its descendants** (roll-up); the table column shows the node's own seats. (Matches `kartochka_image3`, where the parent number is ≥ the children.)
- Right-pane title: "Buxgalteriya — 2 ish o'rni (1 band, 1 vakant)".
- Active employees count stays available as a tooltip/secondary figure and is what `can_close` uses (A2).
Acceptance test: create dept → hire 1 → add 1 vacant seat → shows 2; delete the vacant seat → shows 1; hire again → 1 band.

### A5. Bo'linma / bo'lim hierarchy (kartochka_image3, kartochka_image4)
Business rule from the doc: "Bo'linma bor va bo'lim bor. Bo'lim har doim bo'linma ichida bo'ladi." Flow: a new company has only **"Bo'linma mavjud emas"**. Create bo'lim "A" → choose parent "Bo'linma mavjud emas". Create bo'lim "B" → choose parent "A". Now "A" is a bo'linma that contains bo'lim "B".
Today: tree exists, but (1) the parent `<select>` in `department_form.html` and the department `<select>` in `workplace_form.html` are **flat, unindented lists** (names can look identical at different levels), (2) department edit allows choosing **itself or its own descendant** as parent → cycles are possible, (3) duplicates names under one parent are not checked.
Required:
- Department form: "Bo'linma" parent select shows the full tree with indentation (root first, then A, then B …), unlimited depth. Exclude the department itself and its descendants; server-side validation of the same rule.
- Reject duplicate names (case-insensitive) under the same parent.
- Tree: chevron expand/collapse, folder icons, per-node badge (A4), search keeps ancestors of a match visible. A node that has children shows a small tag "Bo'linma"; a leaf shows "Bo'lim" (derived label, not a stored field).
- **Seat creation (kartochka_image4):** "Ish joyini yaratish" → "Bo'linma *" dropdown must list the same indented tree and allow creating a seat **inside every level**: inside "Bo'linma mavjud emas", inside A, inside B. The node selected on the main page is preselected.
Acceptance tests: create A under root, B under A, seats in all three; edit A and try to set parent = B (rejected); two "A" siblings (rejected).

### A6. Vacancy data must flow automatically to every next step (kartochka_image5)
Evidence: the contract wizard step "2-qadam. Umumiy qoidalar" shows **Lavozim = "Bosh mikrobiolog"** (hint "Tanlangan ish o'rnidan avtomatik olinadi") although the seat being filled is "Bosh vrach"; Stavka is also wrong.
Likely cause (verify by test first): `default_data()` copies `title_uz`/`stavka`/department into the draft **once**; `_ec_get()` then reuses the draft from session or `HireDraft`, and `workplace_edit` never refreshes the draft. If the seat is edited or another seat's draft is reused, step 2 shows stale/foreign values.
Required:
- Write a failing regression test first: start a draft on seat X, edit seat X (title/stavka), reopen → wizard must show the new values; start drafts on two seats → each shows its own.
- Seat-derived fields (department, lavozim, classifier title, stavka, salary type/amount) are **not stored as copies**. They are read from the `Workplace` on every wizard step, preview, finalize, PDF, order and payroll snapshot. Store `workplace_id` inside the draft and reject a mismatch.
- Fields are shown read-only with the existing hint; an explicit "O'zgartirish" toggle may unlock lavozim for the contract text only (then show a warning that it differs from the shtat jadvali).
- The same rule for the paper flow (`hire_contract`) and for candidate data entered in step 1 (passport, PINFL, FIO, phone, address): prefilled everywhere they appear again, editable but never retyped (HR3 rule A2 stays).
- When a vacant seat is edited while it has a draft, show a notice and refresh the draft's seat fields.
Acceptance: the e-contract preview, hire-order PDF, employee card, orders archive and the payroll snapshot all show the seat's current title/stavka/department.

### A7. Contract and order numbering (docx: "Shartnoma avtomat E-1 … buyruq ham E-1")
Today: contract number = `E-{count of electronic contracts + 1}`; hire order number = `BY-{HrOrder count + 1:03d}` (different series); paper flow starts with contract number "1" and an empty order number. `count()+1` also breaks after any deletion.
Required:
- Suggested order number = contract number (E-1 → order E-1) in both modes (electronic preview and paper form). Shown prefilled, **editable**.
- Numbering = max existing numeric suffix + 1 within the year (not `count()+1`); warn on duplicates across `LaborContract` and `HrOrder`.
- The suggestion refreshes if the contract number is edited and the order number has not been edited by hand.

### A8. Order template ("Buyruq shablonini o'zgartirish lozim") — **needs the owner's sample**
The docx gives no target layout. Today `build_hire_order_blocks()` produces a few free-text paragraphs.
Required deliverable now: make the hire order and the dismissal order **template-driven** (blocks in one place) and ship this proposed layout, to be replaced when the owner sends the desired form:
- Header: organization name, STIR, city; title "BUYRUQ № {raqam}, {sana}"; subject "Ishga qabul qilish to'g'risida" / "Mehnat shartnomasini bekor qilish (ishdan bo'shatish) to'g'risida".
- Basis line: mehnat shartnomasi № / sana (+ ariza for dismissal).
- Table: F.I.Sh., JShShIR, bo'lim, lavozim, stavka, oklad / tarif, ish boshlanish sanasi, sinov muddati, ish turi (asosiy/o'rindosh).
- Dismissal: last working day, asos (modda), kompensatsiya/ta'til to'lovi.
- Signature block (rahbar), "Buyruq bilan tanishdim: ____ (xodim imzosi, sana)", QR verification link (keep existing).
Mark this item **[CONFIRM-OWNER]**.

### A9. Paper contract: auto order + PDFs (docx bullet)
Today: on submit the paper flow already creates the contract and order documents, but the user must type the order number/date and there is no preview or order-PDF upload.
Required:
- When "Qog'oz shaklda to'ldirish" is chosen, the hire **order is generated automatically** (A7 number, A8 template) and shown in a preview block next to the contract form.
- "Saqlash" stores contract + order on the employee card (Hujjatlar) as PDFs and creates the `HrOrder` row.
- Order PDF controls: "PDF yuklab olish" (generated) and "Imzolangan nusxani yuklash" (PDF ≤ 10 MB) both on the form and on the card document row. Same for the paper contract scan.

### A10. Person recognition — no double entry (docx bullet)
Two triggers: **passport series+number** and **JShShIR (PINFL)**.
Today: only `create_employee_from_stored()` restores a *dismissed* card with the same PINFL at the very end; there is no check against *active* employees, no passport check, and no database guard.
Required:
- At hire step 1 (on blur and on submit) and again server-side before saving: normalise (upper-case series, strip spaces) and look up by PINFL **and** by passport.
- Active employee found → block with: "Bu xodim allaqachon korxona xodimi: {F.I.Sh.}, {bo'lim}, {lavozim}" + link to the card. Applies to any department/position, including "doctor hired again as doctor".
- Dismissed employee found → offer "Arxivdan tiklash": prefill the stored person data, restore the same card on save, keep old contracts/orders (HR3 T6 stays).
- PINFL matches person X but passport matches person Y → conflict error.
- Database guard: partial unique constraint on `pinfl` for active employees (non-empty).
- Default decision: a second simultaneous seat for the same person (ichki o'rindoshlik) is **not allowed** — see §F-7.

### A11. "Barcha mavjud xodimlar ro'yxati" (docx bullet, owner offers button or table)
Decision: add a button **"Barcha xodimlar"** in the page toolbar that opens one flat list of **all confirmed (active) employees across all departments, vacancies excluded**, plus **"Excelga eksport"**.
- Columns: №, F.I.Sh., JShShIR, Bo'lim (full path), Lavozim, Stavka, Oklad, Ishga qabul sanasi, Telefon, ko'rish.
- Search, sort, department filter, pagination; the Excel export respects the filters; header row, Uzbek labels.
- Employees with only an unfinished draft are not listed.

============================================================
B. MAOSH HISOBLASH / TABEL — CHANGES vs the built HR3 (from HR maosh)
============================================================
The 12 tiles, month strip and year dropdown from HR3 stay. This section lists only what is **new or different**.

### B1. Top tabs (maosh_image1, 4, 9)
Four tabs: **Kadrlar kartochkasi | Arxiv kartochkalar | Maosh hisoblash / tabel | HR moduli uchun dashboard**.
The mock labels the first one "Arxiv kadrlar kartochkasi"; treat it as a typo of "Kadrlar kartochkasi" (§F-11). Add the new Dashboard tab (§C). Older mocks (image2–8) show only 2 tabs — they are older chrome; ship 4.

### B2. Month status + "Tasdiqlash" (maosh_image1, 4, 9) — NEW
Month buttons are colour-coded; legend "Maosh statusi (oylar)" at the bottom of Maosh jami hisobi:
| Status | Colour | Meaning (default rule) |
|---|---|---|
| Tasdiqlangan | green | month explicitly approved |
| Muddati o'tgan | red | month before the current month and not approved |
| Tasdiqlash kutilmoqda | yellow | current month, not approved |
| Muddati kelmagan | blue | future month |
The selected month also has a dark outline. Status is shown on the month strip in **all** sub-sections.
- New model `PayrollPeriod(year, month, status, approved_at, approved_by, unapproved_log)`.
- Button **"Tasdiqlash"** (bottom-right of Maosh jami hisobi). Click → modal with totals (jami daromad, soliq, INPS, ushlanma, to'lovga, to'langan) and warnings. Hard errors block approval (e.g. missing actual days in Tabel, sick leave without dates, negative net). Future months: button disabled.
- Approved month = **locked**: all inputs disabled, Excel import disabled, banner "Oy tasdiqlangan". "Tasdiqlashni bekor qilish" requires admin + reason, written to an audit log.
- Deadline for "Muddati o'tgan" is configurable; default = month end (§F-3).

### B3. Maosh jami hisobi — new column set (maosh_image1)
Replace the current 21 columns (`templates/hr/payroll/summary.html`). New order:
1. T/R, Xodim nomi, Bo'lim nomi, Lavozimi, JShShIR
2. **Oy boshiga:** Korxona qarzi | Xodim qarzi
3. Tabel bo'yicha hisoblangan ish haqi
4. Mehnat ta'tili
5. Vaqtincha mehnatga layoqatsizlik
6. Xizmat safari to'lovi
7. Ustamalar va mukofotlar
8. Moddiy yordam
9. Avans va bo'nak to'lovga (label partly unreadable in the mock)
10. **Jami hisoblangan daromad**
11. Daromad solig'i stavkasi (%) | Daromad solig'i summasi
12. INPS summasi
13. Maoshdan ushlanmalar
14. **Xodim qo'liga hisoblangan maosh**
15. **Oy oxiriga:** Korxona qarzi | Xodim qarzi (both headers read "xodim qarzi" in the mock; the data shows the first = company owes employee, the second = employee owes company)
16. **To'langan summa** — the only manual column (outlined input)
17. YAIT stavkasi (%) | YAIT summasi (employer-side single social payment, shown at the far right, visually separated, information only)
- Totals row "Jami"; footer "Jami: N ta xodim"; "Tasdiqlash" button; month-status legend; horizontal scroll with sticky identity columns; Avtomatik / Qo'lda legend.
- All columns except "To'langan summa" are **read-only and computed** (§D).
- Mock check: net 4 400 000 − paid 4 000 000 = 400 000 company debt (row 1) ✔; the mock shows INPS = 600 000 equal to the income tax and not subtracted from the net — arithmetic error in the mock, see §E-3.

### B4. Excel logic of Maosh jami hisobi — the docx calls it "eng asosiy joyi"
Docx: only in this section, exporting to Excel must output **all sections' data together**; after editing in Excel and uploading, **all data on the site must change according to that Excel**. In every other section, Excel template/import affects **only that section**.
Today (`payroll_excel.py`): export/import is per section; summary import only reads the "paid" column.
Required:
- Maosh jami hisobi buttons exactly as the mock: **"Excelga eksport qilish"** and **"Excel faylni import qilish"**.
- Export = one workbook for the selected year/month, one sheet per section (Maosh jami hisobi, Xodim ma'lumoti, Kalendar, Tabel, Mehnat ta'tili, VML, Xizmat safari, Ustamalar va mukofotlar, Moddiy yordam va bo'naklar, Soliq, Ushlanmalar, JShDS) + a hidden `meta` sheet (year, month, schema version, export timestamp). Manual cells are highlighted.
- Import of that workbook matches rows by JShShIR, validates every sheet, updates all manual fields of all sections inside one transaction, then recalculates everything (§D). The result page lists per-sheet/per-row errors; default behaviour all-or-nothing, with an explicit "faqat to'g'ri qatorlarni import qilish" option.
- Section screens keep "Excel shablonni yuklash" + "Excel faylni import qilish" for that section only (Kalendar has none).
- Import is rejected for approved months and for a file whose `meta` year/month differs from the screen.

### B5. Xodim ma'lumoti (maosh_image3)
Columns now: T/R | Xodim nomi | Lavozimi | Bo'linma nomi | JShShIR | Ish o'rni tashkil qilingan sana | Jismoniy shaxs turi | Hisobot davridagi holati | Shartnoma turi | Ish vaqti/stavka | Ish o'rni turi | **Tabel raqami (NEW)** | Ish turi | Haftasiga ish kuni | Belgilangan maosh miqdori | O'rtacha oylik maosh (oxirgi 12 oy) | O'rtacha kunlik maosh (25.3 ga bo'lingan) | Sug'urta staji (oy) (from the docx note, T32).
- Header info (i) icons show the code tables for Jismoniy shaxs turi, Hisobot davridagi holati, Shartnoma turi, Ish o'rni turi (reuse the JShDS reference codes; the mock only shows "1").
- **Tabel raqami**: unique per employee, assigned at hire (next free number), kept after re-hire, editable by HR admin with uniqueness check. Add to `Employee` and the month snapshot; show on the employee card.
- Ish turi dropdown (1-Vaqtbay, 2-Ishbay, 3-Kunlik); Haftasiga ish kuni dropdown (5 kun, 6 kun) only for Vaqtbay, otherwise "—" disabled.
- Note line "Ma'lumotlar tanlangan oy holatida saqlanadi." stays; later card edits never rewrite closed months.
- **Formulas fixed** (verified against the mock's numbers): O'rtacha oylik = average gross monthly income of the previous 12 months (fewer months → average of available months; none → belgilangan maosh). **O'rtacha kunlik = O'rtacha oylik ÷ 25.3** (1 455 000 / 25.3 = 57 509,88 ✔, 1 520 000 / 25.3 = 60 079,05 ✔, 1 224 000 / 25.3 = 48 379,45 ✔). Today the code uses salary ÷ work days of the month and `avg_monthly = salary` — wrong.
- **Month roster by dates:** today `active_employees()` returns everyone who is active *now* for any month, so a person hired in December appears in January's table. A month lists employees with `hired_at ≤ last day of month` and (`dismissed_at` empty or `≥ first day of month`).

### B6. Kalendar (maosh_image4)
- Layout: left month calendar (weeks start Monday: Du Se Ch Pa Ju Sh Ya; prev/next arrows); right two blocks "5 kunlik ish haftasi" / "6 kunlik ish haftasi" with columns Shu oydagi jami kunlar soni | Dam olish kunlari soni | Qo'shimcha dam olish kunlari soni | **Ish kunlari soni**.
- Auto: total days, weekend rest days. Manual: extra rest days (day checkboxes already exist). Work days = total − rest − extra.
- Footnote kept: "Namunaviy qiymatlar — tasdiqlangan ishlab chiqarish kalendari bilan tekshiriladi."
- **NEW checkbox "Korxonada shu oyda ish bo'lmadi"** with helper text "Belgilansa, tanlangan oyda barcha xodimlarning tabeldagi ishlangan kun va soatlari 0 bo'ladi." Effect: every Tabel row's worked days/volume = 0 and oklad = 0 for that month; uncheck restores previous manual values (store them, don't overwrite). Shown as a banner on Tabel and Maosh jami hisobi.
- Mock check: Nov 2026 → 5-day: 30 / 9 / 0 / 21; 6-day: 30 / 5 / 0 / 25 ✔ (equals weekends only).
- **Correction of the docx example, §E-1:** Dec 2026 is 5-day → 8 rest + 1 extra → **22**; 6-day → 4 rest + 1 extra → **26**. The docx text has them swapped; code and mock are right. Fix the wrong comment in `payroll.py::calendar_stats`.

### B7. Tabel (maosh_image5)
- Columns: T/R | Xodim nomi | Bo'lim nomi | Lavozimi | JShShIR | Ish turi | Haftasiga ish kuni | **Vaqtbaylar uchun:** Shu oydagi ish kunlari soni, Mehnat ta'tili va VML sabab ishlamagan kunlari, **Haq to'lanmaydigan ishlamagan kunlar (qo'lda)** | **Haqiqatda ishlangan kunlar yoki bajarilgan ish/xizmat miqdori (qo'lda)** | Belgilangan maosh miqdori | Haqiqatda hisoblangan oklad.
- Exactly **two manual columns** (outlined inputs with pencil icon): unpaid days, and actual days/volume. All others auto. For Ishbay/Kunlik rows the vaqtbay-only cells are "—" and disabled.
- "Haqiqatda ishlangan" is **prefilled** (ish kunlari − ta'til/VML − haq to'lanmaydigan) and may be overridden.
- Formulas (all verified on the mock): Vaqtbay: `oklad ÷ ish kunlari × haqiqatda ishlangan` (1 365 000 ÷ 26 × 24 = 1 260 000 ✔); Ishbay: `miqdor × narx` (450 × 3 500 = 1 575 000 ✔); Kunlik: `kunlar × kunlik stavka` (8 × 250 000 = 2 000 000 ✔).
- The label in the mock reads "Haq to'lanadigan ishlamagan kunlar" but the numbers behave as **unpaid** days (24 = 26 − 1 − 1, pay drops) — use "Haq to'lanmaydigan…" (§E-4).
- Ta'til/VML days come from the Mehnat ta'tili and VML sections (live link, §D); "Korxonada ish bo'lmadi" (B6) zeroes the row.

### B8. Mehnat ta'tili (maosh_image6)
Columns as drawn: identity | O'rtacha oylik daromad | O'rtacha kunlik daromad | Asosiy mehnat ta'tili kunlari (manual) | Imtiyozli ta'til: soni (manual), nomi (manual) | Qo'shimcha mehnat ta'tili kunlari (manual) | Jami ta'til kunlari: soni (auto), summasi (auto) | Qo'shimcha koeffitsiyent summasi (agar mavjud bo'lsa) (manual).
Formula: soni = asosiy + imtiyozli + qo'shimcha; summasi = soni × o'rtacha kunlik + koeffitsiyent summasi (1 day → 57 509,88 ✔). Feeds Tabel (days) and Maosh jami hisobi.

### B9. Vaqtincha mehnatga layoqatsizlik (maosh_image7)
Columns: identity | Sug'urta staji (oy) | O'rtacha oylik | O'rtacha kunlik | **Kasallik varaqasi raqami (manual)** | **Boshlangan sana (manual)** | **Tugagan sana (manual)** | Kasallikning kalendar kunlari | Nafaqa hisoblanadigan kunlar | Imtiyozli toifa (dropdown, "Imtiyoz mavjud emas") | Nafaqa hisoblash foizi (%) | **Kasallik varaqasi (PDF): Biriktirish + ko'rish + yuklab olish** | Ish beruvchi hisobidan | Davlat jamg'armasi hisobidan | Jami kasallik nafaqasi | Yil boshidan jami kasallik kunlari.
- Calendar days = end − start + 1; benefit = days × o'rtacha kunlik × % (57 509,88 × 3 × 60 % = 103 517,78 ✔).
- Split employer / state fund by a configurable "first N days paid by employer" (§F-5) — today the code always puts 100 % on the employer.
- Footnote: "Sug'urta staji xodim kartochkasidagi tasdiqlangan ma'lumotlar asosida olinadi" — see §F-8 for whether months at this company are added.
- **Multiple sheets in a month:** `PayrollRow` is unique per (year, month, section, employee), so one employee cannot have two sick sheets (or two trips) in a month. Allow several line items per employee for VML and Xizmat safari (sheet spanning two months → days allocated per month, PDF attached once).

### B10. Xizmat safari (maosh_image8)
Columns: identity (JShShIR) | Boshlanish sanasi (manual) | Tugash sanasi (manual) | Safar kunlari (auto) | Manzil (manual) | Maqsad (manual) | Sutkalik jami | Yo'l xarajatlari | Turar joy | Boshqa xarajatlar | Berilgan avans (all manual) | **Jami xarajat (auto)** | **Xizmat safari to'lovi: Xodimga to'lanadi / Xodim qaytaradi (auto)** | Buyruq raqami va sanasi (manual) | Hujjatlar (PDF) biriktirish/ko'rish/yuklab olish. Note "Summalar so'mda."
Formula: jami = sutkalik + yo'l + turar joy + boshqa; xodimga to'lanadi = max(0, jami − avans); xodim qaytaradi = max(0, avans − jami) (2 500 000 − 2 000 000 = 500 000 ✔). Needs the multi-line support from B9.

### B11. Ustamalar va mukofotlar (maosh_image9 — PARTIAL)
Visible header: identity | "Haqiqatda ishlagan oylik / O'rtacha oylik" | **Ustamalar** group (calculation base + ish staji, malaka, noqulay iqlim, zararli/og'ir mehnat, KPI, boshqa; % and so'm) | **Mukofot hisoblash bazasi** | **Mukofotlar** group (alohida muhim topshiriq, yil yakuni, chorak yakuni, bayram, ijodiy/innovatsion, yuqori natijalar; % and so'm) | Jami ustama va mukofot. The existing `bonus.html` already has both bases (`ustama_base`, `mukofot_base`). **[CONFIRM-IMG]** compare the existing table with the full image when it is re-sent.

### B12. Moddiy yordam va bo'naklar, Soliq hisob-kitoblari, Maoshdan ushlanmalar, JShDS forma — text unchanged; screenshots missing **[CONFIRM-IMG]**
Keep the HR3 behaviour (spravochniklar for aid type/base/method and advance type; Jami stavka default 12 % editable; ushlanma groups with (+); JShDS with growing privilege range and "Excelga eksport"). Only these changes:
- They become locked when the month is approved (B2) and feed Maosh jami hisobi live (§D).
- Moddiy yordam tax-free/taxable split drives the Soliq tax base.
- JShDS year-to-date columns accumulate January → selected month from the other sections.

### B13. Arxivdan fayl yuklash (maosh_image2)
Layout as mock: "Arxivlangan hisob-kitoblar — 2024-yildan oldingi davrlar"; accordion by year (2023, 2022, 2021 …); each year shows `FinAccount_{yil}.zip` + "Yillik ZIPni yuklab olish"; expanded year lists 12 months with `FinAccount_{yil}_{Oy}.xlsx` + "Yuklab olish". Year dropdown = last 3 calendar years + this option (already built).
Today: archive rows are **stub records** created for years 2022… (hard-coded "company started April 2022") and the download returns a fake CSV line when no file exists.
Required: build real files — each monthly file is the multi-sheet workbook from B4 generated from stored data; the yearly ZIP bundles the months; list only months that really have data, starting from the company's first data month (so a company that started in April 2022 starts at April 2022). Remove the hard-coded stub generation. If there is nothing older than the live window, hide the option's list instead of showing empty rows.

### B14. Data hygiene found in the current payroll code (must fix)
- `ensure_payroll_rows()` writes **invented demo values** into real tables for any month the user opens (sick sheet "KV-001" for the first employee, 10 % bonus, 1 000 000 aid, 1 350 000 deductions, a 5 000 000 fallback salary for staff-table seats, "paid = to_pay"). Move demo data into an explicit seed command; real months start empty/zero.
- Section values are copied once into JSON (`PayrollRow.values`) and never recalculated — editing Tabel does not change Maosh jami hisobi, i.e. the central promise "qolgan bo'limlar asosida avtomat to'ladi" is not met. See §D.

============================================================
C. DASHBOARD (docx last section; maosh_image15 is MISSING)
============================================================
New tab "HR moduli uchun dashboard". The docx gives the intent and allows changes/additions ("ehtimoliy… o'zgartirishingiz mumkin, qo'shishingiz mumkin"). No chart library exists in the project: vendor one locally (no CDN) or use plain SVG.
- Filters: Yil (last 3 years, default current); Qamrov switch **Korxona | Bo'limlar | Xodimlar**; "faqat tasdiqlangan oylar" toggle (default off; non-approved months marked "taxminiy").
- **Korxona kesimi:** KPI cards — hisoblangan daromad, ustamalar va mukofotlar, ushlanmalar, soliqlar (daromad solig'i, INPS, YAIT), xodim qo'liga to'langan, qarzlar (korxona/xodim), o'rtacha oylik, xodimlar soni, kasallik nafaqasi, ta'til to'lovlari, xizmat safari, moddiy yordam; 12-month trend chart; composition chart; comparison with the previous two years.
- **Bo'limlar kesimi:** table + bar chart per department (headcount, daromad, o'rtacha oylik, ustama, ushlanma, soliq); click → that department's trend and employees.
- **Xodimlar kesimi:** employee table (search, department filter, sortable). Selecting an employee opens a panel with the **whole selected year** (not one month): 12-month table (jami daromad, ustama/mukofot, ushlanma, soliq, qo'lga, to'langan), year totals, o'rtacha oylik, ta'til/kasallik kunlari, safarlar, qarz.
- All numbers come from the same computed payroll data as Maosh jami hisobi (§D); Excel export of the visible table.
- **[CONFIRM-IMG]** re-check against `image15` when re-sent; the layout above is a proposal.

============================================================
D. CALCULATION SPEC (new — makes Maosh jami hisobi truly automatic)
============================================================
Build one calculation module (`hr/payroll_calc.py`) used by screens, Excel import, archive build and dashboard. Recalculate on every save/import; store only manual inputs + month snapshot; computed values may be cached but must be invalidated on change.

Dependency order: Xodim ma'lumoti (snapshot) → Kalendar → Mehnat ta'tili + VML + Xizmat safari + Ustamalar/mukofotlar + Moddiy yordam/bo'naklar → Tabel (needs leave/VML days) → Soliq → Ushlanmalar → Maosh jami hisobi → JShDS (YTD).

Maosh jami hisobi per employee:
```
jami_daromad   = tabel_oklad + ta'til + VML_nafaqa + safar_to'lovi + ustama_mukofot + moddiy_yordam(soliq bazasiga qarab)
daromad_solig'i = soliq_bazasi × stavka (12 % default, editable per employee, minus imtiyoz)
INPS            = per Soliq section (default 0.1 %, configurable)
net (qo'lga)    = jami_daromad − daromad_solig'i − INPS − ushlanmalar
YAIT            = jami_daromad × 12 %   (employer cost, not deducted)
balans          = oy_boshi_korxona_qarzi − oy_boshi_xodim_qarzi + net − to'langan(+ avans/bo'nak ta'siri)
oy_oxiri_korxona_qarzi = max(0,  balans);  oy_oxiri_xodim_qarzi = max(0, −balans)
```
Opening debts = previous month's closing debts. Assumption on bo'nak types (confirm §F-4): "Ish haqi avansi" counts as already paid; "qaytariladigan qarz/boshqa" increases xodim qarzi; "Xizmat safari avansi" is netted inside Xizmat safari. Everything is rounded to tiyin (2 decimals), `Decimal` only.

============================================================
E. MISTAKES FOUND INSIDE THE SOURCE DOCS (decisions)
============================================================
1. **Docx Kalendar example swaps 5-day and 6-day** (Dec 2026: says 5-day → 4 rest → 26 work, 6-day → 8 rest → 22). Correct: 5-day = 8 weekend days + 1 extra → **22**; 6-day = 4 Sundays + 1 extra → **26**. Mock `maosh_image5` and the code are already right; tests must assert 22 / 26.
2. Docx lists "Maosh jami hisobi" twice and "Maosh hisoblash" + "Tabel" as separate tiles; the final set is the 12 tiles in image1/3/4 (Tabel replaces Maosh hisoblash).
3. Mock `maosh_image1` arithmetic: INPS summasi equals the income tax and is not subtracted from "Xodim qo'liga" (14 000 000 − 1 680 000 = 12 320 000). Implement the full formula (§D); the mock's numbers are layout-only.
4. Tabel label "Haq to'lanadigan ishlamagan kunlar" contradicts its effect (pay decreases) → use "to'lanmaydigan".
5. Mock numbers disagree between screens (Atajanov has 3 sick days in image7 but 0 leave/VML days in Tabel image5; VML shows 60 % for 60 months of staj). After the live links (§D) values differ from the mock; tests assert formulas, not the mock figures. Staj-to-percent table must be confirmed (§F-5).
6. JShShIR is masked (`********001`) in some screens (image1, 8) and full in others → keep **one** rule everywhere (default: full, as in the built system; §F-9).
7. Column order differs between mocks (Lavozimi/Bo'linma nomi swapped in image3; "Bo'linma" vs "Bo'lim" filter label). Standardise to T/R, Xodim nomi, Bo'lim nomi, Lavozimi, JShShIR; use "Bo'lim" everywhere in payroll.
8. Month name in the Cyrillic reference screens and some headings uses "Kalendarb", "Moddiy yordam v a bo'naklar" — typos; use the 12 official labels.

============================================================
F. OPEN QUESTIONS (each has the default that will be implemented if unanswered)
============================================================
1. Re-send `HR maosh.docx` images 10–15 (file is truncated). Default: keep HR3 behaviour for those sections (B12), dashboard as in §C.
2. Desired **buyruq template** (A8). Default: the proposed layout.
3. "Muddati o'tgan" deadline and who may cancel approval (B2). Default: month end; only admin with a reason.
4. Tax treatment: taxable part of moddiy yordam and of xizmat safari per-diem; INPS rate; how bo'nak types affect debts (§D). Default: as in §D, INPS 0.1 %, everything configurable.
5. Sick-leave %-by-staj table and the "first N days by employer" rule (B9). Default: table kept as configurable settings, first 3 days employer / rest state fund; the owner/accountant confirms values (the mock shows 60 % at 60 months).
6. Public holidays on weekdays: auto rest days or manual "qo'shimcha dam olish"? Default: manual only (matches the doc's example and mock numbers); offer a "Bayram kunlarini taklif qilish" helper that prefills but does not force.
7. May one person hold two simultaneous seats (ichki/tashqi o'rindoshlik)? Default: no (A10).
8. Does Sug'urta staji = prior tenure (card) **plus** months at this company? Default: yes, auto-added from the hire date.
9. Mask JShShIR? Default: show full everywhere.
10. Dashboard content (C) — confirm or send image15.
11. First tab label: "Kadrlar kartochkasi" (default) vs "Arxiv kadrlar kartochkasi".
12. Parent seat badge = roll-up of descendants (default, A4) vs own seats only.

============================================================
G. DATA MODEL / MIGRATIONS (summary)
============================================================
- `Department.closed_at`, `Workplace.closed_at` (soft close, A2/A3); employee/document text snapshot of department/position.
- `Employee.tabel_number` (unique), partial unique index on active `pinfl`.
- `PayrollPeriod` (status, approved_at/by) + audit log; `PayrollMonthCalendar.no_work` (B6).
- `EmployeeMonthSnapshot.tabel_number`, recalculated `avg_monthly` / `avg_daily`.
- Payroll lines: allow several lines per employee for VML and Xizmat safari (B9/B10); keep one row for the other sections.
- Archive: remove stub generation; real xlsx/zip builder (B13).
- Settings: income-tax default, INPS rate, YAIT rate, sick-leave tables, deadline day.

============================================================
H. TESTS AND DONE-WHEN
============================================================
Tests (extend `hr/tests.py`; run `python manage.py test hr` and `python manage.py check`):
1. Dept delete rules incl. soft-close with archived history; vacant seat delete; **a deleted seeded department/seat stays deleted after the next GET of the HR page (no re-seed)**; seat counts (A2–A4).
2. Hierarchy: parent select tree, cycle rejection, duplicate names, seats at every level (A5).
3. Draft staleness regression + seat data flow to contract/order/card/payroll (A6).
4. Order number = contract number, editable; no-duplicate numbering after deletions (A7).
5. Paper flow creates order, PDFs on card, upload of signed copy (A9).
6. Duplicate detection by PINFL and by passport; restore of dismissed card; DB constraint (A10).
7. "Barcha xodimlar" list + Excel export content (A11).
8. Calendar: Nov 2026 → 21/25, Dec 2026 → 22/26, "ish bo'lmadi" zeroes Tabel and restores (B6).
9. Tabel formulas for the three work types; leave/VML links; month roster by hire/dismissal dates (B5, B7).
10. Averages: ÷ 25.3 and 12-month average (B5).
11. Sick-leave calc and split; trip balance; several sheets/trips per month (B9, B10).
12. Summary formulas (§D), debt carry-over month to month, approved month is read-only, status colours (B2, B3).
13. Multi-sheet export → edit → import round-trip updates all sections; per-section import touches only that section; wrong month rejected (B4).
14. Archive builds real xlsx/zip from data and starts at the first data month (B13).
15. Dashboard totals equal the sum of monthly Maosh jami hisobi; employee-year panel equals the 12 monthly rows (C).
Done when: all items A1–A11 and B1–B14 behave as written, §C exists, no demo data appears in real months, `manage.py check` is clean and the test suite passes; screenshots at three window sizes attached for A1.

OUT OF SCOPE: live my.mehnat.uz / bank / tax-authority APIs; official production-calendar service; other modules (EHF, TMZ, Bank).

============================================================
APPENDIX — what each screenshot shows (read from the images)
============================================================
**HR kartochka kamchiligi**
- `kartochka_image1` — FinAccount shell, HR → Kadrlar kartochkasi; search block (Bo'lim, Lavozim, JShShIR, Ism, Familiya, Otasining ismi + Izlash); left "Bo'limlar" with tree (Bo'linma mavjud emas 0 / Kasanachilik 0 / Doktorlar bo'limi 2 / LOR 1 / Hamshiralar 0 / Tish doktorlar 0) — the edit icon shows on every row but the X only on the 0-count rows; right "Doktorlar bo'limi" table (Holat, JShShIR, Familiya va ism, Otasining ismi, Stavka, Ish haqi, Amallar) with 2 occupied + 2 vacant rows (orange "Xodimni rasmiylashtirish"); columns are cut, large empty area below.
- `kartochka_image2` — Russian-language tree "Отделы" with counts (Bo'linma 0, Kasanachilik 0, Doktorlar 1, Hamshiralar 0, Tish doktorlar 0, Buxgalteriya 1, Boshqaruv 1, Ombor 1, Texnik 0) and right pane "Buxgalteriya": Bosh buxgalter (31234567890123, Karimova Dilnoza, 1,00, 8 500 000) + Buxgalter **Vakant** (5 500 000) — count says 1, rows are 2; action buttons cut at the right edge.
- `kartochka_image3` — reference tree: "Бўлинма мавжуд эмас 0", "Doktorlar bo'limi 5" (expanded), children "Hamshiralar 2", "Tish doktorlar 0"; green "Бўлимни яратиш".
- `kartochka_image4` — reference "Иш жойини яратиш": Бўлинма dropdown listing Bo'linma mavjud emas, Kasanachilik, Doktorlar bo'limi (selected), then indented Tish doktorlar, Hamshiralar.
- `kartochka_image5` — wizard "2-qadam. Umumiy qoidalar", "E-1 -сон меҳнат шартномаси", Bo'lim = Doktorlar bo'limi, **Lavozim = Bosh mikrobiolog** (wrong), Stavka 1.00, hint "Tanlangan ish o'rnidan avtomatik olinadi".

**HR maosh**
- `maosh_image1` — Maosh jami hisobi, Noyabr 2026: 4 tabs, colour month strip (Yan–Sen green, Okt red, Noy yellow+outline, Dek blue), 12 tiles, buttons Excelga eksport / Excel import, search + Bo'lim filter, the 17-group column set (B3), totals 14 000 000 / 1 680 000 / 12 320 000 / paid 10 000 000, "Jami: 4 ta xodim", "Tasdiqlash", legend of 4 statuses.
- `maosh_image2` — archive mode: "Arxivlangan hisob-kitoblar, 2024-yildan oldingi davrlar", 2023 expanded with 12 `FinAccount_2023_<Oy>.xlsx` + Yuklab olish, ZIP `FinAccount_2023.zip` + "Yillik ZIPni yuklab olish", 2022/2021/2020 collapsed.
- `maosh_image3` — Xodim ma'lumoti, Dekabr 2026 (columns in B5, 4 employees; Ish turi/Haftasiga ish kuni dropdowns; averages 1 455 000 → 57 509,88 etc.).
- `maosh_image4` — Kalendar, Noyabr 2026: calendar + 5/6-day tables (30/9/0/21 and 30/5/0/25) + checkbox "Korxonada shu oyda ish bo'lmadi".
- `maosh_image5` — Tabel, Dekabr 2026 (B7; 22 / 26 work days; results 1 365 000, 1 575 000, 1 260 000, 2 000 000).
- `maosh_image6` — Mehnat ta'tili (B8).
- `maosh_image7` — VML with sheet KV-001, 01.12–03.12.2026, 60 %, 103 517,78 (B9).
- `maosh_image8` — Xizmat safari, Samarqand trip 01.12–03.12.2026, 2 500 000 cost, 2 000 000 avans, 500 000 to the employee, order 12-K / 30.11.2026 (B10).
- `maosh_image9_PARTIAL` — Ustamalar va mukofotlar: only the top ~60 % was recovered (B11).
