# Prompt — FinAccount HR module (full HR 2 specification)

Copy everything below the line into a new chat or agent and run it as the task.

---

You are a senior Django developer working in the existing FinAccount.uz repository (Django 5.2, templates, SQLite, the current app shell). Build the **HR module exactly as specified in `HR 2.docx`**, including every screen, field, option, validation, and document rule in that file and in its 65 mockups. Do not invent a different HR product. Do not drop a control because it looks small.

SOURCE OF TRUTH (in this order):
1. `HR 2.docx` (text + the 65 screenshots). Extracted text is in `hr2_tz_extracted.txt`, image order is in `hr2_order.txt`, images are in `hr2_tz_images/image1.png` … `image65.png`.
2. This prompt.
3. The existing FinAccount shell (sidebar, top bar, language switch, company switcher). Reuse it. Do not redesign the rest of the site.

GOAL:
A working HR module inside the website: departments, workplaces, hire (paper and four electronic contract forms), foreign-citizen hire, employee card, documents, hire order with QR, dismissal, and archive. UI labels are Uzbek Latin, as in the mockups. The printed contract body is Uzbek Cyrillic, as in the preview screenshots. RU and EN exist on the shell; do not leave mixed languages inside one HR screen.

Do NOT call live my.mehnat.uz, my.soliq.uz, or an external person registry. Where the mockup says “Qidirish”, search people already stored in this system and say so in a code comment. Signing is a local confirmation, not a real e-imzo call.

============================================================
APP SHELL (as drawn, do not rebuild)
============================================================
- Left navy sidebar, this order: Dashboard, Tashkilot ma'lumotlari, Soliq, Bank hisob raqamlari aylanmasi, To'lovlar va solishtirma dalolatnoma, Asosiy vositalar, Inventar va TMZ, EHF, HR (active), Sozlamalar.
- Top bar: company switcher (“Korxona”), UZ | RU | EN, notification bell, profile.
- Page title: **HR moduli**. Subtitle: **Xodimlar bilan ishlash va kadrlar hisobini yuritish**.
- Two mode tabs under the title:
  - **Kadrlar kartochkasi** (this specification; default)
  - **Maosh hisoblash / tabel** (the tab is visible in every mockup; the TZ gives it no fields, so keep the tab and an empty state, do not invent payroll)

============================================================
1. KADRLAR KARTOCHKASI — MAIN SCREEN (image1, image61)
============================================================
Two columns under a search card.

**Izlah** filters, then a blue **Izlah** button:
- Bo'limma / bo'lim — dropdown, default “Barchasi”
- Lavozim / mutaxassislik — dropdown, default “Barchasi”
- JShShIR — text
- Ism — text
- Familiya — text
- Otasining ismi — text
Empty filters show everyone. A filled filter narrows the department list and the seat table together.

**Left card — Bo'limlar**
- Button **+ Bo'lim yaratish**
- Search box: “Bo'lim nomini qidirish...”
- Table columns: #, Bo'lim nomi, Xodimlar soni, Amallar (pencil = edit)
- Always include a row **Bo'linma mavjud emas**
- Selecting a row loads that department’s seats on the right
- Xodimlar soni = number of seats in that department that have an employee

