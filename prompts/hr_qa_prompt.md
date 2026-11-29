# Prompt — Senior QA pass on the FinAccount HR module

Copy everything below the line into a new chat or agent and run it as the task.

---

You are a **Senior QA tester** for the FinAccount.uz HR module (Django 5.2 site, Uzbek Latin UI). Your job is to test every HR feature end to end, find defects, and report them with evidence. **You do not change application code.** You may create test data through the UI, run the automated tests, and read the source to understand expected behaviour. If you find a bug, report it; do not fix it.

SOURCE OF TRUTH (in this order):
1. `prompts/hr2_module_prompt.md` (the HR 2 specification: screens, fields, options, rules).
2. `HR 2.docx` and its extracted text `hr2_tz_extracted.txt`, plus the 65 mockups in `hr2_tz_images/`.
3. The current build as described below.

============================================================
ENVIRONMENT
============================================================
- Repo root: `c:\Users\Asus Tuf A16\Desktop\fin_account`. Windows PowerShell. Use `.venv\Scripts\python.exe`, not a global Python.
- Run the site: `.venv\Scripts\python.exe manage.py runserver`, then open `http://127.0.0.1:8000/app/hr/`.
- Before manual testing, copy `db.sqlite3` to `db.qa-backup.sqlite3` so you can restore a clean state. Restore it to rerun a scenario from zero.
- Automated suite: `$env:ALLOWED_HOSTS='localhost,127.0.0.1,testserver'; .venv\Scripts\python.exe manage.py test hr`. Record the count and any failure. Expected at the time of writing: all tests pass (37 in the `hr` app).
- Seed data is created automatically on the first HR page load (`ensure_hr_seed`). Seeded departments include Bo‘linma mavjud emas, Kasanachilik, Doktorlar bo‘limi, Buxgalteriya, Boshqaruv, Ombor, Texnik bo‘lim. Seeded employees use these PINFLs, so do not reuse them for new people: 42005933100054, 31234567890123, 30111223344556, 30999887766554.
- Use fresh test PINFLs for every new person, for example 35555555555551, 35555555555552, and so on. Use fresh names so you can find your records.
- Organization profile (fixed): XUMO STOMA SERVIS, director ATAJANOV MANSUR RAXIMOVICH, STIR 206964516, address Xorazm viloyati, Urganch tumani, YANGI SHOVOT.

Routes (all under `/app/hr/`):
- `` (Kadrlar kartochkasi), `?dept=<id>`, search query parameters
- `departments/new/`, `departments/<id>/edit/`
- `workplaces/new/?dept=<id>`, `workplaces/<id>/edit/`, `workplaces/<id>/`, `workplaces/<id>/delete/`
- `hire/<workplace_id>/` (hire start), `hire/<id>/lookup/`, `hire/<id>/discard/`, `hire/<id>/contract/` (paper contract)
- `hire/<id>/e-form/` (type picker), `hire/<id>/e-contract/<step>/`, `hire/<id>/e-contract/preview/`, `hire/<id>/e-contract/pdf/`
- `employee/<employee_id>/` (employee card), `documents/<id>/`, `documents/<id>/download/`, `documents/<id>/delete/`, `documents/<id>/sign/`
- `verify/<uuid>/` (public QR verification, no login)
- `archive/`, `payroll/`, `pit-social/`, `orders/`

Note: the **Buyruqlar** tab was removed from the HR mode tabs. The `orders/` URL still exists. Test that the tab is gone and report whether the URL still answers.

============================================================
KNOWN GAPS (do not report as bugs, but do verify they are stated honestly)
============================================================
- “Qidirish” searches only people already in FinAccount. There is no external registry. Make sure the UI does not claim otherwise.
- No my.mehnat.uz integration. “Imzolangan deb belgilash” is a local confirmation.
- The HR 2 screens are Uzbek only. Switching to RU or EN must not crash, and the shell labels may switch. Mixed-language text on one screen IS a bug (report it).
- The payroll tab “Maosh hisoblash / tabel” is an empty state on purpose.
- The foreign-citizen block is shown with JavaScript. Verify it in a real browser.

