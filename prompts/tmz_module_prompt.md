# Prompt — FinAccount TMZ (Tovar-moddiy zaxiralar) module

Copy everything below the line into a new chat or agent and run it as the task.

---

You are a senior Django developer working in the existing FinAccount.uz repository (Django 5.2, server-rendered templates, SQLite, WhiteNoise, current app shell with Inter + Lucide `{% icon %}`, design tokens in `finaccount.css` / `ui.css`, EHF and Bank modules already present). Implement the **entire TMZ / Inventar module** from the TZ document **`TMZ 1 (1).docx`**, including every rule in the prose and every control visible in its **17 mockups**. Do not invent a different inventory product. Do not drop a column because the table is wide. Do not ship the current demo-only stubs in `inventory/` as the final product.

SOURCE OF TRUTH (in this order):
1. The **17 mockup PNGs** in `prompts/tmz_tz_work/images/image1.png` … `image17.png` for **layout, chrome, exact columns, badges, icons, and button labels**. Vision extract of every mockup (icons/buttons/columns): `prompts/tmz_tz_work/tmz_image_vision_notes.md` — **re-read the PNGs** if notes conflict with a pixel.
2. Docx prose in `TMZ 1 (1).docx` / extract `prompts/tmz_tz_work/extracted.md` (opening balances, EHF activity-type gate, ishonchnoma, chiqim-type field switching, warehouse types, ACID/chronology/EHF JSON notes).
3. This prompt.
4. Existing FinAccount shell, EHF module, Bank module, Organization / HR pickers. Reuse them. Wire TMZ tightly to EHF and Bank as the TZ states.
5. Premium UI tokens and patterns from `prompts/premium_ui_prompt.md` / current `ui.css` — TMZ must look like the rest of the premium app, not the mock’s older blue kit literally copied. Match **structure and controls** of the mockups; use **project tokens** (`--fa-primary-*`, semantic success/warning/danger, `.btn`, `.data-table`, `{% icon %}`) for paint.

IMAGE RULES:
- Every sub-section must match its mockup’s columns, Excel buttons, filters, footer «Jami: N ta yozuv», status pills, and action icon set.
- **Chiqim turi** changes the whole middle of the create form (images 5–10). Implement **all five** outflow types with the correct field blocks; hide columns that do not apply.
- **Ishonchnoma** checkbox behavior on Sotuv is mandatory (image5 + TZ).
- **Inventarizatsiya**: warehouse selection loads **only** SKUs that exist in that warehouse (image15 + TZ).
- Horizontal scroll + sticky header on wide tables (Kirim/Chiqim). Ombor column may start empty on Kirim.

GOAL (one product):
A full **Inventar va TMZ** module under the existing sidebar entry, with year/month/activity chrome, seven sub-tabs from the mockups, opening-balance entry, derived stock (Kardex), Excel template/import/export where shown, PDF chips where shown, and transactional posting into stock + Kardex + (where applicable) EHF drafts and GL stubs.

UI labels: Uzbek Latin as in the mockups for primary copy. Keep shell **UZ | RU | EN**. Add label keys for all new strings in the existing i18n pattern (`core/i18n_*`). Guest/demo read-only rules already used elsewhere must apply.

============================================================
0. CURRENT STATE (replace, do not leave stubs)
============================================================

- App: `inventory/` — empty `models.py`, demo lists in `views.py`, thin templates (`registry.html`, `movements.html`, `warehouses.html`, `inventory_check.html`).
- Sidebar already links to Inventar / TMZ.
- EHF module exists (`ehf/`) with documents, statuses, Excel cards — **TMZ Kirim from EHF** and **Chiqim → EHF draft** must integrate, not duplicate EHF UI.
- Bank module exists — payment/purchase type and cash-sale paths must not invent a second cash book; link or stub clearly to Bank where the TZ implies money movement.

============================================================
1. MODULE SHELL (shared chrome — every list page)
============================================================

### 1.1 Entry
- Sidebar: **Inventar va TMZ** active with package/cube `{% icon %}`.
- Page title block: icon + **TMZ moduli** + subtitle **Tovar-moddiy zaxiralar hisobi**.

