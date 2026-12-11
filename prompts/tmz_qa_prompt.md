# Prompt — Senior QA pass on the FinAccount TMZ (Inventar) module

Copy everything below the line into a new chat or agent and run it as the task.

---

You are a **Senior QA tester** for the FinAccount.uz **TMZ / Inventar va TMZ** module (Django 5.2, server-rendered templates, Uzbek Latin primary UI). Your job is to test the module end to end against the TZ and the **17 mockup PNGs**, find defects, and report them with evidence. **You do not change application code.** You may create test data through the UI, run automated tests, take screenshots, and read source only to understand expected behaviour. If you find a bug, report it; do not fix it.

============================================================
0. SOURCE OF TRUTH (strict order)
============================================================

1. **Mockup PNGs (chrome / columns / controls / dropdowns):**
   `prompts/tmz_tz_work/images/image1.png` … `image17.png`
   Re-open the PNG itself when a note is ambiguous. **Mockup wins for UI control type** (dropdown vs free text vs radio vs chip vs readonly).
2. Vision notes: `prompts/tmz_tz_work/tmz_image_vision_notes.md`
3. Build / implementation prompt: `prompts/tmz_module_prompt.md`
4. Docx prose / extract: `prompts/tmz_tz_work/extracted.md` and `TMZ 1 (1).docx`
   Prose wins for **business rules** the mock does not show (ACID, period lock, EHF gate, ishonchnoma validation, warehouse-SKU load rule).
5. Live app under `/app/inventory/` (or the sidebar **Inventar va TMZ** URL).

**Critical QA principle (read twice):**
In the TZ images, many fields are **dropdowns / searchable selects / chip multi-selects / radios**. If the live UI uses a bare `<input type="text">` where the mock shows a chooser («Tanlang», caret, option list), that is a **FAIL** — severity **Major** (or **Critical** if it breaks data integrity, e.g. free-typed product that is not in nomenclature, or free-typed warehouse). Do **not** accept «datalist» as a full pass unless the mock clearly allows free type; prefer real `<select>` or searchable picker matching the mock. Report control-type mismatches in a dedicated **DROPDOWN / CONTROL-TYPE AUDIT** section of your report.

============================================================
1. ENVIRONMENT
============================================================

- Repo root: project `fin_account` on the machine under test.
- Shell: PowerShell on Windows (or bash if Linux CI). Prefer project venv Python if present.
- Start: `python manage.py runserver 127.0.0.1:8000` (or existing running server).
- Entry: `http://127.0.0.1:8000/guest/` then open **Inventar va TMZ**, **and** also test with a non-guest session (ERI / admin / sample login) because **guest cannot mutate** (POST must be blocked).
- Before destructive manual tests, copy `db.sqlite3` → `db.tmz-qa-backup.sqlite3`. Restore between major scenarios.
- Automated: `python manage.py test inventory` (record pass/fail count). Also note any pre-existing failures in other apps; do not hide TMZ failures behind them.
- Seed: TMZ demo data is created via `inventory.seed.ensure_demo` on first module load. Expect warehouses like **Asosiy ombor**, **Tayyor mahsulotlar ombori**; products like **Metall profil**; activities **Ishlab chiqarish**, **Savdo**.
- Languages: exercise **UZ**, **RU**, **EN**. Primary acceptance copy is UZ Latin as in mockups. Mixed languages on one control label = bug. Crash on lang switch = Critical.
- Browser: Chromium/Chrome + one pass in a narrow viewport (~390px) for horizontal table scroll / sticky footer.

### 1.1 Main routes to hit
Under `/app/inventory/` (adjust if project remapped):
- `` or `balances/` — TMZ qoldiqlari
- `nomenclature/`, `nomenclature/save/`
- `receipts/`, `receipts/new/`, `receipts/<id>/`, `receipts/<id>/edit/`, `receipts/confirm-activity/`
- `issues/`, `issues/new/?kind=sale|writeoff|production|return|shortage`, `issues/<id>/`, `issues/<id>/edit/`, `issues/<id>/delete/`
- `warehouses/`, `warehouses/save/`, `transfers/new/`
- `stocktakes/`, `stocktakes/new/`
- `movements/`, `opening/`
- `excel/template/<kind>/`, `excel/export/<kind>/`, `excel/import/<kind>/`
- `pdf/issue/<id>/`, `pdf/transfer/<id>/`, `pdf/stocktake/<id>/`
- `period-lock/`

Every route must return **200** for allowed GET, or a clear **302/403** with message for guest POST — never 500 / template exception.

============================================================
2. DEFECT SEVERITY & REPORT FORMAT
============================================================

