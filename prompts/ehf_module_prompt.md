# Prompt — FinAccount EHF (TZ: `EHF.docx`)

Copy everything below the line into a new chat or agent and run it as the task.

---

You are a senior Django developer working in the existing FinAccount.uz repository (Django 5.2, templates, SQLite, the current app shell). Replace the **demo EHF module** with the electronic-invoice section specified in `EHF.docx`. Do not invent a different product. Do not drop a column, filter, status, or button because the table is wide.

The current `ehf` app is a placeholder: empty `models.py`, five demo pages (Kiruvchi, Chiquvchi, Shakllanayotgan, Shartnomalar, Arxiv), and hard-coded rows in `ehf/views.py`. This TZ **replaces** that information architecture. Do not keep the old Shartnomalar / Arxiv pages in the EHF navigation.

SOURCE OF TRUTH (in this order):
1. The mockup PNGs in `ehf_tz_images/image1.png` … `image9.png` for layout, chrome, columns, filters, and buttons. Re-read a PNG when a label below is uncertain; the pixels win.
2. The short prose in `EHF.docx` (extracted in `ehf_tz_work/ehf_extracted.txt`).
3. This prompt.
4. The existing FinAccount shell (sidebar, topbar, UZ | RU | EN, `finaccount.css`, organization profile). Reuse it. Do not rebuild the sidebar.

IMAGE MAP (filenames are the docx media names, not “figure order”):
- **image1** — Kiruvchi list inside the FinAccount shell. This is the default EHF page.
- **image2** — Chiquvchi list. Same chrome, different status tabs and document types.
- **image3** — Qoralama list. Same chrome, fewer status tabs, click a row to edit.
- **image4** — Didox crop of an empty **Shablonlar** page. The author has no field spec yet. Ship the tab **open and empty**.
- **image5** — Excel yuklash: five document-type cards, each with Shablon, Yo‘riqnoma, and Yuklash. Second tab **Excel yuklash tarixi** is visible but not screenshotted.
- **image6** and **image9** — the **same** Didox **Balans** screen (image9 is a larger duplicate). One balance page, not two.
- **image7** — **Tranzaksiyalar tarixi** on that balance screen.
- **image8** — the **Yaratish** document form (Didox “Hujjat yaratish”). This is the main create/edit screen. The prose says to stop here because the module depends on integration.

INTEGRATION RULE (prose, binding):
- The TZ says every real document action goes through **didox.uz**, and then: *“Bu modul asosan integratsiyaga tayanganligi uchun hozircha shu joyida to‘xtab turamiz.”*
- **Do not call didox.uz.** No API keys, no outbound invoice send, no real card charge, no live roaming id.
- Persist everything locally. **Yuborish** saves the document and sets a local status (queued / waiting for signature). It does not leave the app.
- Roaming ID on seed and created rows is a local id, clearly not a Didox roaming id.
- Excel “create many and send” creates local documents in **Chiquvchi** (or **Qoralama** if a row is incomplete). It does not transmit them.
- Top-up on Balans writes a local transaction. It does not charge a card.
- Leave a single settings placeholder `DIDOX_API_BASE` empty. Code may branch on it later; with it empty, every send path stays local.

UI language: Uzbek Latin labels exactly as in the FinAccount mockups (image1–3, image5). Restyle the raw Didox screens (image4, image6, image7, image8) into the same FinAccount panel, blue primary buttons, and table style. Keep UZ | RU | EN on the shell; add keys for every new label. Do not copy Didox’s yellow buttons or its left icon rail into FinAccount.

============================================================
1. MODULE SHELL
============================================================

Page title: **EHF moduli**. Subtitle: **Elektron hujjatlar bilan ishlash**.

One row of section controls, in this order (image1–image3, image5):

| Control | Style | Route |
|---|---|---|
| Kiruvchi | tab, download icon; **default / active on open** | `/app/ehf/` |
| Chiquvchi | tab, upload icon | `/app/ehf/outgoing/` |
| Qoralama | tab, pencil icon | `/app/ehf/drafts/` |
| Shablonlar | tab, bookmark icon | `/app/ehf/templates/` |
| Excel yuklash | tab | `/app/ehf/excel/` |
| **+ Yaratish** | primary button, separated to the right | `/app/ehf/new/` |

Remove the old in-module pages **Shartnomalar** and **Arxiv** from urls, sidebar targets, and templates. The sidebar still has a single **EHF** item pointing at Kiruvchi.

Show the signed-in organization name somewhere quiet in the page header if you surface “Korxona” at all. Do not build a multi-company switcher. The app is one organization per session.

============================================================
2. SHARED LIST CHROME (image1, image2, image3)
============================================================

