# TZ — FinAccount HR 5: Maosh hisoblash / Tabel / Dashboard — defects, additions, full spec (v2, all 15 screenshots read)

Status: DRAFT for owner review. Nothing in this TZ has been implemented yet.
Prepared from: `HR maosh (1) (1).docx` (complete: text + 15 screenshots) and `HR maosh.docx` (truncated older copy of the same document), cross-checked against the current code in `hr/` and `templates/hr/payroll/`.
Relation to `prompts/hr4_fixes_tz.md`: **this file replaces its parts B, C, D, E, F (payroll / dashboard / calculation / source mistakes / open questions)**. Part A of hr4 (Kadrlar kartochkasi defects A1–A11) is unchanged and still valid. Where hr4 and this file disagree, this file wins (list of changes in §0.3).
Copy everything below the first line `---` into an agent chat to implement it, after the open questions in §9 are answered (or accept the stated defaults).

---

You are a senior Django developer in the existing FinAccount.uz repository (Django 5.2, templates, SQLite, HR module HR 2 + HR 3 already built, payroll in `hr/payroll*.py` and `templates/hr/payroll/`).
Implement this TZ. Do not rebuild what already works. Every item says what is wrong today and what must be true afterwards.

SOURCE OF TRUTH (in this order):
1. Screenshots `hr5_tz_images/maosh_image1..15.png` (zoomed crops of every table are in `hr5_tz_images/crops/`). Details and verified numbers are in the Appendix.
2. Docx prose: `hr4_maosh_extracted.txt` (text of both docx files is identical — verified).
3. This TZ (it also corrects mistakes found inside the source, §7).
4. Older HR 3 TZ (`prompts/hr3_module_prompt.md`) only where this file is silent.

UI language: Uzbek Latin labels exactly as in the mock-ups; keep UZ | RU | EN switching; every new string must exist in all three languages.
Money: `Decimal`, rounded to 2 decimals (tiyin) with `ROUND_HALF_UP`. Do not call live my.mehnat.uz / my.soliq.uz / bank APIs.

============================================================
0. READ FIRST — source health, what is new, what changed
============================================================

### 0.1 Files analysed
| File | Health | Notes |
|---|---|---|
| `HR maosh (1) (1).docx` (11.8 MB, saved 17.12.2026 12:27) | **complete**, 15 images | the authoritative version |
| `HR maosh.docx` (6.4 MB, saved 17.12.2026 11:23) | **corrupt / truncated** — no zip end record, cut inside image9 | same text, `image1–8` byte-identical to the complete file; nothing unique. Ignore it; do not try to repair it |

All 15 images were extracted and read. `hr5_tz_images/maosh_image1..15.png` is the full set.

### 0.2 What the 7 newly readable screenshots added (previously `[CONFIRM-IMG]` in hr4)
image9 Ustamalar va mukofotlar (full), image10 Moddiy yordam va bo'naklar, image11 Soliq hisob-kitoblari, image12 Maoshdan ushlanmalar, image13 JShDS forma, image14 Maosh jami hisobi (confirms image1), image15 **Dashboard** (4 scopes, 12 KPI cards, two charts).

### 0.3 Decisions in hr4 that this TZ changes
| hr4 | Was | Now |
|---|---|---|
| E-3 / §D net formula | INPS subtracted from net; mock called "arithmetic error" | **Wrong.** image11 footnote: "Majburiy INPS JShDS tarkibida — qayta qo'shilmaydi". INPS 0.1 % is *inside* the 12 % JShDS and is **not subtracted again**. Net = jami daromad − JShDS − ixtiyoriy INPS badal − ushlanmalar. The real error in the mock is the INPS *amount* (600 000 instead of 5 000), see §7 M2 |
| B11 | Ustamalar columns guessed from code | replaced by the real column set (§3.8) — several columns differ from the code |
| B12 | "text unchanged, screenshot missing" | real column sets for Moddiy yordam, Soliq, Ushlanmalar, JShDS (§3.9–3.12); several things change (multi-line ushlanma, multi-imtiyoz, YAIT block, YTD columns) |
| C Dashboard | 3 guessed scopes | **4 scopes: Korxona / Bo'linma / Bo'lim / Xodim**, filters Yil + Taqqoslash, exact KPI set (§5) |
| F-1, F-10, F-11 | open | closed by the screenshots (first tab label still open, §9) |

============================================================
1. GLOBAL (all payroll screens)
============================================================

### G1. Top tabs
Final 4 tabs: **Kadrlar kartochkasi | Arxiv kartochkalar | Maosh hisoblash / tabel | HR moduli uchun dashboard**.
image1/4/9/14/15 show the first tab as "Arxiv kadrlar kartochkasi" which duplicates the second tab — treat as a typo, keep "Kadrlar kartochkasi" (§9-1). image2/3/5–8/10–13 show only 2 tabs — older chrome, ignore. Today `_hr_mode_tabs.html` has 3 tabs; add the dashboard tab (`/hr/dashboard/`).

### G2. Year dropdown and archive
Year select = last 3 calendar years + "Arxivdan fayl yuklash" (exists). Selecting a year changes all data to that year. Archive mode hides the month strip and sub-section buttons (image2). See §4.

### G3. Month strip with status colours — on every sub-section (image1, 4, 9, 14)
Green *Tasdiqlangan*, red *Muddati o'tgan*, yellow *Tasdiqlash kutilmoqda*, blue *Muddati kelmagan*; selected month has a dark outline. Legend + "Tasdiqlash" button under Maosh jami hisobi (§3.1). Rules in §3.1. Today the strip is neutral (no status).

### G4. Section buttons (12, two rows) — final labels
Maosh jami hisobi | Xodim ma'lumoti | Kalendar | **Tabel** | Mehnat ta'tili | Vaqtincha mehnatga layoqatsizlik | Xizmat safari | Ustamalar va mukofotlar | Moddiy yordam va bo'naklar | Soliq hisob-kitoblari | Maoshdan ushlanmalar | JShDS forma.
The old label "Maosh hisoblash" must not appear anywhere (image3 still shows it) — docx: "Ushbu bo'lim nomini 'Maosh hisoblash'dan 'Tabel'ga o'zgartirish lozim." Landing section when the module opens = **Maosh jami hisobi, current year + current month**.

### G5. Common column prefix and cell conventions
Every section table starts with: **T/R | Xodim nomi | Bo'lim nomi | Lavozimi | JShShIR** (same order everywhere; image3/13 swap or drop columns — standardise, §7 M7). Cells: grey fill = Avtomatik ma'lumotlar, outlined white input = Qo'lda kiritiladigan maydonlar (legend at the bottom of every table, already in mocks), pencil icon in the header of a manual column. Footer "Jami: N ta xodim". Search box "Xodimni qidirish…" + "Bo'lim: Barchasi" filter. Subtitle "Namunaviy hisob-kitob. Summalar so'mda." is a mock note — show a neutral "Summalar so'mda." only.
JShShIR: full everywhere (one rule, §9-9).