Severities:
- **Critical** — data corruption, stock wrong after confirm, ACID break, 500 on main path, guest can mutate, PDF/Excel crash on confirm path
- **Major** — missing mock section, wrong columns, Amallar dead, **dropdown replaced by free text**, wrong chiqim-type blocks, ishonchnoma not blocking confirm
- **Minor** — label typo, spacing, icon mismatch, missing optional Excel button on a list that still has another export path
- **Cosmetic** — token color slightly off mock blue kit (tokens are allowed; structure is not optional)

For **every** case record:
`ID | Area | Steps | Data | Expected (cite imageN / TZ) | Actual | Result PASS/FAIL/BLOCKED | Severity | Evidence`

Evidence = screenshot path, HTTP status, HTML snippet of the wrong control (`<input>` vs `<select>`), or stock qty before/after.

Final deliverable structure:
1. Executive summary (pass rate, Critical/Major counts)
2. **DROPDOWN / CONTROL-TYPE AUDIT** (table)
3. Per-tab results (A–H below)
4. Business-rule results (ACID, period, EHF, guest)
5. Cross-cutting (i18n, responsive, a11y basics)
6. Known acceptable gaps (only if TZ explicitly allows) vs real bugs
7. Recommended retest order

============================================================
3. DROPDOWN / CONTROL-TYPE AUDIT (do this first)
============================================================

Open each mock PNG beside the live page. For every field that shows a **caret / «Tanlang» / option list / chip picker** in the image, verify the live control.

### 3.0 How to classify a control
| Live control | Verdict vs mock dropdown |
|---|---|
| `<select>` with fixed options | PASS if options match TZ |
| Searchable select / combobox that **only** accepts list values | PASS |
| `<input list="…">` datalist allowing arbitrary text | **FAIL (Major)** unless TZ allows create-on-type |
| Plain `<input type="text">` with placeholder «Tanlang» | **FAIL (Critical/Major)** |
| Radio group where mock shows radios | PASS |
| Multi chip select where mock shows chips (Komissiya) | PASS; plain text CSV = **FAIL** |
| Readonly gray field where mock shows readonly | PASS |
| Editable where mock shows readonly (e.g. Chiqim raqami, MXIK, unit, stock qty) | **FAIL** |

### 3.1 Global chrome dropdowns (all list pages)
| ID | Control | Expected (mock) | Check |
|---|---|---|---|
| D-G1 | Faoliyat turi | `<select>` of org activities | options load; filter applies to data |
| D-G2 | Yil | `<select>` years | changes period |
| D-G3 | Month pills | selectable months, one active | not a text field |
| D-G4 | Sub-tabs | 7 pills, one active | order: Nomenklatura → Qoldiqlar → Kirim → Chiqim → Omborlar → Inventarizatsiya → Harakatlar |

### 3.2 Nomenklatura (image16–17)
| ID | Control | Expected |
|---|---|---|
| D-N1 | Filter Nomenklatura turi | dropdown: Xomashyo / Tovar / Tayyor mahsulot / Xizmat (+ Barchasi) |
| D-N2 | Filter Holati | dropdown Faol / Nofaol / Barchasi |
| D-N3 | Modal: Nomenklatura turi* | **dropdown**, not text |
| D-N4 | Modal: O‘lchov birligi* | **dropdown** (dona, kg, m, litr, …) — not free improvisation without list |
| D-N5 | Modal: Standart QQS* | **dropdown** 0% / 12% (or TZ rates) |
| D-N6 | Modal: Schyot* | dropdown or searchable chart-of-accounts picker |
| D-N7 | Modal: MXIK | searchable picker (not blank free text only without search UI) |

### 3.3 TMZ qoldiqlari (image1)
| ID | Control | Expected |
|---|---|---|
| D-B1 | Ombor filter | dropdown of warehouses + Barchasi |
| D-B2 | Dan / Gacha | date pickers |
| D-B3 | View toggles | pills Qoldiqlar jadvali / Barcha harakatlar — not text |

### 3.4 Kirim list + create (image2–3)
| ID | Control | Expected |
|---|---|---|
| D-K1 | Filter Kirim turi | dropdown EHF / Naqd / Ishlab chiqarish / Boshqa / Barchasi |
| D-K2 | Filter Holati | draft / pending_activity / confirmed |
| D-K3 | Filter Kontragent | dropdown or searchable select of counterparties |
| D-K4 | Filter Faoliyat turi | dropdown |
| D-K5 | Create: Kirim turi* | **dropdown** 4 kinds; switching changes visible fields |
| D-K6 | Create: Faoliyat turi* | **dropdown** |
| D-K7 | Create: Kontragent nomi* | **searchable dropdown / select**, not anonymous free text only |
| D-K8 | Create: To‘lov / Xarid turi* | **dropdown** (Bank o‘tkazmasi, Naqd, …) |
| D-K9 | Create: Ishonchnomani tanlang | **dropdown** when POA block present |
| D-K10 | Line: Mahsulot / MXIK | **dropdown / searchable** from nomenclature |
| D-K11 | Line: Ombor | **dropdown** per row |
| D-K12 | Line: QQS % | **dropdown** 0 / 12 |
| D-K13 | Extra: Xarajat turi | **dropdown** Transport / Bojxona / … |
| D-K14 | Extra: Taqsimlash usuli | **dropdown** Qiymati bo‘yicha / Miqdori bo‘yicha |

