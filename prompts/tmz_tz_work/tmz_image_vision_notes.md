# TMZ mockup vision extract (image1–17)

Source: `TMZ 1 (1).docx` → `prompts/tmz_tz_work/images/image1.png` … `image17.png`.
Read by vision on each PNG (not OCR). When layout / columns / buttons conflict with short TZ prose, **mockup wins for chrome**; TZ prose wins for business rules that the mock does not show.

Conflict to resolve in the prompt:
- TZ prose: «TMZ qoldiqlari bo‘limi bo‘lmaydi» and «TMZlar harakati» becomes the main section.
- Mockups still show both tabs (**TMZ qoldiqlari** + **TMZ harakatlari**). Image1 is the rich balances + kardex view.
- **Ship the mockup tab strip.** Balances are always derived from movements; opening balances use «Boshlang‘ich qoldiqni qo‘shish». No Excel **import** of balances (export only).

---

## Shared chrome (every list/form mock)

### Sidebar (navy)
FinAccount logo (bar-chart mark) → Dashboard · Tashkilot ma’lumotlari · Soliq · Bank hisob raqamlari aylanmasi · To‘lovlar va solishtirma dalolatnoma · Asosiy vositalar · **Inventar va TMZ** (active: bright blue pill + **wireframe cube / package** icon) · EHF · HR · Sozlamalar (gear).

### Top bar
- Left: **Korxona:** dropdown «Tashkilot Nomi MCHJ»
- Right: **UZ | RU | EN** (UZ solid blue) · **bell** with red unread dot · **Profil** (user icon + caret)

### Module header (list pages)
- Large **blue wireframe cube** icon
- Title **TMZ moduli** · subtitle **Tovar-moddiy zaxiralar hisobi**
- Filters: **Faoliyat turi** dropdown · **Yil** dropdown
- Month strip: Yanvar…Dekabr as equal pills; **active month = solid primary blue**
- Sub-tabs (rounded pills; active = solid blue):
  1. Nomenklatura
  2. TMZ qoldiqlari
  3. Kirim
  4. Chiqim
  5. Omborlar
  6. Inventarizatsiya
  7. TMZ harakatlari

### Form pages
- Breadcrumb: cube icon · **TMZ / {Kirim|Chiqim|…} / Yangi …**
- Back button (left chevron + label) top-left of title
- Sticky footer triad almost everywhere:
  - **Bekor qilish** — white / gray border
  - **Qoralama sifatida saqlash** — blue outline
  - Primary confirm — solid blue (**Kirimni / Chiqimni / Ko‘chirishni / Inventarizatsiyani tasdiqlash**)

### Recurring controls
| Control | Look |
|---|---|
| Primary CTA | Solid blue, white text, `+` left |
| Excel export | Green solid or green outline + download/upload icon |
| Excel template | Blue outline + download icon |
| Excel import | Green/blue outline + upload icon |
| Search | Magnifying-glass inside left of input |
| Extra filters | Funnel icon + «Qo‘shimcha filtrlar» |
| View | Blue outlined circle · eye |
| Edit | Blue outlined circle · pencil |
| Delete | Red trash |
| Attach file | Blue outline · paperclip · «Fayl biriktirish» |
| Add row | Blue `+ Qator qo‘shish` |
| Status Faol | Green pill |
| Status Nofaol / Qoralama | Gray pill |
| Status Tasdiqlangan | Green pill + check |
| Status Jarayonda | Orange pill + clock |
| Status Faoliyat turi tanlanmagan | Red/pink pill |
| Required | Red asterisk after label |
| Read-only | Light gray fill |
| Info tip | Blue `i` circle + muted text |
| PDF chip | Document / PDF glyph + auto-PDF label |

---

## image1 — TMZ qoldiqlari + Kardex side panel

**Active tab:** TMZ qoldiqlari.

### Buttons / toggles
- Green **Excelga eksport** (top right of content)
- Two blue toggle pills under it:
  - **Qoldiqlar jadvali** (active)
  - **Barcha harakatlar lentasi**
- Search: «Mahsulot nomi yoki MXIK»
- Warehouse dropdown (sample: Asosiy ombor)
- Date range: **Dan** / **Gacha** with calendar icons

### Balance table columns
Mahsulot nomi / MXIK · Ombor · Boshlang‘ich qoldiq · Kirim (+) · Chiqim (−) · Yakuniy qoldiq · Jami tannarx

### Semantics
- Positive qty movements tint green; negative tint red
- Row click / action opens right **Harakatlar tarixi (Kardex)** drawer