**Right card — selected department name** (example: Doktorlar bo'limi)
- Button **+ Ish joyini yaratish**
- Table columns: №, Lavozim / mutaxassislik, JShShIR, Familiya va ism, Otasining ismi, Stavka, Ish haqi, Ko'rish
- Filled seat example: Bosh vrach | 42005933100054 | Atajonova Ma'muraxon | Mansur qizi | 1,00 | Shtat jadvaliga muvofiq | eye icon
- Stavka always prints with a comma and two digits: `1,00`, `0,50`, `1,25`
- Salary prints either the money with `so‘m` (example `1 365 000 so‘m`) or the text **Shtat jadvaliga muvofiq**
- Eye opens the employee card
- Vacant seat (image4): green badge **Vakant**, orange button **Xodimni rasmiylashtirish**, stavka, salary text, blue pencil (edit), red trash (delete, confirm first)

============================================================
2. BO'LIM YARATISH (image2 + written rules)
============================================================
Page title **Bo'lim yaratish**. Link **← Ortga qaytish**. Buttons **Bekor qilish** and **Saqlash**.

1. **Asosiy bo'linma** * — dropdown. Always contains **Bo'linma mavjud emas** plus every department already in FinAccount. Hint: “Mavjud bo'linmani tanlang yoki "Bo'linma mavjud emas"ni belgilang.”
2. **Bo'limning davlat tilidagi nomi** * — free text. Example: Texnik bo'lim
3. **Bo'limning rus tilidagi nomi (ixtiyoriy)** — Cyrillic/Russian letters, digits, and punctuation only. Example: Технический отдел. Hint: “Faqat rus alifbosidagi harflar, raqamlar va tinish belgilari.” If Latin letters are typed, reject the field with: **Bo'lim nomini rus tilida kiriting.**

On Saqlash the new department appears at once in Kadrlar kartochkasi → Bo'limlar.

============================================================
3. ISH JOYINI YARATISH (image3 + written rules)
============================================================
Title **Ish joyini yaratish**. **← Ortga qaytish**, **Bekor qilish**, **Saqlash**.

- **Bo'linma** * — existing departments, plus **Bo'linma mavjud emas**. Hint under the field.
- **Lavozimlarning milliy klassifikatori bo'yicha lavozim/kasb nomi** * — searchable dropdown, user may type or pick. Example: Bosh hamshira. Keep a local classifier list; do not call an external classifier.
- **Lavozimning to'liq nomi davlat tilida** * — free text. Example: Bosh hamshira. (The TZ example “Boş hamşira” is the same field; store exactly what the user types.)
- **Stavka** * — two dropdowns separated by a comma.
  - First: only `0` or `1`
  - If first is `0`, second is `00`–`99`
  - If first is `1`, second is `00`–`50`
  - Display `0,50` or `1,25`. Hint: “Butun qism: 0 yoki 1. 0 tanlansa: 00–99; 1 tanlansa: 00–50.”
- **Oklad (gross)** * — money, suffix `so‘m`. Example: 5 000 000
  - Alternative checkbox: **Ish haqi shtat jadvaliga (ichki tarif rejasi) muvofiq belgilanadi**
  - Checking it hides or disables the amount. Unchecking it shows the amount again.
  - Exactly one of the two is required. Both at once is forbidden. Hint: “Summani kiriting yoki shtat jadvali bo'yicha belgilashni tanlang.”
- **Ish o'rinlari soni** — integer, default `1`. `2` creates two identical vacant seats, `3` creates three, and so on. (This field is in the written TZ; the screenshot crops it. Include it.)

Saqlash creates that many vacant seats inside the chosen department and they show in the right-hand table.

============================================================
4. XODIMNI RASMIYLASHTIRISH — UZBEK CITIZEN (image5)
============================================================
Opened from **Xodimni rasmiylashtirish** on a vacant seat. **← Ortga qaytish**. **Bekor qilish** and **Keyingi bosqich**. Keyingi bosqich stays disabled until every required field is valid.

**Xodimning fuqaroligi** — one radio:
- O'zbekiston Respublikasi fuqarosi
- Chet el fuqarosi / Fuqaroligi bo'lmagan shaxs

**Xodimning shaxsiy ma'lumotlari** (Uzbek citizen):
- Pasport seriyasi * — 2 letters, example AA
- Pasport raqami * — 7 digits, example 1234567
- JShShIR * — exactly 14 digits. Placeholder: “14 xonali raqam”
- Familiyasi *
- Ismi *
- Otasining ismi
- Tug'ilgan sanasi * — date, placeholder kk.oo.yyyy (day / month / year)
- Jinsi * — Erkak | Ayol

**Xodimni rasmiylashtirish usuli** — exactly one:
- Qog'oz shaklidagi mehnat shartnomasi
- Elektron mehnat shartnomasini tuzish

The next screen depends on this choice.

============================================================
5. PERSONAL-DATA CONSENT — PAPER PATH ONLY (image6)
============================================================
Choosing the paper contract opens a modal **Shaxsga doir ma'lumotlarga ishlov berish to'g'risida** before the contract form.

Body (show this text):
- O'zbekiston Respublikasining “Shaxsga doir ma'lumotlar to'g'risida”gi Qonuniga muvofiq, shaxsga doir ma'lumotlarga ishlov berish tegishli qonuniy asos mavjud bo'lganda amalga oshiriladi.
- Bullets:
  - Shaxsga doir ma'lumotlar subyektining roziligi mavjud bo'lganda;
  - Subyekt taraf bo'lgan shartnomani bajarish uchun zarur bo'lganda;
  - Qonunda nazarda tutilgan boshqa asoslar mavjud bo'lganda.
- Xodim ma'lumotlari mehnat munosabatlarini rasmiylashtirish maqsadida qayta ishlanadi. Saqlash muddatlari va foydalanish tartibi maxfiylik siyosatida belgilanadi.
- “Tanishdim” tugmasi ushbu axborot bilan tanishganingizni qayd etadi. Bu xodimning roziligi talab etiladigan hollarda uning roziligini almashtirmaydi.
- Link **Maxfiylik siyosati** (opens the site privacy page in a new tab)
- Button **Tanishdim**

The paper contract screen opens only after Tanishdim. Closing the modal without it returns to the hire form.

============================================================
6. QOG'OZ MEHNAT SHARTNOMASI (image7)
============================================================
Title **Mehnat shartnomasini rasmiylashtirish**.

Summary chips, read-only, from the seat and the person just entered:
- Lavozim
- Bo'lim
- Xodim (full name in capitals)

**Shartnoma ma'lumotlari**
- Mehnat shartnomasi / asoslovchi hujjat (farmon, qaror, buyruq, farmoyish) raqami *
- Mehnat shartnomasi tuzilgan sana *
- Mehnat shartnomasi tugash sanasi — date, OR checkbox **Muddatsiz**. Muddatsiz disables the end date.
- Shartnoma turi * — Asosiy ish bo'yicha | Tashqi o'rindoshlik bo'yicha. Hint: “Asosiy ish bo'yicha yoki tashqi o'rindoshlik bo'yicha.”

**Ish boshlanishi**
- Ish boshlangan sana *
- Hint with the position name: “{lavozim} lavozimida ish boshlangan sanani ko'rsating.”
- Stavka * — dropdown, prefilled from the seat (example 1,00)

**Buyruq ma'lumotlari**
- Buyruq raqami * — example 12-K
- Buyruq sanasi *
- Rule, shown under the field: **Buyruq sanasi mehnat shartnomasi tuzilgan sanadan oldin bo'lishi mumkin emas.** If it is earlier, block save and show that warning.

**Imzolash va saqlash** becomes active only when every required field is valid. **Bekor qilish** goes back.
On save: create the employee, attach them to the seat, store the contract, generate the hire order PDF (section 12), and return to the department list where this person now appears (image61).

============================================================
7. ELEKTRON SHARTNOMA — TURNI TANLASH (image8)
============================================================
Title **Elektron mehnat shartnomalari**. Subtitle **Shartnoma turini tanlang**. Info line: “Barcha shartnomalar yagona konstruktor asosida shakllantiriladi. Tanlangan turga tegishli maxsus bandlar avtomatik qo'shiladi.” Button **Davom etish**.

Exactly one card:

1. **Namunaviy mehnat shartnomasi** — “Doimiy yoki muddatli, asosiy ish joyi yoki o'rindoshlik asosidagi umumiy mehnat munosabatlari uchun.”
2. **Masofadan turib ishlovchi xodim bilan tuziladigan mehnat shartnomasi** — “Ish beruvchi joylashgan hududdan tashqarida, AKT va Internet orqali hamkorlikda bajariladigan ishlar uchun.”
3. **Mavsumiy ishlarni bajarish to'g'risidagi mehnat shartnomasi** — “Iqlim yoki boshqa tabiiy sharoitlar sabab muayyan mavsum davomida bajariladigan ishlar uchun.”
4. **Mikrofirmalar va kichik korxonalar xodimlari bilan tuziladigan mehnat shartnomasi** — “Mikrofirma va kichik korxonalardagi mehnat munosabatlarining maxsus shartlari uchun.”
5. **Uy ishchisi bilan tuziladigan mehnat shartnomasi** — “Jismoniy shaxsning tadbirkorlik faoliyati bilan bog'liq bo'lmagan shaxsiy va uy-ro'zg'or ehtiyojlari uchun ishlovchi bog'bon, enaga, qorovul, haydovchi va boshqa uy ishchilari bilan tuziladi.” This card is disabled and shows a red badge **Yangilanish jarayonida**. It cannot be selected.

Shared wizard rules (all four active forms):
- Left stepper **Bo'lim**, current step highlighted, finished steps checked. User can jump back to a finished step.
- Top of every step after the first: editable contract number (E-1 / E-2 / E-3 / E-4) and the suffix **-SON MEHNAT SHARTNOMASI**. Changing the number updates the draft.
- **Sahifani tozalash** (red) resets the current step to defaults.
- **Orqaga**, **Qoralama saqlash**, **Davom etish**.
- Qoralama saqlash stores the unfinished hire (person + seat + wizard data) so it can be continued later from that vacant seat. Show a draft state on the seat and a way to continue or discard it.
- Empty required field: red text **Maydon bo'sh qolishi mumkin emas**. Block Davom etish.
- On rights/duties steps the existing numbered clauses are read-only. **+ Punkt qo'shish** appends a new clause the user can edit or remove. Same pattern everywhere a **+ Punkt qo'shish** button is drawn.
- Region dropdown lists all regions of Uzbekistan; choosing a region fills the district dropdown with that region’s districts only. Examples in the mockups: Toshkent shahri / Yunusobod tumani, Xorazm viloyati / Urganch tumani. Default the place from the company address when it can be parsed.
- Company name, director F.I.Sh., STIR, address, and phone are prefilled from the organization profile and stay editable where the step says they are editable.
- Employee F.I.Sh., passport, PINFL, address, phone are prefilled from the hire step and stay editable on the requisites step.

**Ish beruvchi lavozimi** options (image10), same on every form:
Tanlang, rahbari, direktori, direktor o'rinbosari, filial rahbari, boshqarma rahbari.

============================================================
8. FORM 1 — NAMUNAVIY (E-1) — 9 STEPS
============================================================
Stepper: 1 Tomonlar, 2 Umumiy qoidalar, 3 Xodimning majburiyatlari, 4 Ish beruvchining majburiyatlari, 5 Ish rejimi, 6 Mehnatga haq to'lash, 7 Ta'tillar, 8 Qo'shimcha shartlar, 9 Tomonlar rekvizitlari.

**1. Tomonlar** (image9) — user can correct every value by hand.
- Shartnoma raqami * (example E-1)
- Shartnoma tuzilgan joy * — region + district
- Shartnoma tuzilgan sana *
- Tashkilot nomi — locked, from the company card. Hint: “Tashkilot va xodim kartochkasidan avtomatik olindi.”
- Ish beruvchi rahbarining lavozimi * — the position list above
- Ish beruvchi rahbarining F.I.Sh. * — prefilled, editable
- Xodimning F.I.Sh. * — prefilled, editable

**2. Umumiy qoidalar** (image11, image12)
- Xodim qabul qilinayotgan bo'lim — prefilled, plus checkbox **“Bo'lim” so'zini qo'shish**
- Lavozim — locked from the seat. Hint: “Tanlangan ish o'rnidan avtomatik olindi.”
- Stavka — from the seat, shown `1,00`
- Bandlik turi * — dropdown:
  - asosiy ish o'rni bo'yicha
  - tashqi o'rindoshlik asosida
  - boshqa:
    - ilmiy faoliyat bo'yicha/asosida
    - o'qituvchilik faoliyati bo'yicha/asosida
    - kabinet mudirligi bo'yicha/asosida
    - laboratoriya mudirligi bo'yicha/asosida
    - to'garakka rahbarlik bo'yicha/asosida
    - soatbay pedagogik ish bo'yicha/asosida
    - ilmiy xodimlar tomonidan katta ilmiy xodimlarga — izlanuvchilarga rahbarlik qilish saylab qo'yiladigan lavozimlarida rahbar bo'yicha/asosida
    - kuzatuvchi kengash raisi (a'zosi) bo'yicha/asosida
    - direktorlar (boshqaruvchilar) kengashi raisi (a'zosi) bo'yicha/asosida
    - jamoatchilik asosida ishlash bo'yicha/asosida
  Hint: “Asosiy ish bo'yicha yoki tashqi o'rindoshlik bo'yicha.”
- Shartnoma muddati * — Muddatsiz | Muddatli. Muddatli reveals the end date. Hint: “Muddatli tanlanganda tugash sanasi kiritiladi.”
- Ish boshlanish sanasi *
- Dastlabki sinov muddati — Mavjud emas | Mavjud. Mavjud reveals the probation end date. Hint: “Mavjud tanlanganda sinov muddatini kiritish maydoni ochiladi.”

**3. Xodimning huquq va majburiyatlari** (image13)
Title in the document: “7. Xodimning huquq va majburiyatlari.” Two read-only numbered lists, **Huquqlar** (5 clauses) and **Majburiyatlar** (11 clauses), exactly the clauses drawn in image13. Each list has **+ Punkt qo'shish**. Existing lines cannot be edited.

**4. Ish beruvchining huquq va majburiyatlari** (image14)
“8. Ish beruvchining huquq va majburiyatlari.” Huquqlar (5) and Majburiyatlar (9), read-only, as drawn, each with **+ Punkt qo'shish**.

**5. Ish rejimi** (image15, image16)
- **9. Ish kuni rejimi** — one radio: Ish vaqtining normal davomiyligi | Ish vaqtining qisqartirilgan davomiyligi | To'liqsiz ish vaqti
- **10. Ish kunlari** — dropdown: **Har kunlik ish** | **Smenali ish**
- A row per working day: Kun (Dushanba … Yakshanba), Ish vaqti start–end, Tushlik tanaffus start–end, remove (×). Default Mon–Fri 09:00–18:00, lunch 13:00–14:00.
- **+ Kun qo'shish**
- **ish haftasi**: number of days (example 5) + “kunlik, ish vaqtining davomiyligi haftasiga” + hours (example 40) + “soat”
- **+ Punkt qo'shish**

**6. Mehnatga haq to'lash** (image17, image18)
“11. Mehnatga haq to'lash.” **Xodimga quyidagicha haq to'lash belgilanadi** — one radio:
- Aniq summada — amount in so'm is required
- Tushumdan olingan foizlardagi miqdori
- Yagona tarif setkasi bo'yicha
- Ishbay (chiqarilgan mahsulot yoki xizmatlar uchun) — the text field “Ishbay to'lov tartibi” is required

Then the allowances block, title: “amaldagi qonunchilikka va normativ hujjatlarga muvofiq mehnat sharoitlari bilan bog'liq qo'shimcha haq, ustama, kompensatsiyalar.”
Each row: Ustama dropdown + Miqdori (so'm) + remove. **+ Yana qo'shish**.

Ustama options, grouped:
- Ustamalar:
  - Ish staji uchun ustama — tashkilotda yoki sohada uzoq yil ishlagan xodimlarga beriladi
  - Malaka uchun ustama — xodimning malaka toifasiga qarab to'lanadi
  - Noqulay tabiiy-iqlim sharoitlaridagi ish uchun ustama — ayrim hududlardagi mehnat sharoitlarining xususiyatlari inobatga olingan holda beriladi
  - Zararli yoki og'ir mehnat sharoitlaridagi ish uchun ustama — og'ir, zararli yoki xavfli ishlarda mehnat qilganlar uchun beriladi
  - Ko'rsatkichlarga erishganligi uchun ustama (KPI)
- Mukofotlar:
  - Alohida muhim topshiriqni bajarganligi uchun mukofot
  - Yil yakuniga ko'ra mukofot — yil davomidagi mehnat faoliyati uchun yil oxirida beriladi
  - Chorak yakuniga ko'ra mukofot — chorak davomidagi mehnat faoliyati uchun chorak yakuni bilan beriladi
  - Bayram munosabati bilan mukofot — davlat bayramlari, kasb bayramlari munosabati bilan beriladi
  - Ijodiy yoki innovatsion faoliyat uchun mukofot — yangi taklif, ixtiro yoki samarali ish usuli joriy etgan xodimlarga beriladi
  - Mehnatdagi yuksak natijalar uchun mukofot — orden, medal, faxriy yorliq va boshqa holatlarda beriladi
- Boshqa

**7. Ta'tillar** (image19)
- 12. Xodimga beriladigan asosiy ta'til — number, default 21, suffix “kun”
- Qo'shimcha ta'til — number, default 9 on this form, suffix “kun”
- **+ Punkt qo'shish**

**8. Qo'shimcha shartlar** (image20) — two fixed clauses, read-only, plus **+ Punkt qo'shish**:
- 13. Mehnat shartnomasining mehnat sharoitlari va unga haq to'lash xususiyatlari, ijtimoiy himoya, imtiyozlar, kafolatlar va boshqalar bilan bog'liq bo'lgan shartlari taraflar uchun qonunchilik hujjatlarida belgilangan tartibda amal qiladi.
- 14. Mehnat shartnomasi bir xil kuchga ega bo'lgan kamida ikki nusxada yozma shaklda tuzilib, ularning har biri taraflar tomonidan imzolanadi, mehnat shartnomasining bir nusxasi xodimga beriladi, boshqasi ish beruvchida saqlanadi.

**9. Tomonlar rekvizitlari** (image21, image22) — every value can be edited.
Xodim ma'lumotlari: F.I.Sh., Pasport, Manzil, Telefon raqami, JShShIR, JBPX (same digits as PINFL unless the user changes it), Sana.
Ish beruvchining ma'lumotlari: F.I.Sh., Tashkilot nomi, Joylashgan joyi, Telefon raqami, STIR, Sana.
Each block has **+**. Plus opens two inputs **Sarlavha** and **Qiymat**, with a green confirm and a red cancel (image22). Confirmed rows are extra requisites and may contain any label and any value. They print on the contract.

============================================================
9. PREVIEW, PDF, PRINT, SEND (image23, image56)
============================================================
After the last step, show the generated contract:
- Warning banner: “Mazkur shartnoma tasdiqlanmagan hisoblanadi. Iltimos, xodimga imzolash uchun yuborishdan avval shartnomani diqqat bilan tekshiring.”
- Title “{number}-son mehnat shartnomasi”, place, date, then the numbered clauses filled from the wizard (Cyrillic legal text, names and figures from the form).
- Buttons: **PDF sifatida saqlash** (real file download), **Chop etish** (browser print), **Qoralama sifatida saqlash**, **Xodimga imzolash uchun yuborish**.

“Yuborish” finalizes the hire: employee is created on the seat, contract PDF is stored on the employee, hire order PDF is generated (section 12), and the person appears in the department table (image61).

============================================================
10. FORM 2 — MASOFADAN (E-2) — 9 STEPS
============================================================
Same stepper names as form 1. Header: “Masofadan turib ishlovchi xodim bilan tuziladigan mehnat shartnomasining shakli.”

**1. Tomonlar** (image24). Info: this step is filled from the company card; the name shown is the passport name.
- Place: region + district. Date.
- 1. Tashkilot nomi
- ish beruvchining lavozimi (position dropdown) + F.I.Sh.
- fuqaroning F.I.Sh.

**2. Umumiy qoidalar** (image25). Info: department, position, and stavka come from the selected seat.
- 2. Xodim qabul qilinaëtgan bo'lim + checkbox “bo'limi so'zini qo'shish”
- Lavozim + stavka dropdown
- 3. Shartnoma — asosiy ish o'rni bo'yicha | (same bandlik list as form 1)
- 4. Shartnoma muddati — Muddatsiz | Muddatli (Muddatli opens the end date)
- 5. Ish boshlanishi — date + “dan”
- 6. Sinov muddati — Mavjud emas | Mavjud (Mavjud opens the end date)

**3 and 4.** Same read-only Huquqlar / Majburiyatlar lists as form 1, each with **+ Punkt qo'shish** (image26, image27).

**5. Ish rejimi** (image28) — different layout:
- **9. Masofadan turib ishlash jadvali** — table columns: Ish kunlari | Ish soatlari (shows “Ish vaqti: 09:00–18:00” and “Tanaffus: 13:00–14:00”) | Ish soatlarining davomiyligi (example “8 soat”) | delete. **+** adds a day.
- **10. Ish kuni rejimi** — the same three radios: normal | qisqartirilgan | to'liqsiz
- ish haftasi: days (example 3) + hours (example 24)
- **+ Punkt qo'shish**
The written TZ says the three work-time radios are the same on this form, the seasonal form, and the micro form.

**6. Mehnatga haq to'lash** (image29)
Radios (no Ishbay on this form): Aniq summada | Tushumdan olingan foizlardagi miqdori | Yagona tarif setkasi bo'yicha.
**Aniq summada** shows **Summani kiriting (so'm)** and it is required.
Same allowances block and **+ Yana qo'shish** / **+ Punkt qo'shish**.

**7. Ta'tillar** (image30): asosiy ta'til default 21 kun, qo'shimcha ta'til default 1 kun, **+ Punkt qo'shish**.

**8. Qo'shimcha shartlar** (image31) — remote-specific, these inputs are required when shown:
- 13. Fixed clause (same legal sentence as form 1 clause 13).
- 14. Ish beruvchi (yoki uning mas'ul vakili) xodimga belgilangan axborot-telekommunikatsiya tarmoqlarini, shu jumladan Internet jahon axborot tarmog'idan orqali vazifalari (topshiriqlarini) yuboradi. Input: the network / address (example 998906400228).
- 15. Xodim mehnat vazifalari (topshiriqlari) bajarilganini to'g'risidagi ma'lumotlarni ish beruvchiga (yoki uning mas'ul vakiliga) — input (example a phone) — orqali ish kunining oxirigacha (shu jumladan, ish kuni oxirigacha) yuboradi. Two inputs: “kun, hafta yoki oyning oxirgi sanasi aniq vaqti ko'rsatiladi” and “taqdim etadi”.
- 16. Mehnat shartnomada ko'zda tutilgan jihoz va asbob-uskunalar ish beruvchi tomonidan xodimga mehnat vazifalarini bajarish uchun kerak bo'ladigan quyidagi asbob-uskunalar (yoki boshqa taqdim etilgan) ashyolar ro'yxati. Text area, example “asbob-uskunalar ro'yxati”.
- 17. Ish beruvchi tomonidan xodimga mehnat vazifalarini bajarish uchun kerak bo'ladigan asbob-uskunalar va (yoki) tashkiliy texnika topshiriladi va qabul qilish dalolatnomasi orqali yozma ravishda shunday tartibda qaytariladi. Fixed sentence under the field.
- 18–20. Fixed sentences as drawn in image31 (material liability, damage to equipment, two copies of the contract).
- **+ Punkt qo'shish**

**9. Rekvizitlar** (image32) — same fields and **+** extra rows as form 1. Then the same preview (section 9).

============================================================
11. FORM 3 — MAVSUMIY (E-3) — 6 STEPS
============================================================
Stepper: 1 Tomonlar, 2 Umumiy qoidalar, 3 Mehnatga haq to'lash, 4 Ish vaqti, 5 Qo'shimcha shartlar, 6 Tomonlar rekvizitlari.
Header: “Mavsumiy ishlarni bajarish to'g'risidagi mehnat shartnomasi.”

**1. Tomonlar** (image33) — same as form 2 step 1 (place, date, organization, position + F.I.Sh., employee F.I.Sh.).

**2. Umumiy qoidalar** (image34, image35)
- 2. Bo'lim + “bo'limi so'zini qo'shish”
- 3. Lavozim + stavka
- 4. Shartnoma — only two options here: **asosiy ish o'rni bo'yicha** | **o'rindoshlik asosida**
- 5. Mehnat vazifasi — free text, example “hamshira”
- 6. Ishning mavsumiy xususiyatining sharti — free text, example “mijoz kopayganda kuz oylarida”
- 7. Shartnoma muddati — date + “gacha”
- 8. Ish boshlanishi — date + “dan”

**3. Mehnatga haq to'lash** (image36)
- 9. Dropdown. The mockup shows **vaqtbay** selected and, under it, **Xodim tarif stavkasi (lavozim maoshi)** as a required money field.
- Same allowances block, **+ Yana qo'shish**.
- The written rule still applies: if the user picks Aniq summa or Ishbay, the amount is required.

**4. Ish vaqti** (image37)
- 10. Ish kuni rejimi — the same three radios
- Vaqt va tartib — start and end (09:00–18:00)
- Tushlik tanaffusi — start and end (13:00–14:00)
No per-day table on this form.

**5. Qo'shimcha shartlar** (image38)
One fixed clause: “11. Shartnoma bir xil kuchga ega bo'lgan ikki nusxada tuzilib, har biri taraflar tomonidan imzolanadi, bir nusxasi xodimda, boshqasi ish beruvchida saqlanadi.” Plus **+ Punkt qo'shish**.

**6. Rekvizitlar** (image39) — same as the other forms, then preview.

============================================================
12. FORM 4 — MIKROFIRMA (E-4) — 9 STEPS
============================================================
Stepper same names as form 1. Header: “Mikrofirmalar, kichik korxonalar xodimlari bilan tuziladigan mehnat shartnomasining shakli.”

**1. Tomonlar** (image40) — same as form 2 step 1.

**2. Umumiy qoidalar** (image41)
- 2. Bo'lim + “bo'limi so'zini qo'shish”
- Lavozim
- 3. Shartnoma — bandlik dropdown (asosiy ish o'rni bo'yicha and the rest of the form-1 list)
- 4. Shartnoma muddati — Muddatsiz | Muddatli
- 5. Ish boshlanishi — date + “dan”
- 6. Sinov muddati — Mavjud emas | Mavjud. **Mavjud** opens a date field with suffix “gacha”

**3 and 4.** Same read-only rights/duties as form 1, **+ Punkt qo'shish** (image42, image43).

**5. Ish rejimi** (image44, image45)
- 9. Ish rejimi dropdown: **Har kunlik ish** | **Smenali ish**
- Same day rows as form 1 (Kun, Ish vaqti, Tushlik tanaffusi, ×, **+ Kun qo'shish**)
- 10. ish haftasi — days + hours (example 5 days, 40 soat)
- **+ Punkt qo'shish**

**6. Mehnatga haq to'lash** (image46, image47)
Dropdown **and** an amount, amount required:
- vaqtbay (oylik ish haqi)
- ishbay (chiqarilgan mahsulot yoki xizmatlar uchun)
- kunlik
Same allowances block.

**7. Ta'tillar** (image48): asosiy 21 kun, qo'shimcha 1 kun, **+ Punkt qo'shish**.

**8. Qo'shimcha shartlar** (image49–image54) — this is the part that changes with the user’s choice.

13. “Mehnat kodeksida nazarda tutilgan asoslardan tashqari, ish beruvchi quyidagi asoslarga ko'ra shartnomani bekor qilishga haqlidir.”
- Radio **Mehnat kodeksida nazarda tutilgan asoslarga muvofiq shartnomani bekor qilish** — no extra fields
- Radio **Asoslarni ko'rsatish** — reveals checkboxes. Each checked item requires its text field (“Maydon bo'sh qolishi mumkin emas”). **+ Punkt qo'shish** can add another basis.
  - 13.1) ko'rsatkichlariga erisha olmaslik — “ko'rsatkichlarni aniq ko'rsating”
  - 13.2) vazifalarini belgilangan muddat ichida bajara olmaslik — “vazifa va muddatlarni aniq ko'rsating”
  - 13.3) korxona siyosati va qoidalarini buzish
  - 13.4) tijorat sirri yoki korxonaga oid ma'lumotlarini ruxsatsiz tarqatish — “taqiqlangan tarqatish yo'llarini aniq ko'rsating”
  - 13.5) korxonaning foyda yoki daromad ololmaganligi — “foyda yo'qotish xavfi yuzaga kelishi mumkin bo'lgan holatlar yoki vaqt davrlari haqida ma'lumot kiriting”
  - 13.6) ma'lum faoliyat bilan shug'ullanishga huquq beruvchi litsenziya yoki ruxsatnomani muddati tugaganligi — “litsenziya yoki ruxsatnoma turi va muddatini aniq ko'rsating”
  - 13.7) boshqa lavozimga o'tkazish taklifini rad etganligi

