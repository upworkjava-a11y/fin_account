# TZ — FinAccount HR 7: Kadrlar kartochkasi defects

Status: DRAFT for owner review. **Do not implement until the owner says start.**
Prepared 21.12.2026 from the Word file in `Desktop\Hr kartochka xatoligi\`, cross-checked against the live app at `http://127.0.0.1:8000/app/hr/` and the current code.

This file **supersedes Part A of `prompts/hr4_fixes_tz.md`**. Payroll / dashboard work is out of scope (see `prompts/hr5_payroll_fixes_tz.md` and `prompts/hr6_complete_payroll_tz.md`).

Copy everything below the line into an agent chat to implement it.

---

You are a senior Django developer in the existing FinAccount.uz repository (Django 5.2, templates, SQLite). The HR module already exists. Implement this TZ. Do not rebuild what already works. Do not touch payroll calculation, the archive of payroll months, or the HR dashboard except where a kartochka change would break them.

SOURCE OF TRUTH (in this order):
1. Screenshots: `prompts/hr7_kartochka_images/kartochka_image1.png` … `kartochka_image5.png` (copied from the docx). Look at them. Do not work from memory.
2. Docx prose, extracted in `prompts/hr7_kartochka_extracted.txt`.
3. This TZ (it also records mistakes and gaps in the source file, §E).
4. Older kartochka notes in `prompts/hr4_fixes_tz.md` Part A — use only when this TZ is silent.

UI language: Uzbek Latin labels as in the mock-ups. Keep UZ | RU | EN switching. Every new string must exist in all three languages. Department names in lists must follow the active language (`name_uz` in UZ/EN, `name_ru` when RU and `name_ru` is filled).
The Cyrillic screens in `kartochka_image3` and `kartochka_image4` / `kartochka_image5` are reference screens from my.mehnat.uz. Copy their **structure** (tree, indented dropdown, step header), not their Cyrillic strings.
Do not call live my.mehnat.uz / my.soliq.uz / bank APIs.

Guest sessions are read-only for save/sign/dismiss (`hr/access.py::guest_stop`). Keep that. Demo seed (`demo_seed`) runs only for guests.

============================================================
0. READ FIRST — source file and what was analysed
============================================================

### 0.1 File health

| File | Size | Content | Health |
|---|---|---|---|
| `Desktop\Hr kartochka xatoligi\HR kartochka kamchiligi (1).docx` | 183 856 bytes, valid zip | title + 11 requirement bullets + 5 PNG screenshots | OK, complete. Created 2025-08-29, last saved 2026-12-21. This is the same document that HR4 Part A was written from. |

No other files are in that folder.

### 0.2 Every sentence of the docx, in order

The extracted text is short. Nothing below may be dropped.

