# TZ — FinAccount Asosiy vositalar module

Status: DRAFT for owner review. **Do not implement until the owner says start.**
Prepared 22.12.2026 from `C:\Users\Asus Tuf A16\Downloads\Asosiy vositalar.docx` (21 screenshots, document text) and the current placeholder at `/app/assets/`.

This file replaces the 3-page demo that was built from the older MVP text (`mvp_yakuniy_extracted.txt`, section «Asosiy vositalar moduli»). That MVP described only registry, depreciation, and inventory. The new docx and its screenshots are the source for this module.

Copy everything below the line into an agent chat to implement it.

---

You are a senior Django developer in the existing FinAccount.uz repository (Django 5.2, templates, SQLite). Replace the Asosiy vositalar placeholder with the module described here. Do not rebuild HR, payroll, TMZ, EHF, Bank, or the dashboard. Do not change payroll formulas. Do not call live my.soliq.uz or E-ijara APIs. Reuse existing organization, HR employee, warehouse, nomenclature, and EHF counterparty data where this TZ says so.

SOURCE OF TRUTH (in this order):
1. Screenshots `prompts/av_module_images/image1.png` … `image21.png`. Look at them. Do not work from memory. If this prompt and a pixel disagree, the pixel wins, except where section E records a known mock conflict.
2. Docx prose in `prompts/av_module_extracted.md`.
3. This prompt.
4. Current FinAccount shell, tokens, `{% icon %}`, UZ/RU/EN, guest read-only.

The screenshots are mockups with sample numbers. Several samples disagree with each other. Section E lists every conflict and the rule to implement. Seed one consistent demo dataset. Do not try to make every screenshot true at the same time.

UI: Uzbek Latin as on the mockups. Keep the shell language switch. Add every new string to the existing i18n files. Guest may open every page and may not save, confirm, upload, post, or delete. Use the same guest block already used in TMZ (`guest_stop`).

Paint with current project tokens. Match the mockups' structure, columns, badges, and button labels. Do not copy the mock sidebar. The live sidebar already has Dashboard, Tashkilot, Soliq, Bank, To‘lovlar, Asosiy vositalar, Inventar va TMZ, EHF, HR. Keep that shell. Mock user «Gukayo Matyoqubova» and mock company chip are sample chrome only.

============================================================
0. CURRENT STATE (replace, do not leave stubs)
============================================================

- App `assets/`: empty `models.py`, `DEMO_ASSETS` in `views.py`, three GET pages.
- URLs today: registry `/app/assets/`, depreciation `/app/assets/depreciation/`, inventory `/app/assets/inventory/`.
- Sidebar children today: Asosiy vositalar reyestri, Amortizatsiya, Inventarizatsiya. Those three links are rendered again by `templates/partials/module_tabs.html`.
- Registry columns today: Inventar №, Nomi, Turi, Xarid, Boshlang‘ich, Eskirish, Qoldiq, Joyi, Mas'ul, Holati. Demo rows AV-001 Ofis binosi, AV-014 Chevrolet Cobalt, AV-088 Dell OptiPlex. Groups are the old MVP emoji groups.
- Depreciation page shows dashes for monthly, yearly, and accumulated. Inventory page is a static Bor / 0 / 0 table.
- `assets/tests.py` is empty.
- TMZ is a real module: warehouses, nomenclature, receipts, guest guard, Excel, PDF. Asset intake warehouses and utilization scrap must use that warehouse and nomenclature data. Do not create a second warehouse master.
- HR employees already exist. MOL, commission, and responsible-person pickers use them.

When this module ships:
- Sidebar item Asosiy vositalar opens the registry.
- Remove the three sidebar child links. The eight section tabs live in the page, the way TMZ keeps its own tab bar. Do not show both the old three module tabs and the new eight tabs.
- Old URLs `/app/assets/depreciation/` and `/app/assets/inventory/` redirect to the new depreciation and inventory tabs.

============================================================
1. MODULE SHELL
============================================================

Page title: **Asosiy vositalar**.

Eight tabs, in this order, matching images 1–15. The registry opens by default.

1. Asosiy vositalar reestri
2. Kirim va ekspluatatsiyaga kiritish
3. Mulkni qayta modernizatsiyalash
4. Amortizatsiya hisoblash
5. Ko‘chirish va hisobdan chiqarish
6. Ijaraga olingan mulklar
7. Inventarizatsiya
8. Arxiv inventarlar

The docx prose lists only five sections and omits modernization, leased property, and the archive. The screenshots include all eight. Build all eight.

Images 16–21 use an older five-tab bar and place **Arxiv inventarlar** under Ko‘chirish va chiqim. The owner wrote on the inventory screenshots: «Rasm tepasidagi bo‘limlar xato aks etgan.» Use the eight-tab bar from images 1–15 on every page, including inventory and archive. Take columns, fields, and buttons from images 16–21. Ignore their tab bar.

Year and month strip, as on images 1, 7, and 8:
- Year select, sample 2026.
- Months Yanvar … Dekabr.
- Past months green, the selected month outlined, a later month blue.
- Registry image1 selects Noyabr. Depreciation image8 selects Noyabr and labels the page «Noyabr 2026 - Joriy hisob». Depreciation image7 selects Dekabr and labels the page «Dekabr 2026 - Prognoz».
- Show this strip on the registry and on depreciation. Other list pages in images 2, 5, 9, and 11 have no month strip.

Wide tables scroll horizontally. Footer shows the row count and the money totals drawn on that screen. Sample footnote «Namunaviy ma’lumotlar» is mock copy. Live pages show real counts.

Every list that has «Excelga eksport qilish» must export the visible filtered rows. Registry also has «Excel faylni yuklash».

Eye / view: the docx says the eye opens everything that was entered, and those values can be edited and saved. There is no screenshot of the registry card, the intake card, or the lease card. Build those cards from the fields on the create forms of the same section. A confirmed document stays editable only where the docx asks for edit. A posted month is not silently rewritten: a money change after depreciation has been posted creates a correcting entry and keeps the old posting. The depreciation footnote says: «Oldingi provodkalar saqlandi. Farqlar tuzatish provodkasi bilan aks ettiriladi.»

============================================================
2. ASOSIY VOSITALAR REESTRI — image1
============================================================

Opens by default. Shows assets that are already in operation. Warehouse assets that are not yet commissioned stay on the intake tab.

Buttons: Excelga eksport qilish, Excel faylni yuklash.
Search placeholder: «AV nomi, inventar raqami yoki MXIK bo‘yicha qidirish».
«Qo‘shimcha filtrlar» opens the filter row.

Filters, each defaulting to Barchasi, then Izlash and Tozalash:
- Asosiy vosita turi
- Holatnoma
- Bo‘linma
- Moddiy javobgar shaxs
- Holati

The second filter is drawn as **Holatnoma**. The type column is headed «Asosiy vosita turi (Hisobvaraq)» and prints the account under the type name. Holatnoma filters that account code (0120, 0130, 0150 in the sample). Do not invent a second status filter.

Columns:
T/R, Inventar raqami, MXIK kodi, Asosiy vosita nomi, Asosiy vosita turi (Hisobvaraq), Boshlang‘ich qiymati, Yillik norma (%), Yig‘ilgan amortizatsiya (%), Amortizatsiya hisoblash usuli, Qoldiq qiymati, Bo‘linma, Moddiy javobgar shaxs, Holati / Amallar.