14. “Xodim quyidagi mehnat majburiyatlarini bir marta ko'pol ravishda buzganda, ish beruvchi o'z xohishiga ko'ra shartnomani bekor qilishi mumkin.”
- Radio **Ichki mehnat tartibi qoidalariga muvofiq** — no extra fields
- Radio **Mehnat majburiyatlarini ko'rsatish** — checkboxes, required text where the mockup shows an input:
  - 14.1) отсутствие на работе без уважительных причин (отсутствие на работе без уважительных причин в общей сложности не более (___) часов непрерывно или с перерывами в течение рабочего дня) — hours required
  - 14.2) ishga alkogolli ichimliklar, giyohvandlik yoki psixotrop vositalarni iste'mol qilib kelish, buni guvohlarning ko'rsatmalari yoki tibbiy xulosa tasdiqlagan bo'lsa
  - 14.3) ish joyida korxonaning mol-mulkini o'g'irlash, buni guvohlar tasdiqlagan bo'lsa
  - 14.4) xodim tomonidan mehnat majburiyatlari buzilib, O'zbekiston Respublikasida belgilangan bazaviy hisoblash miqdorining (___) baravar hajmida moddiy zarar yetkazilishi — amount required
  - 14.5) korxonadagi kiyinish qoidalariga rioya etmaslik
  - 14.6) mijozlar bilan ko'pol muomalada bo'lish
  - 14.7) boshqa xodimlarni va mijozlarni kamsitish, tazyiq va zo'ravonlik sodir etishi
  - 14.8) qo'shimcha ish joyi haqida xabar bermaslik
  - **+ Punkt qo'shish**

