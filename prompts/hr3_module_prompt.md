# Prompt — FinAccount HR (updated TZ: “HR talab va taklif”)

Copy everything below the line into a new chat or agent and run it as the task.

---

You are a senior Django developer working in the existing FinAccount.uz repository (Django 5.2, templates, SQLite, current app shell and the HR module already built from HR 2). Implement **everything in the updated TZ `HR talab va taklif.docx`**, including every rule in the text and every control visible in its **17 mockups**. Do not invent a different payroll product. Do not drop a column because the table is wide.

SOURCE OF TRUTH (in this order):
1. The **17 mockup PNGs** in `hr3_tz_images/image1.png` … `image17.png` for **layout, chrome, and exact column sets**. Vision extract of every mockup: `hr3_image_vision_notes.md` (re-read the PNGs if notes conflict with a pixel).
2. Docx prose rules in `HR talab va taklif.docx` / `hr3_order.txt` / `hr3_extracted.txt` (PINFL, archive timing, disabled kelishish, spravochnik lists, 12% default, rename Tabel, etc.).
3. This prompt.
4. Existing FinAccount shell and the current HR module (personnel card, hire flows, documents). Reuse them. Change only what this TZ changes or adds.
5. Older `HR 2.docx` / `prompts/hr2_module_prompt.md` for hire/contract detail this update does not replace.

IMAGE RULES:
- Every payroll sub-section must match its mockup’s columns, Excel buttons, search/Bo'lim filter, footer “Jami: N ta xodim”, and Avtomatik / Qo'lda legend.
- **image4** shows a *short* Maosh jami hisobi summary; **image17** is the **full** Maosh jami hisobi — implement **image17**.
- image4 still labels tile 4 “Maosh hisoblash”; **image8 + T28** rename it to **Tabel** — ship **Tabel**.
- image1–3 govern department tree and Organization→e-contract auto-fill; image5 governs archive year mode.

GOAL (two parts):
A. **Fixes and rules for Kadrlar kartochkasi** (department tree, auto-fill from Organization, e-contract Save while my.mehnat.uz is offline, immediate Archive, PINFL as the person key).
B. **Full Maosh hisoblash / tabel** mode with year/month navigation and **12 sub-sections**, defaulting to **Maosh jami hisobi** for the current year and month.

UI labels: Uzbek Latin as in the mockups. Keep UZ | RU | EN on the shell. Do **not** call live my.mehnat.uz / my.soliq.uz. Excel import/export may be local files only. Mark auto vs manual columns exactly as the mockups (legend: Avtomatik ma'lumotlar / Qo'lda kiritiladigan maydonlar).

============================================================
A. KADRLAR KARTOCHKASI — CHANGES FROM THIS TZ
============================================================

### A1. Department hierarchy (T2, image1)
- At the start there is only **Bo'linma mavjud emas**.
- New departments choose a parent; if parent is **Bo'linma mavjud emas**, the department is a top-level branch under that root.
- If a second department picks the first department as **Asosiy bo'linma**, it opens **under** the first (tree, not a flat list).
- image1 shows: root **Bo'linma mavjud emas** (count 0) → **Doktorlar bo'limi** (6, selected, expanded) → children **Hamshiralar** (3), **Tish doktorlar** (0). Counts are employee headcounts (or occupied seats) for that node.
- **Close/delete a department** only when it has **zero employees**.
- **Close the “Bo'linma mavjud emas” root usage** (or remove that empty root branch) only when there are **zero departments** under it. Do not allow orphaning occupied seats.

### A2. Auto-fill primary data (T3, image2, image3)
- Any field that was entered once elsewhere must **pre-fill** when it appears again. User may edit, but must not retype from scratch.
- Example called out in the TZ: electronic contract **Ish beruvchi rahbarining F.I.Sh.** must come from **Tashkilot ma'lumotlari → Rahbar / Bosh buxgalter → Rahbar** (image2 shows “Rahimov Aziz” + Saqlash; image3 shows the contract field filled as **ATAJANOV MANSUR RAXIMOVICH** in the mock — in the product, use the **saved Organization director**, not a hard-coded name).
- Apply the same auto-fill rule to other repeated fields (company name, STIR, address, employee PINFL/F.I.Sh. when reopened, etc.).