Sample rows, November 2026:

| Inv | MXIK | Name | Type / account | Initial | Annual % | Accum. % | Method | Residual | Dept | MOL | Status |
|---|---|---|---|---|---|---|---|---|---|---|---|
| INV-0001 | empty | Ofis stoli | Binolar va inshootlar / 0120 | 420 000 000 | 5% | 5% | To‘g‘ri chiziqli | 399 000 000 | Ma’muriyat | A. Karimov | Faol |
| INV-0002 | 000000000000002 | Ishlab chiqarish stanogi | Mashina va uskunalar / 0130 | 120 000 000 | 15% | 15% | To‘g‘ri chiziqli | 102 000 000 | Ishlab chiqarish | B. Rahimov | Faol |
| INV-0003 | 000000000000003 | Noutbuk | Kompyuter uskunalari / 0150 | 15 000 000 | 20% | 20% | To‘g‘ri chiziqli | 12 000 000 | Xizmat ko‘rsatish | D. Aliyev | Faol |

Jami: initial 555 000 000, residual 513 000 000. «Jami: 3 ta asosiy vosita».
Checks: 420+120+15=555. 399+102+12=513. 420×5%=21 and 420−21=399. 120×15%=18 and 120−18=102. 15×20%=3 and 15−3=12. In this sample, accumulated % equals one year of the annual norm.

Action: eye. Opens the card with every intake field, current department, MOL, cost, depreciation, status, and conservation state. Fields can be edited and saved.

Statuses used later: Faol (green), Eskirish tugagan, conserved, written off. A written-off asset leaves this registry and appears in Arxiv inventarlar.

Asset types for new cards, from the docx, all eight:
1. Yer
2. Binolar, inshootlar va uzatuvchi moslamalar
3. Mashina va asbob-uskunalar
4. Transport vositalari
5. Kompyuter, periferiya va ma’lumotlarni qayta ishlash uskunalari
6. Mebel va ofis jihozlari
7. Ishchi va mahsuldor hayvonlar
8. Boshqa asosiy vositalar

The registry sample shortens some of these names. Store the full docx type. The list may show the shorter mock label.

Account codes in the samples: 0120 buildings, 0130 machinery, 0150 computers, and on the intake list 0710 / 0720 for equipment still in warehouse. Accumulated-depreciation accounts on the depreciation page: 0220, 0230, 0250. Expense accounts: 9420, 2010, 9410.

============================================================
3. KIRIM VA EKSPLUATATSIYAGA KIRITISH — images 2, 3, 4
============================================================

Docx: first fill the property data and open a card, then confirm and put it into operation.

### 3.1 Intake list — image2

No month strip.
Buttons:
- + Yangi asosiy vosita kirim qilish
- Tarlangalarni ekspluatatsiyaga kiritish
- «2 ta tanlangan» beside that button when rows are checked
- Excelga eksport qilish

The mock spells the bulk button «Tarlangalarni». The control means the checked rows. Label the live button **Tanlanganlarni ekspluatatsiyaga kiritish**.

Search: name, inventory number, or MXIK.
Ombor select, default «Barcha omborlar».
Qo‘shimcha filtrlar.

Columns: checkbox, T/R, Inventar raqami, MXIK kodi, Asosiy vosita nomi, Asosiy vosita turi (Hisobvaraq), Xarid qiymati (so‘m summasi), Xarid sanasi, Ombor, Moddiy javobgar shaxs, Holati, Amallar.

Sample:
- INV-0004, MXIK 000000000000001, Metallga ishlov berish stanogi, Uskuna 0710, 120 000 000, 05.11.2026, Asosiy ombor, A. Karimov, Ekspluatatsiyaga kiritilmagan
- INV-0005, MXIK 000000000000002, Kompressor, Uskuna 0710, 36 000 000, 12.11.2026, Asosiy ombor, A. Karimov, same status
- INV-0006, MXIK 000000000000003, Payvandlash uskunasi, Uskuna 0720, 24 000 000, 18.11.2026, 2-ombor, B. Rahimov, same status

Jami xarid 180 000 000. «Jami: 3 ta uskuna». 120+36+24=180.

Row actions: eye, and a check button that commissions that one row. Eye opens the saved card and allows edit before commissioning. After commissioning the asset leaves this list and appears in the registry.

Bulk commission of checked rows asks for department, MOL, commissioning date, method, annual norm, and expense account when those are still empty, then commissions each selected row.

### 3.2 New intake form — image3 and image4

Breadcrumb: Asosiy vositalar > Kirim va ekspluatatsiyaga kiritish > Yangi asosiy vosita kirim qilish.
Button Qaytish.

**1. Umumiy va MXIK ma’lumotlari**
- Asosiy vosita turi, sample Transport vositalari
- Asosiy vosita nomi, sample Yangi avtomobil
- Inventar raqami, sample INV-0007, suggested and editable, unique
- MXIK kodi, sample 000000000000001, with search and clear
- Asosiy vosita izohi (modeli, rangi, turi), sample «Cobalt, qora, 2026»
- Kuzov / Kadastr / Seriya raqami, sample XWBJA69VENA784

**2. Kirim hujjati va qiymat ko‘rsatkichlari**
Kirim manbasi, all eight from the docx:
1. EHF orqali xarid (Mahalliy yetkazib beruvchi)
2. Import (BYuD orqali xarid)
3. Onlayn-NKM cheki / Korporativ karta
4. Jismoniy shaxsdan xarid (Sotib olish dalolatnomasi)
5. Ustav kapitaliga ulush sifatida
6. Tekinga (beg‘araz) olingan mulk
7. O‘z kuchimiz bilan qurilgan / tayyorlangan
8. Boshqa

Sample selects «EHF orqali xarid».
- Hujjat raqami EHF-125
- Hujjat sanasi 05.11.2026
- Yetkazib beruvchi Namuna Uskuna MCHJ
- Fayl biriktirish

Money:
- Xarid qiymati (QQSsiz) 100 000 000 so‘m
- QQS stavkasi 12%
- QQS summasi 12 000 000 so‘m, calculated
- Jami hujjat summasi 112 000 000 so‘m, calculated

QQSni hisobga olish tartibi, four radios, sample selects the first:
- QQSni zachetga olish
- Asosiy vosita qiymatiga qo‘shish
- Mutanosib (proporsional)
- Davr xarajatlariga olish

«+ Qo‘shimcha xarajat qo‘shish». Sample already has «Yetkazib berish xarajati: 5 000 000 so‘m».
Qo‘shimcha xarajatlar: 5 000 000 so‘m.
Hisoblangan boshlang‘ich qiymat: 105 000 000 so‘m.

Initial-cost rule for the sample: purchase without VAT, because VAT is credited, plus extra costs whose VAT is also credited. 100 000 000 + 5 000 000 = 105 000 000. Document total 112 000 000 is the supplier invoice including VAT and is not the initial cost.

Other VAT treatments:
- Asosiy vosita qiymatiga qo‘shish: purchase VAT enters initial cost.
- Davr xarajatlariga olish: purchase VAT is a period expense and stays out of initial cost.
- Mutanosib: only the non-creditable share enters initial cost. The mock does not show the proportion field. Ask for the creditable percent when this radio is selected, and show the amount that enters cost.