### G6. Month roster by dates
A month lists employees with `hired_at ≤ last day of month` and (`dismissed_at` empty or `≥ first day of month`). Today `active_employees()` lists everyone active *now* in every month.

### G7. Approved month = locked
After "Tasdiqlash": all inputs disabled, imports disabled, banner "Oy tasdiqlangan". Cancel = admin + reason, audit-logged. (hr4 B2 stays; model `PayrollPeriod`.)

### G8. Demo data must never enter real months
`ensure_payroll_rows()` today writes invented values into real tables (sick sheet "KV-001", 10 % bonus, 1 000 000 aid, 500 000 opening debt, aliment 1 250 000 + 100 000, a 5 000 000 fallback salary, "paid = to_pay") and creates archive stubs from 2022. **The mock-ups in this document were obviously produced from exactly that seed** (5 000 000 / 4 000 000 / 3 000 000 / 2 000 000, KV-001, 1 350 000). Move the seed to an explicit management command (`seed_hr_demo`); real months start empty/zero; remove stub archive creation.

============================================================
2. DATA FLOW — one calculation, all screens
============================================================
Today every section stores its own copied values in `PayrollRow.values` and nothing is recalculated, so editing Tabel does not change Maosh jami hisobi. Build **`hr/payroll_calc.py`** (pure functions, `Decimal`) used by screens, Excel import, archive build and dashboard. Store only manual inputs + the month snapshot; computed values are derived (cached only if invalidated on save/import).

Dependency order (each layer reads only layers above it):
```
Xodim ma'lumoti (snapshot) → Kalendar
 → Mehnat ta'tili, VML, Xizmat safari, Ustamalar va mukofotlar, Moddiy yordam + bo'naklar
 → Tabel (needs leave/VML working days)
 → Soliq hisob-kitoblari (JShDS, INPS, YAIT)
 → Maoshdan ushlanmalar (needs net after JShDS)
 → Maosh jami hisobi → JShDS forma (YTD) → Dashboard
```
Formulas are in §6. Section screens show results of the calc, they never hold their own copy.

============================================================
3. SECTION-BY-SECTION CHANGES (columns exactly as in the screenshots)
============================================================
Legend: **A** automatic, **M** manual. "Today" = current code.

### 3.1 Maosh jami hisobi (image1, image14)
Buttons: **Excelga eksport qilish**, **Excel faylni import qilish** (not "shablon"). Excel semantics = §4. Columns in this order (replaces the 21 current columns in `summary.html`):
| # | Column | Source |
|---|---|---|
| 1–5 | T/R, Xodim nomi, Bo'lim nomi, Lavozimi, JShShIR | A |
| 6–7 | **Oy boshiga:** Korxona qarzi, Xodim qarzi | A (= previous month's closing) |
| 8 | Tabel bo'yicha hisoblangan ish haqi | A (Tabel) |
| 9 | Mehnat ta'tili | A |
| 10 | Vaqtincha mehnatga layoqatsizlik | A (jami nafaqa) |
| 11 | Xizmat safari to'lovi | A (xodimga to'lanadi) |
| 12 | Ustamalar va mukofotlar | A |
| 13 | Moddiy yordam | A |
| 14 | Avans va bo'nak to'lovlar (label is unreadable in the mock: "Avans to'lovga to'lovlar", §9-4) | A |
| 15 | **Jami hisoblangan daromad** | A |
| 16–17 | Daromad solig'i stavkasi (%), Daromad solig'i summasi | A (Soliq) |
| 18 | INPS summasi | A — **informational, part of JShDS, not subtracted** (§6) |
| 19 | Maoshdan ushlanmalar | A |
| 20 | **Xodim qo'liga hisoblangan maosh** | A |
| 21–22 | **Oy oxiriga:** Korxona qarzi, Xodim qarzi | A — fix duplicate header, §7 M3 |
| 23 | **To'langan summa** | **M — the only manual column** (outlined input) |
| 24–25 | YAIT stavkasi (%), YAIT summasi | A, employer-side, visually separated, information only |
Totals row "Jami" in bold; "Jami: N ta xodim"; bottom-right **Tasdiqlash**; legend "Maosh statusi (oylar)" with the 4 colours; horizontal scroll with sticky T/R + Xodim nomi.
**Tasdiqlash (new):** button → modal with totals (jami daromad, JShDS, ushlanma, qo'lga, to'langan, qarzlar) + warnings. Hard errors block: missing actual days in Tabel for a vaqtbay employee, sick sheet without both dates, negative net, unresolved Excel import errors. Disabled for future months. Status rules: Tasdiqlangan = approved; Muddati o'tgan = earlier than current month and not approved; Tasdiqlash kutilmoqda = current month not approved; Muddati kelmagan = future (configurable deadline, §9-3). Model `PayrollPeriod(year, month, status, approved_at, approved_by)` + `PayrollAudit`.

### 3.2 Xodim ma'lumoti (image3)
Everything is pulled from the employee card and **frozen for that month**; later card edits never rewrite closed months (new months pick up the new data).
Columns: T/R | Xodim nomi | Lavozimi | Bo'linma nomi | JShShIR | Ish o'rni tashkil qilingan sana | Jismoniy shaxs turi ⓘ | Hisobot davridagi holati ⓘ | Shartnoma turi ⓘ | Ish vaqti / stavka ⓘ | Ish o'rni turi ⓘ | **Tabel raqami ⓘ (new — on the screenshot only, not in the docx text)** | Ish turi ⓘ (M dropdown 1-Vaqtbay, 2-Ishbay, 3-Kunlik) | Haftasiga ish kuni ⓘ (M dropdown 5 kun / 6 kun, **only for Vaqtbay**, otherwise "–" disabled) | Belgilangan maosh miqdori ⓘ | O'rtacha oylik maosh (oxirgi 12 oy) ⓘ | O'rtacha kunlik maosh (25.3 ga bo'lingan) ⓘ | **Sug'urta staji (oy)** (new column required by the docx note, not drawn on the screenshot).
- Each ⓘ opens a tooltip/popover with the code table (reuse JShDS reference codes; mock shows only "1").
- Belgilangan maosh: Vaqtbay = oklad, Ishbay = narx per unit (3 500), Kunlik = per-day rate (250 000).
- **Formulas (verified on the mock):** O'rtacha oylik = average gross monthly income of the previous 12 months (fewer months → average of available; none → belgilangan maosh); **O'rtacha kunlik = O'rtacha oylik ÷ 25.3** (1 455 000 → 57 509,88; 1 520 000 → 60 079,05; 1 530 000 → 60 474,31; 1 224 000 → 48 379,45). Today the code divides salary by the work days of the month and sets avg_monthly = salary — wrong.
- **Tabel raqami:** unique per employee, assigned at hire (next free), kept on re-hire, editable by HR admin with a uniqueness check; also shown on the employee card and printed on Tabel.
- **Sug'urta staji = "Ishga kirgunga qadar sug'urta staji"** (new manual number-of-months field on the employee card, hire wizard step 1 and card edit) **+ months at this company** (§9-8). Docx ESLATMA.

