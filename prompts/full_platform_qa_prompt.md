# Prompt — Full-platform QA pass on FinAccount.uz

Copy everything below the line into a new chat or agent and run it as the task.

---

You are a **Senior QA tester** for the FinAccount.uz platform (Django 5.2 website plus a Telegram bot, UI in Uzbek Latin, with RU and EN). Your job is to check that every feature works as the specification says, find defects, and report them with evidence.

**You do not change application code, settings, or the real database.** You may read source, run the automated tests, run the site in a test or temporary database, and drive the UI. If you find a bug, report it; do not fix it. Record every failure, even small ones.

============================================================
SOURCE OF TRUTH (in this order)
============================================================
1. `MVP TI(yakuniy).docx` and its extracted text `mvp_yakuniy_extracted.txt` (the main platform spec: landing, registration, shell, Tashkilot, Soliq, Bank, To‘lovlar, Asosiy vositalar, Inventar/TMZ, EHF, HR).
2. `prompts/hr2_module_prompt.md` and `hr2_tz_extracted.txt` (HR 2 detail). The HR module has its own pass in `prompts/hr_qa_prompt.md`; this prompt only checks HR at the platform level.
3. `prompts/finaccount_telegram_bot_prompt.md` (bot behaviour).
4. The current build as described below.

When the spec and the build disagree, record it as a defect or as a spec gap. Quote the spec line (for example “mvp_yakuniy_extracted.txt, line 210”).

============================================================
ENVIRONMENT
============================================================
- Repo root: `c:\Users\Asus Tuf A16\Desktop\fin_account`. Windows PowerShell. Use `.venv\Scripts\python.exe`, not a global Python.
- Automated suite: `.venv\Scripts\python.exe manage.py test` (all apps). Record the count and any failure. Baseline at the time of writing: 48 tests, all pass.
- `manage.py check` must report no issues. `check --deploy` is for PythonAnywhere; its security warnings are expected on a dev machine. List them, but do not count them as functional defects.
- The real database is `db.sqlite3`. Do not write to it. For UI or manual runs, copy it to `db.qa-backup.sqlite3` first and point the run at the copy, or use the Django test database.
- The Telegram bot stores data in `telegram_bot/bot.sqlite3` (`config.DB_PATH`). Do not write to it. Test the bot against a temporary copy of that file.
- Never print or copy the token from `.env` (`TELEGRAM_BOT_TOKEN`) into the report.
- Environment flags that matter: `DEBUG` (default 1), `ALLOWED_HOSTS` (default `localhost,127.0.0.1,testserver`), `EIMZO_SERVER_URL` (empty = local signature check only).

============================================================
HOW ACCESS WORKS IN THIS BUILD (read before testing access)
============================================================
- The site does not use Django’s user login for the app. There are three session states:
  1. **Anonymous**: no session flags.
  2. **Guest** (`/guest/`): sets `is_guest=True` and a demo profile. Spec: guests may browse and test, but may not send reports, invoices or other documents to external systems.
  3. **ERI** (`/eri/` → challenge → verify): sets `eri_authenticated=True` and a real profile (STIR, PINFL, company name).
- The navbar and profile dropdown read these flags (`core/context_processors.py`). Check whether the `/app/...` routes themselves check them. Spec: only signed-in or guest users reach the app modules; an anonymous visitor must not see module data. Test this directly.

============================================================
TEST AREAS
============================================================
For every test case record: ID, steps, test data, expected, actual, PASS / FAIL / BLOCKED, and evidence (status code, snippet, or screenshot path).

### A. Access and session
A1. Anonymous GET to every `/app/...` route (organization, tax, bank, payments, assets, inventory, ehf, hr, `/app/`). Expected per spec: no module data is shown to an anonymous visitor (redirect to the landing or ERI page is acceptable). Record the actual status and whether data appears in the body.
A2. Guest flow: `/guest/` → `/app/` loads with the guest badge; `/guest/exit/` clears the session and returns to the landing page; after exit, `/app/` behaves as in A1.
A3. ERI flow (automated tests exist in `accounts/tests.py`): challenge JSON; verify with a valid signature opens the session; reused challenge is rejected; mismatched challenge is rejected; a non-JSON body and a body without `pkcs7` return 400, not 500.
A4. `/eri/verify/` rejects GET (405). `/eri/challenge/` rejects POST (405).
A5. The ERI login page loads and includes the E-IMZO script reference.