**3. Joylashuv va javobgarlik** — two modes.

Image4, «Omborga kirim qilish» selected:
- Ombor, sample Asosiy ombor
- Moddiy javobgar shaxs, sample A. Karimov
- Note: «Amortizatsiya sozlamalari ekspluatatsiyaga kiritilganda ochiladi.»
- Buttons: Bekor qilish, Saqlash (Omborga kirim), and Saqlash va ekspluatatsiyaga kiritish disabled

Image3, «Darhol ekspluatatsiyaga kiritish» selected:
- Bo‘linma *, sample Xizmat ko‘rsatish
- Moddiy javobgar shaxs *, sample A. Karimov
- Ekspluatatsiya sanasi *, sample 10.11.2026
- Amortizatsiya hisoblash usuli *, sample To‘g‘ri chiziqli
- Yillik norma % *, sample 20
- Xarajat schyoti *, sample 9420, options shown 2010, 9410, 9420
- Buttons: Bekor qilish, Saqlash (Omborga kirim) inactive, Saqlash va ekspluatatsiyaga kiritish

Warehouse save creates the intake row with status Ekspluatatsiyaga kiritilmagan. Immediate commissioning creates the registry row, status Faol, and starts depreciation from the commissioning month.

Useful life is not a separate field on this form. Derive months from the annual norm: 5% → 240 months, 15% → 80 months, 20% → 60 months. Formula: months = 1200 / annual percent, when the percent divides evenly. Show the derived month count on the card.

### 3.3 Extra-cost modal — image4

Title: Qo‘shimcha xarajat qo‘shish.
- Xarajat turi *, placeholder Tanlang
- Hint under the type: «Yetkazib berish, montaj, davlat raqami yoki texnik pasport»
- Hujjat raqami, Hujjat sanasi, Fayl biriktirish
- Xarajat summasi (QQSsiz) *
- QQS stavkasi, sample 0
- QQS summasi, sample 0 so‘m, calculated
- Checkbox «QQSni zachetga olish», checked in the sample
- «Boshlang‘ich qiymatga qo‘shiladigan summa: 0 so‘m» while the checkbox is on and the amount is still empty
- Bekor qilish, Qo‘shish

Extra-cost types, all eight from the docx:
1. Transport va yetkazib berish xarajatlari (yuk tashish, tushirish-ortish)
2. O‘rnatish, montaj va sozlash (pusko-naladka) xarajatlari
3. Bojxona bojlari, yig‘imlari va rasmiylashtirish xarajatlari (import uchun)
4. Davlat ro‘yxatidan o‘tkazish, kadastr va notarial yig‘imlar (YHXX / GAI nomer, texpasport, kadastr)
5. Vositachilik (brokerlik / dilerlik) xizmat haqlari
6. Axborot, maslahat (konsalting) va baholash xizmatlari
7. Qaytarilmaydigan soliqlar va yig‘imlar (zachetga olinmaydigan soliqlar)
8. Boshqa bevosita xarajatlar

If QQSni zachetga olish is checked, only the amount without VAT enters initial cost. If it is unchecked, the VAT enters initial cost too. Several extra costs can be added. The form total is their sum.

============================================================
4. MULKNI QAYTA MODERNIZATSIYALASH — images 5 and 6
============================================================

Info: «Faqat ekspluatatsiyaga kiritilgan asosiy vositalar ko‘rsatiladi.»
Warehouse-only assets do not appear.
Excel export, search by name / inventory / MXIK, Qo‘shimcha filtrlar.

Columns: T/R, Inventar raqami, MXIK kodi, Asosiy vosita nomi, Qolgan muddat (oy), Qoldiq qiymati, Modernizatsiya summasi, Jami asosiy vosita summasi, Amallar.

Sample:
- INV-0001, MXIK —, Ofis binosi, 228 months, residual 399 000 000, modernization 0, total 399 000 000
- INV-0002, MXIK 000000000000002, Ishlab chiqarish stanogi, 80, 102 000 000, 30 000 000, 132 000 000
- INV-0003, MXIK 000000000000003, Noutbuk, 48, 12 000 000, 0, 12 000 000

Jami residual 513 000 000, modernization 30 000 000, total 543 000 000.
Action: + Ma’lumot qo‘shish.

### Modal — image6

Title: Modernizatsiya ma’lumotlari. Subtitle INV-0002 · Ishlab chiqarish stanogi.

Two blocks. Docx: modernization and term extension are separate blocks. Note on the mock: «Bitta blokni yoki ikkalasini to‘ldirish mumkin.»

Modernizatsiya qilish:
- Modernizatsiya sanasi 15.11.2026
- Modernizatsiya nomi «Stanok quvvatini oshirish»
- Modernizatsiya summasi 20 000 000 so‘m
- + Yana modernizatsiya qo‘shish

Muddat qo‘shish:
- Dalolatnoma raqami OS-3/045
- Dalolatnoma sanasi 20.11.2026
- Qo‘shiladigan muddat (oy) 12

Tasdiqlashdan oldingi hisob, live:
- Qoldiq qiymat: 132 000 000 + 20 000 000 = 152 000 000 so‘m
- Qolgan muddat: 80 + 12 = 92 oy

History «Modernizatsiya va muddat o‘zgarishlari tarixi»:
- 12.11.2024, Boshqaruv tizimini yangilash, 10 000 000 so‘m, +6, OS-3/034
- 18.03.2023, Dvigatelni modernizatsiyalash, 8 000 000 so‘m, +6, OS-3/021

Buttons: Bekor qilish, Tarixni Excelga eksport qilish, Tasdiqlash.

On confirm: add the modernization amount to the asset value, add the months to remaining life, write the history row, and recalculate later monthly depreciation from the new residual and the new remaining months. A draft that was not confirmed does not change the list.

============================================================
5. AMORTIZATSIYA HISOBLASH — images 7 and 8
============================================================

Excel export, search «AV nomi yoki inventar raqami bo‘yicha qidirish», Qo‘shimcha filtrlar.

KPI cards:
- Faol AVlar soni
- Jami oylik amortizatsiya
- Soliq hisobida chegiriladigan summa

Image7, December forecast: count 3, monthly 3 650 000 so‘m, tax deduction «—».
Image8, November current: count 3, monthly 3 500 000 so‘m, tax deduction 3 500 000 so‘m.

Columns: T/R, Inventar raqami, Asosiy vosita nomi, Schyot (AV / Eskirish), Xarajat schyoti, Boshlang‘ich qiymat, Qolgan muddat (oy), Yillik norma (%), Oylik amortizatsiya (so‘m), Yig‘ilgan amortizatsiya (so‘m), Qoldiq qiymat (so‘m), Holati / Amallar.

Image7 sample, December forecast:

| Inv | Name | Accounts | Expense | Initial | Months | Rate | Monthly | Accumulated | Residual | Status |
|---|---|---|---|---|---|---|---|---|---|---|
| INV-0001 | Ofis binosi | 0120 / 0220 | 9420 | 420 000 000 | 228 | 5% | 1 750 000 | 21 000 000 | 399 000 000 | Faol |
| INV-0002 | Ishlab chiqarish stanogi | 0130 / 0230 | 2010 | 150 000 000 | 80 | 15% | 1 650 000 | 18 000 000 | 132 000 000 | Faol |
| INV-0003 | Noutbuk | 0150 / 0250 | 9420 | 15 000 000 | 48 | 20% | 250 000 | 3 000 000 | 12 000 000 | Faol |