### 3.5 Chiqim list + create (image4–10) — highest risk
| ID | Control | Expected |
|---|---|---|
| D-C1 | Filter Chiqim turi | dropdown of 5 kinds |
| D-C2 | Create: Chiqim turi* | **dropdown**; changing kind reloads correct middle blocks (image5–10) |
| D-C3 | Create: Faoliyat turi* | dropdown |
| D-C4 | Create: Qaysi ombordan* | dropdown |
| D-C5 | Sotuv: Kontragent* | searchable dropdown |
| D-C6 | Sotuv: Sotuv turi | **radios** EHF / Kassa / Naqd — not a text box |
| D-C7 | Sotuv line: Mahsulot | dropdown of stocked products in selected warehouse |
| D-C8 | Sotuv line: Ustama % | **dropdown** (0/10/15/20/25/30/50 or TZ set) |
| D-C9 | Sotuv line: QQS % | dropdown |
| D-C10 | Writeoff: Sababi* | **dropdown with full TZ list** (11 reasons) — free text = FAIL |
| D-C11 | Writeoff: Komissiya tarkibi | **multi chip select** of people — plain single text = FAIL |
| D-C12 | Production: Bo‘linma / sex | dropdown of production units / warehouses where possible |
| D-C13 | Return: Asosiy kirim hujjati | **dropdown of confirmed receipts** |
| D-C14 | Shortage: Moddiy javobgar shaxs | dropdown / HR picker |
| D-C15 | Shortage: Inventarizatsiya hujjati | dropdown of stocktake docs when available |
| D-C16 | Shortage: Aybdorlik | **radios** (not dropdown, not text) |
| D-C17 | Aybdor xodim | dropdown of employees |
| D-C18 | Undirish usuli | dropdown (Kassaga to‘lov / Ish haqidan / …) |
| D-C19 | Signatory F.I.Sh. | **dropdown** of people |
| D-C20 | Signatory Rol | **dropdown** Moddiy javobgar / Komissiya raisi / a’zo / Tasdiqlovchi |
| D-C21 | Chiqim raqami | **readonly**, auto CH-… — editable = FAIL |

### 3.6 Omborlar + transfer (image11–13)
| ID | Control | Expected |
|---|---|---|
| D-W1 | Ombor turi* (modal) | **dropdown** with exact TZ 6 types |
| D-W2 | MJS | HR employee **picker/dropdown**; lavozim autofill readonly |
| D-W3 | Faol | toggle, not text |
| D-W4 | Transfer: Qaysi ombordan / omborga | dropdowns |
| D-W5 | Transfer line: Mahsulot | **dropdown filtered to source warehouse stock** — free text of unstocked SKU = FAIL |
| D-W6 | Topshirdi / Qabul qildi | dropdown or autofilled from MJS (choosable), not empty mystery text |

### 3.7 Inventarizatsiya (image14–15)
| ID | Control | Expected |
|---|---|---|
| D-I1 | Ombor* | dropdown; changing loads **only** SKUs in that warehouse |
| D-I2 | Komissiya raisi | dropdown / picker |
| D-I3 | Komissiya a’zolari | **chip multi-select** |
| D-I4 | Line product (if add row) | dropdown limited to warehouse stock |

**Deliverable for §3:** a Markdown table of every D-* ID with PASS/FAIL and a one-line note. Any FAIL here is automatically filed as a defect in the main report.

============================================================
4. MODULE SHELL & NAVIGATION
============================================================

### A. Shell
A1. Sidebar **Inventar va TMZ** is active with package/cube icon (not emoji).
A2. Title **TMZ moduli** + subtitle **Tovar-moddiy zaxiralar hisobi** (UZ).
A3. Exactly **7** sub-tabs in mock order; each opens 200 and highlights active pill.
A4. Faoliyat turi + Yil + month strip present on list pages; changing them scopes tables/footers.
A5. Breadcrumbs on create pages: `TMZ / {Kirim|Chiqim|Omborlar|…} / Yangi …`.
A6. Back buttons labels match mock (Kirimga qaytish, Chiqimga qaytish, Omborlarga qaytish, Inventarizatsiya jurnaliga qaytish).
A7. Guest badge visible in guest mode; mutating buttons may show but POST must refuse with clear message.
A8. UZ/RU/EN switch does not 500; key buttons remain present.