### 1.2 Global filters
- **Faoliyat turi** dropdown (org activity types; sample «Ishlab chiqarish»).
- **Yil** dropdown.
- **Month strip**: Yanvar…Dekabr pills; selected month solid primary. Changing year/month reloads period data for all tabs.
- Closing a month: ending balance becomes next month’s opening (TZ). Confirmed data in **closed** periods must not silently mutate from later edits; open-period backdating recalculates forward (see §9).

### 1.3 Sub-tabs (exact order from mockups)
1. **Nomenklatura** (image16–17)
2. **TMZ qoldiqlari** (image1) — balances + kardex; export only  
3. **Kirim** (image2–3)
4. **Chiqim** (image4–10)
5. **Omborlar** (image11–13)
6. **Inventarizatsiya** (image14–15)
7. **TMZ harakatlari** — movement feed / journal (TZ: this is the conceptual main ledger; can reuse image1’s «Barcha harakatlar lentasi» data model; if a dedicated list is needed, same columns as kardex timeline flattened)

**TZ vs mock conflict:** prose says remove TMZ qoldiqlari as a section. **Ship the mockup tab strip.** Implement balances as a **read-only derived view** over movements; only «Boshlang‘ich qoldiqni qo‘shish» writes opening stock.

### 1.4 Opening balance
- On TMZ qoldiqlari (and/or first-run empty state): primary/secondary control **Boshlang‘ich qoldiqni qo‘shish**.
- Used for first registration stock only. After that, stock changes only via Kirim / Chiqim / Ichki ko‘chirish / Inventarizatsiya confirm.
- Balances section: **Excel export allowed; Excel import forbidden** (TZ).

============================================================
2. NOMENKLATURA (image16 list · image17 modal)
============================================================

### 2.1 List toolbar
- Link/button: **Excel shablonni yuklab olish** (download icon)
- Outline: **Excel faylni import qilish** (upload)
- Green outline: **Excelga eksport**
- Solid blue: **`+ Yangi mahsulot / xizmat`**
- Search: «Nomi, MXIK, artikul yoki shtrix-kod bo‘yicha qidirish»
- Filters: Nomenklatura turi · Holati
- Red: **Tanlanganlarni o‘chirish** (only inactive / unused SKUs — refuse delete if stock or docs exist)

### 2.2 Columns
Checkbox · T/R · Mahsulot / xizmat nomi · **Turi** (color pills) · MXIK (IKPU) · Shtrix-kod / Artikul (barcode mark + text) · O‘lchov birligi · Buxgalteriya schyoti · Standart QQS · Amallar (edit pencil · archive)

**Turi pills:** Xomashyo · Tovar · Tayyor mahsulot · Xizmat (and any extra types you need for production; keep colors distinct via semantic tokens).

Footer: **Jami: N ta yozuv**

### 2.3 Create/edit modal (image17)
Sections:
1. **Asosiy rekvizitlar** — Nomenklatura turi* · O‘lchov birligi* · Nomi* · Izoh
2. **Soliq va MXIK** — MXIK* with search · MXIK o‘lchov birligi kodi · Shtrix-kod · Ichki artikul
3. **Buxgalteriya hisobi** — Schyot* · Standart QQS* · Minimal qoldiq chegarasi (+ unit)
Footer: **Faol** toggle · Bekor qilish · **Kartochkani saqlash**

============================================================
3. TMZ QOLDIQLARI + KARDEX (image1)
============================================================

### 3.1 View toggles
- Green **Excelga eksport**
- Toggle pills: **Qoldiqlar jadvali** | **Barcha harakatlar lentasi**
- Search · Ombor · Dan / Gacha

### 3.2 Balance table columns
Mahsulot / MXIK · Ombor · Boshlang‘ich qoldiq · Kirim (+) · Chiqim (−) · Yakuniy qoldiq · Jami tannarx

Filter also by **moddiy javobgar shaxs** (TZ) even if the column is not always visible — expose in «Qo‘shimcha filtrlar» if needed.

### 3.3 Kardex side panel
On product (or product+warehouse) select, open right drawer **Harakatlar tarixi**:
- Card per movement with type badge:
  - Kirim — success green
  - Chiqim — danger red
  - Ichki ko‘chirish — info blue
  - Inventarizatsiya — warning/purple tone
- Show: datetime · document link · party / from→to · qty & sum · Birlik tannarxi · running Qoldiq