### Kardex drawer (per product)
Timeline cards, each with:
- Type badge color: **Kirim** green · **Chiqim** red · **Ichki ko‘chirish** blue · **Inventarizatsiya** purple
- Doc link (EHF-… / CH-… / IK-…)
- Date-time · counterparty or from→to · qty / sum · **Birlik tannarxi** · running **Qoldiq**

---

## image2 — Kirim list

**Active tab:** Kirim.

### Buttons (top right)
1. Solid blue **`+ Yangi kirim yaratish`**
2. Green **`Excelga eksport qilish`** (+ export icon)

*(TZ also requires template download + import on this section — place with the Excel group even if this mock shows only export.)*

### Filters
Row 1: Dan · Gacha · Kontragent · Faoliyat turi · Kirim turi · Holati (all «Barchasi» default)
Row 2: wide search «Hujjat raqami, kontragent, mahsulot nomi yoki MXIK…» · blue **Izlash** · **Qo‘shimcha filtrlar** (funnel)

### Table
Checkbox (header = select all) · T/R · Hujjat raqami va sanasi · Kirim turi (colored badge, e.g. «EHF orqali») · Kontragent nomi · STIR · Mahsulot nomi (MXIK under) · Ombor (may be empty) · Miqdori · Narxi · QQS va jami summa · Holati · Amallar (eye, pencil)

### Status badges
- Green **Tasdiqlangan**
- Blue **Qoralama**
- Red **Faoliyat turi tanlanmagan**

### Footer bar (light blue)
**Jami: N ta yozuv** · **Jami summa: … so‘m**

### TZ rules overlay
- Multi-activity orgs: EHF lines arrive as «Faoliyat turi tanlanmagan»
- Select rows → pick activity → **Tasdiqlash** → status **Qabul qilingan / Tasdiqlangan** and only then hit balances
- Unconfirmed never enter stock
- Horizontal scroll; sticky header; Ombor starts empty until set

---

## image3 — Yangi kirim yaratish (full page)

### Top actions
- Back: **Kirimga qaytish** (chevron-left)
- Blue outline **Excel shablonini yuklash** (download)
- Green **Excel faylni import qilish** (upload)
- Breadcrumb: TMZ / Kirim / Yangi kirim

### Block 1 — header fields
Kirim turi* (dropdown; sample «EHF orqali») · Kirim sanasi* · Hujjat raqami · Hujjat sanasi · Faoliyat turi* · Kontragent nomi* (searchable) · Kontragent STIRI · Asoslovchi hujjat (**Fayl biriktirish** paperclip) · To‘lov / Xarid turi

### Checkboxes (sample cluster)
QQSni zachetga olish · TMZ tannarxiga qo‘shish · (and related VAT/cost flags — keep as mock shows)

### Block 2 — Ishonchnoma
Optional POA fields (number, date, representative) when applicable

### Block 3 — Mahsulotlar
- Blue **`+ Qator qo‘shish`**
- Columns: T/R · Mahsulot / MXIK · O‘lchov birligi · Ombor (dropdown) · Miqdor · Narx (QQSsiz) · Yetkazib berish · QQS % · QQS summa · Jami (QQS bilan) · Birlik tannarxi
- Footer **Jami** totals row

### Block 4 — Qo‘shimcha xarajat
- Button **`+ Qo‘shimcha xarajat qo‘shish (Transport, bojxona va b.)`**
- Fields: xarajat turi · xizmat kontragent · hujjat № · summa · QQS · **Taqsimlash usuli** (*Qiymati bo‘yicha* | *Miqdori bo‘yicha*) · allocated amount
- Info line: how much landed on each product

### Footer
Bekor qilish · Qoralama sifatida saqlash · **Kirimni tasdiqlash**

### Kirim turi variants (TZ)
EHF orqali · Naqd xarid · Ishlab chiqarilgan tayyor mahsulot · Boshqa asoslovchi hujjat — fields switch by type.

---

## image4 — Chiqim list

Same chrome as Kirim; **Chiqim** tab active.

### Buttons
- Blue **`+ Yangi chiqim yaratish`**
- Green **`Excelga eksport qilish`**

### Filters
Dan · Gacha · Kontragent · Faoliyat turi · **Chiqim turi** · Holati · search · Izlash · Qo‘shimcha filtrlar

### Extra columns vs Kirim
Chiqim turi badges · Ustama / sotuv narxi · Chiqim summasi (type-dependent; hide unused)

### Chiqim turi badge colors (samples)
- Green **Sotuvga**
- Blue **Ishlab chiqarishga**
- Yellow **Ichki ko‘chirish** (if shown in list)