============================================================
5. NOMENKLATURA (image16 list · image17 modal)
============================================================

### B. List
B1. Toolbar: Excel shablon · Excel import · Excel eksport · **+ Yangi mahsulot / xizmat**.
B2. Search placeholder mentions nomi / MXIK / artikul / shtrix-kod.
B3. Columns match image16: checkbox · T/R · nomi · Turi pill · MXIK · shtrix/artikul · o‘lchov · schyot · QQS · Amallar (pencil · archive).
B4. Turi pills colors distinct for Xomashyo / Tovar / Tayyor mahsulot / Xizmat.
B5. Footer **Jami: N ta yozuv** updates with filters.
B6. Amallar pencil opens edit; archive/deactivate works; delete of SKU with stock/docs is refused.
B7. Excel template downloads `.xlsx`; import with bad row shows error; export reflects filter.

### C. Create / edit modal
C1. Sections: Asosiy rekvizitlar · Soliq va MXIK · Buxgalteriya hisobi.
C2. Required asterisks on turi, o‘lchov, nomi, MXIK, schyot, QQS.
C3. Faol toggle works; save creates list row immediately.
C4. Empty required → no save + error.
C5. Duplicate MXIK / name policy: document actual behaviour; inconsistent silent overwrite = bug.

============================================================
6. TMZ QOLDIQLARI + KARDEX (image1)
============================================================

### D. Balances
D1. Green Excel eksport present; **Excel import absent** on balances (TZ). Presence of import = FAIL.
D2. Toggles: Qoldiqlar jadvali | Barcha harakatlar lentasi.
D3. Columns: Mahsulot/MXIK · Ombor · Boshlang‘ich · Kirim(+) · Chiqim(−) · Yakuniy · Jami tannarx.
D4. Kirim qty tint green; chiqim tint red (or equivalent semantic).
D5. **Boshlang‘ich qoldiqni qo‘shish** available when appropriate; after first stock, later qty only via documents.
D6. Opening balance confirm increases stock; draft opening does not.
D7. Ombor / date / search filters change rows and footer.

### E. Kardex drawer
E1. Selecting a product opens **Harakatlar tarixi**.
E2. Movement badges: Kirim green · Chiqim red · Ichki ko‘chirish blue · Inventarizatsiya purple/warning.
E3. Each card shows datetime, doc link/number, party or from→to, qty/sum, birlik tannarxi, running qoldiq.
E4. After confirming a kirim, kardex gains a Kirim card and running qty matches balance table.
E5. Doc link navigates to detail or shows readable reference (no dead `#`).

============================================================
7. KIRIM (image2 list · image3 form)
============================================================

### F. Kirim list
F1. Buttons: **+ Yangi kirim yaratish** · Excel eksport · (shablon + import present per TZ).
F2. Filters: Dan · Gacha · Kontragent · Faoliyat · Kirim turi · Holati · search · Izlash · Qo‘shimcha filtrlar.
F3. Columns: checkbox · T/R · hujjat+sana · turi badge · kontragent · STIR · mahsulot/MXIK · ombor · miqdor · narx · QQS/jami · holat · Amallar (eye · pencil).
F4. Status badges: Tasdiqlangan · Qoralama · Faoliyat turi tanlanmagan (red).
F5. Footer: Jami N ta yozuv · Jami summa.
F6. Wide table: horizontal scroll; header sticky if implemented.
F7. Amallar: eye → detail 200; pencil → edit for non-confirmed; confirmed pencil disabled/blocked.
F8. Multi-activity gate: pending rows selectable → choose activity → Tasdiqlash → status confirmed → stock increases only then.
F9. Unconfirmed kirim never changes TMZ qoldiq.

### G. Yangi kirim yaratish (image3) — full form
G1. Top: back · Excel shablon · Excel import · breadcrumb.
G2. Header fields all present: Kirim turi · sana · hujjat № · hujjat sanasi · faoliyat · kontragent · STIR · fayl biriktirish · to‘lov/xarid turi.
G3. VAT/cost checkboxes cluster: QQSni zachetga olish · TMZ tannarxiga qo‘shish · Mutanosib · Davr xarajatlariga olish (as mock).
G4. Ishonchnoma block: select + raqam · sana · JShShIR · F.I.Sh. when applicable.
G5. Mahsulotlar table columns exact: T/R · Mahsulot/MXIK · o‘lchov · Ombor · soni · Narx QQSsiz · Yetkazib berish · QQS% · QQS summa · Jami · Birlik tannarxi.
G6. `+ Qator qo‘shish` clones a working row; delete row works when >1.
G7. Changing qty/price recalculates delivery, VAT, jami, unit cost live.
G8. Qo‘shimcha xarajat: add button label matches mock; allocation by value/qty updates unit costs; info strip shows QQS + per-product share.
G9. Footer: Bekor · Qoralama · **Kirimni tasdiqlash**; draft hint that stock does not change.
G10. Draft save → list as Qoralama; confirm → stock + kardex + list confirmed.
G11. Kirim turi switch: EHF / Naqd / Production / Other shows/hides correct fields (kontragent required rules differ for production).
G12. Guest POST blocked.