### 3.3 Kalendar (image4) — see hr4 B6, unchanged, plus
- Left: month calendar (Du Se Ch Pa Ju Sh Ya, prev/next arrows). Right: two tables "5 kunlik ish haftasi" and "6 kunlik ish haftasi": Shu oydagi jami kunlar soni | Dam olish kunlari soni | Qo'shimcha dam olish kunlari soni | **Ish kunlari soni** = jami − dam olish − qo'shimcha.
- Auto: jami, dam olish. Manual: qo'shimcha (pick days on the calendar).
- Checkbox **"Korxonada shu oyda ish bo'lmadi"** + helper "Belgilansa, tanlangan oyda barcha xodimlarning tabeldagi ishlangan kun va soatlari 0 bo'ladi." Effect: all Tabel actual days/volume = 0 and oklad = 0; unchecking restores the previous manual values (they are stored, not overwritten). Banner on Tabel and Maosh jami hisobi.
- **Verified:** Nov 2026 → 5-day 30/9/0/**21**, 6-day 30/5/0/**25**. Dec 2026 (1 Dec = Tuesday) → weekends: 8 (Sat 5,12,19,26 + Sun 6,13,20,27) and 4 Sundays; with 31-Dec extra rest → **5-day = 22, 6-day = 26**. The docx text has them swapped (§7 M1). Fix the wrong comment in `payroll.py::calendar_stats` and assert 22 / 26 in a test.

### 3.4 Tabel (image5) — hr4 B7 stays
Columns: T/R … JShShIR | Ish turi | Haftasiga ish kuni | **Vaqtbaylar uchun:** Shu oydagi ish kunlari soni, Mehnat ta'tili va VML sabab ishlamagan kunlari, **Haq to'lanmaydigan ishlamagan kunlar (M)** | **Haqiqatda ishlangan kunlar yoki bajarilgan ish/xizmat miqdori (M)** | Belgilangan maosh miqdori | **Haqiqatda hisoblangan oklad**. Exactly two manual columns; Ishbay/Kunlik rows show "—" disabled in the vaqtbay-only cells. "Haqiqatda ishlangan" is prefilled (ish kunlari − ta'til/VML − to'lanmaydigan) and overridable.
Formulas (verified): Vaqtbay `oklad ÷ ish kunlari × haqiqatda` (1 365 000 ÷ 26 × 24 = 1 260 000); Ishbay `miqdor × narx` (450 × 3 500 = 1 575 000); Kunlik `kunlar × stavka` (8 × 250 000 = 2 000 000). Header label must read "Haq **to'lanmaydigan** ishlamagan kunlar" (mock says "to'lanadigan" but the numbers treat them as unpaid: 26 − 1 − 1 = 24).
Leave/VML days come **live** from §3.5/§3.6 and count only the **working days of the employee's schedule** inside the period (calendar days stay in the VML screen).

### 3.5 Mehnat ta'tili (image6) — hr4 B8 stays
M: asosiy kunlari, imtiyozli kunlar (soni, nomi), qo'shimcha kunlari, qo'shimcha koeffitsiyent summasi; A: jami soni, jami summasi. Formula: soni = asosiy + imtiyozli + qo'shimcha; summasi = soni × o'rtacha kunlik + koeffitsiyent summasi (1 kun → 57 509,88 ✔).

### 3.6 Vaqtincha mehnatga layoqatsizlik (image7) — hr4 B9 stays, with these confirmations
- Docx: **only** Kasallik varaqasi raqami, Boshlangan sana, Tugagan sana are manual; everything else automatic. The screenshot additionally shows **Imtiyozli toifa** as a dropdown ("Imtiyoz mavjud emas") — decision: preselected from the employee card (auto), HR may change it; it is the only extra manual field (§7 M18).
- Columns: Sug'urta staji (oy) ⓘ | O'rtacha oylik | O'rtacha kunlik | raqami (M) | boshlangan (M, date picker) | tugagan (M) | Kasallikning kalendar kunlari | Nafaqa hisoblanadigan kunlar | Imtiyozli toifa | Nafaqa hisoblash foizi (%) | **Kasallik varaqasi (PDF): Biriktirish + yuklab olish + ko'rish** | Ish beruvchi hisobidan | Davlat jamg'armasi hisobidan | Jami kasallik nafaqasi | Yil boshidan jami kasallik kunlari.
- Verified: 3 kalendar kun × 57 509,88 × 60 % = 103 517,78. Staj → % table and "first N days by employer" must be settings (§9-5); the mock shows 60 % at 60 months (boundary value) and 100 % employer share for 3 days.
- Several sick sheets per employee per month must be possible (hr4 B9 multi-line); PDF attached per sheet.

### 3.7 Xizmat safari (image8) — hr4 B10 stays
M: boshlanish/tugash sanasi, manzil, maqsad, sutkalik jami, yo'l, turar joy, boshqa, berilgan avans, buyruq raqami va sanasi, PDF hujjat; A: safar kunlari (= end − start + 1), jami xarajat, **xodimga to'lanadi / xodim qaytaradi**. Verified: 500 000 + 800 000 + 1 200 000 + 0 = 2 500 000; avans 2 000 000 → 500 000 to the employee. Multi-trip per employee per month allowed. "Summalar so'mda."

### 3.8 Ustamalar va mukofotlar (image9) — **NEW COLUMN SET** (today's `bonus.html` is different)
Columns:
1. T/R … JShShIR
2. **Haqiqatda joriy oy uchun hisoblangan oklad** (A, from Tabel) and **O'rtacha oylik daromad** (A)
3. **Ustamalar** group: **Ustama hisoblash tartibi** (M dropdown *Oklad / O'rtacha daromad*) | Qo'shimcha yuklatilgan ish uchun (%) | Ish hajmi uchun (%) | Malaka uchun (%) | Noqulay sharoit (iqlim) uchun (%) | Zararli / og'ir mehnat uchun (%) | KPI (%) | Boshqa (%) — all M | **Miqdori: Foizda** (A = sum of the %) | **So'mda** (A)
4. **Mukofot hisoblash tartibi** (M dropdown *Oklad / O'rtacha daromad*)
5. **Mukofotlar** group: Alohida topshiriq uchun | Yil yakuni | Chorak uchun | Bayram mukofoti uchun | Moddiy rag'batlantirish | Mehnatdagi yutuqlar uchun | Boshqa — all **M, in %** | **Miqdori: Foizda** (A) | **So'mda** (A)
6. **Jami ustama va mukofot (so'm)** (A, bold)
Differences from today: code has "Staj %" (image has none — see §9-12), has no "Qo'shimcha yuklatilgan ish" / "Ish hajmi", and its mukofot types are **so'm amounts** (image: **percentages**, with its own base dropdown). Labels in the mock are partly unreadable/typos ("Nogay", "Zarari yo'q mehnat", "Moddiy yo'l rag'at-rag'bat-lantirish"); use the labels above (§9-13).
Formulas (verified on rows 1–3): ustama = base × Σ% (1 365 000 × 45 % = 614 250); mukofot = base × Σ% (1 365 000 × 10 % = 136 500; 1 520 000 × 10 % = 152 000); jami = ustama + mukofot (750 750; 467 000; 189 000). "Boshqa" may carry a free-text name per employee.
Mock row 4 is internally wrong, §7 M6.

### 3.9 Moddiy yordam va bo'naklar (image10)
Buttons: Excel shablonni yuklash, Excel faylni import qilish. Columns:
T/R … JShShIR | Haqiqatda joriy oy uchun hisoblangan oklad (A) | O'rtacha oylik daromad (A) | **Yil boshidan hisoblangan jami moddiy yordam (A, YTD)** |
**Moddiy yordam:** Moddiy yordam turi (M, 10-item dropdown from the docx) | Hisoblash bazasi (M: 1-Oklad / 2-O'rtacha daromad / 3-Aniq summa) | Hisoblash usuli (M: 1-foiz / 2-baravar; "—" disabled when base = Aniq summa) | Foiz yoki koeffitsiyent (M; "—" disabled when Aniq summa) | Moddiy yordam summasi (M when Aniq summa, otherwise A = base × % or × koeffitsiyent) | **Shundan:** Soliqdan ozod qismi (A) | Soliqqa tortiladigan qismi (A) — each with an orange ⓘ "Soliq imtiyozi: tekshirish talab etiladi" until the tax-free limit table is configured (§9-6) |
**Qaytariladigan bo'naklar:** Oldingi bo'naklar bo'yicha xodim qarzi (A, carried from last month) | Bo'nak turi (M: the 5 types from the docx — mock shortens #2 to "2-Qaytariladigan qarz", §7 M12) | Berilgan sana (M, date) | Berilgan summa (M) | Qaytarilgan summa (M) | **Qolgan qarzdorlik (A)**.
Verified: 500 000 + 1 000 000 − 300 000 = 1 200 000.
Footer info line (orange ⓘ): "Soliq imtiyozi: tekshirish talab etiladi".
Required changes vs today: add YTD column, tax-free/taxable split (today a fake split), carry-over of previous debt, **several aid lines and several bo'nak lines per employee per month** (today one row per employee), the base/method/koeffitsiyent enabling rules above.
Effects: soliqqa tortiladigan qismi feeds the JShDS/YAIT base (§6); a "Ish haqi avansi" counts as already paid (info column 14 of §3.1); "qaytariladigan qarz / boshqa" raises the employee's debt; "Xizmat safari avansi" is netted inside Xizmat safari (no double count); "Qaytarilgan summa" paid via payroll auto-creates an *Xodim arizasiga asosan* ushlanma line "Bo'nak qaytarish" (§9-11).

### 3.10 Soliq hisob-kitoblari (image11)
Buttons: Excel shablonni yuklash, Excel faylni import qilish. Columns:
T/R … JShShIR | **Joriy oy uchun jami soliqqa tortiladigan daromad (A)** |
**Daromad solig'i:** Jami stavka (%) (M, default **12 %**, editable) | **Imtiyoz:** Raqami (M text/code) | Stavka (%) (M, default 0 %) | **[+]** adds another imtiyoz (columns/lines grow) | Soliqqa tortiladigan stavka (%) (A) | Hisoblangan soliq (so'm) (A) |
**Yagona ijtimoiy to'lov:** same block (Jami stavka 12 % M, Imtiyoz raqami/stavka M, [+], Soliqqa tortiladigan stavka A, Hisoblangan soliq A) |
**INPS:** Majburiy badal: Stavka (**0,1 %**, M/settings) | Summa (A) ; **Ixtiyoriy badal (M, so'm)** |
**Jami ushlanma (so'm)** (A).
Footer info: "Ijtimoiy soliq ish beruvchi hisobidan. Majburiy INPS JShDS tarkibida — qayta qo'shilmaydi."
Rules (defaults, confirm §9-6/§9-7):
- Effective rate = max(0, Jami stavka − Σ imtiyoz stavka). Imtiyoz applies only when its Raqami is filled.
- JShDS = taxable base × effective rate; **INPS majburiy = base × 0,1 % and is already inside JShDS**; YAIT (ijtimoiy soliq) = base × effective YAIT rate, **paid by the employer, not deducted**.
- **Jami ushlanma (this screen) = JShDS + ixtiyoriy INPS badal** (the mock's 600 000 is JShDS only because ixtiyoriy = 0). It does **not** include YAIT and not the payroll ushlanmalar of §3.11.
- Taxable base = Jami hisoblangan daromad − soliqdan ozod qismlar (moddiy yordam limit, per-diem within norm, other exemptions).
- Verified: 5 000 000 × 12 % = 600 000; INPS 0,1 % = 5 000; 4 000 000 → 480 000 / 4 000; 3 000 000 → 360 000 / 3 000; 2 000 000 → 240 000 / 2 000.
Today the code has one imtiyoz *name* text field, one YIT, no [+], and puts INPS next to JShDS as separate money.

### 3.11 Maoshdan ushlanmalar (image12) — structure change
Buttons: Excel shablonni yuklash, Excel faylni import qilish. Columns:
T/R … JShShIR | **Qo'liga tegishli daromad (so'm)** (A, = base for % deductions) |
**Majburiy ushlanmalar [+]:** Turi (M dropdown, e.g. Aliment) | Asosi — hujjat raqami va sanasi (M text, "Ijro varaqasi №12 / 01.12.2026") | Foizi (%) (M) | Summasi (so'm) (A, or M if no % given) — and a link **"+ yana N ta"** under the sum when the employee has more lines than visible |
**Xodim arizasiga asosan ushlanmalar [+]:** Turi | Asosi (hujjat raqami va sanasi) | Foizi (%) | Summasi (so'm) |
**Jami ushlanma (so'm)** (A, bold).
Footer info: "+ tugmasi yangi ushlanmalar ustunlarini qo'shadi."
Required:
- The **[+]** of a group header adds one more visible Turi/Asosi/Foizi/Summasi column set for all rows; "+ yana N ta" opens a popover listing and editing all lines of that employee. Data model: `DeductionLine(employee, year, month, group[mandatory|by_application], type, basis_doc, pct, amount_override)`. Today the code has exactly two fixed lines and the template says "keyingi iteratsiya".
- Type catalogues (editable settings, defaults): Majburiy — Aliment, Sud qarori, MIB ijro varaqasi, Moddiy zararni qoplash, Boshqa; Ariza — Kasaba uyushma badali, Qarz/bo'nak qaytarish, Kredit, Ixtiyoriy sug'urta, Boshqa.
- Base = net after JShDS (and ixtiyoriy INPS), **not gross** (§7 M5). Rule: Σ ushlanma may not make net negative (hard error); warn above a configurable cap (default 50 % of net, §9-10). Percent lines use the base; amount lines use the entered sum.
- Verified (as drawn): 25 % × 5 000 000 = 1 250 000, plus 1 more hidden line 100 000 → Jami 1 350 000. With the base fixed to net the same line is 25 % × 4 400 000 = 1 100 000 — the figures change, the structure does not.

### 3.12 JShDS forma (image13) — everything automatic
Buttons: Excel shablonni yuklash, Excel faylni import qilish, **Excelga eksport** (the only section besides Maosh jami hisobi with a plain export). Columns:
T/R | Xodim nomi | (Bo'lim nomi — missing on the screenshot, add it for consistency with the filter) | Lavozimi | JShShIR (full) | Ish o'rni tashkil qilingan sana | Jismoniy shaxs turi | Hisobot davrida xodimning holati | Shartnoma turi | Ish vaqti (stavka) | Ish o'rni turi | **Jami hisoblangan mehnatga haq to'lash tarzidagi daromadlar (YTD)** | Shundan hisobot davrida hisoblangan daromadlar | **Jismoniy shaxslardan olinadigan daromad solig'i:** Jami hisoblangan soliq summasi (YTD) | Shundan hisobot davrida hisoblangan soliq summasi | **Soliq imtiyozlari:** Imtiyoz raqami | Jami soliqqa tortilmaydigan mehnatga haq to'lash tarzidagi daromadlar (YTD) | Shundan hisobot davrida soliqqa tortilmaydigan daromadlar.
- Footer: "Jami — yil boshidan; hisobot davri — tanlangan oy." and "Ma'lumotlar tegishli bo'limlardan avtomatik olinadi."
- YTD = sum **January → selected month** of the real monthly results (never `12 × month`; the mock's 60 000 000 / 7 200 000 are 12 equal months).
- **Imtiyoz range grows:** docx — if an employee has 2+ imtiyoz, the "Soliq imtiyozlari" block repeats (Raqami | Jami | Shundan) once per imtiyoz; the number of repeats = max over the filtered employees; rows with fewer show "–".
- Exempt income per imtiyoz = taxable income × (imtiyoz stavka ÷ jami stavka) (consistent with §3.10; confirm §9-7).
- Import: docx says the section is fully automatic — a file **import** makes no sense. Default: hide "Excel faylni import qilish" here (keep template + export) (§7 M16, §9-14).

============================================================
4. EXCEL AND ARCHIVE
============================================================
### 4.1 Excel rules (docx: "eng asosiy joyi")
- **Maosh jami hisobi → Excelga eksport qilish** = one workbook for the selected year/month with **one sheet per section** (Maosh jami hisobi, Xodim ma'lumoti, Kalendar, Tabel, Mehnat ta'tili, VML, Xizmat safari, Ustamalar va mukofotlar, Moddiy yordam va bo'naklar, Soliq, Ushlanmalar, JShDS) + hidden `meta` sheet (year, month, schema version, exported_at). Manual cells highlighted.
- **Maosh jami hisobi → Excel faylni import qilish**: match rows by JShShIR, validate every sheet, write all manual fields of all sections in **one transaction**, recalculate everything (§6); result page lists errors per sheet/row; default all-or-nothing, optional "faqat to'g'ri qatorlarni import qilish". Rejected for approved months and when `meta` year/month differs from the screen. Docx: "excelda qayta ishlab saytga yuklagan barcha ma'lumotlar shu excel asosida o'zgarishi lozim."
- In every **other** section, "Excel shablonni yuklash" / "Excel faylni import qilish" touch **only that section** (Kalendar has none; JShDS see §3.12).
- Today `payroll_excel.py` exports one section at a time and the summary import reads only "paid".

### 4.2 Arxivdan fayl yuklash (image2)
Page "Arxivlangan hisob-kitoblar — 2024-yildan oldingi davrlar" (older than the 3 live years). One accordion row per year: `[+]/[–]  2023   FinAccount_2023.zip  [Yillik ZIPni yuklab olish]`; expanded year lists 12 rows: Oy | `FinAccount_2023_<Oy>.xlsx` | [Yuklab olish]. **Real files**: each monthly file is the multi-sheet workbook of §4.1 built from stored data; the yearly ZIP bundles the existing months. Start at the company's **first data month** (company started April 2022 → 2022 lists April–December). Remove the hard-coded 2022 stubs and the fake-CSV download. If nothing older than the live window exists, show "Arxivda fayl yo'q" instead of empty rows.

============================================================
5. DASHBOARD — "HR moduli uchun dashboard" (image15) — now specified
============================================================
Docx: all key figures by **bo'limlar, xodimlar and korxona**; year selected, last three years; accrued income, ustamalar, ushlanmalar, soliqlar, o'rtacha oylik "va hakazo"; per-employee view must show the **whole year**, not one month. The owner explicitly allows changes and additions.

### 5.1 Layout (as drawn)
- Title "HR moduli uchun dashboard" + the 4 tabs (G1).
- **Scope switch (4 big buttons): Korxona | Bo'linma | Bo'lim | Xodim.**
- Filters: **Yil** (last 3 years) | **Taqqoslash** (default "2024–2026" = last 3 years; option "Faqat tanlangan yil") | button **Excelga eksport qilish** (exports exactly the visible figures + monthly series).
- Info bar: "Tanlangan kesimga qarab ma'lumotlar yangilanadi." — switching scope/filter refreshes without a full page reload.
- Heading "Korxona kesimida · 2026-yil" (changes with scope: "«Doktorlar bo'limi» kesimida · 2026-yil", "Xodim: …").

### 5.2 Korxona scope (the drawn one)
Twelve KPI cards in two rows of six — **yearly totals of the selected year** (not one month; the mock's 14 000 000 is a single month while its chart peaks near 16 000 000 per month, §7 M9):
Hisoblangan daromad | Ustamalar va mukofotlar | Mehnat ta'tili | Moddiy yordam | Majburiy ushlanmalar | Ariza asosidagi ushlanmalar | JShDS | INPS | YAIT (ish beruvchi xarajati) | To'langan ish haqi | O'rtacha oylik (per employee per month) | Xodimlar soni (end of the selected period).
**Additions (allowed by the docx):** Vaqtincha mehnatga layoqatsizlik nafaqasi, Xizmat safari to'lovlari, Qarzlar (korxona / xodim, year-end), Jami ish beruvchi xarajati (daromad + YAIT).
Charts:
1. **Ish haqi dinamikasi** — line chart, 12 months (Yanvar–Dekabr) × up to 3 years (2024 green, 2025 light blue, 2026 dark blue); y axis in so'm; legend with the year names; months without data are gaps, not zeros.
2. **Xizmat safari** panel — three small KPIs (Safarlar soni, Safar kunlari, Jami safar xarajatlari) + bar chart "Safar xarajatlari taqqoslash (2024–2026)", one bar per year with a value label.
3. **Additions:** tax composition (JShDS / INPS / YAIT), ustama vs mukofot split, top-5 departments by income, headcount trend.
"Namunaviy ma'lumotlar" in the mock is not copied; never show demo numbers.

### 5.3 Bo'linma and Bo'lim scopes
A dropdown picks the unit. **Bo'linma** = a department node that has children → figures = the node **plus all descendants**; **Bo'lim** = a single department (leaf or node, own employees only). Same 12 KPI cards, the same two charts, plus a table of child units (headcount, income, o'rtacha oylik, ustama, ushlanma, soliq); click a row → drill into it. Hierarchy comes from hr4 A5.

### 5.4 Xodim scope
Employee table (search, bo'lim filter, sortable, with yearly income and o'rtacha oylik columns). Selecting an employee opens a panel for the **whole selected year**: 12-month table (tabel oklad, ta'til, VML, safar, ustama/mukofot, moddiy yordam, jami daromad, JShDS, ushlanma, qo'lga, to'langan, qarz), year totals, o'rtacha oylik, ta'til/kasallik kunlari, safarlar, plus the same line chart for this person across the compared years.

### 5.5 Data rules
- Numbers come from the **same calc module** as Maosh jami hisobi (§2). Dashboard totals must equal Σ of monthly Maosh jami hisobi rows (test).
- Toggle "Faqat tasdiqlangan oylar" (default off); non-approved months get a "taxminiy" mark.
- Access: only roles allowed to see payroll (`hr/access.py`); employees' salaries are sensitive.
- No external chart library via CDN; vendor a small local library or plain SVG.

============================================================
6. CALCULATION SPEC (corrected)
============================================================
All per employee per month; `D(x)` = Decimal, round to 2 d.p. at each stored result.
```
work_days            = Kalendar (5- or 6-day week of the employee)  [0 if "ish bo'lmadi"]
avg_monthly          = mean(gross income of previous 12 months; fewer → available; none → belgilangan maosh)
avg_daily            = avg_monthly / 25.3

tabel_oklad          = vaqtbay: oklad / work_days * actual_days
                       ishbay : qty * rate
                       kunlik : days * rate                         [0 if "ish bo'lmadi"]
leave_pay            = leave_days * avg_daily + coefficient_sum
vml_total            = benefit_days * avg_daily * pct                 (employer part / state part by first-N-days rule)
trip_pay_to_emp      = max(0, trip_total - advance)                   trip_total = per_diem + travel + hotel + other
ustama               = base_u * sum(ustama_%)      base_u in {tabel_oklad, avg_monthly}
mukofot              = base_m * sum(mukofot_%)     base_m in {tabel_oklad, avg_monthly}
moddiy_yordam        = Σ lines (foiz: base*%/100 ; baravar: base*koef ; aniq: amount)
                       exempt part by limit table, taxable part = rest

jami_daromad         = tabel_oklad + leave_pay + vml_total + trip_pay_to_emp + ustama + mukofot + moddiy_yordam
soliq_bazasi         = jami_daromad − (exempt part of moddiy yordam + exempt part of trip + other exemptions)
eff_rate_jshds       = max(0, jami_stavka_jshds − Σ imtiyoz_stavka_jshds)              default 12 %
JShDS                = soliq_bazasi * eff_rate_jshds
INPS_majburiy        = soliq_bazasi * 0.1 %           ← INFORMATIONAL, INCLUDED IN JShDS
ixtiyoriy_INPS       = manual (Soliq screen)          ← extra withholding
YAIT                 = soliq_bazasi * eff_rate_yait   default 12 %, employer cost, NOT deducted
net_before_deduct    = jami_daromad − JShDS − ixtiyoriy_INPS          ← "Qo'liga tegishli daromad" (Ushlanmalar base)
ushlanma_total       = Σ lines (pct lines: net_before_deduct * pct ; amount lines: amount)
qo'liga (net)        = net_before_deduct − ushlanma_total             ← "Xodim qo'liga hisoblangan maosh"
balans               = open_company_debt − open_employee_debt + qo'liga − paid_total
paid_total           = To'langan summa (manual) + wage advance already paid in the month
close_company_debt   = max(0, balans)
close_employee_debt  = max(0, −balans)
JShDS YTD            = Σ JShDS of January … selected month
```
Opening debts = previous month's closing; the first data month starts at 0. Mock check (image14): 5 000 000 − 600 000 = 4 400 000; paid 4 000 000 → company debt 400 000; Σ 12 320 000 − 10 000 000 = 2 320 000.
Everything recalculates on every save/import; recalculating an approved month is forbidden (use "Tasdiqlashni bekor qilish").

============================================================
7. MISTAKES FOUND INSIDE THE SOURCE (xato-kamchiliklar) — decisions
============================================================
| # | Where | Mistake | Decision |
|---|---|---|---|
| M1 | docx Kalendar example | Dec 2026 5-day/6-day work days swapped (says 26 / 22) | correct: 5-day = **22**, 6-day = **26**; image4/5 and the code are right; add test |
| M2 | image14, image1, image15 | **INPS summasi = 600 000** (copy of JShDS) and dashboard INPS 1 680 000; image11 shows the right 5 000 (0,1 %). INPS is inside JShDS | INPS = 0,1 % of base, informational, not subtracted. Net 4 400 000 in the mock is therefore **correct** (reverses hr4 E-3) |
| M3 | image1, image14 | Header "Oy oxiriga xodim qarzi" appears twice | first = **Korxona qarzi**, second = **Xodim qarzi** (data confirm: 400 000 | 0 → company owes) |
| M4 | image11 | "Jami ushlanma" = 600 000 = JShDS only | define = JShDS + ixtiyoriy INPS (§3.10); YAIT excluded |
| M5 | image12 | Column "Qo'liga tegishli daromad" = 5 000 000 = **gross**, so aliment 25 % = 1 250 000 | base must be net after JShDS (4 400 000 → 1 100 000); confirm with accountant (§9-10) |
| M6 | image9 | Row 4: 5 % + 2 % + 2 % shown but "Foizda" = 7 % → 140 000; header says Noyabr 2026 but oklad column holds Dekabr data (1 365 000 …) while image14 for Noyabr has 5 000 000 | implement the formulas, ignore the mock numbers; tests assert formulas |
| M7 | all | Same 4 people have different names across screens (Atajanov/Ajaniyov Mansur; Atajanova Ma'mura/Mehribon; Quchqarova Matluba/Mufida/Qurbanova); JShShIR masked with 8 stars (1, 9–12, 14), 12 stars (8), full (3, 5–7, 13); column order differs | one rule: full JShShIR, standard column prefix (G5); demo/test fixtures use one consistent person set |
| M8 | image3 vs others | still says "Maosh hisoblash"; tabs differ (2 vs 4) | G1 / G4 |
| M9 | image15 | KPI cards (14 000 000 = one month) vs chart (~16 000 000 monthly peak); YAIT 600 000 vs 1 680 000 in image14; "Xodimlar soni 48" vs 4 in tables; "Majburiy ushlanmalar 1 680 000" equals JShDS; ustama 1 680 000 vs 0 (image14) / 1 669 150 (image9); moddiy yordam 240 000 vs 1 000 000 (image10) | all dashboard figures are computed from §6, KPI = yearly totals |
| M10 | image5 | "Haq to'lanadigan ishlamagan kunlar" but behaves as unpaid | label "to'lanmaydigan" |
| M11 | image5/6/7 | Atajanov has 1 leave day (image6) + 3 sick days (image7) but Tabel shows 0 for him and 1 for Atajanova | live links (§3.4); tests assert formulas |
| M12 | image10 vs docx | bo'nak type #2 shortened "Qaytariladigan qarz" | use the docx names |
| M13 | image9 | typos in headers ("joyi yo'q uchun", "Nogay", "Zarari yo'q mehnat", "rag'at-rag'bat-lantirish") | official labels in §3.8, confirm §9-13 |
| M14 | image14/1 | label "Avans to'lovga to'lovlar" unreadable/garbled | "Avans va bo'nak to'lovlar", confirm §9-4 |
| M15 | image11 vs 13 | imtiyoz is a *rate* on Soliq (Stavka %) but an *exempt-income amount* on JShDS | consistent model in §3.10/§3.12 (exempt income = income × imtiyoz% ÷ jami%), confirm §9-7 |
| M16 | image13 vs docx | docx: JShDS fully automatic, mock has an import button | hide import, keep template + export |
| M17 | image3 vs docx | docx demands "Ishga kirgunga qadar sug'urta staji" as a new column — absent on the mock; "Tabel raqami" is on the mock but not in the docx | both added (§3.2) |
| M18 | image7 vs docx | docx: only 3 manual columns; mock also has Imtiyozli toifa dropdown + PDF button | §3.6 |
| M19 | image10 | tax-free vs taxable split shows "—" with "tekshirish talab etiladi" | limits table in settings; until set the split is shown as "tekshirish talab etiladi" and the whole aid is taxable |
| M20 | docx | "Kalendarb", "Moddiy yordam v a bo'naklar bo'limio'li", "Maosh jami hisobi" listed twice, "Maosh hisoblash" and "Tabel" both listed | typos; final list = G4 |
| M21 | image2 | archive subtitle "2024-yildan oldingi davrlar" is only true while the live window is 2024–2026 | compute from `live_years()` |
| M22 | image7 | 60 months of staj → 60 % (boundary of the staj table) | settings table, boundary rule configurable (§9-5) |

============================================================
8. ADDITIONS CHECKLIST (qo'shimchalar) — everything new vs the built HR 3
============================================================
1. 4th tab Dashboard; month status colours; Tasdiqlash + lock + audit.
2. Maosh jami hisobi: new 25-column set, Excel multi-sheet export/import, YAIT block, status legend.
3. Xodim ma'lumoti: Tabel raqami, Sug'urta staji, ⓘ code tables, 12-month averages ÷ 25.3, frozen month snapshot, roster by dates.
4. Kalendar: "Korxonada shu oyda ish bo'lmadi" checkbox with restore.
5. Tabel: two manual columns, live links to leave/VML, correct label.
6. VML and Xizmat safari: several lines per employee per month, PDF attachments.
7. Ustamalar va mukofotlar: new column set, all in %, per-group base dropdowns, Foizda/So'mda totals.
8. Moddiy yordam: YTD, tax-free/taxable split, multi-line, debt carry-over.
9. Soliq: imtiyoz [+] (multi), YAIT block, INPS block, ixtiyoriy badal.
10. Ushlanmalar: two groups, dynamic lines, "+ yana N ta", net-based base.
11. JShDS: YTD, growing imtiyoz range, Excelga eksport.
12. Archive: real files, starts from first data month.
13. Dashboard: 4 scopes, KPI cards, line chart, trip panel, Excel export, year view per employee.
14. Employee card: "Ishga kirgunga qadar sug'urta staji" field.
15. Demo-data removal (G8), single calc module (§2).

============================================================
9. OPEN QUESTIONS (each with the default that will be implemented if unanswered)
============================================================
1. First tab label: "Kadrlar kartochkasi" (default) vs the mock's "Arxiv kadrlar kartochkasi".
2. (closed) Missing images 10–15 — received.
3. "Muddati o'tgan" deadline and who may cancel approval. Default: end of month; only admin with a reason.
4. Meaning/placement of column 14 "Avans va bo'nak to'lovlar" (garbled label). Default: informational, counted in paid_total, **not** added to jami daromad.
5. VML staj → % table, boundary rule (60 months = 60 %?), "first N days by employer" (default 3 days employer, rest state fund). Provided as settings; accountant fills.
6. Tax: tax-free limits of moddiy yordam per type, per-diem norm, INPS rate (0,1 %), YAIT rate (12 %); default = rates in this TZ, limit tables empty ⇒ everything taxable and the ⓘ warning stays.
7. Imtiyoz semantics (rate reduction vs exempt income). Default: effective rate = jami − Σ imtiyoz stavka; exempt income = income × imtiyoz% ÷ jami%.
8. Sug'urta staji = prior tenure (card) **+** months at this company. Default yes.
9. JShShIR mask. Default: full everywhere.
10. Ushlanma base (net after JShDS) and cap (default warn at 50 % of net; error only if net < 0).
11. Does "Qaytarilgan summa" auto-create a payroll ushlanma line? Default yes (flag "ish haqidan ushlab qolish" per bo'nak, on by default).
12. Ustama "Ish staji uchun" exists in the code but not on the mock. Default: follow the mock (remove); allow it as a named "Boshqa" item.
13. Header labels in image9 (Noqulay sharoit / Zararli yoki og'ir mehnat / Moddiy rag'batlantirish). Default: as in §3.8.
14. JShDS import button. Default: hidden.
15. Public holidays on weekdays: auto or manual "qo'shimcha dam olish". Default: manual only, with an optional "Bayram kunlarini taklif qilish" helper.
16. Dashboard scopes: Bo'linma = node + descendants, Bo'lim = single department (default). Confirm.

============================================================
10. DATA MODEL / MIGRATIONS (summary)
============================================================
- `PayrollPeriod(year, month, status, approved_at, approved_by)`, `PayrollAudit(period, action, user, reason, at)`.
- `PayrollMonthCalendar.no_work` (bool) + stored manual Tabel values for restore.
- `Employee.tabel_number` (unique), `Employee.prior_insurance_months`; `EmployeeMonthSnapshot.tabel_number`, recalculated `avg_monthly`/`avg_daily`, `insurance_months`.
- Multi-line tables: `SickLine`, `TripLine`, `AidLine`, `AdvanceLine`, `DeductionLine` (several per employee per month); other sections keep one row.
- `TaxPrivilege(employee, year, month, number, rate)` (several per employee).
- Settings: JShDS 12 %, INPS 0,1 %, YAIT 12 %, divisor 25.3, VML staj table, employer-days N, aid tax-free limits, ushlanma type catalogues, ushlanma cap, approval deadline.
- Remove `ensure_payroll_rows` demo writes and archive stubs; add `seed_hr_demo` command.
- Real archive builder (xlsx + zip) replacing `PayrollArchiveFile` stubs.

============================================================
11. TESTS AND DONE-WHEN
============================================================
Run `python manage.py test hr` and `python manage.py check`. Add tests for:
1. Calendar: Nov 2026 → 21/25, Dec 2026 → **22/26**; "ish bo'lmadi" zeroes Tabel and restores.
2. Averages ÷ 25.3 and 12-month average; month roster by hire/dismissal dates.
3. Tabel formulas (vaqtbay/ishbay/kunlik) with the numbers in §3.4; leave/VML working-day links.
4. Ustamalar/mukofotlar formulas with rows 1–3 of image9; base dropdown switching.
5. Moddiy yordam: base/method/koef enabling rules; 500 000 + 1 000 000 − 300 000 = 1 200 000; YTD; several lines.
6. Soliq: 12 % → 600 000, INPS 5 000 **not subtracted**, imtiyoz [+] reduces the rate, YAIT not deducted, "Jami ushlanma" = JShDS + ixtiyoriy.
7. Ushlanmalar: base = net; several lines per group; "+ yana N ta"; negative-net error.
8. Summary: net 4 400 000, paid 4 000 000 → company debt 400 000; debt carry-over to next month; totals row.
9. JShDS: YTD = Jan→month of real monthly values; imtiyoz range grows to the maximum.
10. Approval: status colours, Tasdiqlash errors, locked month (no edit/import), cancel with reason + audit.
11. Excel: multi-sheet export → edit → import round-trip updates all sections in one transaction; per-section import touches only its section; wrong `meta` month rejected; JShDS has no import.
12. Archive: real xlsx/zip, starts at first data month, no stubs.
13. Dashboard: scope totals = Σ monthly summary rows; Bo'linma includes descendants; employee-year panel = 12 monthly rows; year/compare filters; access control.
14. No demo data in a freshly opened real month; `seed_hr_demo` only on demand.
Done when: §3.1–3.12, §4, §5 behave as written; Maosh jami hisobi is fully derived from the other sections; no demo values in real months; no label "Maosh hisoblash" remains; `manage.py check` clean; tests pass; screenshots of Maosh jami hisobi, Ustamalar, Soliq, Ushlanmalar, JShDS and the Dashboard (all 4 scopes) attached.

OUT OF SCOPE: live my.mehnat.uz / bank / tax-authority APIs; official production-calendar service; Kadrlar kartochkasi defects (hr4 part A); other modules (EHF, TMZ, Bank).

============================================================
APPENDIX — what each screenshot shows (read from the images; verified arithmetic in brackets)
============================================================
- `maosh_image1` — Maosh jami hisobi, Noyabr 2026: 4 tabs, month strip (Yan–Sen green, Okt red, Noy yellow + outline, Dek blue), 12 section buttons, Excelga eksport / Excel import, 25 columns (§3.1), totals 14 000 000 / 1 680 000 / 12 320 000 / paid 10 000 000, YAIT 1 680 000, "Tasdiqlash", legend.
- `maosh_image2` — archive: 2023 expanded with 12 `FinAccount_2023_<Oy>.xlsx` + Yuklab olish, `FinAccount_2023.zip` + "Yillik ZIPni yuklab olish"; 2022/2021/2020 collapsed.
- `maosh_image3` — Xodim ma'lumoti, Dekabr 2026: 18 columns incl. Tabel raqami 1–4; averages 1 455 000/57 509,88; 1 520 000/60 079,05; 1 530 000/60 474,31; 1 224 000/48 379,45 [= ÷ 25.3].
- `maosh_image4` — Kalendar, Noyabr 2026: 30/9/0/21 and 30/5/0/25; checkbox "Korxonada shu oyda ish bo'lmadi".
- `maosh_image5` — Tabel, Dekabr 2026: 22 / 26 work days; oklad 1 365 000, 1 575 000 (450 × 3 500), 1 260 000 (26 − 1 − 1 = 24), 2 000 000 (8 × 250 000).
- `maosh_image6` — Mehnat ta'tili: 1 asosiy day = 57 509,88.
- `maosh_image7` — VML: KV-001, 01.12–03.12.2026, 3 days, 60 %, 103 517,78 employer, 0 state, YTD 3 days, PDF attach/download/view.
- `maosh_image8` — Xizmat safari: Samarqand, 01–03.12.2026 (3 days), 500 000 + 800 000 + 1 200 000 + 0 = 2 500 000, avans 2 000 000 → 500 000 to the employee, order 12-K / 30.11.2026.
- `maosh_image9` — Ustamalar va mukofotlar (§3.8): 614 250 + 136 500 = 750 750; 315 000 + 152 000 = 467 000; 63 000 + 126 000 = 189 000; 140 000 + 122 400 = 262 400; Jami 4 ta xodim.
- `maosh_image10` — Moddiy yordam va bo'naklar, Dekabr 2026: row 1 type "9-Mehnat ta'tiliga chiqish munosabati bilan", base "3-Aniq summa", 1 000 000, split "—" with ⓘ; bo'nak: opening 500 000, "2-Qaytariladigan qarz", 02.12.2026, 1 000 000, repaid 300 000, left 1 200 000; open dropdown shows the 10 aid types; footer "Soliq imtiyozi: tekshirish talab etiladi".
- `maosh_image11` — Soliq: base 5/4/3/2 million, 12 % → 600/480/360/240 thousand, YAIT same, INPS 0,1 % → 5 000/4 000/3 000/2 000, ixtiyoriy 0, Jami ushlanma 600/480/360/240 thousand; footnote about INPS inside JShDS.
- `maosh_image12` — Ushlanmalar: row 1 Aliment, "Ijro varaqasi №12 / 01.12.2026", 25 %, 1 250 000 "+ yana 1 ta", Jami 1 350 000; two groups with [+].
- `maosh_image13` — JShDS forma: codes "1", YTD 60/48/36/24 million, period 5/4/3/2 million, JShDS 7 200 000/5 760 000/4 320 000/2 880 000 [= 12 % × YTD], period 600/480/360/240 thousand, imtiyoz "–", 0, 0.
- `maosh_image14` — same screen as image1 (confirms the column set; INPS error M2, duplicate header M3).
- `maosh_image15` — Dashboard: Korxona kesimida · 2026-yil; 12 KPI cards (14 000 000; 1 680 000; 420 000; 240 000; 1 680 000; 320 000; 1 680 000; 1 680 000; 600 000; 10 000 000; 3 500 000; 48); line chart 2024/2025/2026 (≈ 6–16 million per month); Xizmat safari: 12 trips, 60 days, 1 200 000; bar chart 800 000 / 1 000 000 / 1 200 000; "Namunaviy ma'lumotlar".