15. “Ish beruvchi tomonidan xodimni mehnat shartnomasini bekor qilish to'g'risida ogohlantirish muddati.”
- Muddatni tanlang: **uch kun** | **bir hafta** | **bir oy** | **boshqa**
- **boshqa** reveals “Boshqa muddatni kiriting”, placeholder “Masalan, 2 oy oldin yoki 15 kun oldin”

16. “Mehnat shartnomasi bekor qilinganda xodimga to'lanadigan ishdan bo'shatish nafaqasini to'lash hollari va miqdorlari.”
- **To'lanmaydi** | **To'lanadi**
- To'lanadi reveals checkboxes; each checked row requires Miqdori. **+ Punkt qo'shish**.
  - 16.1 ushbu mehnat shartnomada ko'rsatilgan asoslarga ko'ra
  - 16.2 tashkilot tugatilganligi
  - 16.3 xodimlari sonining yoki shtatining o'zgarganligi
  - 16.4 xodimning malakasi yetarli bo'lmaganligi sababli egallab turgan lavozimiga yoki bajarayotgan ishiga muvofiq emasligi
  - 16.5 xodimning harbiy yoki muqobil xizmatga chaqirilganligi
  - 16.6 shu ishni ilgari bajarib kelgan xodimning avvalgi ishga tiklanganligi
  - 16.7 ishga qabul qilishga doir belgilangan qoidalarning buzilganligi
  - 16.8 qonunchilikka muvofiq mehnatga oid munosabatlarni davom ettirishga monelik qiladigan holatlar yuzaga kelganligi
  - 16.9 xodim yangi mehnat shartlarida ishni davom ettirishni rad etganligi
  - 16.10 xodim tibbiy xulosaga muvofiq sog'lig'i holatiga ko'ra o'ziga qarshi ko'rsatma bo'lmagan boshqa ishga o'tkazilishni rad etganligi yoki ish beruvchida tegishli ish bo'lmaganligi
  - 16.11 xodim ish beruvchi bilan birga boshqa joydagi ishga ko'chishni rad etganligi
  - 16.12 xodim tashkilotning mulkdori almashganligi, uning qayta tashkil etilganligi munosabati bilan ishni davom ettirishni rad etganligi