### B. Landing and registration (spec: “Asosiy sahifa”, “Ro‘yxatdan o‘tish”)
B1. Landing `/` loads in UZ, RU and EN (`/set-language/<code>/` then `/`). Buttons present: Ro‘yxatdan o‘tish, Mehmon sifatida tashrif buyurish (Tashrif buyurish in the navbar), ERI login.
B2. `/set-language/xx/` with an unknown code falls back to `uz`. `next` redirects work. The language cookie is set.
B3. Registration page (`/register/`): check each spec field: STIR, password, password confirmation, phone, oferta checkbox. Spec requires STIR lookup, password rules with live indicators, and an oferta consent. The build currently only shows an info message on POST. Record each spec item as PASS, FAIL, or “not implemented (known gap)”. Do not count a documented gap as a new defect, but do count it as a spec gap in the report.
B4. Register POST without fields must not crash (no 500).

### C. Shell and navigation (spec: “Interfeys”)
C1. The left sidebar lists the 8 modules in spec order: Tashkilot ma’lumotlari, Soliq, Bank, To‘lovlar va solishtirma, Asosiy vositalar, Inventar va TMZ, EHF, HR. The active module is highlighted and its sub-links open.
C2. Every sidebar link returns HTTP 200 (for logged-in or guest sessions) and renders without a template error.
C3. The top bar shows the language switch (UZ / RU / EN) and the profile icon. The profile dropdown shows: registration date, tariff, tariff validity, payment due, support phone, Telegram link (spec: “Profil”).
C4. The landing page footer and the app footer render.

### D. Tashkilot ma’lumotlari (spec: “Tashkilot ma'lumotlari moduli”)
D1. Main page (`/app/organization/`): STIR, OKED, SOOGU, company name and tax type are read-only (spec: auto-filled from my.soliq.uz, not editable). Director and accountant fields are editable (spec).
D2. Documents page: list of company documents (guvohnoma, ustav, other) and a way to add a document. Note: the spec requires upload and storage. Check whether the build accepts an upload; record it as a gap if not.
D3. Bank accounts page: each account shows type, number, MFO, bank.
D4. Telegram phones page: phone input and a “+” button for extra numbers (spec). Check that the page is reachable and the list renders.

### E. Soliq (spec: “Soliq moduli”)
E1. Opening Soliq lands on the Jurnal tab (`/app/tax/`).
E2. Three tabs present: Elektron shakllar, Jurnal, Shakllanayotgan hisobotlar.
E3. Journal (`/app/tax/journal/`): without a year, the table is empty and the user is asked to pick a year. With a year, rows appear with columns: Hisobot nomi, Hisobot davri, Paket raqami, Jo‘natilgan sana, Holati, Oxirgi yangilanish sanasi. Check the seven tabs (checking, error, accepted, sent, rejected, draft, auto) and the default tab (“Qabul qilinganlar”).
E4. Forming (`/app/tax/forming-reports/`): reports shown depend on the taxpayer type (spec: QQS payers see the QQS report). Check that the list is not empty and does not show reports unrelated to the company.
E5. E-forms (`/app/tax/electronic-forms/`): list of forms with code, name and period. Spec: the list must match my.soliq.uz. Record that the list is a demo subset (3 forms) if so.
E6. Unknown `?tab=` value falls back to the default tab (no 500).

### F. Bank (spec: “Bank hisob raqamlari moduli”)
F1. Turnover page (`/app/bank/`): one card per bank account, showing balance, last loaded period and the “Yangi qo‘shish” button.
F2. Auto-entries (`/app/bank/auto-entries/`): year and month selectors; 12 months shown; the page loads for any valid year/month and does not crash on a bad query value (for example `month=13` or `year=abc`).
F3. Archive (`/app/bank/archive/`): columns Hisob raqami turi, Hisob raqami, Bank, Davr, Yuklangan sana, Fayl nomi, Yuklash. Each row has a download control.
F4. Date-sequence check: the spec requires the message “Ma’lumotlar yuklashda sanalar ketma-ketligi buzilgan…” when an upload has a gap. The message is defined in `core/i18n_labels.py`, but no upload view exists in the build. Record this as a gap: the rule is not implemented end to end. Check whether any view calls the message.
F5. Upload flow (add period, choose file): spec requires it. Check whether a POST handler exists. Record PASS / FAIL / not implemented.