All quantities and costs = computed from posted documents (weighted average or TZ-required cost method; default **weighted average unit cost** unless TZ later specifies FIFO — document the choice in code comments).

============================================================
4. KIRIM (image2 list · image3 form)
============================================================

### 4.1 List
Buttons: **`+ Yangi kirim yaratish`** · Excel eksport · (also **Excel shablon** + **Excel import** per TZ)
Filters: Dan · Gacha · Kontragent · Faoliyat turi · Kirim turi · Holati · search · **Izlash** · **Qo‘shimcha filtrlar**
Table: checkbox (select-all) · T/R · Hujjat raqami va sanasi · Kirim turi badge · Kontragent · STIR · Mahsulot / MXIK · Ombor · Miqdor · Narx · QQS va jami · Holati · Amallar (eye · pencil)
Footer: Jami yozuvlar · Jami summa
Wide table: horizontal scroll, sticky header.

### 4.2 Activity-type gate (TZ — critical)
- Org with **one** activity: EHF goods auto-bind that activity → show as accepted path toward stock.
- Org with **2+** activities: EHF-sourced lines arrive with status **Faoliyat turi tanlanmagan** (red badge).
- User checks rows → chooses Faoliyat turi → **Tasdiqlash** → status becomes confirmed/accepted and **only then** stock increases.
- Unconfirmed lines **never** enter TMZ balances.

### 4.3 Create form (image3)
Back **Kirimga qaytish** · Excel shablon · Excel import

**Kirim turi** drives visible fields:
- EHF orqali
- Naqd xarid
- Ishlab chiqarilgan tayyor mahsulot
- Boshqa asoslovchi hujjat

Common fields: sana · hujjat №/sana · faoliyat · kontragent + STIR · asoslovchi fayl · to‘lov/xarid turi · VAT/cost checkboxes as mock
Optional **Ishonchnoma** block when relevant
**Mahsulotlar** grid with `+ Qator qo‘shish` and cost/VAT columns from image3
**`+ Qo‘shimcha xarajat qo‘shish (Transport, bojxona va b.)`**:
- kontragent · hujjat № · summa · taqsimlash usuli (**Qiymati bo‘yicha** | **Miqdori bo‘yicha**)
- allocated into product unit costs automatically; show allocation info line

Footer: Bekor · Qoralama · **Kirimni tasdiqlash**
On confirm: ACID stock+kardex+GL; appear in Kirim list and balances.

============================================================
5. CHIQIM (image4 list · images 5–10 forms)
============================================================

### 5.1 List
Buttons: **`+ Yangi chiqim yaratish`** · Excel eksport
Filters like Kirim but **Chiqim turi** instead of Kirim turi
Extra columns: Chiqim turi · ustama / sotuv / chiqim summa (hide N/A by type)
Amallar: eye · pencil · trash
Statuses: Tasdiqlangan · Qoralama · Faoliyat turi tanlanmagan

### 5.2 Shared create chrome
Back **Chiqimga qaytish**
Always: Chiqim raqami (auto, read-only) · sana/vaqt* · **Chiqim turi*** · Faoliyat turi* · Qaysi ombordan*
Footer triad: Bekor · Qoralama · **Chiqimni tasdiqlash**

### 5.3 Chiqim turi matrix (implement ALL)

| Type | Mock | Middle blocks | Products columns | Docs generated |
|---|---|---|---|---|
| **Sotuv (Mijozga)** | image5 | Sotuv ma’lumotlari + Sotuv turi radios + Ishonchnoma | qty, unit cost, **ustama %**, sale price, delivery, VAT, total · profit card | EHF draft; + Ishonchnoma PDF if checked; yuk xati; akt rules per TZ |
| **Hisobdan chiqarish (Spisaniye)** | image6 | Sabab (full list) · komissiya · izoh · fayl | cost-only | Hisobdan chiqarish dalolatnomasi PDF |
| **Ishlab chiqarishga chiqim** | image7 | sex/bo‘linma · usta · buyurtma · izoh · fayl | cost-only | Info: ichki operatsiya — no external EHF |
| **Yetkazib beruvchiga qaytarish (Vozvrat)** | image8 | kontragent · asosiy kirim hujjati · sabab · fayl | qty from receipt; price/VAT from source doc | Qaytarish akti PDF + **Tuzatuvchi EHF** draft |
| **Kamomadni hisobdan chiqarish** | image9–10 | MJS · inv doc · sabab · aybdorlik radios | book vs actual · shortage · cost · (± recovery cols) | PDF depends on aybdor path; signatories table |