============================================================
8. CHIQIM (image4 list · images 5–10 forms)
============================================================

### H. Chiqim list
H1. **+ Yangi chiqim yaratish** · Excel eksport.
H2. Filters include **Chiqim turi**.
H3. Extra columns vs kirim: chiqim turi badge · ustama/sotuv · chiqim summa as applicable.
H4. Amallar: PDF/file · eye · pencil · **red trash** (4 icons as product may show; at least eye/pencil/trash per image4).
H5. PDF icon downloads/opens act PDF (200, application/pdf or attachment).
H6. Eye → detail; pencil → edit draft; trash deletes draft only; confirmed trash blocked.
H7. Footer jami rows + summa.

### I. Shared create chrome (all kinds)
I1. Chiqim raqami auto readonly CH-…/year.
I2. Sana va vaqt* · Chiqim turi* · Faoliyat* · Qaysi ombordan*.
I3. Changing Chiqim turi navigates/switches to correct form blocks (must not keep Sotuv fields on Writeoff).
I4. Footer triad: Bekor · Qoralama · **Chiqimni tasdiqlash**.
I5. Draft does not reduce stock; confirm reduces stock (or posts shortage) with ACID.

### J. Sotuv (image5)
J1. Sotuv ma’lumotlari: kontragent · STIR · shartnoma · fayl · sotuv turi radios.
J2. Ishonchnoma checkbox default off → chip **EHF qoralamasi**; fields hidden.
J3. Checkbox on → 4 fields required; confirm blocked if empty or JShShIR ≠ 14 digits; chip becomes **EHF + Ishonchnoma… (Avtomat PDF)**.
J4. Product columns include ustama%, sotuv narxi, yetkazib berish, QQS%, QQS summa, jami, trash.
J5. Totals card: jami tannarx · yetkazib berish · jami QQS · **jami to‘lovga** emphasized · **yalpi foyda** green · ustama %.
J6. Goods-only: no Akt bilan/tuzilmaydi chooser.
J7. Confirm creates/links EHF draft when sale_type=ehf (open EHF module and find draft).

### K. Hisobdan chiqarish (image6)
K1. Sababi dropdown contains **all 11** TZ reasons (exact strings).
K2. Komissiya tarkibi is multi-select chips, not one text box.
K3. Product table cost-only (no ustama/sale columns).
K4. PDF chip: Hisobdan chiqarish dalolatnomasi.
K5. **Dalolatnomaga imzo qo‘yuvchilar** (if shipped on this type) has choosable people + roles + Kutilmoqda badges — empty useless section = FAIL.
K6. Confirm reduces stock; PDF available after.

### L. Ishlab chiqarishga (image7)
L1. Fields: bo‘linma/sex · usta/brigadir · buyurtma · izoh · fayl.
L2. Info: ichki operatsiya — no external EHF.
L3. Cost-only lines; total tannarx.

### M. Vozvrat (image8)
M1. Asosiy kirim hujjati dropdown of confirmed receipts.
M2. Note that price/VAT come from source receipt — verify line prices match source.
M3. Two chips: Qaytarish akti PDF · Tuzatuvchi EHF qoralama.
M4. Confirm posts stock out + EHF corrective draft.

### N. Kamomad — Aybdor aniqlandi (image9)
N1. Radios: Aybdor shaxs aniqlandi selected shows Aybdor xodimlar table.
N2. Table columns: xodim · undirish usuli · asos fayl · summa · ulushi% · trash; badge Tasdiqlash kutilmoqda.
N3. Product columns include undiriladigan bozor narxi · jami zarar.
N4. **Dalolatnomaga imzo qo‘yuvchilar**: title exact; `+ Imzo qo‘yuvchi qo‘shish`; columns F.I.Sh · Lavozimi · Dalolatnomadagi roli · Imzo holati (Kutilmoqda); rows prefilled or choosable — **blank empty section = FAIL**.
N5. PDF chip: Kamomad va zararni undirish dalolatnomasi.
N6. Totals: jami tannarx · undiriladigan jami zarar.
N7. Note about debt not forming until confirmed (if on mock).