Jami initial 585 000 000, monthly 3 650 000, accumulated 42 000 000, residual 543 000 000.
1 750 000 + 1 650 000 + 250 000 = 3 650 000. 21+18+3=42. 399+132+12=543. 420+150+15=585.

Footnotes:
- «Yig‘ilgan amortizatsiya va qoldiq qiymat — oy boshiga.»
- «Oldingi provodkalar saqlandi. Farqlar tuzatish provodkasi bilan aks ettiriladi.»

Row actions: eye, and pause for conservation.

Monthly amount on image7 equals opening residual divided by remaining months, and each division is exact:
- 399 000 000 / 228 = 1 750 000
- 132 000 000 / 80 = 1 650 000
- 12 000 000 / 48 = 250 000

Use that formula. It matches straight-line when residual and remaining life are still consistent with the annual norm, and it also matches the machine row after modernization. Do not use 150 000 000 × 15% / 12 = 1 875 000: the screen shows 1 650 000.

A forecast month shows the calculated amount and leaves the tax-deduction KPI as «—» until the month is the current posted month. Posting a month increases accumulated depreciation, decreases residual, and decreases remaining months by 1. Conserved assets post 0 for that month. An asset with remaining months 0 posts 0.

### Fully depreciated asset — docx and image9

When life is finished:
- Qolgan muddat (oy): 0
- Oylik amortizatsiya: 0
- Yig‘ilgan amortizatsiya equals boshlang‘ich qiymat. Docx example: 15 000 000 = 15 000 000
- Qoldiq qiymat: 0
- Status is no longer green Faol. Image9 badge text is «Eskirish tugagan». Use that badge. Docx also calls the state «To‘liq eskirgan».
- Conservation is disabled. Docx: a finished asset is not put into conservation.

Image7 still shows the laptop as Faol with residual 12 000 000. Image9 is the later finished state of the same sample laptop. Both states must be reachable in the product. The seed may keep the laptop active, and a test can drive it to residual 0.

### Conservation — images 7 and 8

Pause opens «Konservatsiyaga o‘tkazish»:
- Konservatsiya sanasi *
- Buyruq raqami *
- Sabab *
- Bekor qilish, Saqlash. Saqlash stays disabled until the required fields are filled.

Eye opens «Konservatsiya» — image8:
- Asset line INV-0002 · Ishlab chiqarish stanogi, badge Faol
- Konservatsiyaga o‘tkazish
- Konservatsiyadan qaytarish, disabled while the asset is Faol
- Konservatsiya tarixi, Excelga eksport qilish
- Columns: Sana, Amal, Buyruq raqami, Sabab, Hujjat
- Sample history:
  - 10.06.2026, Konservatsiyaga o‘tkazildi, 45-son, Vaqtincha foydalanilmaydi, document icon
  - 15.09.2026, Konservatsiyadan qaytarildi, 78-son, Ishlab chiqarish tiklandi, document icon
- Yopish

While conserved, monthly depreciation is 0 and remaining months do not decrease. Returning from conservation needs its own date, order number, and reason, and writes the second history row.

Image8 table behind the modal shows residuals 399 000 000, 102 000 000, 12 000 000, total 513 000 000, and names INV-0001 «Ofis binosi». That is the November registry state, before the depreciation-page modernization figures. See section E.

============================================================
6. KO‘CHIRISH VA HISOBDAN CHIQARISH — images 9 and 10
============================================================

Excel export, search «Asosiy vosita nomi yoki inventar raqami bo‘yicha qidirish», Qo‘shimcha filtrlar.

Status summary «Asosiy vositalar holati»:
- Faol: 2, long green bar
- Eskirish tugagan: 1, shorter grey bar

Columns: T/R, Inventar raqami, Asosiy vosita nomi, Boshlang‘ich qiymati, Yig‘ilgan amortizatsiya, Qoldiq qiymati, Qolgan muddat (oy), Holati, Amallar.

Sample:
- INV-0001 Ofis binosi, 420 000 000, 21 000 000, 399 000 000, 228, Faol
- INV-0002 Ishlab chiqarish stanogi, 150 000 000, 18 000 000, 132 000 000, 80, Faol
- INV-0003 Noutbuk, 15 000 000, 15 000 000, 0, 0, Eskirish tugagan

Action icon opens the write-off / transfer form.

### Chiqim qilish — image10

INV-0003 · Noutbuk, badge Eskirish tugagan.
Summary: Boshlang‘ich qiymati 15 000 000 so‘m, Yig‘ilgan amortizatsiya 15 000 000 so‘m, Qoldiq qiymati 0 so‘m.

Fields:
- Chiqim sanasi 20.12.2026
- Chiqim qilish turi, sample «Eskirish muddati tugagan»
- Chiqim sababi «Foydalanishdan chiqarib, omborga topshirilmoqda»
- Dalolatnoma raqami CH-001
- Dalolatnoma sanasi 18.12.2026
- Komissiya tomonidan baholangan chiqim qiymati 1 500 000 so‘m
- Qabul qiluvchi bo‘lim, sample Asosiy ombor
- Topshiruvchi D. Aliyev
- Qabul qiluvchi «A. Karimov · Ombor mudiri»
- Bekor qilish, Tasdiqlash

Chiqim turlari, all five from the docx:
1. Eskirish muddati tugagan
2. Yaroqsiz holga kelgan
3. Ma’nan eskirgan
4. Bo‘limlararo ko‘chirish
5. Boshqa sabab

The screenshot shows the finished-life case, and the asset is handed to a warehouse. On confirm, the asset leaves the operating registry and appears in Arxiv inventarlar, still tied to that warehouse and the assessed exit value.

Bo‘limlararo ko‘chirish is the one type that does not archive the asset. It changes Bo‘linma and Moddiy javobgar shaxs, keeps the asset in the registry, and stores the movement. The mock does not draw a separate transfer form. Reuse the same modal, and for this type the receiving department and receiving person are the new location. Do not send an internal transfer to the archive.

Sale, free transfer, return to service, and utilization happen later, from the archive. Docx: archive holds written-off inventories, and from there the asset goes to sale, free transfer, and similar exits.

============================================================
7. IJARAGA OLINGAN MULKLAR — images 11 to 15
============================================================

This list is property the company rents in. It is not the company’s own fixed-asset registry. Leased assets do not receive the company’s depreciation.

Buttons: + Yangi ijara shartnomasi, Excelga eksport qilish.
Search: «Shartnoma raqami yoki ijaraga beruvchi bo‘yicha qidirish».
Qo‘shimcha filtrlar.

Columns: T/R, Shartnoma raqami, Shartnoma sanasi, Tugash sanasi, Ijaraga beruvchi, STIR / JShShIR, MXIK kodi, Mulk turi, Oylik ijara summasi, JShDS / QQS, E-ijara holati, Shartnoma holati, Amallar.