### 5.4 Sotuv — Ishonchnoma (TZ exact)
- Default ☐ Ishonchnoma mavjud → no extra fields; indicator **EHF qoralamasi**
- Checked → required: raqami* · sanasi* · vakil JShShIRi* (14 digits) · F.I.Sh.* — **block confirm** until filled; indicator **EHF + Ishonchnoma ma’lumotlari (Avtomat PDF)**
- Auto PDF does **not** replace attaching the real POA file

### 5.5 Sotuv — Akt / EHF rules (TZ)
- Goods only: do **not** show «Akt bilan / Akt tuzilmaydi»; build EHF + yuk xati
- Services: auto «Akt bilan» + service act
- Mixed goods+services: split into the proper documents

### 5.6 Spisaniye sabab list (exact)
Yaroqsiz / Brak; Yaroqlilik muddati o‘tgan; Korxonaning o‘z xo‘jalik ehtiyojlari uchun; Reklama va namuna uchun; Tabiiy kamayish me’yori doirasida; Tabiiy kamayish me’yoridan ortiqcha kamomad; Inventarizatsiyada aniqlangan kamomad; Qabul qilish vaqtida aniqlangan kamomad; O‘g‘irlik / Talon-toroj; Favqulodda holatlar; Boshqa sabablar

### 5.7 Kamomad — two modes
**Aybdor aniqlandi (image9):**
- Table **Aybdor xodimlar** with `+ Aybdor xodim qo‘shish`
- Columns: xodim · undirish usuli · javobgarlik asosi (file) · summa · ulushi %
- Badge **Tasdiqlash kutilmoqda**
- Products include undiriladigan bozor narxi · jami zarar
- Signatories table `+ Imzo qo‘yuvchi qo‘shish` with **Kutilmoqda** clock badges
- PDF: Kamomad va zararni undirish dalolatnomasi

**Aybdor aniqlanmadi (image10):**
- No guilty-employees table
- Cost write-off PDF: Kamomadni hisobdan chiqarish dalolatnomasi
- Info tip for expense account posting (e.g. 9430)

============================================================
6. OMBORLAR (image11–13)
============================================================

### 6.1 List page (image11)
Buttons: outline **Ombordan-omborga ko‘chirish** (swap icon) · solid **`+ Yangi ombor qo‘shish`**

**Omborlar ro‘yxati:** T/R · nomi+kodi · turi · MJS · manzil/telefon · SKU count · jami qoldiq qiymati · Holati · Amallar (edit · transfer · view stock)

**Ichki ko‘chirishlar jurnali:** № · sana · from · to · mahsulotlar · summa · holat · **Yuk xati PDF** button · Amallar (eye · pencil · trash)

### 6.2 Transfer form (image12)
Back **Omborlarga qaytish**
Auto IK- number · datetime · from warehouse (show topshiruvchi MJS) · to warehouse (show qabul qiluvchi MJS) · izoh
Products: only SKUs with stock in source warehouse; cannot transfer more than qoldiq
Topshirdi / Qabul qildi · PDF yuk xati · total tannarx
Confirm: **Ko‘chirishni tasdiqlash** (ACID: −source +dest + two kardex lines)

### 6.3 New warehouse modal (image13)
Types (TZ): Asosiy ombor · Ishlab chiqarish ombori (Sex) · Savdo do‘koni (Chakana nuqta) · Tayyor mahsulotlar ombori · Bojxona ombori · Boshqa
Fields: auto code · name · type · GL account · MJS (HR) · lavozim auto · JShShIR · shartnoma №/sana · manzil · telefon · izoh · **Faol** toggle
Save: **Omborni saqlash**

============================================================
7. INVENTARIZATSIYA (image14–15)
============================================================