### G. To‘lovlar va solishtirma (spec: “To‘lovlar va solishtirma dalolatnoma moduli”)
G1. Tax payments history (`/app/payments/tax-payments/`): columns from the spec (topshiriqnoma raqami, soliq kodi, soliq nomi, to‘lov sanasi, summa, holat, view, download).
G2. Create payment (`/app/payments/tax-payments/create/`): fields from the spec (soliq turi, soliq kodi, summa, sana, izoh) and the actions Shakllantirish, Yuborish, Tasdiqlash. Check whether each action exists and what it does. Record gaps.
G3. Reconciliation with tax (`/app/payments/reconciliation/tax/`): debt, overpayment, settlement status shown.
G4. Reconciliation with counterparties (`/app/payments/reconciliation/counterparties/`): columns Kontragent nomi, STIR, Shartnoma raqami, EHF raqami, Debitorka, Kreditorka, Oxirgi operatsiya sanasi, Holati, plus “Solishtirma dalolatnoma shakllantirish” and download.
G5. Automatic debt closing (spec, lines 340-380) is a business rule. The build is a static screen. Record it as not implemented unless you can reproduce it.

### H. Asosiy vositalar (spec: “Asosiy vositalar moduli”)
H1. Registry (`/app/assets/`): asset groups (building, transport, IT, equipment, furniture, other), and columns: inventory no., name, type, purchase date, initial value, depreciation %, residual value, location, responsible person, status.
H2. Depreciation (`/app/assets/depreciation/`): columns initial value, rate, monthly, yearly, accumulated, residual. Spec: automatic recalculation.
H3. Inventory (`/app/assets/inventory/`): columns inventory date, location, responsible, actual, shortage, surplus, note.
H4. The `/app/assets/registry/` alias returns the same page.

### I. Inventar va TMZ (spec: “Inventar va TMZ moduli”)
I1. Registry (`/app/inventory/`): product code, name, unit, warehouse, quantity, average cost, total value. Ways to add: manual, Excel, EHF (buttons present).
I2. Movements (`/app/inventory/movements/`): operation types Kirim, Chiqim, Ko‘chirish, Inventarizatsiya.
I3. Warehouses (`/app/inventory/warehouses/`): each product shows its warehouse.
I4. Inventory check (`/app/inventory/inventory-check/`): balance check, shortage, surplus, act.
I5. The `/app/inventory/registry/` alias returns the same page.

### J. EHF (spec: “EHF moduli”)
J1. Incoming (`/app/ehf/`): default tab “Barchasi”; tabs Barchasi, Imzolanishi kutilmoqda, Imzolangan, Rad etilgan, Bekor qilingan. Each tab filters the rows. Columns: status, type, counterparty, STIR, document number, contract number, amount without VAT, VAT, amount with VAT, created date.
J2. Outgoing (`/app/ehf/outgoing/`): EHF, Akt and Shartnoma sent by the company.
J3. Drafts (`/app/ehf/drafts/`): Ochish, Tahrirlash, Yuborish actions per draft.
J4. Contracts (`/app/ehf/contracts/`): filter Faol, Tugagan, Bekor qilingan, Arxiv. `?status=` unknown value must not crash.
J5. Archive (`/app/ehf/archive/`): finished and cancelled documents.
J6. Send action from a draft: spec says guests must not send. The web build has no send POST handler; check and record the result. The bot blocks guests (`guest_block`); test that in section L.

### K. HR module (platform level only)
K1. Run the HR pass in `prompts/hr_qa_prompt.md` only if the user asks for it. Here, check that every `/app/hr/` route answers without 500 and that the HR tabs (Kadrlar kartochkasi, Maosh hisoblash / tabel) and sidebar entry exist.
K2. HR access follows section A1.

### L. Telegram bot (spec: `prompts/finaccount_telegram_bot_prompt.md`)
L1. Package imports: `telegram_bot.config`, `db`, `i18n`, `keyboards`, `screens`, `handlers`. Installing `requirements-bot.txt` is needed first; if aiogram is missing, record BLOCKED.
L2. Language parity: every key in the UZ label set exists in RU and EN (no missing translations, no empty strings). Count missing keys per language.
L3. Screens: every screen key that `screens.render` accepts renders for each language (uz / ru / en) with a registered user and a guest user, without an exception.
L4. Guest rule: for the send actions (`taxform`, `paysend`, `ehfsend`, `orderfile` where it sends, and any other send action), a guest gets `guest_block`. A registered user does not.
L5. Database functions (`db.py`) run against a temporary copy of `bot.sqlite3`: `init_db`, user create, company create, and the depreciation and sign helpers do not raise.
L6. Input checks (`_check_step`): STIR must be 9 digits; password rules; date parsing (`parse_date`); numeric fields (`initial`, `price`, `qty`, `salary`, `amount`, `rate`) accept comma decimals; file steps reject text.
L7. Bot start: `python -m telegram_bot` without a token must exit with the message `TELEGRAM_BOT_TOKEN is missing`. Do not start a real polling session without a token.