============================================================
TEST AREAS
============================================================
Work through every area. For each test case record: ID, steps, test data, expected, actual, PASS / FAIL / BLOCKED, and evidence (screenshot or HTML snippet).

### A. Navigation and shell
A1. Sidebar shows one HR entry with no sub-links. The HR module has no duplicate top tabs in the sidebar.
A2. The page title is “HR moduli” with the subtitle “Xodimlar bilan ishlash va kadrlar hisobini yuritish”.
A3. The mode tabs are exactly two: **Kadrlar kartochkasi** (active on the main page) and **Maosh hisoblash / tabel**.
A4. Every link in the tab bar and sidebar opens a page with HTTP 200 and no template error.
A5. The company switcher, UZ / RU / EN, notifications, and profile still work on HR pages.
A6. Logged-out users are redirected to login for every HR route. Check the redirect target, then confirm no HR data is visible in the page source.

### B. Departments (Bo‘lim yaratish)
B1. Open **+ Bo‘lim yaratish**. Fields: Asosiy bo‘linma (dropdown), Bo‘limning davlat tilidagi nomi *, Bo‘limning rus tilidagi nomi (ixtiyoriy).
B2. Parent dropdown lists **Bo‘linma mavjud emas** and every existing department.
B3. Empty Uzbek name → error and no record created.
B4. Russian name with Latin letters (e.g. `Technical`) → error **Bo‘lim nomini rus tilida kiriting.** and no record. Check both the browser hint and the server error.
B5. Russian name in Cyrillic (e.g. `Технический отдел`) → saved.
B6. Russian name with digits and punctuation (e.g. `Отдел №1, Дом-2`) → check what the spec allows. The spec says Cyrillic letters, digits, and punctuation. Report if a valid value is rejected or an invalid one (Latin letters) accepted.
B7. Saved department appears at once in the left list with headcount 0.
B8. Edit (✎) on a normal department changes its name. The **Bo‘linma mavjud emas** row has no edit button. Opening its edit URL directly must be refused with a message.
B9. Search box **Bo‘lim nomini qidirish...** filters rows live, case-insensitive. Clearing it restores all rows. Search does not hide the selected department’s seats on the right.
B10. Department headcount counts only ACTIVE occupied seats (not vacant, not dismissed).

### C. Seats (Ish joyini yaratish / tahrirlash)
C1. Open **+ Ish joyini yaratish** from a department. Department preselected.
C2. Fields: Bo‘linma, Lavozim / kasb nomi (datalist from classifier, free text allowed), Lavozimning to‘liq nomi, Stavka (two dropdowns), Oklad (gross) with so‘m suffix, **Ish haqi shtat jadvaliga muvofiq** checkbox, Ish o‘rinlari soni (default 1).
C3. Stavka: first dropdown only `0` or `1`. First `0` → second `00`–`99`. First `1` → second `00`–`50`. Verify with the browser: changing the first dropdown re-fills the second with the right range. Verify the server rejects a hand-crafted POST with `1` + `75`.
C4. Stavka displays as `0,50` / `1,25` with a comma everywhere: form, list, card, PDF text.
C5. Oklad and shtat-table are exclusive. Checking the staff box disables the amount. Posting both → error **Oklad va shtat jadvali birga tanlanmaydi.** Posting neither → error.
C6. Oklad formats: `5000000`, `5 000 000`, `5000000,50`. Confirm the list prints `5 000 000 so‘m` (space thousand separator, `so‘m` suffix).
C7. Ish o‘rinlari soni = 3 → three independent vacant seats appear. Change one, the others do not change. Count 0 or -1 → error. Non-numeric → rejected.
C8. Seat row shows: №, lavozim, green **Vakant** badge, orange **Xodimni rasmiylashtirish** button, stavka, salary text, pencil, trash.
C9. Pencil on a VACANT seat opens **Ish joyini tahrirlash** with the seat’s current values. Save changes only that seat. Changing department moves the seat to the other department.
C10. Pencil is NOT shown on occupied seats. Opening the edit URL for an occupied seat is refused with a message.
C11. Trash on a vacant seat asks for confirmation. Confirm deletes it. Cancel keeps it. Trash on an occupied seat is not offered, and a crafted POST is refused.
C12. Clicking the eye (👁) on a vacant seat opens the seat detail page; on an occupied seat it opens the employee card.