Sample:
- LI-001, 01.01.2026, 31.12.2026, A. Karimov, JShShIR 00000000000001, MXIK 000000000000001, Bino, 10 000 000, JShDS 1 200 000, E-ijara «Ro‘yxatdan o‘tgan», Faol
- LI-002, 01.03.2026, Muddattsiz, Namuna Transport MCHJ, STIR 000000002, MXIK 000000000000002, Transport vositasi, 5 000 000, QQS 600 000, E-ijara —, Faol
- LI-003, 01.01.2026, 30.09.2026, Namuna Uskuna MChJ, 000000003, MXIK 000000000000003, Uskuna, 3 000 000, tax —, E-ijara —, Yakunlangan

Jami oylik ijara 18 000 000. Tax total shows both JShDS 1 200 000 and QQS 600 000.
10+5+3=18. 10 000 000 × 12% = 1 200 000. 5 000 000 × 12% = 600 000.

Eye: docx says the card shows everything entered on the lease form, and the user can edit and confirm. Build that card from the create form. A closed contract stays visible with status Yakunlangan.

### New lease form — fields change with lessor type and property type

Shared block **1. Shartnoma rekvizitlari va ijara turi**, same on images 12–15:
- Shartnoma raqami, sample LI-004

- Shartnoma sanasi 18.12.2026
- Ijara boshlanish sanasi 01.01.2027
- Tugash sanasi 31.12.2027
- Checkbox Muddattsiz. When checked, end date is cleared and the list shows Muddattsiz
- Ijara turi, sample «Operativ ijara (001)»
- Fayl biriktirish
- E-ijara holati, sample «Ro‘yxatdan o‘tgan»
- E-ijara ID, sample EJ-004

**2. Ijaraga beruvchi** radios: Yuridik shaxs, YaTT, Jismoniy shaxs.

Yuridik shaxs — images 12 and 14:
- STIR, Korxona nomi
- Hisob raqami (H/R), MFO
- QQS to‘lovchimi? Ha / Yo‘q

YaTT — image15:
- JShShIR (14 raqam)
- F.I.Sh.
- Guvohnoma №, sample YATT-004
- Hisob raqami (H/R)
- QQS maqomi: QQS to‘lovchisi emas / QQS to‘lovchisi

Jismoniy shaxs — image13:
- JShShIR
- F.I.Sh.
- Karta raqami / Hisob raqami
- No VAT-payer question

**3. Mulk tavsifi** changes with Mulk turi. Samples show four types: Transport vositasi, Bino / Ko‘chmas mulk, Mebel / Texnika, Uskuna. Keep those four. MXIK is on every type.

Transport — image12, lessor is the VAT-paying company Namuna Transport MCHJ:
- Ijara shakli: Ekipajsiz / Ekipaj bilan
- Rusumi / modeli Chevrolet Cobalt
- Ishlab chiqarilgan yili 2026
- Davlat raqami 01 A 123 AA
- Rangi Qora
- Kuzov raqami XWBJA69VENA784
- Dvigatel raqami ENG-2026-001
- Shartnomaviy qiymat (001) 150 000 000
- Yoqilg‘i turi Benzin
- Ro‘yxatga oluvchi
- Sug‘urta xarajatlari (OSAGO / KASKO), sample Ijaraga beruvchi
- Ijaraga oluvchi
- Biriktirilgan bo‘linma Ma’muriyat
- Moddiy javobgar shaxs D. Aliyev

Bino / Ko‘chmas mulk — image13, lessor is the person A. Karimov:
- Mulk nomi Ofis binosi
- Shartnomaviy qiymat 500 000 000
- Kadastr raqami 10:01:02:03:04:0001
- Hudud Toshkent sh.
- Manzil «Toshkent sh., Amir Temur ko‘chasi, 15-uy»
- Two area fields, both labeled «Ijara maydoni (m²)», both filled with 100. Keep both fields as drawn.
- Turar / Noturar, sample Noturar
- Biriktirilgan bo‘linma Ma’muriyat
- Moddiy javobgar shaxs D. Aliyev

Mebel / Texnika — image14, lessor Namuna Mebel MCHJ, VAT payer Ha:
- Mulk nomi Ofis mebeli to‘plami
- Zavod (seriya) raqami SN-2026-004
- Miqdori (dona) 5
- Shartnomaviy qiymat (001) 30 000 000
- Biriktirilgan bo‘linma Ma’muriyat
- Moddiy javobgar shaxs D. Aliyev

Uskuna — image15, lessor YaTT A. Karimov, QQS to‘lovchisi emas:
- Mulk nomi Havo kompressori
- Zavod (seriya) raqami SN-2026-004
- Miqdori (dona) 1
- Shartnomaviy qiymat (001) 30 000 000
- Biriktirilgan bo‘linma Ishlab chiqarish
- Moddiy javobgar shaxs D. Aliyev

**4. To‘lov va soliq hisob-kitobi**
- Checkbox Tekin foydalanish. When checked, monthly rent is 0 and tax is 0.
- To‘lov davriyligi, sample Oylik
- Monthly amount label follows the tax case: «Oylik ijara summasi (QQSsiz)» when VAT applies, otherwise «Oylik ijara summasi»

Tax block follows the lessor:
- VAT-paying company, images 12 and 14: radios QQSsiz / QQS bilan (12%). Sample selects QQS bilan. Pre-confirm: Asosiy summa 10 000 000, QQS (12%) 1 200 000, Jami to‘lov 11 200 000.
- Person, image13: radios Brutto / Netto, sample Brutto. Note: «Minimal ijara stavkasi hudud va mulk turiga qarab tekshiriladi.» Pre-confirm: Oylik ijara summasi 10 000 000, Ushlab qolinadigan JShDS (12%) 1 200 000, Egasiga o‘tkaziladigan summa 8 800 000.
- YaTT who is not a VAT payer, image15: Hisoblash usuli QQSsiz. Pre-confirm: Oylik ijara summasi 10 000 000, Soliq ushlanmaydi 0, To‘lanadigan summa 10 000 000.

A YaTT or company marked as a VAT payer uses the VAT block. A person always uses the JShDS block. Brutto means the entered rent is the gross amount and JShDS is withheld from it. Netto means the entered amount is what the owner receives, and the payable amount is grossed up so that 12% JShDS is still withheld. The mock only draws the Brutto result. Implement both radios.

Buttons: Bekor qilish, Tasdiqlash. Confirm adds the row to the lease list.

============================================================
8. INVENTARIZATSIYA — images 16 and 17
============================================================

Use the eight-tab bar. The old five-tab bar on these two images is wrong.

### List — image16

Buttons: Excelga eksport qilish, + Yangi inventarizatsiya o‘tkazish.
Search: «Nomi, MXIK yoki INV raqami bo‘yicha qidirish».
Qo‘shimcha filtr.

Section title: O‘tkazilgan inventarizatsiyalar.
Bulk bar: «2 ta tanlandi», Ommaviy amal select «Tasdiqlash», hint «Tasdiqlash yoki bekor qilish», button Amalga oshirish.

Columns: checkbox, T/R, Inventarizatsiya o‘tkazilgan sana, INV raqami, Inventarizatsiya o‘tkazilgan bo‘lim, Mas’ul shaxs, Komissiya a’zolari, Buxgalteriya hisobi bo‘yicha jami inventar summasi, Haqiqatda mavjud inventarlar summasi, Farq (+/−), Farq chiqish sababi, Aybdor shaxs, Holati, Amallar.