### O. Kamomad — Aybdor aniqlanmadi (image10)
O1. Selecting Aybdor aniqlanmadi **hides** aybdor table and recovery columns.
O2. Hides or swaps signatory/PDF to **Kamomadni hisobdan chiqarish dalolatnomasi**.
O3. Info tip about expense account (e.g. 9430).
O4. Single tannarx total.

============================================================
9. OMBORLAR + ICHKI KO‘CHIRISH (image11–13)
============================================================

### P. Omborlar list
P1. Buttons: outline **Ombordan-omborga ko‘chirish** · solid **+ Yangi ombor qo‘shish**.
P2. Columns match image11 including Holati Faol/Nofaol and Amallar (edit · transfer · view stock).
P3. Ichki ko‘chirishlar jurnali table with **Yuk xati PDF** button working.
P4. Journal Amallar: eye · pencil · trash behaviour coherent with status.

### Q. Yangi ombor (image13)
Q1. Ombor kodi auto / «Avtomatik berildi».
Q2. Ombor turi dropdown exact 6 TZ options.
Q3. MJS picker; lavozim autofill disabled; JShShIR · shartnoma №/sana.
Q4. Manzil · telefon · izoh · Faol toggle.
Q5. Save appears in list; inactive warehouse excluded from «active» pickers on forms.

### R. Ombordan-omborga ko‘chirish (image12) — often under-built
R1. Hujjat raqami auto IK-… readonly.
R2. Sana va vaqt · source · destination · izoh.
R3. Under source: **Topshiruvchi mas’ul shaxs: {Name} (Lavozim)**; under dest: **Qabul qiluvchi…**.
R4. Mahsulotlar columns: T/R · nomi · MXIK · o‘lchov · ombordagi qoldiq · ko‘chirish soni · birlik tannarxi · jami · trash.
R5. Product chooser is dropdown of **source stock only**; qty > qoldiq blocked client + server.
R6. Source == destination blocked.
R7. Section **Topshirish va qabul qilish**: Topshirdi · Qabul qildi (choosable / autofilled).
R8. PDF chip Ichki ko‘chirish yuk xati + total **Jami ko‘chirilayotgan summa (tannarx)**.
R9. Confirm: source −qty, dest +qty, two kardex lines; draft changes nothing.
R10. If UI still shows only «Mahsulot | Miqdor» two columns — **Critical/Major FAIL** vs image12.

============================================================
10. INVENTARIZATSIYA (image14–15)
============================================================

### S. Journal
S1. **+ Yangi inventarizatsiya**.
S2. Columns: №+sana · ombor · MJS · checked count · Ortiqcha(+) green · Kamomad(−) red · holat · PDF · Amallar.
S3. Action matrix: confirmed → eye only; jarayonda → eye+pencil; qoralama → eye+pencil+trash.

### T. Create
T1. Excel shablon · Excel import on form.
T2. Auto INV- number · datetime · Ombor* with MJS subtext · Buyruq/Asos · Komissiya raisi · a’zolari chips.
T3. Toolbar: Tanlanganlarni o‘chirish · Ombordagi barcha tovarlarni yuklash · + Qator.
T4. **Warehouse change loads ONLY existing warehouse SKUs** — prove by picking a warehouse with 2 SKUs; table must not list unrelated nomenclature.
T5. Columns: checkbox · T/R · mahsulot/MXIK · izoh · unit · hisobdagi · haqiqiy · farq colored · unit cost · kamomad · ortiqcha · sverka izohi.
T6. Editing haqiqiy recalculates farq and sums.
T7. Bottom: Solishtirma dalolatnoma PDF · Avtomatik operatsiyalar preview.
T8. Confirm posts surplus in / shortage out ACID; balances and kardex update; journal status Tasdiqlangan.

============================================================
11. TMZ HARAKATLARI + PERIOD LOCK
============================================================

### U. Movements feed
U1. Tab reachable; shows flattened movements with type badges.
U2. Filters by period/activity/warehouse/product work.
U3. Consistent with kardex (same docs appear).

### V. Period lock
V1. Closing/locking a month prevents confirm of docs dated in that month (clear error).
V2. Open period allows confirm.
V3. Confirmed past closed data cannot be silently edited (edit blocked or reopen required).

============================================================
12. EXCEL / PDF / ICONS
============================================================

### W. Excel
W1. Every mock that shows shablon/import/export: file downloads and imports without 500.
W2. Balances: export yes, import no.
W3. Import validation messages reference row numbers.

### X. PDF
X1. Issue / transfer / stocktake PDF endpoints return PDF bytes or clear download.
X2. Chips on forms match mock labels (EHF qoralamasi, yuk xati, dalolatnoma names).
X3. PDF content includes document number, dates, lines, totals (spot-check).