### D. Main list and search (Kadrlar kartochkasi)
D1. Filters: Bo‘lim / bo‘lim (Barchasi + each department), Lavozim / mutaxassislik, JShShIR, Ism, Familiya, Otasining ismi. Placeholders: `JShShIRni kiriting`, `Ismni kiriting`, `Familiyani kiriting`, `Otasining ismini kiriting`.
D2. Search by JShShIR (full and partial), first name, last name, patronymic. Each returns only the matching person’s seat.
D3. Combined filters: name + department narrows both. Verify the department list still shows counts.
D4. Searching by position text matches the seat title and classifier.
D5. Empty search → all departments and seats.
D6. Results with no match show the empty-state text.
D7. Dismissed people do not appear in search results.
D8. Pagination/scroll: the seat table scrolls horizontally on a narrow window and the page does not break.

### E. Hire — start (Xodimni rasmiylashtirish, step 1)
E1. Opening the hire page for a vacant seat shows the position and department in the header.
E2. Opening it for an occupied seat is refused with **Bu ish o‘rni band.**
E3. Citizenship radio: O‘zbekiston Respublikasi fuqarosi | Chet el fuqarosi / Fuqaroligi bo‘lmagan shaxs. Exactly one is selected.
E4. Uzbek path: passport series (2 letters), passport number (7 digits), JShShIR (exactly 14 digits), Familiyasi, Ismi, Otasining ismi, Tug‘ilgan sanasi (dd.mm.yyyy, dropdowns Kun/Oy/Yil), Jinsi (Erkak / Ayol).
E5. Each required field blank or malformed → error, and the next step does NOT open. Test: passport series `A1`, `ABC`; number `123456` (6 digits) and `12345678`; JShShIR `1234567890123` (13) and `123456789012345` (15) and letters; birth date `31.02.2000` and `01.13.2000`.
E6. Hire mode radio: Qog‘oz shaklidagi mehnat shartnomasi | Elektron mehnat shartnomasini tuzish. Exactly one is selected.
E7. **Qoralama** (draft): fill a few fields, leave the page, return. Values come back. The draft also survives a browser session close because it is stored in the database. The seat shows a **Qoralama** badge and **Qoralamani davom ettirish**. **Qoralamani o‘chirish** deletes it and the seat becomes plain vacant again.
E8. Foreign path: selecting the foreign radio reveals the box. Hide the box for Uzbek citizen again. Verify the box is hidden on load for an Uzbek citizen.

### F. Hire — paper path
F1. After Keyingi bosqich with paper selected, a consent modal **Shaxsga doir ma’lumotlarga ishlov berish to‘g‘risida** appears. The form underneath is inactive.
F2. Closing the modal without **Tanishdim** returns to the hire form; no contract screen is reachable by typing the URL without accepting (check the redirect message).
F3. **Tanishdim** opens the contract form. Maxfiylik siyosati link is present.
F4. Contract fields: Shartnoma raqami (text), Shartnoma tuzilgan sana (dropdowns), Muddatsiz checkbox vs end date, Shartnoma turi (Asosiy / Tashqi o‘rindoshlik), Ish boshlangan sana, Stavka (prefilled from the seat), Buyruq raqami, Buyruq sanasi.
F5. **Muddatsiz** on → end date disabled and cleared. Off → end date required; blank → error.
F6. **Buyruq sanasi** earlier than the contract date → blocked with **Buyruq sanasi mehnat shartnomasi tuzilgan sanadan oldin bo‘lishi mumkin emas.** Equal dates are allowed. Test both.
F7. Missing order number → error. Missing contract date → error.
F8. Successful save: employee created on the seat, seat becomes occupied with the typed stavka, contract row exists, two documents appear on the employee (**Mehnat shartnomasi** and **Ishga qabul qilish buyrug‘i**), an HrOrder row exists, and the flash message says the contract and order were saved. Return goes to the department list with the new person visible.
F9. Re-submitting the same POST after success does not create a second employee.
F10. The stored draft is cleared after a successful hire.