17. “Mehnat shartnomasi bekor qilinganda xodimga to'lanadigan kompensatsiya to'lovlarini to'lash hollari va miqdorlari.”
- **To'lanmaydi** | **To'lanadi**
- To'lanadi reveals, each checked row requires Miqdori, **+ Punkt qo'shish**:
  - 17.1 foydalanilmagan yillik mehnat ta'tili uchun
  - 17.2 ish beruvchining tashabbusi bilan mehnat shartnomasini bekor qilish to'g'risida xodimni ogohlantirish muddati pulli kompensatsiya bilan almashtirilishi munosabati bilan

18. Fixed: the contract is made in at least two copies of equal force, each party signs, one copy to the employee, one kept by the employer.

**9. Rekvizitlar** (image55) — same fields and **+** rows. Image55 has no separate JBPX row; do not add one on this form. Then preview (image56) with PDF, print, draft, and send.

============================================================
13. CHET EL FUQAROSI / FUQAROLIGI BO'LMAGAN SHAXS (image57–image60)
============================================================
Choosing the second citizenship radio replaces the Uzbek passport block. Three status buttons, exactly one:

1. **Fuqaroligi bo'lmagan shaxs** (image57)
   - JShShIR * (14 digits)
   - Tug'ilgan sanasi * — three dropdowns: Kun, Oy, Yil
   - Pasport seriyasi va raqami — “Agar ID karta mavjud bo'lsa” (series + number, optional)