### 7.1 Journal (image14)
Button **`+ Yangi inventarizatsiya`**
Columns: №+sana · ombor · MJS · checked SKU count · Ortiqcha (+) green · Kamomad (−) red · Holati · PDF · Amallar
Action rules: confirmed → eye only; in progress → eye+edit; draft → eye+edit+trash
Footer Jami yozuvlar

### 7.2 Create (image15)
Back to journal · Excel shablon · Excel import
Rekvizitlar: auto INV- № · datetime · Ombor* (shows MJS under) · Buyruq/Asos · Komissiya raisi · a’zolari chips
Sverka toolbar: **Tanlanganlarni o‘chirish** · **Ombordagi barcha tovarlarni yuklash** · `+ Qator qo‘shish`
**Rule:** warehouse change loads **only existing warehouse stock lines** — never SKUs that are not there.
Columns: checkbox · T/R · mahsulot/MXIK · izoh · unit · hisobdagi · **haqiqiy (fakt)** · farq (± colored) · unit cost · kamomad sum · ortiqcha sum · sverka izohi
Bottom: Solishtirma dalolatnoma PDF · Avtomatik operatsiyalar preview (surplus → income/stock in; shortage → write-off/stock out)
Totals: book · actual · ortiqcha · kamomad
Footer: Bekor · **Qoralama / Jarayonda saqlash** · **Inventarizatsiyani tasdiqlash**
Confirm posts ACID stock adjustments + kardex inventory lines + optional follow-up chiqim for shortages per business rules.

============================================================
8. EXCEL / PDF / ICONS (do not freestyle)
============================================================

### 8.1 Excel
Wherever mock/TZ shows them, implement working local file flows:
- Shablon yuklash (xlsx with headers)
- Import (validate, show row errors)
- Eksport (current filter set)
Balances tab: **export only**

### 8.2 PDF chips
Use `{% icon %}` document/pdf marks; generate real PDF or a clear downloadable placeholder that includes the same fields the mock labels — prefer real PDF via the project’s existing PDF approach if any.

### 8.3 Icons (map to Lucide sprite names already in `static/img/icons.svg`; add symbols if missing)
| UI spot | Intent |
|---|---|
| Module / sidebar | package / cube |
| Search | search |
| Extra filters | funnel / filter |
| Excel export | download or file-spreadsheet |
| Excel import | upload |
| Add | plus |
| View | eye |
| Edit | pencil |
| Delete | trash-2 |
| Attach | paperclip |
| Transfer | arrow-left-right |
| Warehouse view stock | boxes / package |
| Notification | bell |
| Profile | user |
| Calendar | calendar |
| PDF / EHF draft | file-text / file |
| Status pending | clock |
| Status ok | check |
| Info tip | info |
| Back | arrow-left / chevron-left |

Do **not** use emoji in UI.

============================================================
9. BACKEND RULES (TZ closing triad — non-negotiable)
============================================================

1. **ACID:** Confirming Kirim, Chiqim, Ichki ko‘chirish, or Inventarizatsiya must update warehouse qty, append Kardex, and create accounting entries inside **one DB transaction**. Any failure → full rollback; UI shows a clear error; no partial stock.
2. **Chronology:** If a user posts or edits a document with a past date inside an **open** period, recalculate that product’s subsequent movements and unit cost from that date forward. **Closed / confirmed past periods** stay immutable (TZ: «O‘tgan davrlardagi tasdiqlangan ma’lumotlar … o‘zgarmaydi») — refuse silent mutation; require an explicit reopen/admin path if you add one later.
3. **EHF integration:** On confirmed **Sotuv** and **Vozvrat**, push a ready **EHF draft JSON** into the EHF module (no fake second EHF). Status badges and links should open the EHF draft.
4. **Bank link:** Naqd xarid / kassa / naqd sotuv paths should reference Bank turnover concepts; do not silently invent cash balances without a Bank touchpoint (create payment stub or deep-link with clear TODO only if Bank API is incomplete — still show the UI fields).
5. **Permissions / guest:** Respect demo read-only; mutating POSTs forbidden for guest like other modules.

============================================================
10. DATA MODEL (suggested; adapt names to project style)
============================================================