Sample:
1. 11.12.2026, AV-INV-001/2026, Bosh ofis, A. Karimov, commission B. Rahimov / D. Rahimova / S. Tursunov, book 120 000 000 so‘m, actual 118 000 000 so‘m, farq −2 000 000, «Inventar obyekti topilmadi», aybdor Aniqlanmagan, Tasdiqlangan, action Ko‘rish
2. 12.12.2026, AV-INV-002/2026, 1-sex, B. Usmonov, A. Karimov / G. Saidova, 85 000 000, 86 500 000, +1 500 000, «Hisobga olinmagan inventar», aybdor —, Jarayonda, Ko‘rish and Tasdiqlash
3. 14.12.2026, AV-INV-003/2026, 2-sex, Q. Normatov, B. Rahimov / G. Saidova, 46 000 000, 46 000 000, 0, —, —, Jarayonda, Ko‘rish and Tasdiqlash
4. 15.12.2026, AV-INV-004/2026, Servis bo‘limi, D. Xolmatova, S. Tursunov / D. Rahimova, amounts —, status Bekor qilingan, Ko‘rish

Checks: 120 000 000 − 2 000 000 = 118 000 000. 85 000 000 + 1 500 000 = 86 500 000.

Ko‘rish opens the saved count, shows every entered value, and allows edit while the status is Jarayonda. Tasdiqlangan and Bekor qilingan open read-only, with the entered values still visible. Docx: viewing or entering new data must show what was entered, and edit must be possible. Apply edit to Jarayonda. A confirmed count is corrected by a new document, not by silently changing the confirmed one.

### New count — image17

Back: Jurnalga qaytish.
Title: Yangi inventarizatsiya o‘tkazish.
Links: Excel shablonni yuklab olish, Excel faylini import qilish.

Rekvizitlar:
- Hujjat raqami AV-INV-005/2026, assigned, shown read-only
- Sana va vaqt * 21.12.2026 10:00
- Buyruq / Asos №42
- Komissiya raisi * B. Rahimov
- Komissiya a’zolari * D. Rahimova, S. Tursunov, multi-select with remove
- Inventarizatsiya usuli * Oddiy inventarizatsiya
- Bo‘linmalar * chips Bosh ofis, 1-sex, button + Bo‘linma qo‘shish
- Moddiy javobgar shaxslar * chips A. Karimov, B. Usmonov, button + Mas’ul shaxs qo‘shish
- Ko‘r-ko‘rona sanoq toggle, off in the sample
- Note: «Hisob ma’lumotlari komissiyaga ko‘rinadi.»
- Fayl biriktirish

When Ko‘r-ko‘rona sanoq is on, hide book quantity, book amount, and difference until the count is submitted. When it is off, the commission sees the book figures, as the note says.

Lines «Asosiy vositalarni tekshirish»:
Buttons: Barcha asosiy vositalarni yuklash, + Qator qo‘shish, Tanlanganlarni o‘chirish.
«Barcha asosiy vositalarni yuklash» loads operating assets of the selected departments only.

Columns: checkbox, T/R, Inventar raqami, Nomi, MXIK kodi, Hisobdagi bo‘linma, O‘lchov birligi, Buxgalteriya hisobi bo‘yicha miqdori, Buxgalteriya hisobi bo‘yicha summasi, Haqiqatda miqdor, Haqiqatda summasi, Farq (+/−), Farq sababi, Javobgar shaxs, Mulk holati, Amallar (delete).

Sample lines:
- AV-0001, Noutbuk, MXIK 0847100100100000, Bosh ofis, dona, book 1 and 20 400 000 so‘m, actual 1 and 20 400 000, farq 0, A. Karimov, Yaxshi
- AV-0002, Printer, MXIK 000000000000002, 1-sex, dona, book 1 and 2 000 000, actual 0 and 0, farq −2 000 000, sabab Obyekt topilmadi, B. Usmonov, Topilmadi
- AV-0003, Monitor, MXIK 000000000000003, Bosh ofis, dona, book 1 and 1 800 000, actual 1 and 1 800 000, farq 0, A. Karimov, Yaxshi

Mulk holati values shown: Yaxshi, Topilmadi. Difference = actual amount − book amount.
Button: Inventarizatsiyani tasdiqlash. Saving a draft keeps status Jarayonda. Confirm sets Tasdiqlangan. Cancel sets Bekor qilingan.

Excel template and import fill the same line columns.

============================================================
9. ARXIV INVENTARLAR — images 18 to 21
============================================================

No screenshot shows the archive list. The docx says this section holds every written-off inventory, and sale, free transfer, and similar exits start here. Images 18–21 are those exit forms. Put Arxiv inventarlar on the eight-tab bar.

Archive list, built from the fields those forms display:
Inventar raqami, nomi, MXIK, saqlash joyi, moddiy javobgar shaxs, chiqim dalolatnomasi, chiqim sanasi, boshlang‘ich qiymat, jamg‘arilgan amortizatsiya, qoldiq qiymat, arxiv holati.
Row actions open the four forms that have screenshots:
- Sotish
- Beg‘araz berish
- Modernizatsiya qilib qayta ishga tushirish
- Utilizatsiya qilish

Each form has Arxivga qaytish, a Qoralama badge while draft, Qoralamani saqlash, and a confirm button. After confirm, the form note says the accounting-postings button becomes available. Show that button after confirm. A real GL journal can stay a stored posting record in this pass; do not block the asset flow on a full chart-of-accounts module.

Left side of every archive form, read-only Mulk ma’lumotlari: inventar raqami, nomi, MXIK, saqlash joyi, MOL, chiqim dalolatnomasi, boshlang‘ich qiymat, jamg‘arilgan amortizatsiya, qoldiq qiymat.

### 9.1 Sale — image18

Sample asset AV-0012 Yuk avtomobili GAZ-53, MXIK 000000000000001, Asosiy ombor, B. Rahimov, chiqim AV-CH-014/2026 · 11.12.2026.
Initial 120 000 000 so‘m, accumulated 95 000 000 so‘m, residual 25 000 000 so‘m.
120 000 000 − 95 000 000 = 25 000 000.

Xaridor:
- Turi: Yuridik shaxs / YaTT / Jismoniy shaxs
- Tashkilot yoki shaxs nomi * Navbahor Logistika MChJ
- STIR * 309123456
- Sotuv narxi (QQSsiz) * 30 000 000 so‘m
- QQS 12%
- QQS summasi 3 600 000 so‘m
- Jami 33 600 000 so‘m
- «Dastlabki moliyaviy natija: +5 000 000 so‘m (Foyda)»
- Second green note: «Soliq xarajati hisobga olinmagan». The profit figure does not subtract tax.

30 000 000 × 12% = 3 600 000. 30 000 000 + 3 600 000 = 33 600 000. Profit = sale price without VAT − residual = 5 000 000. If sale price without VAT is below residual, show a loss.

Sotuv dalolatnomasi:
- Raqam AV-SOT-008/2026
- Sana 21.12.2026
- Mulk AV-0012 — Yuk avtomobili GAZ-53
- Sotuv summasi 33 600 000 so‘m
- Tasdiqlovchi mas’ul shaxslar A. Karimov, D. Rahimova, + Mas’ul shaxs qo‘shish
- Dalolatnoma PDF

Biriktirilgan hujjatlar:
- + Shartnoma yaratish, Mavjud shartnomani tanlash
- + EHF yaratish, + Ishonchnoma yaratish
- Status lines: Chiqim dalolatnomasi AV-CH-014/2026; Shartnoma, EHF, Ishonchnoma each «Yaratilmagan»
- Link to the related outgoing-invoice register