### Amallar
Eye · Pencil · **Red trash** (3 icons)

### Footer
Jami: N ta yozuv · Jami summa

---

## image5 — Yangi chiqim · Sotuv (Mijozga)

### Header fields
Chiqim raqami* (auto, disabled, e.g. CH-004/2026) · Chiqim sanasi va vaqti* · Chiqim turi* = **Sotuv (Mijozga)** · Faoliyat turi* · Qaysi ombordan*

### Sotuv ma’lumotlari
Kontragent* · STIR* · Shartnoma · Fayl biriktirish ·
**Sotuv turi** radios: **EHF orqali** | Kassa apparati orqali | Naqd sotuv

### Ishonchnoma
- Default: unchecked ☐ **Ishonchnoma mavjud** → no extra fields
- Checked → open required: Ishonchnoma raqami* · sanasi* · vakil JShShIRi* (14) · F.I.Sh.* — block confirm until all four filled
- Indicator left:
  - unchecked → 📄 **EHF qoralamasi**
  - checked → 📄 **EHF + Ishonchnoma ma’lumotlari (Avtomat PDF)**
- Original POA attach still allowed; auto PDF does not replace the original

### Mahsulotlar (13-ish columns)
T/R · Mahsulot · O‘lchov · Ombordagi qoldiq · Chiqim soni* · Birlik tannarxi · **Ustama %** · Sotuv narxi · Yetkazib berish · QQS % · QQS summa · Jami · Amallar (trash)

### Totals card
Jami tannarx · Yetkazib berish · Jami QQS · **Jami to‘lovga** (emphasized) · **Yalpi foyda** green · Ustama %

### Akt rule (TZ)
Goods sale: no «Akt bilan / Akt tuzilmaydi» chooser; EHF + yuk xati auto.
Service: «Akt bilan» auto + service act.
Mixed: split documents.

### Footer
Bekor · Qoralama · **Chiqimni tasdiqlash**

---

## image6 — Yangi chiqim · Hisobdan chiqarish (Spisaniye)

Chiqim turi = **Hisobdan chiqarish (Spisaniye)**

### Hisobdan chiqarish ma’lumotlari
- Sababi dropdown (full TZ list below)
- Komissiya tarkibi (multi chip select)
- Izoh
- Fayl biriktirish

### Sabab list (TZ — all options)
Yaroqsiz / Brak · Yaroqlilik muddati o‘tgan · Korxonaning o‘z xo‘jalik ehtiyojlari uchun · Reklama va namuna uchun · Tabiiy kamayish me’yori doirasida · Tabiiy kamayish me’yoridan ortiqcha kamomad · Inventarizatsiyada aniqlangan kamomad · Qabul qilish vaqtida aniqlangan kamomad · O‘g‘irlik / Talon-toroj · Favqulodda holatlar · Boshqa sabablar

### Products table (cost-only — no markup/sale cols)
Mahsulot · O‘lchov · Ombordagi qoldiq · Chiqim soni · Birlik tannarxi · Jami tannarx · trash

### Left doc chip
**Hisobdan chiqarish dalolatnomasi** — «Akt — avtomatik PDF»

### Total
Jami hisobdan chiqarish summasi (tannarx)

---

## image7 — Yangi chiqim · Ishlab chiqarishga chiqim

Chiqim turi = **Ishlab chiqarishga chiqim**

### Ishlab chiqarish ma’lumotlari
Qaysi bo‘linma / sexga · Qabul qiluvchi usta / brigadir · Ishlab chiqarish buyurtmasi · Izoh · Fayl biriktirish

### Products
Same cost-only pattern as write-off (no sale/markup)

### Left info box
`i` **Ichki ishlab chiqarish operatsiyasi** — external EHF/PDF not required

### Total
Jami tannarx summasi

---

## image8 — Yangi chiqim · Yetkazib beruvchiga qaytarish (Vozvrat)

Chiqim turi = **Yetkazib beruvchiga qaytarish (Vozvrat)**

### Qaytarish ma’lumotlari
Kontragent · STIR · **Asosiy kirim hujjati** (dropdown of prior receipts) · Qaytarish sababi · Fayl biriktirish

### Products
Columns pull price/VAT from source receipt:
Mahsulot · O‘lchov · Kirimdagi soni · Qaytarish soni · Kirim narxi · Yetkazib berish · QQS % · QQS summa · Jami
Note: «Narx va QQS asosiy kirim hujjatidan olinadi»