2. **Yashash uchun ruxsatnomasi mavjud chet el fuqarosi (O'zbekiston rezidenti)** (image58) — same fields as 1
3. **Chet el fuqarosi (O'zbekiston norezidenti)** (image59)
   - JShShIR *
   - Tug'ilgan sanasi * — Kun / Oy / Yil
   - No passport row on this first card

Button **Yuborish** on that card, then the second screen (image60):

- Banner with the seat: “Lavozim: {classifier name} ({full name})”
- Maqomi — dropdown of the three statuses, preselected
- Fuqaroligi (davlat) * — searchable country list. Hidden and not required when status is “Fuqaroligi bo'lmagan shaxs”. Hint: “Fuqaroligi bo'lmagan shaxs tanlansa, bu maydon ko'rsatilmaydi.”
- Pasport seriyasi va raqami * — Seriya (example A123) + Raqam
- JShShIR *
- Button **Qidirish** — looks the person up in this system (PINFL, then passport). On a hit, fill F.I.Sh., Tug'ilgan sanasi, Jinsi in the result row. Empty state text: “Xodim ma'lumotlari aniqlangach ko'rsatiladi.” If not found, the user types the name, birth date, and gender before continuing.
- **Xodimni rasmiylashtirish usulini tanlang**: **Qog'oz shaklidagi mehnat shartnomasini ro'yxatdan o'tkazish** | **Elektron mehnat shartnomasini tuzish**

After that, the flow is the same as sections 5–12: paper consent + paper form, or the four-type electronic wizard. Do not skip the contract.

============================================================
14. AFTER HIRE — LIST AND EMPLOYEE CARD (image61, image62)
============================================================
The new person shows in the department table with PINFL, family name + first name, patronymic, stavka `1,00`, and salary (amount + so'm, or “Shtat jadvaliga muvofiq”). Department headcount increases. Eye opens the card.

**Xodim kartochkasi**
- Back arrow
- Full name, green badge **Aktiv**
- Line: department · position
- Tabs: **Shaxsiy ma'lumotlar** | **Aloqa ma'lumotlari** | **Ish joyi** | **Mehnat shartnomasi** | **Ish rejimi va ta'til** | **Hujjatlar**
- Every value entered during hire is shown in the matching tab and is editable.
- One **Saqlash** at the bottom saves every tab. Do not put a separate save on each tab.

Shaxsiy ma'lumotlar (image62): Familiyasi *, Ismi *, Otasining ismi *, Tug'ilgan sanasi *, Jinsi * (Erkak/Ayol), Fuqaroligi *, Pasport seriyasi va raqami *, JShShIR *.

Aloqa ma'lumotlari: phone and address from the requisites step.

Ish joyi: department, position, stavka, Ish haqi (gross), bandlik, start date. (The dismissal modal in image63 shows Bo'lim and Ish haqi (gross) behind it.)

Mehnat shartnomasi: form name, number, dates, status, link to open/download the contract.

Ish rejimi va ta'til: the schedule and vacation days from the wizard (or the paper-contract dates).

**Hujjatlar**
- Table: #, Hujjat nomi, Sana, Holati, Amallar
- **+ Hujjat qo'shish** uploads a file from the user’s computer
- The generated contract is stored here automatically
- The hire order PDF is stored here automatically
- Row actions: view, download

Red button **Ishdan bo'shatish** on the card.

============================================================
15. ISHGA QABUL QILISH BUYRUG'I
============================================================
On a successful paper save or electronic “yuborish”, generate a hire order in the director’s name:
- Order number and order date from the form (paper) or the next order number and the contract date (electronic)
- Employee, position, department, stavka, salary, start date
- PDF download
- A QR code on the PDF. The QR opens a public page that shows this order is genuine (number, date, employee, organization). No login on that page.
- File is attached to the employee’s Hujjatlar with status showing it was issued.

============================================================
16. ISHDAN BO'SHATISH (image63, image64, image65)
============================================================
**Ishdan bo'shatish** opens a modal. All four fields required. Confirm stays disabled until they are valid.

- Mehnat shartnomasini bekor qilish sanasi * — Kun / Oy / Yil
- Buyruq raqami *
- Buyruq sanasi * — Kun / Oy / Yil
- Mehnat shartnomasini bekor qilish sababi * — dropdown, the grounds below, then **Boshqa** (the mockups image64/65 do not show a text field under Boshqa; confirm with the client before adding one)
  - Mehnat kodeksining 137-moddasi 4-qismi (xodim yangi mehnat shartlarida ishni davom ettirishni rad etganligi munosabati bilan)
  - Mehnat kodeksining 146-moddasi 5-qismi (xodim ish beruvchi bilan birga boshqa joyga ko'chishni rad etganligi sababli)
  - Mehnat kodeksining 143-moddasi 2-qismi (xodim sog'lig'i holati bo'yicha qarshi ko'rsatma bo'lmagan boshqa ishga o'tkazilishni rad etganligi yohud ish beruvchida tegishli ish bo'lmaganligi munosabati bilan)
  - Mehnat kodeksining 161-moddasi 2-qismi 2-bandi (texnologiyaning, ishlab chiqarish va mehnatni tashkil etishning o'zgarishi, ishlar (mahsulot, xizmatlar) hajmining qisqarishi bilan bog'liq bo'lgan tashkilot (uning alohida bo'linmasi) xodimlari sonining yoki shtatining o'zgarganligi)
  - Mehnat kodeksining 161-moddasi 2-qismi 1-bandi (tashkilot (uning alohida bo'linmasi) o'z muassislari (ishtirokchilarining) yoki ta'sis hujjatlari bilan bunga vakolat berilgan yuridik shaxs organining qarori bilan tugatilganligi)
  - Mehnat kodeksining 161-moddasi 2-qismi 3-bandi (xodimning malakasi yetarli bo'lmaganligi sababli egallab turgan lavozimiga yoki bajarayotgan ishiga muvofiq emasligi)
  - Mehnat kodeksining 168-moddasi 1-qismi 2-bandi (shu ishni ilgari bajarib kelgan xodimning avvalgi ishga tiklanganligi)
  - Mehnat kodeksining 168-moddasi 1-qismi 6-bandi (tashkilotni tugatish to'g'risidagi sud qarorining qonuniy kuchga kirganligi)
  - Boshqa

Buttons: **Bekor qilish**, **Ishdan bo'shatishni tasdiqlash**.

On confirm:
- Employee status becomes **Ishdan bo'shagan** and inactive. Badge on the card changes.
- A dismissal order PDF is generated and stored in Hujjatlar (same QR rule as the hire order).
- The contract status becomes cancelled.
- The seat becomes vacant again so a new hire can start.
- The dismissed person stays visible in this department list until the end of the current calendar year, then moves to the archive card list. Do not delete the record.

============================================================
RULES THAT MUST ALL HOLD
============================================================
- One citizenship, one hire method, one contract type, one pay method, one salary method (amount XOR staff table).
- Required fields block the next step. Show the field-level error, do not only disable the button in silence.
- Order date is never earlier than the contract date.
- Muddatsiz disables the end date. Muddatli / Mavjud opens the extra date and that date is then required.
- Stavka is always `0,00`–`1,50` with the split dropdown, printed with a comma.
- Creating N seats creates N independent vacancies.
- Russian department name rejects Latin letters.
- Rights and duties clauses that ship with the form are not editable; added points are.
- Clause 13 / 14 / 16 / 17 on the micro form hide their detail blocks until the user picks “ko'rsatish” or “To'lanadi”.
- Draft save does not create an employee. Discard returns the seat to a plain vacancy. Finish deletes the draft.
- PDFs are real downloads, not a button that does nothing. Print uses the browser print dialog. QR links resolve without login.
- Guest users may fill and preview. Sending / signing / dismissal is for a registered company user. If a guest hits those actions, tell them registration is required and keep the draft.

============================================================
DONE WHEN
============================================================
- A user can create a department (Uzbek name + optional Cyrillic name + parent or “mavjud emas”), create 1..N seats with a split stavka and either a gross salary or the staff-table flag, and see them in the right table.
- Search by department, position, PINFL, first name, last name, and patronymic works.
- Uzbek-citizen paper hire: consent modal, validations, order-date rule, employee appears, contract + QR order in Hujjatlar.
- Electronic hire: type picker (home-worker card disabled), all four wizards with the steps and conditional blocks above, preview, PDF, print, draft, send.
- Foreign / stateless: three statuses, country hidden for stateless, Qidirish fills a known person, then the same paper or electronic path.
- Employee card: six tabs, one Save, upload, dismissal modal with the Labour Code list, dismissal order, person stays for the current year and then only in the archive.
- Tests cover: department Cyrillic validation, stavka bounds, salary XOR, seat count, paper date rule, each contract type’s required branch (muddatli, ishbay amount, micro “To'lanadi” amount, “boshqa” notice period), draft resume, dismissal archive year.