Kiruvchi, Chiquvchi, and Qoralama share one filter card and one results table. Only the status tabs and which rows appear change.

### 2.1 Filtrlash
Card title **Filtrlash**.

- Checkbox **Yaratilgan sana bo‘yicha** — on by default.
- Checkbox **Yangilangan sana bo‘yicha**.
- **Dan** and **Gacha** date inputs (the date range applies to whichever date checkbox is on).
- **Hujjat turi** dropdown. Options seen across the mockups: Hisob-faktura, Hisob-faktura akti, Ishonchnoma, TTN, Gibrid hisob-faktura, Erkin shakldagi hujjat. Include an empty “all” choice.
- Text fields: **Hujjat raqami**, **Hujjat summasi**, **Hujjat sanasi dan**, **Hujjat sanasi gacha**, **Shartnoma raqami**, **Shartnoma sanasi**.
- Flag checkboxes: **Faktoring mavjud**, **Bir tomonlama**, **Vositalchi**, **QQS imtiyozi**, **Markirovkalangan**, **To‘lovsiz**.
- **Tozalash** (outline) clears the form. **Qo‘llash** (primary) applies it.

Below the card: search input placeholder **STIR yoki kontragent nomi bo‘yicha qidirish** and primary **Izlash**. Search matches counterparty name and STIR.

### 2.2 Status tabs
Underline tabs with a live count badge. Counts come from the filtered queryset, not from the numbers printed on the screenshots.

**Kiruvchi (image1):** Barchasi, Imzoingiz kutilmoqda, Imzolangan, Rad etilgan, O‘chirilgan, Ishonchli vakil hujjatlari.

**Chiquvchi (image2):** Barchasi, Hamkorning imzosi kutilmoqda, Agent imzosi kutilmoqda, Imzolangan, Rad etilgan, O‘chirilgan.

**Qoralama (image3):** Barchasi, Yaratilgan, O‘chirilgan.

Status color on the row dot:
- green — Imzolangan
- orange — waiting for a signature (Imzoingiz kutilmoqda / Hamkorning imzosi kutilmoqda / Agent imzosi kutilmoqda)
- red — Rad etilgan
- black / dark — O‘chirilgan
- grey — Qoralama with no signature state

### 2.3 Selection and download
- First column is a checkbox (the prose calls this the holat checkbox).
- Header checkbox selects the rows on the current page.
- When at least one row is checked, show **“N ta hujjat tanlandi”** and enable **Yuklab olish**.
- With nothing checked, **Yuklab olish** is disabled. This is the prose rule: a check in the status column is what allows download.
- Download produces one PDF per selected document, or a zip if several are selected. Locally generated. It is a readable summary of the saved document (parties, lines, totals, number, dates), not a Didox original.

### 2.4 Table columns (all three lists)
Do not omit any of these. Horizontal scroll is correct.

1. Checkbox
2. **Holati** — colored dot
3. **Hujjat turi** — two lines when needed: “Hisob-faktura (kiruvchi)” or “(chiquvchi)”
4. **Xavf darajasi** — green **Past** pill on normal rows. Draft rows show **Ma’lumotlar yo‘q** in grey (image3).
5. **Yangilangan sana** — sortable
6. **Kontragent (nomi va STIR)** — name as a link, STIR on the second line
7. **Telefon raqami**
8. **Hujjat raqami va sanasi** — number, then date on the second line; sortable
9. **Shartnoma raqami va sanasi** — same pattern; sortable
10. **QQSsiz summa**
11. **QQS summasi**
12. **QQS bilan summa**
13. **Rouming ID** — local id, truncated with ellipsis

Sort rule from the prose and the footer line on image1: the three headers **Yangilangan sana**, **Hujjat raqami va sanasi**, and **Shartnoma raqami va sanasi** have an arrow. Clicking toggles the direction. Dates toggle **eski → yangi** / **yangi → eski**. Text toggles **A → Z** / **Z → A**. Only one column is the active sort. Footer hint, always visible: **Saralash: A-Z / Z-A; sanalar: eski-yangi / yangi-eski**.

Qoralama only (image3): second footer line **Qoralamani tahrirlash uchun hujjatni bosing.** Clicking the row (not the checkbox) opens Yaratish with that draft loaded.

### 2.5 Pagination
- **Sahifada** selector: 10, 20, 50. image1 shows 10; image2 and image3 show 20.
- Page buttons, current page highlighted.
- Right side: **Jami: N ta hujjat**.

Seed enough local rows to show pagination, both directions (kiruvchi and chiquvchi), the status tabs, and at least two drafts. Use plausible Uzbek counterparties, STIRs, phones, and so‘m amounts. Do not pretend the database contains the screenshot’s “224” unless that is the real count.