1. Title: **"HR checking up and testing"**
2. **"Dizaynni ko`rib chiqish lozim. Bir joyda ma`lumot sig`mayapti, bir joyda bo`sh joylar qolgan."** → screenshot `kartochka_image1`
3. **"Xodimi yo`q bo`limlarni ham o`chirish imkoni yo`q"** → screenshot `kartochka_image2`
4. **"Vacant joylarni ham o`chirish imkoni mavjud emas bundan tashqari bitta ishlavotgan ishchisi bo`lsa hamda bitta vacant joy yaratilsa shu bo`linmada ish o`rinlari soni 2 ta bo`lishi lozim bittamas."** → same screenshot `kartochka_image2` (two defects in one bullet)
5. **"Bo`linma bor va bo`lim bor. Bo`lim har doim bo`linma ichida bo`ladi. Bu masalada my.mehnatni o`zidayam chalkashlik bor. Sayt yangi ochilganda faqat “Bo`linma mavjud emas” turadi. Keyin bo`lim yaratishga bosilganda bo`linma mavjud emasni tanlab A nomli bo`lim ochiladi. Keyin bo`linma mavjud emas va A nomli bo`lim ochiladi. Keyin yana qaytadan bo`lim yaratishga kirib, Bo`linmaga A nomli bo`limni tanlab B nomli bo`lim ochsak. Endi A nomli bo`linmani ichidagi B nomli bo`lim bo`ladi. Interfeysda bo`linma va bo`lim ko`rinishi quyidagicha bo`ladi."** → screenshot `kartochka_image3`
6. **"Lekin ish joyida yaratishda har birini Ichida yaratish imkoni bo`lsin. Bo`linma mavjud emas Ichida ham, A nomli bo`linma Ichida ham, B nomli bo`limda ham."** → screenshot `kartochka_image4`
7. **"Shartnomalar rasmiylashtirishdan oldin vakansiya ochilgandagi ma`lumotlar barchasi keying etaplarga avtomat o`tishi lozim. Bosh vrach to`ldirilmoqda lekin lavozim bosh mikrobiolog bolib qolgan. Stavka ham shunday"** → screenshot `kartochka_image5`
8. **"Shartnoma avtomat E-1 bir bo`lib shakllanib kelinganda Ishga qabul qilish buyrug`iyam E-1 bo`lsin, bu taklif sifatida avtomat chiqsin va o`zgartirib bo`lsin."**
9. **"Buyruq shablonini o`zgartirish lozim"** — no target layout is attached. See §E-1.
10. **"Shartnomani qog`oz shaklda to`ldirish tanlanganda ham avtomat buyruq shakllansin va saqlash bosilganda xodim kartochkasiga o`tib qolsin va buyruq pdfini yuklash bo`lsin."**
11. **"Xodimni tanish mehanizmi bo`lsin ya`ni 2 trigger bo`lsin. 1. Passport seriya 2. PINFL. Xodim shifokor bo`lib ishga kirdi xodimni yana shifokor qilib kiritmoqchi bo`lsa ushbu xodim allaqachon korxona xodimi deb chiqarsin double kirim bo`lmasin."**
12. **"Barcha mavjud xodimlar ro`yxati shakllantirish tugmasi qo`shamiz bunda bo`limlar orqali ajratilmasdan hamma mavjud ishchilar ro`yxati chiqadi Tasdiqlangan. Vakantlar bundan mustasno. Yoki tugmas qilmasdan tagida jadval qilish keremi va u ro`yxatni excelga export qilisham bo`lsin."** The owner is asking which of two UI options to use. Decision in §A11.

### 0.3 What the screenshots actually show

Look at the PNGs. Notes from this analysis:

**kartochka_image1** — Kadrlar kartochkasi, logged-in user (not guest), UZ.
- Four HR tabs. Search block of 6 fields in two rows (Bo‘lim, Lavozim, JShShIR, Ism, Familiya, Otasining ismi) plus Izlash.
- Left table **Bo‘limlar**: columns #, Bo‘lim nomi, Xodimlar soni, Amallar. Flat list, no tree indent, no expand chevron. Counts: Bo‘linma mavjud emas 0, Burchak (?) 0, Kasanachilik 1, Doktorlar bo‘limi 2, Hamshiralar 2, Tish doktorlar 1, UCH 1, Omborxona 1.
- Right table: №, Lavozim, JShShIR, Familiya-ism, Otasining ismi, Stavka, Ish haqi, Amallar. Vacant rows show an orange **Xodimni rasmiylashtirish** button in the name cell. Occupied rows show F.I.Sh.
- The right table is clipped: the Amallar column is cut off at the right edge. Large empty white area under both tables. This is the "sig‘mayapti / bo‘sh joy" complaint.
- Doktorlar bo‘limi count **2** while the right pane of later screens (and the HR4 reading) lists more seats — the count was employees, not seats.

**kartochka_image2** — same page, **Russian UI** mixed with Uzbek data.
- Headers: Отделы / Создать отдел / Название отдела / Число сотрудников / Действия, and right pane "Buxgalteriya" with «+ Создать рабочее место».
- Left list still uses Uzbek department names (Kasanachilik, Buxgalteriya…).
- Buxgalteriya shows **Число сотрудников = 1**. The right pane lists **two** rows: occupied Bosh buxgalter (Karimova Dilnoza) and vacant Buxgalter with «Оформить сотрудника». That is the "1 worker + 1 vacant must be 2, not 1" defect.
- Action icons are clipped. Some rows show only a pencil; the close/delete control is missing or cut off. Vacant-row trash is not visible. This is why "o‘chirish imkoni yo‘q".
- Departments with 0 employees (Hamshiralar 0, Tish doktorlar 0) show a pencil and an X, but the X is at the clipped edge.