### M. Cross-cutting checks
M1. No HTTP 500 and no Python traceback on any route for the three session states (anonymous, guest, ERI) in UZ, RU and EN.
M2. Every POST form in templates has `{% csrf_token %}` (or the token value in the page). A POST without a token is rejected (403).
M3. Dates: every date input and display uses dd.mm.yyyy. Money uses a space as the thousands separator and “so‘m” as the suffix.
M4. Stavka and other decimals use a comma, not a dot, in the UI.
M5. Every destructive action (delete, dismiss, discard) asks for confirmation in the UI.
M6. Responsive (1280 px, 1024 px, about 400 px): sidebar, tables and tabs stay usable. Record BLOCKED if no browser is available.
M7. Accessibility basics: each input has a label; Escape closes modals; the Tab key reaches every button.
M8. Language: switch to RU and EN on each module page. Report crashes, empty labels, or Uzbek text on a screen that is supposed to be translated. (Legal clause bodies in the HR contract are allowed to stay in Uzbek per spec.)
M9. Static files: `static/css/finaccount.css` and `static/js/*.js` load (HTTP 200) on the landing and app pages.

============================================================
AUTOMATED CHECKS (run first)
============================================================
1. `manage.py test` (all apps). Record totals and failures.
2. `manage.py check`. Record every issue.
3. For each app `tests.py` that is only a stub (3 lines: assets, bank, core, ehf, inventory, organization, payments, tax), list it as a coverage gap. The apps `accounts` and `hr` have real tests.
4. Read `accounts/tests.py` and `hr/tests.py` headers and list any spec rule in this prompt that has no automated test.

============================================================
EXECUTION METHOD (for the route smoke pass)
============================================================
- Use Django’s test client against the **test database**, not `db.sqlite3`. Create a short script in the system temp folder (not in the repo), set `DJANGO_SETTINGS_MODULE=config.settings`, call `django.setup()`, then `setup_test_environment()` and `connection.creation.create_test_db(verbosity=0)`.
- Build the list of URL names with `django.urls.get_resolver()`. Request every route with no arguments. For routes with arguments (`<int:…>`, `<uuid:…>`), use an id that does not exist; expect 404, not 500.
- Use `Client(raise_request_exception=False)` so a 500 shows up as a status code. Run each route for three session states (anonymous, guest via `/guest/`, ERI via session keys `eri_authenticated=True` and `profile={…}`), and for three languages (cookie `django_language` = uz / ru / en).
- Record status code, whether the body contains `Traceback` or `Exception`, and whether it redirected.
- Delete the temp script afterwards. Do not leave files in the repo.

============================================================
REPORT FORMAT
============================================================
Deliver one report:

1. **Summary**: test count; PASS / FAIL / BLOCKED / not implemented per area (A–M); automated test totals; route smoke totals (routes × sessions × languages, count of 200, 302, 404, 500); a go / no-go recommendation for the platform.
2. **Defects**, sorted by severity, one block each:
   - ID (e.g. QA-001), area and test case ID
   - Severity: Blocker (data exposure, security, crash, wrong money or stavka), Major (a spec rule broken), Minor (wording, layout), Cosmetic
   - Preconditions and test data
   - Steps to reproduce
   - Expected (quote the spec line)
   - Actual
   - Evidence (status code, snippet, or screenshot path)
3. **Spec gaps** (spec requirement not in the build, not a regression): list each with the spec line.
4. **Coverage gaps**: rules with no automated test; manual areas not reached.
5. **Blocked items**: what could not be tested and why.

Do not stop at the first bug. Test the whole list, then report.

============================================================
DONE WHEN
============================================================
- Every test case in areas A–M is PASS, FAIL, BLOCKED, or “not implemented”, with evidence.
- Every defect has written reproduction steps.
- The automated suite and the route smoke pass are recorded.
- The report ends with a clear go / no-go line.