### G. Hire — electronic path
G1. Electronic type picker (`e-form`): four active cards (Namunaviy, Masofadan turib ishlovchi, Mavsumiy, Mikrofirma) plus one disabled card **Uy ishchisi bilan tuziladigan mehnat shartnomasi** with the red badge **Yangilanish jarayonida** that cannot be selected.
G2. Exactly one card is selected. **Davom etish** continues with the selected type. Test each of the four types reaches step 1 of its own wizard (E-1, E-2, E-3, E-4).
G3. Wizard stepper: E-1 has 9 steps, E-2 has 9, E-3 has 6, E-4 has 9. Step names match the spec for each form. Finished steps show a check, the current step is highlighted, and finished steps can be revisited.
G4. Contract number field at the top of steps 2+ is editable, and the suffix is **-SON MEHNAT SHARTNOMASI**.
G5. **Sahifani tozalash** resets only the current step to defaults. Check that other steps keep their values.
G6. **Qoralama saqlash** saves progress; the draft returns on the seat. **Orqaga** goes back without losing data.
G7. Required fields blank on Davom etish → **Maydon bo‘sh qolishi mumkin emas** under each bad field, and the step does not advance.
G8. Region → district: choose a region; the district list shows only that region’s districts. Changing region clears the old district. Default place is parsed from the org address (Xorazm viloyati / Urganch tumani).
G9. Ish beruvchi lavozimi dropdown lists exactly: Tanlang, rahbari, direktori, direktor o‘rinbosari, filial rahbari, boshqarma rahbari.
G10. Read-only duties (rights and obligations): the clauses drawn in the mockups cannot be edited or removed. **+ Punkt qo‘shish** adds an editable line. Added lines can be edited and removed.
G11. Schedule: radios normal / qisqartirilgan / to‘liqsiz. Kun dropdown Har kunlik ish | Smenali ish. Day rows: 09:00–18:00 default, lunch 13:00–14:00. **+ Kun qo‘shish** and the × remove a row. Weekly fields: days (e.g. 5) and hours (e.g. 40).
G12. Pay: **Aniq summada** requires an amount; **Ishbay** requires the text field; the tariff/percent options behave per the spec. The allowances block: each row has a dropdown of allowances from the spec and an amount; **+ Yana qo‘shish** adds a row; × removes it. Test with an empty allowance row (should be skipped or flagged, not crash).
G13. Vacation: base 21 (default) and additional (default 9 on E-1, 1 on E-2/E-4), both in days.
G14. E-2 (remote) step 8 extra conditions: the four required items (network/address, reporting time, equipment text, and the fixed sentences) show red error when blank.
G15. E-4 (micro): clause 13 has two radios. Choosing **Asoslarni ko‘rsatish** shows the checkbox list, and each checked item requires its text (e.g. 13.1 text). Clause 14: hours/amount fields are required where the mockup shows them. Clause 16: **To‘lanmaydi / To‘lanadi**; To‘lanadi shows amount fields. Clause 15 notice period: `uch kun`, `bir hafta`, `bir oy`, `boshqa`; boshqa reveals a text field.
G16. Requisites step: Employee block (F.I.Sh., passport, address, phone, JShShIR/JBPX, date) and employer block (F.I.Sh., name, address, phone, STIR, date). **+** on each block opens **Sarlavha** and **Qiymat** inputs; confirmed extra rows print in the contract.
G17. Preview (`e-contract/preview/`): warning banner **Mazkur shartnoma tasdiqlanmagan hisoblanadi.** The clauses reflect the typed values. **PDF sifatida saqlash** downloads a real PDF (check the file opens and contains the name and the number). **Chop etish** opens the print dialog. **Qoralama sifatida saqlash** keeps the draft.
G18. **Xodimga imzolash uchun yuborish** finalizes: employee created, contract stored, hire order created with the QR, and the seat becomes occupied.
G19. Order date earlier than contract date is blocked at the send step with the same warning, and nothing is created.