**kartochka_image3** — my.mehnat.uz tree (reference, Cyrillic).
- Header **Бўлимлар** + **+ Бўлимни яратиш**, search **Излаш…**
- Tree: «Бўлинма мавжуд эмас» 0; parent «Doktorlar bo`limi» 5 with chevron, children «Hamshiralar» 2 and «Tish doktorlar» 0 indented under it. Parent number is ≥ the children (roll-up). Folder icons.

**kartochka_image4** — my.mehnat.uz **Иш жойини яратиш**.
- Hint: штат жадвалига мувофиқ иш ўринларини яратасиз.
- Field **Бўлинма *** dropdown, indented: Бо‘линма мавжуд эмас, Касаначилик, Doktorlar bo`limi, then indented Tish doktorlar and Hamshiralar. Every level is selectable.

**kartochka_image5** — electronic contract wizard, step **2-qadam. Umumiy qoidalar**, header **E-1 · -СОН МЕҲНАТ ШАРТНОМАСИ**.
- Bo‘lim: Doktorlar bo‘limi, checkbox «“Бўлим” сўзини қўшиш».
- **Lavozim = Bosh mikrobiolog**, hint «Tanlangan ish o‘rnidan avtomatik olinadi». **Stavka = 1.00**.
- The owner’s sentence says the seat being filled is **Bosh vrach**, but the form shows **Bosh mikrobiolog**. Vacancy data did not follow the chosen seat.

### 0.4 What is already fixed (do not redo, only finish gaps)

Checked in code and on the live guest DB on 21.12.2026.

| Item | State now |
|---|---|
| Seat count = occupied + vacant | **Partly done** on 18.12. Column header is **Ish o‘rinlari soni**. `Department.seat_count` / `department_tree()` roll-up exist. Right-pane title is «{bo‘lim} — N ish o‘rni (X band, Y vakant)». Test `test_seat_count_includes_vacant` passes. |
| Guest re-seed of demo departments on every page load | **Partly done.** `demo_seed()` runs only for guests. A registered user can delete. A **guest** who deletes a demo department or vacant demo seat still sees it come back, because `ensure_hr_seed()` uses `get_or_create` by name and `_seat()` recreates missing demo seats. |
| Vacant seat delete endpoint | `workplace_delete` exists and hard-deletes a vacant seat. Occupied seats are refused. The trash button is in the template. |
| Empty department delete | `department_close` deletes when `employee_count == 0` and the node has no children. The X button is **hidden** when `can_close` is false. |
| Hierarchy model | `Department.parent` exists. `department_tree()` indents children. |
| Seat can be created in a chosen department | The create form preselects `?dept=` and lists every department, including children and «Bo‘linma mavjud emas». The list is **flat and not indented**, and children appear at the end because of `sort_order`. |
| Duplicate person | `create_employee_from_stored()` restores a **dismissed** card with the same PINFL. There is **no** check against an **active** employee, and **no** passport check. Live DB already has two active `Orziqulov` rows with the same PINFL `12222211212121`. |
| Order PDF download | Employee card already has «PDF» on the contract and a download icon on document rows. After paper save the user is sent back to the personnel list, not the employee card. |

============================================================
A. DEFECTS TO FIX
============================================================

Work in this order. Write a failing test before each behaviour change.

### A1. Page design — "ma’lumot sig‘mayapti, bo‘sh joylar qolgan" (`kartochka_image1`, `kartochka_image2`)

Today (`templates/hr/personnel_card.html`, `static/css/finaccount.css` `.hr-split`, `.hr-search-grid`):
- Search is a tall 6-field block above the work area.
- Two panes sit in a grid `minmax(260px, 0.9fr) minmax(0, 1.4fr)`.
- The seat table still has 8 columns: №, Lavozim, JShShIR, Familiya-ism, Otasining ismi, Stavka, Ish haqi, Amallar.
- On a laptop the right edge is clipped: **Amallar** and the top tab **Maosh hisoblash / tabel** are cut off (reproduced 21.12.2026 at 1440×900 in the IDE browser). The Amallar buttons are the only way to view, edit or delete a seat, so clipping also causes A2 and A3.
- Below the tables a large empty area remains.
- In RU the chrome is Russian but department names stay `name_uz` (`kartochka_image2`).