Buttons: Bekor qilish, Qoralamani saqlash, Sotishni tasdiqlash.
Confirm removes the asset from the active archive list and marks it sold. EHF create may open or create a draft in the existing EHF module. Do not invent a second invoice screen. If EHF draft creation is not ready, store the link state «Yaratilmagan» and leave the button visible.

### 9.2 Free transfer — image19

Same sample asset and the same cost figures as the sale form.

Oluvchi:
- Turi Yuridik shaxs / YaTT / Jismoniy shaxs
- Name Navbahor Logistika MChJ
- STIR 309123456
- Beg‘araz berish asosi * «21.12.2026 dagi №48-sonli buyruq»

Soliq va QQS:
- Bozor (baholangan) qiymati 25 000 000 so‘m
- QQS stavkasi 12%
- Hisoblangan QQS (korxona hisobidan) 3 000 000 so‘m
- Jami hisobiy xarajat 28 000 000 so‘m
- Note: «Namuna: qoldiq qiymat + hisoblangan QQS»
- Oluvchidan undiriladigan to‘lov: 0 so‘m

25 000 000 × 12% = 3 000 000. 25 000 000 + 3 000 000 = 28 000 000.

Dalolatnoma AV-BB-008/2026, sana 21.12.2026, same responsible persons and PDF.
Documents: contract, EHF, ishonchnoma, each Yaratilmagan until created.
Buttons: Bekor qilish, Qoralamani saqlash, Beg‘araz berishni tasdiqlash.

### 9.3 Modernize and return to service — image20

Sample AV-0072 Metall dastgoh, MXIK 000000000000004, Asosiy ombor, B. Rahimov, chiqim AV-CH-022/2026.
Initial 38 000 000 so‘m, accumulated 38 000 000 so‘m, residual 0 so‘m.

Modernizatsiya:
- Sana va vaqt 21.12.2026 10:00
- Sabab «Texnik imkoniyatlarni yaxshilash»
- Ish bajarish usuli: O‘z kuchimiz bilan / Tashqi tashkilot, sample Tashqi tashkilot
- Pudratchi Texno Montaj MChJ
- STIR 309123456
- Kiruvchi EHF: Kiruvchi EHFni tanlash
- Izoh «Dvigatel va boshqaruv bloki yangilandi.»
- Fayl biriktirish

Qo‘shilgan materiallar va xarajatlar, + Qator qo‘shish:
- Elektr dvigatel, MXIK from nomenclature, dona, 1, 4 000 000, 4 000 000
- Boshqaruv bloki, dona, 1, 2 000 000, 2 000 000
- Montaj xizmati, xizmat, 1, 1 000 000, 1 000 000
- Jami modernizatsiya 7 000 000 so‘m
4+2+1=7.

Qayta ekspluatatsiyaga kiritish:
- Qabul qiluvchi bo‘linma 1-sex
- Moddiy javobgar shaxs A. Karimov
- Qayta ishga tushirish sanasi 21.12.2026
- Foydali xizmat muddati 36 oy
- Amortizatsiya usuli To‘g‘ri chiziqli
- Xarajat schyoti 2010

Dalolatnoma AV-MOD-005/2026, sana 21.12.2026, rais B. Rahimov, members D. Rahimova and S. Tursunov, approver A. Karimov, PDF.

Before/after:
- Eski qoldiq qiymat 0 so‘m
- Kapitallashtiriladigan xarajat 7 000 000 so‘m
- Yangi balans qiymati 7 000 000 so‘m
- Qolgan xizmat muddati: 0 oy → 36 oy

Buttons: Bekor qilish, Qoralamani saqlash, Modernizatsiyani tasdiqlash.
Confirm returns the asset to the operating registry with the new value and the new life. Materials taken from warehouse reduce TMZ stock through the existing inventory movement, and the line MXIK comes from nomenclature.

### 9.4 Utilization — image21

Sample AV-0042 Metall dastgoh, MXIK 000000000000004, Asosiy ombor, B. Rahimov, chiqim AV-CH-017/2026 · 16.12.2026.
Initial 38 000 000, accumulated 38 000 000, residual 0.

Dalolatnoma:
- UTL-004/2026
- 21.12.2026
- Sabab Jismoniy eskirish
- Rais B. Rahimov
- A’zolar D. Rahimova, S. Tursunov
- Approver A. Karimov
- Izoh «Dastgoh ta’mirlashga yaroqsiz deb topildi.»
- Fayl biriktirish, Dalolatnoma PDF

Usul: O‘z kuchimiz bilan / Tashqi tashkilot orqali, sample the external one.
- Xizmat ko‘rsatuvchi tashkilot Eko Qayta ishlash MChJ
- STIR 309123456
- Xizmat qiymati 400 000 so‘m
- Shartnoma yoki EHF: Hujjatni biriktirish

Checkbox, checked: «Utilizatsiyadan yaroqli ehtiyot qism yoki metallolom olindi».
When checked, show the recovered-items block:
- Qaysi omborga: Asosiy ombor
- + Qator qo‘shish
- Qora metallolom, 150 kg, 2 000 so‘m, jami 300 000 so‘m
- Ehtiyot qism, 2 dona, 100 000 so‘m, jami 200 000 so‘m
- Jami 500 000 so‘m
- Note: recovered items are received into TMZ and posted

150 × 2 000 = 300 000. 2 × 100 000 = 200 000. Total 500 000.

Buttons: Bekor qilish, Qoralamani saqlash, Utilizatsiyani tasdiqlash.
Confirm marks the asset utilized and creates the TMZ receipt for the recovered lines in the selected warehouse.

============================================================
10. DATA, POSTING, AND SEED
============================================================

Persist assets, intake extra costs, commissioning, modernization history, monthly depreciation, conservation history, transfers, write-offs, leases, inventory counts, and archive exits. Inventory numbers are unique. Deleting a posted asset is refused; write-off is the exit path.

Money is integer so‘m in the UI, stored as Decimal. VAT amounts are calculated, not typed, except the rate.

Suggested document numbers, editable where the mock shows an editable number:
- Inventory INV-0001…
- Inventory count AV-INV-001/2026
- Lease LI-001…
- Write-off CH-001 or AV-CH-…
- Sale AV-SOT-…
- Free transfer AV-BB-…
- Modernization act AV-MOD-… or OS-3/…
- Utilization UTL-…

Seed a demo set that a tester can click:
- The three registry assets, using the registry names and the registry costs from image1: Ofis stoli 420 000 000, stanok 120 000 000, Noutbuk 15 000 000.
- The three warehouse intake rows from image2.
- The three lease contracts from image11.
- The four inventory counts from image16, with the image17 lines on the open count.
- One archived GAZ-53 with the image18 cost figures, so sale and free transfer can be opened.
- One archived fully depreciated machine, so modernization-return and utilization can be opened.

Do not seed the conflicting names and costs from the other screenshots as extra live rows.

Departments, employees, and warehouses in the samples must exist in the seed: Ma’muriyat, Ishlab chiqarish, Xizmat ko‘rsatish, Bosh ofis, 1-sex, 2-sex, Servis bo‘limi, Asosiy ombor, 2-ombor, and the named people.