### A3. Electronic contract while my.mehnat.uz is offline (T4)
- Keep the button **Xodim bilan kelishish**, but **disabled**.
- Under it, red text **Jarayonda**.
- Add an enabled **Saqlash** next to it.
- On **Saqlash**:
  - Persist the full contract draft and all entered data onto the employee’s personal card.
  - Generate **contract PDF** and **hire order PDF** and store them in **Hujjatlar**.
  - Opening the eye (Ko'rish) on the card shows all sections in the TZ order.
- On later **Ishdan bo'shatish**, auto-generate and store the **dismissal order PDF** the same way.

### A4. Archive cards (T5)
- Next to **Kadrlar kartochkasi**, add mode/section **Arxiv kartochkalar** (not only a year-end dump).
- When an employee is dismissed, the card moves to **Arxiv kartochkalar immediately**.
- The workplace seat becomes **Vakant** at once.

### A5. PINFL is the person key (T6)
- All person data is keyed by **JShShIR / PINFL**.
- Flow: dismiss → card to archive → later hire with the **same PINFL** → **restore the same card** with new hire data; old contracts and orders **remain** and new ones are **added**. Never create a second card for the same PINFL.

============================================================
B. MAOSH HISOBLASH / TABEL — SHELL (T7–T22, image4)
============================================================

### B1. Entry
- HR page keeps two top modes:
  - **Kadrlar kartochkasi**
  - **Maosh hisoblash / tabel** (this section; active in payroll mockups)
- Subtitle stays: *Xodimlar bilan ishlash va kadrlar hisobini yuritish*.

### B2. Year control (T8, T23, image4, image5)
- Top **Yil** dropdown.
- Options: **last 3 calendar years** (e.g. 2026, 2025, 2024) **plus** **Arxivdan fayl yuklash**.
- Changing a live year reloads all sub-section data for that year.
- Choosing **Arxivdan fayl yuklash**:
  - Month strip **disappears**.
  - Show **Arxivlangan hisob-kitoblar** with note like “2024-yildan oldingi davrlar” (image5).
  - Accordion **by year** (2023, 2022, …). Expanding a year lists **12 months**, each with Excel name + **Yuklab olish**.
  - Per year: zip name + **Yillik ZIPni yuklab olish**.
  - Archive years/months available for download start from the company’s first data month (example in TZ: company started April 2022 → archive download starts April 2022, not earlier empty months).

### B3. Month strip (image4)
- Under the year: **12 month buttons** (Yanvar … Dekabr). Active month is filled blue.
- Default on open: **current year + current month**.

### B4. Sub-section grid (exactly these 12, image4)
Order and labels as drawn (T9–T21; T28 renames the 4th tile):

1. **Maosh jami hisobi** — default active when entering the mode (T22).
2. **Xodim ma'lumoti**
3. **Kalendar**
4. **Tabel** (rename from “Maosh hisoblash” — T28)
5. **Mehnat ta'tili**
6. **Vaqtincha mehnatga layoqatsizlik**
7. **Xizmat safari**
8. **Ustamalar va mukofotlar**
9. **Moddiy yordam va bo'naklar**
10. **Soliq hisob-kitoblari**
11. **Maoshdan ushlanmalar**
12. **JShDS forma**

Active tile is blue; others white with border.

### B5. Shared chrome for every payroll table (images 4, 6, 8–17)
- Section title = active tile name + “ — {Oy} {Yil}”.
- Buttons: **Excel shablonni yuklash**, **Excel faylni import qilish** (JShDS also has **Excelga eksport** — image16).
- Search: **Xodimni qidirish...**
- Filter: **Bo'lim: Barchasi** (or Bo'linma).
- Footer: **Jami: N ta xodim**.
- Legend checkboxes (informational styling): **Avtomatik ma'lumotlar** (filled/gray cells) and **Qo'lda kiritiladigan maydonlar** (outlined/editable cells).
- Wide tables scroll horizontally; do not hide columns.