Required:
- Two-pane layout that uses the remaining viewport height. Left pane 340–420 px, own vertical scroll, sticky header. Right pane takes the rest. No page-level horizontal scroll at ≥ 1280 px.
- Merge **Familiya-ism** + **Otasining ismi** into one column **F.I.Sh.** Stavka and Maosh stay, compact. **Amallar** is sticky on the right, fixed width, always visible, with three icon buttons: ko‘rish, tahrirlash, o‘chirish. Occupied rows: ko‘rish only; tahrirlash/o‘chirish disabled with tooltip «Avval xodimni ishdan bo‘shating».
- Search becomes one compact collapsible bar **Izlash**, collapsed by default, expanded when a filter is active. Results replace the right table and show the department of each hit.
- «Xodimni rasmiylashtirish» may shorten to «Rasmiylashtirish» with the full text as tooltip, so the name cell does not wrap into the next column.
- Status badges **Vakant** / **Band** on every row.
- One language per screen. Department name shown is `name_ru` when the UI language is RU and `name_ru` is non-empty; otherwise `name_uz`.
- Department tree (A5) lives in the left pane. Counts follow A4.
- Empty state is centred in the pane, not a huge blank block.

Acceptance: screenshots at 1366×768, 1440×900 and 1920×1080. No clipped column. Amallar visible on every row at 1366×768. No empty block taller than about 25% of the pane. RU screen shows Russian headers **and** Russian department names where they exist.

### A2. Departments with no employees must be deletable (`kartochka_image2`)

Today:
- `Department.can_close` is true only when this node has zero **occupied** seats, and for the root also zero children.
- The X button is **not rendered** when `can_close` is false, so the user sees no control and no reason.
- `department_close` refuses when the node has children («Avval ichki bo‘limlarni yoping») and then hard-deletes. `Workplace.department` and `Employee.workplace` are `CASCADE`, so a hard delete of a seat that ever had a dismissed employee deletes the archived card, contracts and documents.
- Guest sessions re-create deleted demo departments on the next page load (`ensure_hr_seed`).

Required rule: a department can be closed when **it and all its descendants have zero active employees**.
- Confirmation lists what will be removed: «N ta vakant ish o‘rni, M ta ichki bo‘lim».
- On confirm, vacant seats with no history and empty child departments are closed together with it.
- If any descendant has an active employee: block, and name that department (««Hamshiralar» bo‘limida 3 ta xodim bor»).
- The delete button is **always rendered** for non-root rows. When not allowed it is disabled, with a tooltip stating the reason. Never hide it.
- Root «Bo‘linma mavjud emas» cannot be removed. Its button is disabled with that tooltip. It stays the top node.
- **Data safety:** if a seat or department has any history (dismissed employees, contracts, orders, documents, payroll snapshots or payroll rows), set `closed_at` and hide it from lists. Hard-delete only when there is no history. Archived cards keep a text snapshot of department and position so they still open and display correctly.
- Demo seed must not resurrect a department or seat the user closed. Use a one-time seed marker, or skip names the user closed. A user-deleted seeded object stays deleted, including in a guest session.
- `department_close` and `workplace_delete` must call `guest_stop` (today they do not). Flash messages stay visible after redirect.

Acceptance tests:
- delete an empty root-level department;
- delete a department that has 2 vacant seats and 0 employees;
- delete a department whose child has an employee → blocked, message names the child;
- delete a department that earlier had a dismissed employee → archive card still opens and still shows department and position;
- guest cannot delete; guest who somehow posts is stopped;
- after a registered user deletes demo department «Texnik bo‘lim», reload does not bring it back.

### A3. Vacant seats must be deletable (`kartochka_image2`)

Today the endpoint exists, but the trash button is clipped (A1), a guest can POST delete, a seat with a saved hire draft is deleted with no warning, and history is hard-deleted (CASCADE).