Posting records to store, even before a full GL screen exists:
- commissioning
- monthly depreciation: debit expense account, credit accumulated-depreciation account
- modernization
- conservation start and return
- write-off to archive
- sale, free transfer, return to service, utilization, including TMZ receipt of scrap

A correction after a posted month writes a new correcting record and leaves the old record.

============================================================
11. TESTS AND QA
============================================================

Add `assets` tests and run `manage.py test assets`.

Must pass:
- Guest can open all eight tabs and cannot save, confirm, or upload.
- Registry opens by default and shows commissioned assets only.
- Warehouse save keeps the asset off the registry. Commissioning moves it to the registry and starts remaining life from the annual norm.
- Extra-cost VAT credit changes initial cost the way section 3 says. Sample intake initial cost is 105 000 000.
- Monthly depreciation equals opening residual / remaining months. The three image7 divisions hold.
- A finished asset has monthly 0, residual 0, status Eskirish tugagan, and conservation disabled.
- Conservation posts 0 and writes history. Return restores depreciation.
- Modernization confirm changes residual and remaining months. An unconfirmed draft does not.
- Internal transfer changes department and does not archive. Other write-off types archive.
- Lease form switches fields for company, YaTT, and person, and for the four property types. VAT, JShDS, and no-tax totals match the samples: 11 200 000, 8 800 000, 10 000 000.
- Inventory difference and the blind-count hide rule work. Confirmed count is not silently edited.
- Archive sale profit is 5 000 000 on the sample. Free-transfer expense is 28 000 000. Return-to-service new value is 7 000 000. Utilization scrap total is 500 000 and creates a TMZ receipt.
- Excel export returns the filtered rows. Registry Excel upload creates rows.
- UZ / RU / EN strings exist for the new labels.
- HR pages, payroll totals, and TMZ stock outside the new scrap receipt stay unchanged.

Browser QA after implementation, on the local server:
- Click all eight tabs.
- Create one warehouse intake and commission it.
- Open one registry eye card, edit a non-money field, save.
- Post or preview one depreciation month.
- Open conservation history.
- Create one lease of each lessor type.
- Open one inventory count, including view and edit.
- From the archive, open sale, free transfer, return to service, and utilization, and check the calculated totals.

============================================================
E. GAPS AND CONFLICTS IN THE SOURCE
============================================================

- **E-1. Five sections in the prose, eight tabs in the screenshots.** Build eight. Archive is its own tab, not a child of the old five-tab bar.
- **E-2. Images 16–21 have the wrong tab bar.** Owner note on inventory. Keep their fields. Use the eight-tab bar.
- **E-3. INV-0001 name.** Registry image1 says «Ofis stoli». Images 5, 7, 8, and 9 say «Ofis binosi». Seed and registry use «Ofis stoli».
- **E-4. INV-0002 cost.** Registry: initial 120 000 000, residual 102 000 000. Modernization list: residual 102 000 000, modernization 30 000 000, total 132 000 000. Depreciation and write-off: initial 150 000 000, accumulated 18 000 000, residual 132 000 000. The 30 000 000 modernization explains 120 → 150 and 102 → 132. Seed the registry at 120 000 000 and let a confirmed modernization raise it. Do not seed both initials.
- **E-5. Modernization history sum.** Image6 history is 10 000 000 + 8 000 000 = 18 000 000. The list shows modernization 30 000 000. The confirmed history sum is the list figure. Seed history that adds up to the list amount, or seed the list from history. Do not keep both numbers.
- **E-6. November vs December depreciation totals.** Image8 November monthly total is 3 500 000 and the residuals behind the modal are 399 / 102 / 12. Image7 December total is 3 650 000 and the machine residual is 132 000 000 with monthly 1 650 000. 3 500 000 equals 1 750 000 + 1 500 000 + 250 000, which is the annual-norm amount on the registry costs. Implement residual / remaining months, because every row on image7 divides exactly. Treat 3 500 000 as a mock total from the pre-modernization state.
- **E-7. Remaining months vs accumulated percent.** Registry says one year is already depreciated. Image5 still shows remaining life equal to the full life for 15% (80 months) and shows 228 and 48 for the other two, which is full life minus 12 months. After seed, remaining months come from commissioning date, annual norm, posted months, and modernization months. Do not hardcode the screenshot month counts.
- **E-8. Fully depreciated badge.** Docx says «To‘liq eskirgan». Image9 says «Eskirish tugagan». Use the screenshot badge.
- **E-9. Intake bulk button spelling.** Mock says «Tarlangalarni». Live label is «Tanlanganlarni ekspluatatsiyaga kiritish».
- **E-10. Registry filter «Holatnoma».** Use that label. It filters the account printed under the asset type.
- **E-11. No screenshots** for the registry card, intake view card, lease view card, archive list, internal-transfer variant, or Netto lease result. Build them from the fields and rules in this TZ. Do not invent extra business documents.
- **E-12. Archive list has no mockup.** Use the column set in section 9.
- **E-13. Older MVP** asked for automatic my.soliq.uz import of buildings and land, and for those rows to be undeletable. This docx does not repeat that integration. Do not build a live soliq import in this pass. Manual and Excel entry are in scope.
- **E-14. Image7 tax KPI is «—»** on the December forecast, and image8 shows the November tax amount equal to that month’s depreciation. Forecast months do not fill the tax KPI. The current month does.
- **E-15. STIR 309123456** is the sample tax id on the archive forms. Keep it as sample data only.

============================================================
F. DEFAULTS
============================================================

1. Straight-line is the only method drawn on the forms. Store the method. Other methods are out of scope until a mock shows them.
2. Annual norm drives useful life. The intake form does not ask for months separately.
3. VAT rate choices include 12% and 0, matching the samples.
4. JShDS on a personal lease is 12% in the sample. Use 12% unless the owner later gives another rate.
5. Operational lease «Operativ ijara (001)» is the sample lease type. Keep the field editable.
6. E-ijara status and id are stored fields. No live E-ijara call.
7. Guest stays read-only.
8. Do not change the HR dashboard, payroll, kartochka seat count, or TMZ screens except the stock receipt created by utilization and the stock issue created by archive modernization.

============================================================
APPENDIX — screenshot map
============================================================

| File | What it is |
|---|---|
| image1 | Registry, November 2026 |
| image2 | Intake list, three warehouse assets |
| image3 | New intake, immediate commissioning |
| image4 | Extra-cost modal, warehouse mode behind it |
| image5 | Modernization list |
| image6 | Modernization and term modal |
| image7 | Depreciation, December forecast, conservation form |
| image8 | Depreciation, November, conservation history |
| image9 | Write-off list, laptop finished |
| image10 | Write-off modal |
| image11 | Leased property list |
| image12 | New lease, company, vehicle, VAT |
| image13 | New lease, person, building, JShDS |
| image14 | New lease, company, furniture, VAT |
| image15 | New lease, YaTT, equipment, no tax |
| image16 | Inventory list, wrong tab bar |
| image17 | New inventory count, wrong tab bar |
| image18 | Archive sale |
| image19 | Archive free transfer |
| image20 | Archive modernization and return to service |
| image21 | Archive utilization and scrap receipt |

Docx text extract: `prompts/av_module_extracted.md`.
Original screenshots also remain in `prompts/av_tz_work/images/`.