============================================================
B6. XODIM MA'LUMOTI (T24–T25, T32, image6)
============================================================
- Snapshot of card data **for that month**. Later card edits must **not** rewrite past months.
- Columns (as mock + TZ):
  - T/R, Xodim nomi, Lavozimi, Bo'linma/Bo'lim nomi, JShShIR
  - Ish o'rni tashkil qilingan sana
  - Codes / status fields shown in the mock (keep as in image6)
  - **Ish turi** spravochnik: `1-Vaqtbay` | `2-Ishbay` | `3-Kunlik`
  - **Haftasiga ish kuni** spravochnik (only meaningful for Vaqtbay): `5 kun` | `6 kun`
  - Belgilangan maosh miqdori
  - **O'rtacha oylik** and **O'rtacha kunlik** (TZ: “25.3 qismi o'rtacha kunlik”)
- **NEW (T32):** add on the **employee card** a field **Ishga kirgunga qadar sug'urta staji** (manual number, months). Same value appears as a column here and feeds sick-leave calculations (image10).

============================================================
B7. KALENDAR (T26–T27, image7)
============================================================
- Smallest section: month calendar for the selected year/month (image7: Dekabr 2026).
- Auto-fill for **5 kunlik** and **6 kunlik** weeks:
  - Jami kunlar (from calendar)
  - Dam olish kunlari (auto)
  - **Qo'shimcha dam olish kunlari** (manual)
  - Ish kunlari = jami − dam olish − qo'shimcha dam olish
- TZ example for December 2026: 31 days; 5-day → 4 rest + 1 extra (31-Dec) → **26** work days; 6-day → 8 rest + 1 extra → **22** work days.
- Footnote as in mock: values checked against the approved production calendar (may start with computed defaults).

============================================================
B8. TABEL (T28–T29, image8)
============================================================
- Title **Tabel** (not “Maosh hisoblash”).
- Auto from employee info + calendar + leave/sick:
  - T/R, Xodim nomi, Bo'lim nomi, Lavozimi, JShShIR, Ish turi, Haftasiga ish kuni
  - Shu oydagi ish kunlari soni
  - Mehnat ta'tili / VML ishlamagan kunlari (as in mock)
  - Belgilangan maosh (oklad) miqdori — meaning depends on Ish turi (vaqtbay = oklad; ishbay = per unit; kunlik = per day)
  - Haqiqatda hisoblangan oklad
- **Manual** (exactly two editable ideas in TZ; mock shows editable inputs for unpaid/other days and actual worked days or volume): keep those as the hand-filled columns; everything else locked/auto.

============================================================
B9. MEHNAT TA'TILI (T30–T31, image9)
============================================================
- Employee identity columns auto.
- Manual: Asosiy mehnat ta'tili kunlari; Imtiyozli mehnat ta'tili (soni + nomi); Qo'shimcha mehnat ta'tili kunlari.
- Auto/calc: O'rtacha oylik / kunlik daromad; Jami ta'til kunlari (soni + summasi); Qo'shimcha koeffitsiyent summasi — as drawn.

============================================================
B10. VAQTINCHA MEHNATGA LAYOQATSIZLIK (T33–T34, image10)
============================================================
- Manual only: **Kasallik varaqasi raqami**, **Kasallik boshlangan sana**, **Kasallik tugagan sana**, plus **PDF biriktirish** for the sick sheet.
- Auto: employee block, Sug'urta staji (oy) from card, averages, calendar/benefit days, privilege category, %, employer vs state fund shares, jami nafaqa — as in image10.
- Note in mock: sug'urta staji comes from the employee card.

============================================================
B11. XIZMAT SAFARI (T35–T36, image11)
============================================================
- No brand-new master data type beyond trip rows; mark which columns are auto vs manual per image11.
- Columns include: dates, Safar kunlari, Manzil, Maqsad, Sutkalik jami, Yo'l xarajatlari, Turar joy, Boshqa xarajatlar, Berilgan avans, Jami xarajat, Xodimga to'lanadi / Xodim qaytaradi, Buyruq raqami va sanasi, Hujjatlar (PDF biriktirish).

============================================================
B12. USTAMALAR VA MUKOFOTLAR (T37, image12)
============================================================
- Auto: identity, current oklad / average income.
- Manual/calc grid:
  - Ustama hisoblash tartibi (e.g. Oklad)
  - Ustamalar % / so'm: ish staji, malaka, noqulay iqlim, zararli/og'ir mehnat, KPI, boshqa
  - Mukofotlar % / so'm: alohida muhim topshiriq, yil yakuni, chorak yakuni, bayram, ijodiy/innovatsion, yuqori natijalar
  - Jami ustama va mukofot

============================================================
B13. MODDIY YORDAM VA BO'NAKLAR (T38–T42, image13)
============================================================
Spravochniklar (exact lists from TZ):

**Moddiy yordam turi**
1. Xodimning oila a’zosi vafoti munosabati bilan  
2. Xodim vafot etganda uning oila a’zolariga  
3. Farzand tug‘ilishi munosabati bilan  
4. Xodimning nikohi munosabati bilan  
5. Xodim yoki farzandini davolash uchun  
6. Mehnatda mayib bo‘lish yoki kasb kasalligi munosabati bilan  
7. Pensiyaga chiqish munosabati bilan  
8. Qishloq xo‘jaligi mahsulotlarini xarid qilish uchun  
9. Mehnat ta’tiliga chiqish munosabati bilan  
10. Boshqa moddiy yordam  

**Hisoblash bazasi:** 1-Oklad | 2-O‘rtacha daromad | 3-Aniq summa  
**Hisoblash usuli:** 1-foiz | 2-baravar  

**Bo‘nak turi**
1. Ish haqi avansi  
2. Xodimga berilgan qaytariladigan qarz  
3. Xo‘jalik xarajatlari uchun berilgan avans  
4. Xizmat safari uchun berilgan avans  
5. Boshqa qaytariladigan bo‘nak  

Table also tracks tax-free / taxable parts, previous debt, advance date/amount/repaid/remaining (image13). Footnote: tax incentive may need verification.

============================================================
B14. SOLIQ HISOB-KITOBLARI (T43–T44, image14)
============================================================
- Columns: identity, Daromad, Daromad solig'i (Jami stavka, Imtiyoz, Hisoblangan soliq), Yagona ijtimoiy to'lov, INPS (majburiy / ixtiyoriy), Jami ushlanma.
- **Jami stavka** defaults to **12%** automatically but remains manually editable.
- Imtiyoz nomi and stavkalar are manual where the mock shows editable cells.
- Note: social tax is employer-side; mandatory INPS rolls into JShDS as noted on the mock.

============================================================
B15. MAOSHDAN USHLANMALAR (T45, image15)
============================================================
- Identity + Qo'lga tegishli daromad (auto).
- Repeatable deduction groups **Ushlanma 1**, **Ushlanma 2**, … each with Turi, Asosi, Foizi, Summasi.
- Blue **(+)** adds another ushlanma column group.
- Jami ushlanma.
- Examples in mock: Aliment, Sud/MIB.

============================================================
B16. JShDS FORMA (T46–T47, image16)
============================================================
- Almost everything auto from other sections / card.
- If the employee has **2+ tax privileges**, the **Soliq imtiyozlari** block grows to match (multiple privilege rows/columns).
- Extra export button **Excelga eksport**.
- Columns as in image16 (person type, status in period, contract type, stavka, workplace type, YTD and period income, JShDS totals, privilege number and non-taxable amounts).
- Footer note: YTD from year start; report period = selected month; amounts in so'm.

============================================================
B17. MAOSH JAMI HISOBI (T48–T49, image4, image17)
============================================================
- Default landing view for Maosh hisoblash / tabel.
- Aggregates all other sub-sections for the selected month.
- Columns include (image17): identity, opening debt, tabel-based base salary, leave pay, disability pay, trip pay, bonuses, material aid, advances, **Jami hisoblangan daromad**, JShDS %, JShDS amount, INPS, other deductions, **To'lovga** (net), closing debt, **To'langan summa** (manual input in mock).
- Totals row for money columns where the mock shows **Jami**.

============================================================
DATA / BEHAVIOUR RULES
============================================================
- Month snapshots are immutable relative to later card edits (T25).
- PINFL uniqueness and archive restore (T6).
- Auto-fill from Organization and prior entry (T3).
- Department tree close rules (T2).
- Guest vs registered: follow existing FinAccount guest_stop for irreversible sends if already used elsewhere; payroll Save/import for registered (or admin) users.
- Persist SQLite models for: payroll periods (year/month), employee month snapshots, calendar extras, tabel lines, leave, sick leave (+ PDF), trips (+ PDF), allowances/bonuses, aid/advances, tax lines, deductions, JShDS rows, archive Excel/ZIP metadata.
- Seed enough demo rows to match the mock tables (about 4 employees) so every screen is reviewable.

============================================================
OUT OF SCOPE / STUBS
============================================================
- Live my.mehnat.uz / bank payout APIs.
- Real production-calendar authority API (compute locally; footnote allowed).
- Do not rebuild non-HR modules.

============================================================
DONE WHEN
============================================================
1. image1 department tree works with parent/child and close rules.
2. Organization Rahbar auto-fills e-contract director; Saqlash works with disabled “Xodim bilan kelishish” + red Jarayonda; PDFs land on the card; dismissal order PDF auto-saves.
3. Dismissed cards go to **Arxiv kartochkalar** immediately; seat vacant; same PINFL restores one card with history kept.
4. Maosh hisoblash / tabel opens on **Maosh jami hisobi** for current year/month; all 12 tiles match image4; Tabel is renamed.
5. Year archive mode matches image5 (zip + monthly Excel download; start month respects company start).
6. Each of images 6–17 is implemented with the listed columns, auto vs manual legend, search/department filter, and Excel template/import buttons.
7. Sug'urta staji exists on the employee card and flows to Xodim ma'lumoti + sick leave.
8. `manage.py test` covers the new rules that are testable without Excel binaries; `manage.py check` is clean.

When something in a screenshot conflicts with a one-line sentence, **follow the screenshot for layout/columns** and the sentence for business rules (PINFL, archive timing, disabled kelishish, stavka 12%, spravochnik lists).