============================================================
3. SHABLONLAR (image4 + prose)
============================================================

The author wrote: saved contract templates will live here, but they do not have the data yet, so **leave it open**.

- The tab is enabled.
- The page title is **Shablonlar**.
- Empty state in the same panel style: short sentence that shablonlar will be added when the specification arrives. No fake template rows. No disabled tab.

============================================================
4. EXCEL YUKLASH (image5 + prose)
============================================================

Title **Excel fayllarini yuklash**. Two underline tabs: **Excel yuklash** (default) and **Excel yuklash tarixi**.

Five cards in one row (wrap on a narrow window). Each card has an icon, a title, the line **Excel faylini yuklang** (the last card says **Excel va PDF faylini yuklang**), links **Shablon** and **Yo‘riqnoma**, and a primary **Yuklash** button.

| Card | Files accepted |
|---|---|
| Hisob-fakturalar (tezlashtirilgan yuklash) | .xlsx |
| Hisob-fakturalar | .xlsx |
| TTN (yangi) | .xlsx |
| Gibrid hisob-faktura | .xlsx |
| Erkin shakldagi hujjat | .xlsx and .pdf |

Behavior the prose requires:
- **Shablon** downloads a real `.xlsx` for that document type (openpyxl, not a CSV renamed). Columns must be enough to create a document: hujjat turi, hujjat raqami, hujjat sanasi, shartnoma raqami, shartnoma sanasi, kontragent nomi, STIR, telefon, tovar/xizmat nomi, o‘lchov, miqdor, narx, QQS stavkasi. TTN adds a transport note column. Erkin shakl adds a note column. One workbook can contain many data rows; each row becomes one document.
- **Yo‘riqnoma** downloads a short local instruction (PDF or a text file the browser saves) that says how to fill that template. The author will later replace these files from a separate folder; keep the download buttons working now with generated files, and store them so a dropped-in file can override the generated one.
- **Yuklash** opens a file picker for that card’s type. On a valid file, create one local document per data row and show them in Chiquvchi (incomplete rows stay in Qoralama). Then open **Excel yuklash tarixi** with a new line: date/time, document type, file name, created count, skipped count.
- Reject a file that is not the expected type, and show the error on the card. Do not create half a batch silently; report the bad rows.
- **Excel yuklash tarixi** is a table of those uploads (newest first). It is not on the screenshot; do not invent extra actions beyond download of the original file and the counts.

============================================================
5. BALANS VA TRANZAKSIYALAR (image6 = image9, image7)
============================================================

The list mockups do not show the button. The prose does: **Balans bosilganda**. Add a text button **Balans** on the EHF page header (same row as the tabs, before Yaratish) linking to `/app/ehf/balance/`.

Restyle image6 into a FinAccount panel. Do not leave it as a Didox screenshot.

Header line:
- **Sizning balansingiz:** amount in so‘m (start from a seeded balance, e.g. 100 000.00).
- Organization name and STIR from **Tashkilot ma’lumotlari**, not the hard-coded “XUMO STOMA SERVIS XK” / “200966015” on the screenshot. Use those strings only as demo seed if the organization profile is empty.

Two tabs: **Hisobni to‘ldirish** (image6) and **Tranzaksiyalar tarixi** (image7).

### 5.1 Hisobni to‘ldirish
Left card **To‘lov usuli**:
- Radio **Jismoniy karta** / **Korporativ karta**.
- STIR input (prefilled from the organization).
- **Summa**.
- **Kartani qo‘shish** selector. Saving a card stores only a masked label (brand + last 4). Never store a full card number or CVV.
- Primary **To‘lash**. Locally adds `summa` to the balance and writes a transaction “Hisobni to‘ldirish (Jismoniy karta|Korporativ karta)”.

Right card **Bank orqali to‘lov rekvizitlari** — read-only, from the organization’s saved bank account when it exists, otherwise the fields on the screenshot as empty-capable fields:
- Qabul qiluvchi nomi
- Hisob raqami
- Bank
- MFO
- STIR
- OKED
- Link-style control **To‘lov topshiriqnomasini olish** that downloads a one-page payment order PDF with those requisites and the entered sum.

Under the cards, a read-only instruction block with the three cases visible on the screenshot (personal card, legal-entity transfer, corporate card). Keep the meaning; write it in clear Uzbek. Do not promise a real Didox balance check while `DIDOX_API_BASE` is empty. The balance shown is the local ledger.

### 5.2 Tranzaksiyalar tarixi (image7)
- **Dan**, **Gacha**, button **Ko‘rsatish**.
- Columns: **Xizmat nomi**, **Summa**, **Sana**.
- Pagination as on the other lists.
- A top-up from 5.1 appears here immediately.