### Left doc chips (two)
1. PDF **Qaytarish akti va xati** — Avtomatik PDF
2. **Tuzatuvchi EHF** — Qoralama
Muted note: docs prepared after approval; no physical stamp required

### Totals
Yetkazib berish (QQSsiz) · Jami QQS · **Jami qaytarish summasi**

---

## image9 — Yangi chiqim · Kamomad · Aybdor aniqlandi

Chiqim turi = **Kamomadni hisobdan chiqarish**
Aybdorlik = **Aybdor shaxs aniqlandi**

### Kamomad ma’lumotlari
Moddiy javobgar shaxs · Inventarizatsiya hujjati · Kamomad sababi · radios Aybdor… · Fayl biriktirish

### Aybdor xodimlar table
Header badge **Tasdiqlash kutilmoqda** · button **`+ Aybdor xodim qo‘shish`**
Columns: Aybdor xodim · Undirish usuli (naqd / ish haqidan…) · Javobgarlik asosi (Fayl biriktirish) · Undiriladigan summa · Ulushi % · trash

### Mahsulotlar
Hisobdagi qoldiq · Haqiqiy qoldiq · Kamomad miqdori · Birlik tannarxi · Jami tannarx · **Undiriladigan bozor narxi** · **Jami zarar summasi**

### Imzo qo‘yuvchilar
**`+ Imzo qo‘yuvchi qo‘shish`**
F.I.Sh · Lavozimi · Rol · Imzo holati (**Kutilmoqda** orange clock)

### Left PDF
**Kamomad va zararni undirish dalolatnomasi**

### Totals
Jami tannarx · Undiriladigan jami zarar

---

## image10 — Yangi chiqim · Kamomad · Aybdor aniqlanmadi

Same shell as image9 but:
- Radio **Aybdor aniqlanmadi** selected
- **No Aybdor xodimlar table**
- Products without recovery market-price columns (cost-focused)
- PDF: **Kamomadni hisobdan chiqarish dalolatnomasi**
- Info tip about posting to expense account (e.g. 9430)
- Single total: tannarx sum

---

## image11 — Omborlar list + Ichki ko‘chirishlar jurnali

**Active tab:** Omborlar.

### Top buttons
1. Outline blue **Ombordan-omborga ko‘chirish** (swap / exchange arrows icon)
2. Solid blue **`+ Yangi ombor qo‘shish`**

### Omborlar ro‘yxati columns
T/R · Ombor nomi va kodi · Ombor turi · Moddiy javobgar shaxs · Manzil / Telefon · Tovarlar turi (SKU count «N xil») · Jami qoldiq qiymati · Holati (Faol green / Nofaol gray) · Amallar:
- Pencil (edit)
- Exchange (transfer shortcut)
- Box/stack (view stock)

### Ichki ko‘chirishlar jurnali columns
Hujjat raqami · Sana · Qaysi ombordan · Qaysi omborga · Mahsulotlar · Jami summa · Holati · **Yuk xati** (blue **Yuk xati PDF** button) · Amallar (eye · pencil · trash)

---

## image12 — Ombordan-omborga ko‘chirish (full page)

Back: **Omborlarga qaytish**

### Hujjat va omborlar
Hujjat raqami (auto IK-…) · Sana va vaqt · Qaysi ombordan* (subtext: Topshiruvchi mas’ul …) · Qaysi omborga* (subtext: Qabul qiluvchi mas’ul …) · Izoh

### Mahsulotlar
`+ Qator qo‘shish`
Mahsulot · MXIK · O‘lchov · Ombordagi qoldiq · Ko‘chirish soni · Birlik tannarxi · Jami summa · trash

### Topshirish va qabul qilish
Topshirdi · Qabul qildi
Left: PDF **Ichki ko‘chirish yuk xati**
Right: **Jami ko‘chirilayotgan summa (tannarx)**

### Footer
Bekor · Qoralama · **Ko‘chirishni tasdiqlash**

---

## image13 — Yangi ombor qo‘shish (modal over Omborlar)

### Asosiy ma’lumotlar
Ombor kodi (auto «Avtomatik berildi») · Ombor nomi* · Ombor turi* dropdown · Buxgalteriya schyoti

### Ombor turi options (TZ)
Asosiy ombor · Ishlab chiqarish ombori (Sex) · Savdo do‘koni (Chakana nuqta) · Tayyor mahsulotlar ombori · Bojxona ombori · Boshqa

### Moddiy javobgarlik
MJS (HR picker) · Lavozimi (auto/disabled) · JShShIR · Shartnoma raqami · Shartnoma sanasi

