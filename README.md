# FinAccount.uz — MVP (yakuniy)

Traditional Django UI based on `MVP TI(yakuniy).docx`.

## Run (venv)

```bash
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Open http://127.0.0.1:8000/

## PythonAnywhere (`finaccount.pythonanywhere.com`)

Use `config.settings_pa` on the server. Copy `.env.example` to `.env` and set a real `SECRET_KEY`. Then migrate, `collectstatic`, point the Web app WSGI file at this project, map `/static/` to `staticfiles`, and Reload.

**Before every `migrate` on a server with real data, back up the database** (`cp db.sqlite3 db.sqlite3.bak-$(date +%F)`; the backup is git-ignored). HR migrations `0006`/`0007` only remove legacy auto-seeded payroll demo rows (rows that stored display strings such as `work_type`); user-entered payroll inputs and month snapshots are kept. Migration `0007` also seeds the official 2026 production calendar.

**HR demo data:** only guest sessions get the demo company automatically. For a registered/admin session create it explicitly with `python manage.py seed_hr_demo`.

## Admin / developer sign-in

The landing page has an **Admin sifatida kirish** button (`/admin-login/`). The admin account opens every
module with no restrictions (nothing is blocked the way it is for guests) and uses the normal user UI.

Credentials are read from `.env` and are never stored in the repository:

```
FINACCOUNT_ADMIN_LOGIN=...
FINACCOUNT_ADMIN_PASSWORD_HASH=...
```

Create or change them with `python manage.py make_admin_hash` (it asks for the password, hidden, and prints both
lines). On PythonAnywhere add the same two lines to the server's `.env` and reload. If either value is empty the
admin sign-in is off. After 5 wrong attempts an address is locked for 15 minutes, and an admin session lasts 8 hours.

## Modules in sidebar

1. **Tashkilot ma’lumotlari** — asosiy ma’lumotlar, hujjatlar, bank hisoblari, Telegram
2. **Soliq** — elektron shakllar, jurnal, shakllanayotgan hisobotlar
3. **Bank** — aylanma, avto-provodka, arxiv (+ sana ketma-ketligi tekshiruvi)
4. **To‘lovlar va solishtirma** — to‘lovlar tarixi/shakllantirish, soliq va kontragent solishtirma
5. **Asosiy vositalar** — reyestr, amortizatsiya, inventarizatsiya
6. **Inventar va TMZ** — reyestr, kirim-chiqim, omborlar, inventarizatsiya
7. **EHF** — kiruvchi/chiquvchi/loyiha/shartnomalar/arxiv
8. **HR** — xodimlar, ish haqi, JShDS, buyruqlar arxivi

## Telegram bot

Same modules as the website, in `telegram_bot/`. Token stays in `.env` as `TELEGRAM_BOT_TOKEN` (see `.env.example`).

```bash
.\.venv\Scripts\activate
pip install -r requirements-bot.txt
python -m telegram_bot
```

Create the bot in BotFather, paste the token into `.env`, then open the bot in Telegram and send `/start`.

## Notes

- Landing: ERI key sign-in, Register / Guest, UZ/RU/EN
- App shell: blue sidebar + topbar profile + watermark
- Demo data is in views (no my.soliq.uz / my.mehnat.uz live APIs yet)
- Guest can browse UI; send/report integrations are deferred