### Y. Icons
Y1. No emoji in TMZ UI.
Y2. Amallar use Lucide eye/pencil/trash/file; transfer uses swap; attach paperclip.
Y3. Dead decorative icons that look clickable but do nothing = Major.

============================================================
13. BUSINESS RULES (TZ non-negotiable)
============================================================

### Z. ACID & stock
Z1. Confirm kirim +N stock; force error mid-transaction (if testable) → stock unchanged.
Z2. Confirm chiqim −N; insufficient stock → error, no partial lines posted.
Z3. Transfer conserves total qty across warehouses.
Z4. Stocktake surplus/shortage adjusts correctly; double-confirm refused.
Z5. Draft documents never move stock.

### AA. EHF / Bank
AA1. Sale confirm (EHF) creates draft visible in EHF module with link/status.
AA2. Return confirm creates corrective EHF draft.
AA3. Naqd / kassa paths show Bank-related UI or honest stub — silent fake cash ledger without note = bug.

### AB. Guest / auth
AB1. Guest GET forms OK; guest POST create/confirm/delete → blocked with message, no DB write.
AB2. Logged-out user redirected away from `/app/inventory/*`.
AB3. CSRF on all POST forms.

============================================================
14. CROSS-CUTTING
============================================================

### AC. i18n
AC1. Switch UZ→RU→EN on Kirim list, Chiqim create, Transfer, Stocktake: no 500.
AC2. Month names and status labels translate or stay consistently UZ (report mixed UI).
AC3. Required validation messages readable in active language.

### AD. Responsive / UX
AD1. At 390px width, tables scroll horizontally; primary footer buttons reachable.
AD2. Sticky footers do not cover content permanently.
AD3. Empty states show icon + sentence + CTA where lists are empty.
AD4. Readonly fields visually gray (mock).

### AE. Performance / hygiene (smoke)
AE1. List pages with demo data load under ~3s locally.
AE2. No console JS exceptions on create forms when adding rows / switching kind.
AE3. No broken static icons (404 on svg sprite).

============================================================
15. IMAGE-BY-IMAGE TRACEABILITY MATRIX
============================================================

For each image, mark Covered / Partial / Missing in the UI and list top defects:

| Image | Screen | Covered? | Defect IDs |
|---|---|---|---|
| image1 | Qoldiqlar + Kardex | | |
| image2 | Kirim list | | |
| image3 | Yangi kirim | | |
| image4 | Chiqim list | | |
| image5 | Chiqim Sotuv | | |
| image6 | Chiqim Spisaniye | | |
| image7 | Chiqim Production | | |
| image8 | Chiqim Vozvrat | | |
| image9 | Kamomad aybdor+ | | |
| image10 | Kamomad aybdor− | | |
| image11 | Omborlar + journal | | |
| image12 | Ichki ko‘chirish | | |
| image13 | Yangi ombor modal | | |
| image14 | Inventarizatsiya journal | | |
| image15 | Yangi inventarizatsiya | | |
| image16 | Nomenklatura list | | |
| image17 | Nomenklatura modal | | |

Any image marked Missing with a shipping claim in `tmz_module_prompt.md` acceptance checklist = Major at minimum.

============================================================
16. SUGGESTED MANUAL SCENARIO SCRIPT (happy path)
============================================================

Run once with a writable (non-guest) session. Record qty of **Metall profil** in **Asosiy ombor** before start.

1. Nomenklatura: create «QA Test Tovar» type Tovar, unit dona, QQS 12%, save → appears in list.
2. Ombor: create «QA Ombor» type Savdo do‘koni, Faol on, assign MJS if picker works.
3. Opening or Kirim: create kirim EHF, kontragent from list, 10 units Metall profil @ known price, add transport extra cost allocated by value, save draft → stock unchanged; confirm → stock +10 (or +line qty) and kardex Kirim.
4. Chiqim Sotuv: from Asosiy ombor sell 2 units, ustama 25%, ishonchnoma on with 14-digit PINFL → confirm → stock −2; EHF draft exists; profit card coherent.
5. Transfer: Asosiy → Tayyor mahsulotlar, 1 unit, Topshirdi/Qabul filled → confirm → source−1 dest+1; PDF yuk xati downloads.
6. Writeoff: reason from dropdown, 1 unit → confirm → stock −1; dalolatnoma PDF.
7. Shortage aybdor found: fill signatories from dropdowns → confirm path; switch to aniqlanmadi and verify UI hide rules (can be separate draft).
8. Stocktake: select warehouse → only its SKUs load → set haqiqiy ≠ hisobdagi → confirm → ortiqcha/kamomad reflected in balances.
9. Period lock (if UI exists): lock month → confirm dated in locked month fails.
10. Guest: repeat a confirm POST → blocked.