============================================================
6. YARATISH (image8)
============================================================

This is the screen behind **+ Yaratish** and behind a click on a Qoralama row. Title **Hujjat yaratish**. Re-read `ehf_tz_images/image8.png` before coding the form; it is a wide Didox form and every visible field must exist. Restyle it; do not iframe Didox.

### 6.1 Document type
Tabs or a segmented control across the top for the types the lists and Excel cards already use:
- Hisob-faktura
- Hisob-faktura akti
- Ishonchnoma
- TTN (yangi)
- Gibrid hisob-faktura
- Erkin shakldagi hujjat

Hisob-faktura is the default. Switching type keeps party data and shows type-specific fields (TTN: transport note; Erkin shakl: free-text note and an optional PDF attachment).

### 6.2 Header
- Hujjat raqami, hujjat sanasi
- Shartnoma raqami, shartnoma sanasi
- The same flags as the filter where the form shows them: Bir tomonlama, To‘lovsiz, QQS imtiyozi, Faktoring, Markirovkalangan, Vositalchi

### 6.3 Parties (two columns)
**Sotuvchi** — us. Prefilled from Tashkilot ma’lumotlari (name, STIR, address, bank, MFO, account). User may edit.

**Sotib oluvchi** — counterparty. Search by name or STIR. Fields: nomi, STIR, telefon, manzil, bank, MFO, hisob raqami. If the STIR was used before, prefill the saved counterparty.

### 6.4 Lines
A line table. Re-read image8 for the exact headers and keep all of them. The columns identified on the mock are:

- №
- Tovar yoki xizmat nomi (searchable)
- O‘lchov birligi
- Miqdor
- Narx
- Qiymati (miqdor × narx)
- QQS stavkasi
- QQS summasi
- QQS bilan summa
- row delete

Add a row control. Footer **Jami** repeats QQSsiz, QQS, and QQS bilan. These three numbers are what the list columns show.

### 6.5 Actions (bottom of image8)
- **Saqlash** (blue) — saves a Qoralama and stays on the form.
- **Yuborish** (primary) — saves and moves the document to Chiquvchi with status **Hamkorning imzosi kutilmoqda**. Local only.
- **Bekor qilish** (red outline) — leaves without saving new edits; confirm if the form is dirty.

Editing a draft uses the same form. Yuborish from a draft removes it from Qoralama.

============================================================
7. DATA
============================================================

Real models, not the demo lists in `views.py`. Minimum:
- Document: direction (in/out), kind, status, risk, number, doc date, contract number, contract date, counterparty name, STIR, phone, sums, roaming placeholder, flags, created/updated, link to the organization.
- Document line: name, unit, qty, price, vat rate, amounts.
- Counterparty: remembered by STIR for prefill.
- Excel upload: type, file, created count, skipped count, when.
- Balance ledger: signed amount, service name, when. Balance is the sum of the ledger.
- Saved card label: brand, last4, kind (personal/corporate). No PAN, no CVV.

Incoming vs outgoing is the `direction` field. Seed both. A document created in this app is outgoing. Seeded incoming rows exist so Kiruvchi is not an empty shell.

============================================================
8. DO NOT
============================================================

- Do not call didox.uz or any payment gateway.
- Do not leave the old demo tables (status / type / counterparty / QQSsiz only) as the EHF UI.
- Do not hide Shablonlar.
- Do not drop sortable headers, the selection download, or the wide columns to make the table fit without scroll.
- Do not store a full card number.
- Do not require the author’s future yo‘riqnoma folder for Yuklash to work; ship generated templates now.

============================================================
9. DONE WHEN
============================================================

- `/app/ehf/` matches image1’s structure (filters, six Kiruvchi statuses, 13 columns, disabled download until a checkbox, sort, pagination).
- Chiquvchi matches image2’s status set, including both “imzo kutilmoqda” tabs.
- Qoralama matches image3, and a row click opens the saved form.
- Shablonlar opens and is honestly empty.
- Each Excel card downloads a real xlsx and a yo‘riqnoma, and an upload creates documents that show up in the lists and in Excel yuklash tarixi.
- Balans shows the organization balance, a local top-up, bank requisites, and the transaction tab from image7.
- Yaratish saves, sends locally, and cancels, with totals equal to the line math.
- `manage.py check` is clean. Tests cover: default page, filter by STIR, sort toggle, download disabled then enabled, draft save, local send moves the row to Chiquvchi, excel import of two rows, balance top-up writes a transaction.
- UZ, RU, and EN labels exist for the new strings.