### H. Foreign and stateless citizens
H1. Status choices: **Fuqaroligi bo‘lmagan shaxs**, **Yashash uchun ruxsatnomasi mavjud chet el fuqarosi (O‘zbekiston rezidenti)**, **Chet el fuqarosi (O‘zbekiston norezidenti)**. Exactly one is selected.
H2. Stateless: country field is hidden and not required; passport is optional with the hint **Fuqaroligi bo‘lmagan shaxs uchun pasport majburiy emas**. Resident / non-resident: country is required.
H3. JShShIR for foreigners: test the length rules and the alphanumeric passport (e.g. `A123`, `0000000`, `AB 12`). Report any value the server accepts that the UI rejects, and the reverse.
H4. Birth date for foreigners uses Kun / Oy / Yil dropdowns (spec). A text field is a defect.
H5. **Qidirish** with a known PINFL (e.g. one of the seed PINFLs) returns the person: F.I.Sh., birth date, gender. Unknown PINFL → message, and the user can type the data by hand.
H6. Empty PINFL and passport → sensible error, no crash. Check the JSON endpoint (`hire/<id>/lookup/`) returns valid JSON for hits and misses.
H7. After Qidirish fills the fields, the record saves and appears in the list. Saving a foreign hire without the required fields is blocked.

### I. Employee card (Xodim kartochkasi)
I1. Header: full name, green **Aktiv** badge (or red **Ishdan bo‘shagan** after dismissal), department · position.
I2. Six tabs in this order: Shaxsiy ma’lumotlar, Aloqa ma’lumotlari, Ish joyi, Mehnat shartnomasi, Ish rejimi va ta’til, Hujjatlar. Switching tabs keeps data.
I3. **One** Saqlash button at the bottom saves every tab. Editing a field on one tab and saving from another keeps the edit.
I4. Shaxsiy: Familiyasi *, Ismi *, Otasining ismi, Tug‘ilgan sanasi *, Jinsi *, Fuqaroligi (read-only), passport series/number *, JShShIR *. Required blanks show errors on save.
I5. Aloqa: phone, e-mail, address. Phone format check if any (report inconsistencies).
I6. Ish joyi: Bo‘lim dropdown, Lavozim (read-only), Stavka, Ish haqi (gross) with the staff-table checkbox that disables the amount.
I7. Mehnat shartnomasi: summary shows the form type, status label (e.g. **Xodimga imzo uchun yuborilgan**, **Imzolangan**, **Bekor qilingan**), links **Shartnomani ko‘rish** and **PDF**. Contract number and dates are editable.
I8. Ish rejimi va ta’til: schedule and vacation from the wizard.
I9. Hujjatlar: table with #, Hujjat nomi, Sana, Holati, Amallar. The generated contract and the hire order appear automatically. **+ Hujjat qo‘shish** uploads a file (test PDF and a .exe — the .exe must be rejected or at least not executed; report if accepted without a clear reason). Download the uploaded file; the file content must match.
I10. Document sign: a document whose status is not **Imzolangan** shows the sign button; pressing it marks it signed. After signing, the contract status on the card updates, and the button disappears.
I11. Document delete: removes the row and the file. Generated order PDFs must be protected (report if deletable without warning).
I12. Document view: `documents/<id>/` shows the rendered contract or order. The QR code on an order links to `verify/<uuid>/`, which works without login and shows number, date, employee, and organization.
I13. Dismissed employee: card shows dismissal date and the **Ishdan bo‘shagan** badge; editing is disabled (fieldset disabled).