### Manzil va aloqa
Manzil · Telefon · Izoh

### Holati
Blue **toggle** · label **Faol**

### Footer
Bekor qilish · **Omborni saqlash**

---

## image14 — Inventarizatsiya journal

**Active tab:** Inventarizatsiya.

### Button
Solid blue **`+ Yangi inventarizatsiya`**

### Inventarizatsiya jurnali columns
Hujjat raqami va sanasi · Ombor · Moddiy javobgar shaxs · Tekshirilgan tovarlar soni · **Ortiqcha summa (+)** green · **Kamomad summasi (−)** red · Holati · Hujjatlar (PDF link) · Amallar

### Status → actions
| Holat | Icons |
|---|---|
| Tasdiqlangan | eye only |
| Jarayonda | eye · pencil |
| Qoralama | eye · pencil · trash |

Footer: Jami: N ta yozuv

---

## image15 — Yangi inventarizatsiya

Back: **Inventarizatsiya jurnaliga qaytish**
Top right: Excel shablonni yuklab olish · Excel faylni import qilish

### Rekvizitlar
Hujjat raqami (auto) · Sanasi va vaqti · Ombor* (note: Moddiy javobgar shaxs under) · Buyruq / Asos · Komissiya raisi · Komissiya a’zolari (chips)

### Sverka jadvali controls
Red **Tanlanganlarni o‘chirish** · **Ombordagi barcha tovarlarni yuklash** · blue **`+ Qator qo‘shish`**
*(TZ: choosing a warehouse loads **only** items that exist in that warehouse — never more.)*

### Columns
Checkbox · T/R · Mahsulot / MXIK · Mahsulotga izoh · O‘lchov · Hisobdagi qoldiq · **Haqiqiy qoldiq (Fakt)** editable · Farq (red − / green + cell) · Birlik tannarxi · Kamomad summasi (−) · Ortiqcha summa (+) · Sverka izohi

### Bottom left
PDF **Solishtirma dalolatnoma (INV-…)** · **Avtomatik operatsiyalar** list (surplus → income; shortage → write-off)

### Totals
Hisobdagi jami · Haqiqiy jami · Ortiqcha (+) green · Kamomad (−) red

### Footer
Bekor · **Qoralama / Jarayonda saqlash** · **Inventarizatsiyani tasdiqlash**

---

## image16 — Nomenklatura list

**Active tab:** Nomenklatura.

### Buttons (left→right)
Link **Excel shablonni yuklab olish** · outline **Excel faylni import qilish** · green outline **Excelga eksport** · solid blue **`+ Yangi mahsulot / xizmat`**

### Filters
Search «Nomi, MXIK, artikul yoki shtrix-kod…» · Nomenklatura turi · Holati

### Table toolbar
Red **Tanlanganlarni o‘chirish** (trash)

### Columns
Checkbox · T/R · Mahsulot / xizmat nomi · **Turi** color pills · MXIK (IKPU) · Shtrix-kod / Artikul (barcode glyph + SKU text) · O‘lchov · Buxgalteriya schyoti · Standart QQS · Amallar (pencil · archive/box)

### Turi pill colors (samples)
Teal **Xomashyo** · Yellow **Tovar** · Green **Tayyor mahsulot** · Purple **Xizmat**

Footer: Jami: N ta yozuv

---

## image17 — Yangi mahsulot / xizmat kartochkasi (modal)

### Asosiy rekvizitlar
Nomenklatura turi* · O‘lchov birligi* · Mahsulot / xizmat nomi* · Mahsulotga izoh

### Soliq va MXIK
MXIK (IKPU)* with **search/magnifier** · MXIK o‘lchov birligi kodi · Shtrix-kod · Ichki artikul / Kod

### Buxgalteriya hisobi
Buxgalteriya hisob schyoti* · Standart QQS stavkasi* · Minimal qoldiq chegarasi (+ unit suffix)

### Footer
Toggle **Faol** · Bekor qilish · **Kartochkani saqlash**

---

## Backend triad (from TZ closing notes)

1. **ACID** on confirm (Kirim / Chiqim / Ichki ko‘chirish / Inventarizatsiya): stock update + Kardex + GL entries in one transaction; rollback on any failure.
2. **Chronology**: editing / posting a backdated doc recalculates that SKU’s later movements and unit cost from that date forward *(reconcile with locked closed periods: confirmed closed months stay immutable — only open / reopened periods recalculate).*
3. **EHF handoff**: Sotuv and Vozvrat confirm push a ready EHF draft JSON into the EHF module.