Required:
- Trash button visible on every vacant row (after A1). Confirm dialog.
- If the seat has a saved hire draft, the dialog says the draft will be discarded.
- Seat with history → soft-close (A2). Occupied seat → button disabled, tooltip «Avval xodimni ishdan bo‘shating».
- After delete, the seat count (A4) drops immediately.

Acceptance: create a vacant seat, see the trash button without horizontal scroll, delete it, count decreases by 1. Draft seat: confirm text mentions the draft. Occupied seat: no delete.

### A4. Seat count — finish the 18.12 fix (`kartochka_image2`)

Already implemented: occupied + vacant, column **Ish o‘rinlari soni**, split «X band · Y vakant», parent badge = node + descendants, right-pane title.

Still required:
- Verify on the live page that 1 occupied + 1 newly created vacant seat shows **2**, not 1. The 21.12 live Buxgalteriya row is 2 band / 0 vakant because the vacant Buxgalter seat was later filled; that does not re-open the bug, but the acceptance scenario must still be tested.
- Closed seats (`closed_at` from A2/A3) are **not** counted.
- Search results and RU/EN labels use the same numbers.
- `can_close` keeps using active employees, not seat count.

Acceptance test (already partly in `hr/tests.py::test_seat_count_includes_vacant`): create department → hire 1 → add 1 vacant → shows 2; delete the vacant seat → shows 1; hire again → 1 band, 0 vakant.

### A5. Bo‘linma / bo‘lim hierarchy (`kartochka_image3`, `kartochka_image4`)

Business rule from the doc: **Bo‘linma bor va bo‘lim bor. Bo‘lim har doim bo‘linma ichida bo‘ladi.**
Flow: a new company shows only **«Bo‘linma mavjud emas»**. Create department A under «Bo‘linma mavjud emas». Create department B with parent A. Then A is a **bo‘linma** and B is a **bo‘lim** inside A.

Today the tree exists, but:
- `department_form.html` parent `<select>` and `workplace_form.html` department `<select>` are flat lists of `name_uz`, not indented. On the live create-seat form the children «Hamshiralar» and «Tish doktorlar» appear **after** «Texnik bo‘lim», not under «Doktorlar bo‘limi».
- Edit can set a department’s parent to itself or to its own descendant (no cycle check).
- Duplicate names under the same parent are allowed.
- The left list has indent via padding, but no chevron, no folder icon, no «Bo‘linma» / «Bo‘lim» tag. Search hides non-matching rows and can hide a parent while showing a child.

Required:
- Parent select and seat-create select show the full tree, indented, root first, unlimited depth. Exclude the department itself and its descendants. Server rejects the same cases.
- Reject duplicate names (case-insensitive, trimmed) under the same parent.
- Tree: chevron expand/collapse, folder icon, per-node badge from A4. Search keeps ancestors of a match visible. A node with children is labelled **Bo‘linma**; a leaf is labelled **Bo‘lim**. This is derived from children, not a stored field.
- **Seat creation:** «Ish joyini yaratish» → **Bo‘linma \*** lists the same indented tree and allows a seat **inside every level**: inside «Bo‘linma mavjud emas», inside A, inside B. The node selected on the main page is preselected.
- Labels on those forms follow the UI language (A1).

Acceptance tests:
- create A under the root, B under A; tree shows B nested under A;
- create a seat in the root, in A, and in B;
- edit A and set parent = B → rejected;
- two siblings named «A» under the same parent → rejected;
- the seat-create dropdown order matches the tree, children directly under their parent.

### A6. Vacancy data must follow the chosen seat (`kartochka_image5`)

Evidence: wizard step 2 shows **Lavozim = Bosh mikrobiolog** and **Stavka = 1.00** while the owner says the seat being filled is **Bosh vrach**. The hint says the value came from the selected seat.

Today `default_data()` copies `department`, `position`, `stavka` and salary into the draft **once**, when the contract type is chosen. Later steps read the copy. `workplace_edit` does not refresh the draft. The inputs are `readonly` in HTML, but `apply_step` still accepts posted `position` / `stavka` / `department`. Finalize writes the draft’s stavka onto the seat.