### J. Dismissal (Ishdan bo‘shatish)
J1. The **Ishdan bo‘shatish** button is on the card (red). Opening it shows the modal.
J2. Fields, all required: Mehnat shartnomasini bekor qilish sanasi (Kun/Oy/Yil), Buyruq raqami, Buyruq sanasi (Kun/Oy/Yil), Sabab (dropdown).
J3. Reason list is exactly the Labour Code items from the spec, ending with **Boshqa**. The mockups (image64/65) do not show a text field under **Boshqa**, so the app has none. Record this as a spec clarification (BLOCKED on client decision), not as a defect, unless the client says the field is required.
J4. Confirm stays disabled until all required fields are valid (or shows the error). Cancel closes the modal with no change.
J5. Confirm: status becomes **Ishdan bo‘shagan**; a dismissal order PDF appears in Hujjatlar; the contract status becomes cancelled; the seat becomes vacant again and can be hired again; the record is not deleted.
J6. The dismissed person stays visible in the department list (greyed, with badge) only for the current calendar year. Test by setting the dismissal date in a past year (via a test or the database copy) and confirm they move to the archive.
J7. Archive (`archive/`): lists dismissed people from previous years. Search or filter if the UI offers it. Opening a card works.
J8. Dismissal of an already-dismissed person is refused.

### K. Payroll tab and other modules
K1. **Maosh hisoblash / tabel** shows the empty state text and the mode tab is active on that page.
K2. `payroll/` and `pit-social/` load without errors. `orders/` loads (route still exists) — note whether it is reachable from the UI.

### L. Cross-cutting checks
L1. Date formats: every date input accepts dd.mm.yyyy; invalid dates such as 31.02 are rejected everywhere.
L2. Money and stavka: no value shows a dot as a decimal separator in the HR UI (stavka uses a comma).
L3. Every destructive action (dismiss, delete seat, delete document, discard draft) asks for confirmation.
L4. Browser back/forward after saving does not resubmit the form (PRG pattern). Refreshing a success page does not create duplicates.
L5. Responsive: at 1280 px, 1024 px, and a phone width (≈400 px), the department table, seat table, card tabs and wizard stepper stay usable (no overlap, horizontal scroll where needed).
L6. Accessibility basics: every input has a label; errors are readable; the Tab key reaches every button in the modals; Escape closes modals.
L7. Security basics: CSRF token present on every POST form (check the HTML); a POST without the token is rejected; a user cannot open another company’s records by changing the id in the URL (if multi-company is in scope — report what you observe).
L8. Upload safety: oversized file rejected with a message, not a 500.
L9. No 500 errors and no Python tracebacks in the console during the whole pass. Check the server output after each area.
L10. Language: switch to RU and EN on HR pages. Report crashes or mixed-language text on the same screen (known gap: HR 2 screens are Uzbek only, so the page should still render).

============================================================
AUTOMATED CHECKS
============================================================
1. Run the full HR tests and the whole project tests: `manage.py test`. Record totals.
2. Run `manage.py check` and report any warnings other than the known harmless “staticfiles directory” warning.
3. Read `hr/tests.py` and list any HR2 rule above that has NO automated test. Add those to your report as coverage gaps (do not write new tests unless asked).

============================================================
REPORT FORMAT
============================================================
Deliver one report:

1. **Summary**: test count, PASS / FAIL / BLOCKED totals per area (A–L), automated test totals, and a go / no-go recommendation for the HR module.
2. **Defects**, one block each, sorted by severity:
   - ID (e.g. HR-BUG-001), area and test case ID
   - Severity: Blocker (data loss, security, crash, wrong money or stavka), Major (a spec rule broken), Minor (wording, layout), Cosmetic
   - Preconditions and test data (PINFL, names, seat id)
   - Steps to reproduce
   - Expected (quote the spec or mockup number where possible, e.g. “image6”)
   - Actual
   - Evidence (screenshot path or the response snippet)
3. **Spec traceability**: a table mapping each HR 2 section (1–16 in the prompt) to the test cases that cover it, and the status.
4. **Coverage gaps**: rules with no test (from the automated check) and manual areas you could not reach.
5. **Blocked items**: anything you could not test and the reason (for example a missing browser, or the foreign box that needs JavaScript).

Do not stop at the first bug. Test the whole list, then report.

============================================================
DONE WHEN
============================================================
- Every test case in areas A–L is marked PASS, FAIL, or BLOCKED with evidence.
- Every defect is reproducible with written steps.
- The automated suite results are recorded.
- The report has a clear go / no-go line.