At end, reconcile Kardex running qty vs Qoldiqlar yakuniy qoldiq for Metall profil — mismatch = Critical.

============================================================
17. AUTOMATED TESTS TO RUN / EXTEND (report only)
============================================================

- `python manage.py test inventory`
- Note coverage gaps: if no test for ishonchnoma block, EHF draft on sale, transfer qty guard, stocktake warehouse filter, guest_stop — list as **test debt** (not a product bug, but report it).
- Do not mark product PASS solely because unit tests pass while mock dropdowns are free text.

============================================================
18. SPECIAL FOCUS — «INSERTED TEXT INSTEAD OF DROPDOWN»
============================================================

Developers often ship `input` placeholders that look like the mock label («Tanlang») but are not choosable. Explicitly hunt these on:

1. Yangi kirim — Kontragent, To‘lov turi, Mahsulot line, Ombor line, Extra xarajat turi, Ishonchnoma select  
2. Yangi chiqim — Kontragent, Mahsulot, Ustama, Sababi, Komissiya, Asosiy kirim, MJS, Aybdor, Imzo F.I.Sh., Rol  
3. Transfer — Mahsulot (must be select of stock), Topshirdi/Qabul  
4. Inventarizatsiya — Ombor, Komissiya raisi/a’zolari, line product  
5. Nomenklatura modal — Turi, O‘lchov, QQS, Schyot  
6. Ombor modal — Ombor turi, MJS  

For each offender capture:
- Screenshot of mock control
- Screenshot of live control
- OuterHTML of the live field
- Why it matters (wrong free text creates orphan nomenclature / wrong warehouse / unpayable EHF)

Severity guide:
- Product/warehouse/activity/kind/reason/MJS/signatory role as free text → **Major** (Critical if it corrupted stock or bypassed validation)
- Optional note/izoh as text → PASS
- Readonly computed (MXIK, unit, stock, delivery, VAT sum) as text input editable → **Major**

============================================================
19. ACCEPTANCE GATE (QA sign-off)
============================================================

Sign off **READY** only if:
- [ ] All Critical = 0
- [ ] Dropdown audit D-* has no Major/Critical FAIL on kirim/chiqim/transfer/nomenclature/ombor turi
- [ ] image3, image5, image9, image12, image15 marked Covered or Partial with only Minor issues
- [ ] Amallar eye/pencil/(trash|pdf) work on Kirim + Chiqim
- [ ] Draft vs confirm stock behaviour proven
- [ ] Guest cannot mutate
- [ ] `manage.py test inventory` recorded; no new unexplained fails
- [ ] Image traceability matrix filled

Otherwise sign-off **NOT READY** with top 10 blockers ordered by severity.

============================================================
20. REPORT TEMPLATE (fill at the end)
============================================================

```
# TMZ QA Report — <date> — <build/commit>

## Summary
- Ready?: YES / NO
- Cases run: N | PASS: | FAIL: | BLOCKED:
- Critical: | Major: | Minor: | Cosmetic:

## Dropdown / control-type audit
| ID | Screen | Control | Mock | Live | Result | Notes |
|----|--------|---------|------|------|--------|-------|
| D-K7 | Kirim create | Kontragent | searchable select | text input | FAIL | ... |

## Defects
### DEF-001 — <title>
- Severity:
- Image / TZ ref:
- Steps:
- Expected:
- Actual:
- Evidence:

## Image matrix
| Image | Result | Notes |
|-------|--------|-------|

## Business rules
| Rule | Result | Evidence |
|------|--------|----------|

## Tests
- inventory tests: X passed / Y failed
- Manual scenario script: PASS/FAIL at step #

## Retest priority
1.
2.
3.
```

============================================================
21. OUT OF SCOPE (do not fail the module for these alone)
============================================================

- Pixel-perfect recreation of the mock’s old blue theme (project tokens allowed).
- Real E-IMZO cryptographic signing inside TMZ (local draft / status is enough unless TZ demands live ERI in this module).
- Live my.soliq.uz MXIK network calls if the app documents offline/search-local behaviour — but UI must still be a **searchable picker**, not a nameless text box.
- Performance under millions of rows.

Still report them as **observations** if they confuse users.

============================================================
22. FINAL INSTRUCTION
============================================================

Work like a senior QA on a regulated inventory product: trust the **17 PNGs** for controls, trust the **docx** for posting rules, and be ruthless about **dropdowns that became text inputs**. Prefer evidence over opinion. Do not fix code. Deliver the full report using the template in §20.

---

END OF PROMPT