Required:
- Failing regression test first: start a draft on seat X, edit seat X (title and stavka), reopen step 2 → the new values. Start drafts on two seats → each shows its own title and stavka. Fill seat «Bosh vrach» → step 2, preview, order PDF and employee card all say «Bosh vrach», never «Bosh mikrobiolog».
- Seat-derived fields (department, lavozim, classifier title, stavka, salary type/amount) are **not** stored as the source of truth. Every wizard step, preview, finalize, PDF, order and later payroll snapshot reads them from the `Workplace`. Store `workplace_id` in the draft and reject a mismatch.
- Show those fields read-only with the existing hint. Server ignores a posted change to them.
- Same rule for the paper flow (`hire_contract`): the header already shows the seat title; the saved contract, order and card must use the same seat.
- Candidate data from step 1 (passport, PINFL, F.I.Sh., phone, address) is prefilled everywhere it appears again, editable, never retyped.
- If a vacant seat is edited while it has a draft, show a notice on the next wizard open that the seat data was updated.

Acceptance: e-contract preview, hire-order PDF, employee card, orders list and the month snapshot all show the seat’s current title, stavka and department.

### A7. Contract number and order number

Docx: when the contract is formed automatically as **E-1**, the hire order must also be **E-1**. It is a suggestion, shown automatically, and it must be editable.

Today:
- Electronic contract number = `E-{count of electronic contracts + 1}` (`wizard_views.hire_eform`). After a deletion this repeats a number.
- Preview order number = `BY-{HrOrder count + 1:03d}` — a different series.
- Paper form starts with contract number `1` and an **empty** order number.

Required:
- Suggested order number equals the contract number (E-1 → E-1) in both electronic preview and paper form. Prefilled, editable.
- Next number = max existing numeric suffix + 1 for that prefix and year, not `count()+1`. Warn when the typed number already exists on a `LaborContract` or `HrOrder`.
- If the user edits the contract number and has not edited the order number by hand, the suggestion follows.

Acceptance: first electronic hire suggests contract E-1 and order E-1; user can change the order to E-1/A and save. Second hire suggests E-2. Paper hire suggests the next free number in the order field, not a blank.

### A8. Order template — **[CONFIRM-OWNER]**

The docx says only «Buyruq shablonini o‘zgartirish lozim». No sample file was in the folder.

Today `build_hire_order_blocks()` and `build_dismiss_order_blocks()` are a few free-text paragraphs.

Required now, without waiting:
- Keep hire and dismissal orders template-driven in one place.
- Ship this layout, and replace it when the owner sends the real form:
  - Header: organization name, STIR, city. Title «BUYRUQ № {raqam}». Date. Subject «Ishga qabul qilish to‘g‘risida» or «Mehnat shartnomasini bekor qilish (ishdan bo‘shatish) to‘g‘risida».
  - Basis: mehnat shartnomasi № and date (dismissal: ariza / sabab).
  - Table: F.I.Sh., JShShIR, bo‘lim, lavozim, stavka, oklad or «shtat jadvaliga muvofiq», ish boshlanish sanasi, sinov muddati, ish turi (asosiy / o‘rindosh).
  - Dismissal also: last working day, asos (modda).
  - Signature line for the rahbar, and «Buyruq bilan tanishdim» with employee signature and date. Keep the existing QR verification link.
- Ask the owner for the desired buyruq sample before calling A8 finished. Mark the shipped layout as temporary in the UI only if the owner wants that; otherwise just ship it.

### A9. Paper contract: automatic order, then the employee card, then order PDF

Docx: when **Qog‘oz shaklda to‘ldirish** is chosen, the order must be formed automatically. After **Saqlash**, open the employee card, and the order PDF must be downloadable.

Today the paper save already creates the employee, the contract document and the order document, then redirects to `/app/hr/?dept=…`. The order number must be typed. There is no order preview on the form and no upload of a signed scan on that form. The card does have PDF download for stored documents.

Required:
- On the paper form, show a preview of the hire order (A7 number, A8 template) next to the contract fields. The order is generated; the user may still edit number and date.
- **Saqlash** saves contract + order on the employee and redirects to **that employee’s card**, not the department list. Flash: contract and order were saved.
- On the form and on the card document row: **PDF yuklab olish** (generated) and **Imzolangan nusxani yuklash** (PDF, max 10 MB). Same upload for the signed paper contract scan.
- Guest save stays blocked by `guest_stop`.