Implement real models (not DEMO_* dicts), roughly:
- `Warehouse` (code, name, type, MJS employee FK, address, phone, note, active, gl_account)
- `Nomenclature` (type, name, note, mxik, mxik_unit, barcode, sku, unit, gl_account, vat_rate, min_qty, active)
- `StockBalance` or derive-only views + `StockLedger` / `KardexLine` (product, warehouse, doc_type, doc_id, date, qty_in, qty_out, unit_cost, balance_qty, balance_cost, activity)
- `Receipt` / `ReceiptLine` + `ReceiptExtraCost` (Kirim)
- `Issue` / `IssueLine` + type-specific side tables (sale, writeoff, production, return, shortage + guilty + signatories)
- `WarehouseTransfer` / lines
- `Stocktake` / `StocktakeLine` + commission
- `OpeningBalance` / lines
- Period lock flag per year-month (optional but recommended)

Migrations required. Admin optional. Tests for: confirm kirim increases stock; unconfirmed does not; transfer conserves qty; shortage modes; ACID rollback; EHF draft created on sale confirm.

============================================================
11. URLS / NAV
============================================================

Replace thin `inventory/urls.py` with a coherent tree, e.g.:
- `/app/tmz/` or existing inventory paths — keep sidebar URL working
- sub-routes per tab + create/edit + transfer + opening balance + excel endpoints + pdf endpoints
Use `require_safe` / POST guards consistent with the project.

============================================================
12. UI IMPLEMENTATION NOTES
============================================================

- Prefer extending `ui.css` / module CSS with TMZ classes (`tmz-tabs`, `tmz-month`, `tmz-kardex`, `tmz-badge-*`) using **tokens only**.
- Tables: `.data-table` + `.hr-table-scroll`-style wrapper for overflow.
- Forms: section cards with light header bars as mock; required asterisks.
- Status / type pills: soft bg + solid text (success/warning/danger/info/neutral tokens).
- Sticky form footer for long create pages.
- Empty states with icon + one sentence + primary CTA.
- Responsive: filters wrap; tables scroll horizontally before squashing columns.

============================================================
13. I18N
============================================================

- Primary mock copy is UZ Latin — that is the default string source.
- Add RU and EN for every new user-visible string via existing label dicts.
- Month names, status labels, chiqim/kirim types, warehouse types, write-off reasons — all three languages.

============================================================
14. DELIVERY PLAN (commit as you go)
============================================================

1. Models + migrations + period helpers + kardex service
2. Shell (year/month/activity + tabs) on real URLs
3. Nomenklatura list + modal + excel
4. Warehouses + transfer + modal
5. Kirim list + create + EHF activity gate + extra costs
6. Chiqim list + all five type forms + ishonchnoma + EHF JSON
7. Qoldiqlar + kardex drawer + opening balance + export
8. Inventarizatsiya journal + create + auto ops
9. TMZ harakatlari feed
10. PDFs / polish / tests / browser pass UZ·RU·EN

Commit each vertical slice. Push only when asked. Do not commit secrets or `db.sqlite3`.

============================================================
15. ACCEPTANCE CHECKLIST
============================================================

- [ ] All 7 tabs reachable; month/year/activity filter everything
- [ ] Opening balance button works once; later stock only via docs
- [ ] Balances export works; balances import absent
- [ ] Kirim multi-activity gate + bulk confirm
- [ ] Kirim extra costs allocate by value or qty
- [ ] Chiqim type switch shows/hides the correct blocks (5 types)
- [ ] Ishonchnoma four fields required when checked; indicator text switches
- [ ] Sale / return create EHF drafts in EHF module
- [ ] Transfer cannot exceed source qty; yuk xati chip present
- [ ] Warehouse types match TZ list; Faol toggle
- [ ] Stocktake loads only warehouse SKUs; confirm adjusts stock
- [ ] Kardex shows color-coded movement types with running qty
- [ ] ACID: forced error mid-confirm leaves stock unchanged
- [ ] Closed period immutability honored
- [ ] No emoji; Lucide icons; tokens only; UZ/RU/EN labels
- [ ] Guest cannot POST mutations
- [ ] `manage.py test` green aside from any pre-existing known failures
- [ ] Vision: each mockup’s buttons/icons/columns accounted for in UI

============================================================
16. REPORT BACK WHEN DONE
============================================================

List: models added, URLs, which mockup maps to which template, EHF integration points, cost method chosen, known gaps vs TZ, test results, and commits.

---

END OF PROMPT