Acceptance: paper hire → lands on the new employee card → Hujjatlar lists the contract and the hire order → both PDFs download → signed order upload appears on the same row.

### A10. Person recognition — two triggers, no double hire

Docx: triggers are **passport series (+ number)** and **PINFL**. If a doctor is already an employee and someone tries to hire the same person again as a doctor, show that this person is already a company employee. No double entry.

Today:
- Step 1 validates format only.
- `hire_lookup` searches PINFL or passport, but only for the foreign-citizen «Qidirish» button, and it **returns the person to prefill** — it does not block an active employee.
- `create_employee_from_stored()` reuses a card only when the PINFL belongs to a **dismissed** employee. An active PINFL creates a second employee. The live DB already contains two active employees with PINFL `12222211212121`.

Required:
- At hire step 1, on blur and on submit, and again on the server before any save: normalise (upper-case passport series, strip spaces) and look up by PINFL **and** by passport series+number.
- Active employee found → block with «Bu xodim allaqachon korxona xodimi: {F.I.Sh.}, {bo‘lim}, {lavozim}» and a link to the card. Applies across departments and positions, including «doctor hired again as doctor».
- Dismissed employee found → offer **Arxivdan tiklash**: prefill stored person data, restore the same card on save, keep old contracts and orders.
- PINFL matches person X and passport matches a different person Y → conflict error, do not save.
- Database guard: unique PINFL among **active** employees when PINFL is non-empty. Clean the existing duplicate `12222211212121` before adding the constraint (keep one card, or mark the extra row — do not silently delete history; report what you did).
- Default: the same person may not hold two active seats at once (ichki o‘rindoshlik is not allowed) unless the owner says otherwise (§F-3).

Acceptance tests:
- hire with PINFL of an active employee → blocked, names the employee;
- hire with the same passport series+number and a different PINFL → blocked;
- hire a dismissed employee’s PINFL → restore offer, old documents remain;
- second active row with the same PINFL cannot be inserted.

### A11. «Barcha mavjud xodimlar ro‘yxati»

Docx offers two UIs: a button, or a table under the current page. The list is all current employees, **not split by department**, **confirmed/active only**, **vacancies excluded**, and Excel export.

Decision: add a button **«Barcha xodimlar»** in the personnel-card toolbar. It opens one flat list. Do not also paste a second full table under the two-pane layout (that would recreate the A1 crowding).

- Columns: №, F.I.Sh., JShShIR, Bo‘lim (full path, e.g. «Doktorlar bo‘limi / Hamshiralar»), Lavozim, Stavka, Oklad, Ishga qabul sanasi, Telefon, ko‘rish.
- Only `Employee.status == active` on an occupied seat. Vacant seats, dismissed employees, and unfinished drafts are excluded.
- Search, sort, optional department filter, pagination.
- **Excelga eksport** exports the current filtered list. Header row, Uzbek labels, one row per employee.
- New strings in UZ / RU / EN.

Acceptance: with the demo company, the list count equals the number of active employees, contains no vacant titles, and the Excel file has the same rows.

============================================================
B. IMPLEMENTATION NOTES
============================================================

- Templates: `templates/hr/personnel_card.html`, `department_form.html`, `workplace_form.html`, `hire_start.html`, `hire_contract.html`, `econtract/step_general.html`, `econtract/preview.html`, `employee_card.html`. New list template for A11.
- Views: `hr/views.py` (`personnel_card`, `department_form`, `department_close`, `workplace_create`, `workplace_edit`, `workplace_delete`, `hire_start`, `hire_contract`, `hire_lookup`), `hr/wizard_views.py`, `hr/contracts.py`, `hr/doc_utils.py`, `hr/payroll.py::department_tree`, `hr/models.py`, `hr/access.py`.
- Translations: `core/i18n_labels.py` and, for free text nodes, `core/i18n_hr*.py`.
- CSS: `static/css/finaccount.css` HR section. Do not break payroll pages that share `data-table`.
- Migrations: `closed_at` on Department and Workplace; active-PINFL uniqueness; any snapshot fields needed so an archived card survives a closed seat. Back up `db.sqlite3` before migrating.
- Tests: extend `hr/tests.py`. Each A-item gets at least one test named after the defect. Run `manage.py test hr` and `manage.py check`.
- After UI changes, verify in the browser: Kadrlar kartochkasi at 1366 and 1440, create department A/B, create a seat in B, delete a vacant seat, paper hire redirect, duplicate PINFL block, Barcha xodimlar + Excel. Guest session must stay unable to save or delete.

Do not:
- reintroduce `ensure_hr_seed()` on every request for registered users;
- hard-delete a seat or department that has archive history;
- change payroll formulas or the dashboard;
- call external government APIs.

============================================================
C. ACCEPTANCE CHECKLIST
============================================================

- [ ] A1 layout: Amallar visible, no clipped tab, no large empty pane, one language.
- [ ] A2 empty department closes and stays closed; blocked case names the child department; archive survives.
- [ ] A3 vacant seat trash works; occupied seat cannot be deleted.
- [ ] A4 1 band + 1 vakant = 2.
- [ ] A5 tree, indented selects, seat inside root / A / B, cycle and duplicate rejected.
- [ ] A6 Bosh vrach seat never shows Bosh mikrobiolog on step 2 or in the PDFs.
- [ ] A7 order number suggests the contract number and stays editable.
- [ ] A8 order PDF uses the new template (owner sample still outstanding).
- [ ] A9 paper save opens the employee card; order PDF downloads; signed scan uploads.
- [ ] A10 active PINFL or passport cannot be hired twice; dismissed card can be restored.
- [ ] A11 Barcha xodimlar lists only active employees; Excel matches.
- [ ] `manage.py test hr` passes. UZ / RU / EN strings exist for every new label.

============================================================
E. GAPS AND CORRECTIONS IN THE SOURCE
============================================================

- **E-1.** «Buyruq shablonini o‘zgartirish lozim» has no picture and no text of the target form. A8 ships a complete temporary layout and stays open until the owner sends the sample.
- **E-2.** Bullet 4 joins two defects (cannot delete a vacant seat; seat count ignores vacant seats). They are A3 and A4.
- **E-3.** The last bullet asks «tugma qo‘shamiz … Yoki tugmasiz tagida jadval». A11 picks the button, because a second full-width table would undo the A1 layout fix. Excel export is required either way.
- **E-4.** `kartochka_image2` is a Russian UI with Uzbek department names. Treat mixed language as part of the design defect (A1), not as the desired look.
- **E-5.** `kartochka_image3`–`5` are my.mehnat.uz references in Cyrillic. FinAccount stays in Latin Uzbek (plus RU/EN).
- **E-6.** The docx says «Tasdiqlangan» for the all-employees list. In this module that means an active hired employee, not a payroll-month approval. Vacancies and drafts are out.
- **E-7.** Passport trigger: the docx says «Passport seriya». A passport is series **and** number. Match both. Series alone is not unique.

============================================================
F. DEFAULTS (change only if the owner says so)
============================================================

1. A8 order layout is the temporary official form until a sample arrives.
2. A11 is a separate page opened by **Barcha xodimlar**, plus Excel export.
3. One person, one active seat. No simultaneous internal combination of jobs.
4. Soft-close instead of hard delete whenever history exists.
5. Seat-derived contract fields stay read-only. No «O‘zgartirish» unlock unless the owner asks.

============================================================
APPENDIX — screenshot files
============================================================

| File | Docx image | Used by |
|---|---|---|
| `prompts/hr7_kartochka_images/kartochka_image1.png` | image1 | A1 design |
| `prompts/hr7_kartochka_images/kartochka_image2.png` | image2 | A1, A2, A3, A4 |
| `prompts/hr7_kartochka_images/kartochka_image3.png` | image3 | A5 tree |
| `prompts/hr7_kartochka_images/kartochka_image4.png` | image4 | A5 seat dropdown |
| `prompts/hr7_kartochka_images/kartochka_image5.png` | image5 | A6 vacancy data |
| `prompts/hr7_kartochka_extracted.txt` | document.xml text | §0.2 |
