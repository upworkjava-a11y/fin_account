# Prompt — FinAccount premium UI pass (all sections)

Copy everything below the line into a new chat or agent and run it as the task.

---

You are a senior product designer and senior Django front-end engineer working in the existing FinAccount.uz repository (Django 5.2, server-rendered templates, one main stylesheet `static/css/finaccount.css`, SQLite, UZ | RU | EN). Your job is to make the **whole product look and feel like an expensive, carefully built financial SaaS** — the kind of product a bank, a Big-4 audit firm, or a large holding would pay for — **without changing what the product does**.

This is a **visual and interaction quality pass**, not a rewrite. Every page, form, filter, table column, button, URL, and form field name that exists today must still exist and still work when you finish.

## 0. WHAT "EXPENSIVE" MEANS HERE

Expensive software does not look expensive because of gradients or animations. It looks expensive because **nothing is accidental**. Apply these principles everywhere:

1. **Restraint.** One primary color, one accent at most, a disciplined neutral scale. Color is used to mean something (action, status, risk), never as decoration.
2. **Rhythm.** Every gap, padding, and margin comes from one spacing scale. Two cards side by side have identical padding. Labels sit the same distance above every input on every page.
3. **Typography does the work.** Clear hierarchy from size and weight, not from color and boxes. Numbers are tabular and right-aligned. Long text never runs edge to edge.
4. **Quiet depth.** Soft, layered shadows and hairline borders instead of heavy outlines. Surfaces read as paper on a desk, not as boxes drawn with a marker.
5. **Consistency over novelty.** A button, a table, a tab, a chip, and an empty state look identical in HR, EHF, Bank, and Tax. A user who learns one module already knows the others.
6. **Details that cost time.** Focus rings, hover states, disabled states, loading states, empty states, error states, truncation with tooltips, sticky table headers, keyboard support. Cheap products skip these; expensive ones never do.
7. **Calm motion.** 120–200 ms transitions on hover, focus, open, and close. No bouncing, no spinning logos, no parallax.
8. **Trust signals.** Exact number formatting, correct dates, correct language on every label, no layout jumps, no overlapping text, no clipped icons, no horizontal page scroll.

If a change makes the screen louder, it is probably wrong. If it makes the screen calmer and clearer, it is probably right.

## 1. HARD RULES (DO NOT BREAK)

- **Stack stays the same.** Django templates + one CSS file (you may split it into a few files under `static/css/` and import them, see §3). No React, Vue, Tailwind build, SASS build, npm, or bundler. Vanilla JS only, small and inline or in `static/js/`.
- **No behavior change.** Do not rename URLs, views, form field `name`s, query parameters, model fields, or element `id`s used by JavaScript. Do not remove any column, filter, status tab, button, or section "because it looks cleaner".
- **Keep class names that JS or tests rely on** (for example `ehf-pick`, `ehfAll`, `ehfDownload`, `ehf-click`, `ehf-file`, payroll section tabs, the HR stepper). Search with `rg` before renaming any class; if you rename, update every template and script that uses it.
- **All three languages.** Every new label, tooltip, empty state, and aria-label must exist in UZ, RU, and EN in the existing label/i18n dictionaries (`core/i18n_*`, `ehf/labels.py`, the HR label sources). Never hard-code Russian or Uzbek text in a template.
- **Uzbek Latin characters must render correctly**: `o‘`, `g‘`, `ʼ` (U+2018 / U+02BC). Check them in headings, buttons, PDFs, and Excel exports.
- **Integrations stay off.** Do not call didox.uz, soliq.uz, banks, payment gateways, or any external API. `DIDOX_API_BASE` stays empty. Never store full card numbers or CVV (brand + last 4 digits only).
- **Secrets stay in `.env`.** Do not touch or commit `.env`. Do not commit `_extract_hr2.py`, `core/dev_login.py`, `hr/_qa_*.py`, `hr3_image_vision_notes.md`, `db.sqlite3*`.
- **Tests must pass** (`python manage.py test`) except failures that already existed before you started; list those explicitly in your report.
- **No new external CDN dependencies** at runtime. Fonts and icons are self-hosted under `static/`.
- **Accessibility does not regress.** Contrast ≥ 4.5:1 for text, ≥ 3:1 for UI borders and icons, visible keyboard focus everywhere.

## 2. CURRENT STATE — WHAT MAKES IT LOOK CHEAP TODAY

Fix every item in this list. Verify each one on screen before and after.

1. **Emoji icons** in the sidebar (📊 🏢 📑 🏦 💳 🏗️ 📦 📄 👥), EHF tabs (⬇ ⬆ ✎ 🔖), and buttons. Emojis render differently on every OS and instantly cheapen a finance product. Replace them all with one consistent SVG icon set (§5.12).
2. **Hard-coded colors scattered in CSS** (`#0f63e6`, `#14284b`, `#d6dee9`, `#e8f1fc`, `#5b6676`, …) next to the token `--fa-primary: #1677ff`. Two different "primary blues" are visible on the same page. Collapse every color into tokens (§3).
3. **Native browser controls left raw**: `<input type="file">` ("Choose File / No file chosen" in the OS language), native `<select>` arrows, native date pickers showing `mm/dd/yyyy` on a Russian/Uzbek page. Style them consistently and set the correct `lang` on `<html>` so date inputs follow the UI language.
4. **Inconsistent control heights**: some inputs 32 px, some 38 px, buttons 34–44 px. One control height scale (§3.6).
5. **Wide tables** (EHF has 13 columns, payroll sections are wider) with no sticky header, no sticky first column, no scroll affordance, and cramped cells.
6. **Tabs that look different in every module** (HR mode tabs, payroll section grid, EHF pill tabs, module tabs partial). One tab system (§5.6).
7. **Empty, loading, and error states** are plain text lines or missing.
8. **Numbers** are not consistently tabular or right-aligned; thousand separators vary.
9. **Flash messages** look like default alerts; no toast system.
10. **Landing, login, and register pages** look like a template, not like a bank-grade product.
11. **PDF and Excel exports** use default fonts and no brand header.
12. Font is loaded from Google Fonts via `@import` (render-blocking, privacy, offline issues). Self-host it.

## 3. DESIGN TOKENS (BUILD THIS FIRST)

Create the token layer at the top of `static/css/finaccount.css` (or `static/css/tokens.css` imported first). **After this step, no component rule may contain a raw hex color, raw shadow, or raw pixel spacing except inside the token block.**

### 3.1 Brand color

Keep the FinAccount blue family, but make it deeper and more confident:

```css
--fa-primary-50:  #eef4ff;
--fa-primary-100: #dbe7ff;
--fa-primary-200: #bcd2ff;
--fa-primary-300: #8eb3ff;
--fa-primary-400: #5a8cff;
--fa-primary-500: #2f6bff;
--fa-primary-600: #1f56e6;   /* main action */
--fa-primary-700: #1a45b8;   /* hover/pressed */
--fa-primary-800: #18398f;
--fa-primary-900: #142c66;
```

Map the existing names to the scale so nothing breaks: `--fa-primary: var(--fa-primary-600); --fa-primary-dark: var(--fa-primary-700);`.

### 3.2 Neutral scale (cool slate, slightly blue)

```css
--fa-gray-0:   #ffffff;
--fa-gray-25:  #fbfcfe;
--fa-gray-50:  #f6f8fb;   /* app background */
--fa-gray-100: #eef1f6;
--fa-gray-200: #e3e8ef;   /* hairline borders */
--fa-gray-300: #cfd6e1;   /* input borders */
--fa-gray-400: #a3adbd;
--fa-gray-500: #6f7b8f;   /* muted text */
--fa-gray-600: #535e72;
--fa-gray-700: #3a4457;   /* secondary text */
--fa-gray-800: #232b3b;
--fa-gray-900: #111827;   /* primary text */
```

Map: `--fa-bg: var(--fa-gray-50); --fa-text: var(--fa-gray-900); --fa-muted: var(--fa-gray-500); --fa-border: var(--fa-gray-200);`.

### 3.3 Sidebar / navy surface

```css
--fa-navy-950: #071426;
--fa-navy-900: #0b1d36;   /* sidebar */
--fa-navy-800: #12294a;   /* sidebar hover */
--fa-navy-700: #1a365f;   /* sidebar active background */
--fa-navy-line: rgba(255, 255, 255, 0.08);
```

### 3.4 Semantic colors (each with bg / border / text)

Define `success`, `warning`, `danger`, `info`, `neutral`, each as `-bg`, `-border`, `-text`, `-solid`. Use them for document statuses, risk levels, payroll validation, bank reconciliation results, tax deadlines. Example:

```css
--fa-success-bg: #ecfdf3; --fa-success-border: #abefc6; --fa-success-text: #067647; --fa-success-solid: #17b26a;
--fa-warning-bg: #fffaeb; --fa-warning-border: #fedf89; --fa-warning-text: #b54708; --fa-warning-solid: #f79009;
--fa-danger-bg:  #fef3f2; --fa-danger-border:  #fecdca; --fa-danger-text:  #b42318; --fa-danger-solid:  #f04438;
--fa-info-bg:    #eff8ff; --fa-info-border:    #b2ddff; --fa-info-text:    #175cd3; --fa-info-solid:    #2e90fa;
```

### 3.5 Spacing (4 px base)

`--sp-0: 0; --sp-1: 4px; --sp-2: 8px; --sp-3: 12px; --sp-4: 16px; --sp-5: 20px; --sp-6: 24px; --sp-8: 32px; --sp-10: 40px; --sp-12: 48px; --sp-16: 64px;`

Rules: card padding `--sp-6` (desktop) / `--sp-4` (mobile); gap between stacked cards `--sp-6`; gap between form fields `--sp-4` horizontal, `--sp-5` vertical; label-to-input `--sp-2`.

### 3.6 Control sizes

`--ctl-sm: 32px; --ctl-md: 40px; --ctl-lg: 48px;` Every input, select, date input, button, and chip uses one of these heights. Default is `--ctl-md`. Table toolbars use `--ctl-sm`. Landing hero CTA uses `--ctl-lg`.

### 3.7 Radius

`--r-xs: 4px; --r-sm: 6px; --r-md: 8px; --r-lg: 12px; --r-xl: 16px; --r-full: 999px;` Inputs and buttons `--r-md`; cards `--r-lg`; modals and landing feature cards `--r-xl`; chips, badges, pills `--r-full`.

### 3.8 Shadows (layered, low-opacity, navy-tinted)

```css
--sh-xs: 0 1px 2px rgba(16, 24, 40, 0.05);
--sh-sm: 0 1px 3px rgba(16, 24, 40, 0.08), 0 1px 2px rgba(16, 24, 40, 0.04);
--sh-md: 0 4px 8px -2px rgba(16, 24, 40, 0.08), 0 2px 4px -2px rgba(16, 24, 40, 0.04);
--sh-lg: 0 12px 16px -4px rgba(16, 24, 40, 0.08), 0 4px 6px -2px rgba(16, 24, 40, 0.03);
--sh-xl: 0 20px 24px -4px rgba(16, 24, 40, 0.08), 0 8px 8px -4px rgba(16, 24, 40, 0.03);
--ring: 0 0 0 4px rgba(47, 107, 255, 0.18);
```

Cards: border `1px solid var(--fa-gray-200)` + `--sh-xs`. Hovered interactive cards: `--sh-md`. Dropdowns and popovers: `--sh-lg`. Modals: `--sh-xl`.

### 3.9 Typography

- **Font:** Inter, self-hosted in `static/fonts/` (woff2, weights 400/500/600/700, Latin + Latin-Ext + Cyrillic subsets). Remove the Google `@import`. Use `font-display: swap`. Fallback stack: `Inter, "Segoe UI", system-ui, -apple-system, Roboto, Arial, sans-serif`.
- **Numbers:** `font-variant-numeric: tabular-nums;` on tables, KPI tiles, amounts, dates, balances, payroll cells.
- **Scale** (size / line-height / weight):
  - Display (landing hero): 48/56, 700, letter-spacing −0.02em
  - H1 (page title): 28/36, 700, −0.01em
  - H2 (card title): 18/28, 600
  - H3 (sub-section): 16/24, 600
  - Body: 14/20, 400
  - Body strong: 14/20, 600
  - Small / labels: 13/18, 500
  - Caption / table meta: 12/16, 500
  - Overline (section labels in sidebar, table group headers): 11/16, 600, uppercase, letter-spacing 0.06em
- Text colors: primary `--fa-gray-900`, secondary `--fa-gray-700`, muted `--fa-gray-500`. Never use pure black. Never use more than three text colors on one card.
- Max line length for prose (help texts, landing copy, PDFs preview): 68ch.

### 3.10 Motion

`--ease: cubic-bezier(0.2, 0, 0, 1); --t-fast: 120ms; --t-med: 180ms; --t-slow: 240ms;` Respect `prefers-reduced-motion: reduce` (disable transforms and transitions).

### 3.11 Z-index

`--z-sticky: 10; --z-sidebar: 30; --z-topbar: 40; --z-dropdown: 50; --z-modal: 60; --z-toast: 70;`

## 4. APP SHELL (`base_app.html`, `partials/sidebar.html`, `partials/navbar_app.html`, `partials/profile_dropdown.html`, `partials/lang_switch.html`, `partials/footer.html`)

### 4.1 Sidebar

- Width 264 px expanded, 72 px collapsed (icon-only with tooltips). Persist the collapsed state in `localStorage`.
- Background `--fa-navy-900`, subtle top-to-bottom gradient to `--fa-navy-950`, 1 px right border `--fa-navy-line`.
- Brand block at top: logo mark (SVG, not a PNG with white edges) + "FinAccount" wordmark, 64 px tall, aligned with topbar height.
- Group items under overline labels (UZ/RU/EN): **Asosiy** (Главная, Данные организации), **Moliya** (Налоги, Банковские счета, Платежи и сверка), **Aktivlar** (Основные средства, ТМЗ / Инвентарь), **Hujjatlar** (ЭСФ), **Xodimlar** (HR). Keep every existing link and its order inside groups.
- Item: 40 px tall, 20 px SVG icon, 14/20 500 label, `--r-md` radius, 12 px horizontal padding. Default text `rgba(255,255,255,0.72)`; hover background `--fa-navy-800`, text white; active background `--fa-navy-700`, white text, and a 3 px `--fa-primary-400` indicator bar on the left.
- Nested items (HR children, if any) indent 32 px, 13 px text, no icons, dot indicator for active.
- Help card at the bottom ("Yordam kerakmi? +998 71 200 00 01"): glass-style card (`rgba(255,255,255,0.06)` background, `--fa-navy-line` border), phone number as a `tel:` link, small headset icon.
- Mobile (< 1024 px): sidebar becomes an off-canvas drawer with a scrim (`rgba(7,20,38,0.5)`), slides in 240 ms, closes on Esc, scrim click, and link click. Trap focus while open.

### 4.2 Topbar

- 64 px tall, white, bottom hairline `--fa-gray-200`, sticky. Optional subtle `backdrop-filter: saturate(180%) blur(8px)` with 92% white background when content scrolls under it.
- Left: menu toggle (mobile/collapsed), page breadcrumb (`Moliya / Bank hisoblari / Aylanma`), not a duplicated big title.
- Right, in this order with 12 px gaps: language segmented control (UZ | RU | EN, 32 px, active segment white on gray-100 track with `--sh-xs`), notifications icon button with a small red dot when unread, role badge ("Mehmon" / "Gость" demo pill in warning colors), profile button (avatar circle with initials, name, STIR in caption size).
- Profile dropdown: 280 px, `--sh-lg`, `--r-lg`; header with name, STIR, organization; items with icons; "Chiqish" in danger text at the bottom, separated by a hairline.

### 4.3 Page header pattern (every app page)

```
[Breadcrumb small, muted]
[H1 page title]                                [Primary action] [Secondary action]
[One-line description, muted, max 68ch]
[Module tabs]
```

- Organization line ("Demo Korxona MChJ · 305556789") becomes a small pill with a building icon next to the description, not a separate floating line.
- Primary page action (e.g. "+ Yaratish", "Xodim qabul qilish", "To‘lov yaratish") is always top-right, `--ctl-md`, primary solid, with a leading icon.

### 4.4 Content width

- Max content width 1440 px, centered, 32 px side padding (desktop), 16 px (mobile).
- Data-heavy pages (EHF lists, payroll, bank turnover) may use full width; forms and settings pages max 960 px.

### 4.5 Footer (`partials/footer.html`)

Single quiet line in app pages: © year FinAccount · version · support link. Public footer: four columns (Product, Company, Legal, Contact), language switch, social icons in gray-400 that turn gray-700 on hover.

## 5. COMPONENT LIBRARY

Build each component once in CSS with a clear class prefix (`fa-`), then migrate pages to it. Old module-specific classes may stay as aliases while you migrate, but by the end they must share the same visual rules.

### 5.1 Buttons (`.btn` + variants)

- Variants: `primary` (solid primary-600, white text), `secondary` (white, gray-300 border, gray-800 text), `ghost` (transparent, gray-700, hover gray-100), `danger` (solid danger), `danger-outline`, `link` (primary text, underline on hover).
- Sizes: `sm` 32 px, `md` 40 px, `lg` 48 px. Horizontal padding 12 / 16 / 20 px. Font 14/20 600 (13 px for sm).
- Leading/trailing icon 16 px with 8 px gap. Icon-only buttons are square and need `aria-label` + tooltip.
- States: hover (primary-700 / gray-50), active (translateY(1px)), focus-visible (`--ring`), disabled (opacity 0.5, `cursor: not-allowed`, no hover), loading (inline 16 px spinner replaces the icon, label stays, button keeps its width, `aria-busy="true"`).
- Every form submit button switches to loading on submit (small shared JS) to prevent double submission.
- Button groups: 8 px gap; destructive action is never the right-most button next to Save.

### 5.2 Inputs, selects, textareas, date inputs

- Height `--ctl-md`, padding 0 12 px, `--r-md`, border `--fa-gray-300`, background white, text 14 px gray-900, placeholder gray-400.
- Hover border gray-400; focus border primary-500 + `--ring`; error border danger-solid + danger ring + error text below (13 px danger-text, with an icon); disabled gray-50 background, gray-500 text; read-only gray-25 background, no border change on hover.
- Label above the field: 13/18 500 gray-700, required asterisk in danger color, optional hint text below the field in 12 px gray-500.
- Prefix/suffix adornments: "so‘m", "%", search icon, calendar icon, clear "×" button. Amount fields show the currency suffix inside the field.
- Custom select arrow: one SVG chevron via `background-image`, `appearance: none`, 36 px right padding.
- Date inputs: set `<html lang="uz|ru|en">` from the active language so the browser shows `dd.mm.yyyy`; style the calendar indicator to gray-500, hover gray-700.
- Number/amount inputs: right-aligned text, tabular numbers, format with spaces as thousand separators on blur (`1 250 000,00`), store raw value in the submitted field.
- Search input: leading magnifier icon, `type="search"`, clear button, 40 px.

### 5.3 Checkboxes, radios, switches, chips

- Custom 16 px checkbox and radio (CSS only, keep the native input for accessibility using `appearance: none`), primary fill when checked, white check SVG, focus ring, indeterminate state for "select all" in tables.
- Switch for boolean settings (organization settings, Telegram notifications): 36×20 track.
- Filter chips (EHF flags, HR filters, tax filters): pill, 32 px, gray-300 border; checked = primary-50 background, primary-300 border, primary-700 text, leading check icon. Hover border gray-400.
- Segmented control for 2–4 exclusive options (date mode "Yaratilgan sana / Yangilangan sana", document direction, period type Oy / Chorak / Yil).

### 5.4 Cards and panels

- `.fa-card`: white, 1 px gray-200 border, `--r-lg`, `--sh-xs`, padding `--sp-6`.
- Card header: title (H2 18/28 600) left, actions right, optional description below title in muted 13 px; hairline separator only if the card has a toolbar.
- Card footer for forms: sticky at the bottom of long forms (payroll, e-contract steps, EHF create), white with top hairline and `--sh-md` upward, holding Cancel (secondary) and Save/Next (primary).
- Interactive cards (EHF Excel upload cards, dashboard shortcuts, landing features): hover lifts with `--sh-md` and border gray-300, 180 ms.

### 5.5 KPI / stat tiles (dashboard, balance, payroll summary, bank turnover)

- Label 13 px gray-500, value 28/36 700 tabular gray-900, unit "so‘m" 14 px gray-500 beside the value, delta pill (▲ 12,4% success / ▼ 3,1% danger) with comparison caption ("o‘tgan oyga nisbatan").
- Optional 40 px sparkline (inline SVG polyline, no chart library required) in primary-400.
- Icon in a 40 px rounded square with the semantic `-bg` color.

### 5.6 Tabs (one system everywhere)

- **Module tabs** (`partials/module_tabs.html`, `ehf/_chrome.html`, `hr/_hr_mode_tabs.html`, `hr/payroll/_chrome.html`): underline style. 14/20 500 gray-600, 12 px vertical padding, active text gray-900 600 with a 2 px primary-600 bar under the label, hairline under the whole row, optional count badge. Horizontally scrollable on small screens with fade edges, never wraps into a broken second row.
- **Status tabs** inside a list (EHF statuses, payment statuses): pill segmented style with counts (current EHF style is the reference), counts in gray-100 badges; active pill primary-600 with white text and translucent badge.
- **Payroll sections** (12 sections: Tabel, Bonus, Kasallik, Ta’til, Safar, Moddiy yordam, Ushlanmalar, JSHDS, Soliq, Kalendar, Xulosa, Arxiv …): keep the 6×2 grid on desktop but render each as a compact tile: icon + label + small status dot (filled / empty / has errors). Active tile primary-50 background, primary-300 border.

### 5.7 Tables (the most important component in this product)

Apply to every `data-table` (EHF lists, payroll sections, bank turnover / auto entries / archive, payments history, reconciliations, assets registry / depreciation / inventory, inventory registry / movements / warehouses / inventory check, tax journal, HR employees / archive / orders).

- Container: card with no inner padding; toolbar row on top (search, filters button, column count, export, selected count + bulk actions).
- Header: 40 px, gray-25 background, 12/16 600 gray-600 text, uppercase optional, hairline bottom. **Sticky** (`position: sticky; top: 0` inside the scroll container; also offset under the sticky topbar when the page scrolls).
- Rows: 52 px default, 44 px "compact" density toggle stored in `localStorage`. Hairline separators gray-100. Hover row gray-25. Selected row primary-50 with a 2 px primary-500 left inset.
- First column (checkbox + key identifier, e.g. counterparty or employee name) **sticky left** with a right shadow that appears only when horizontally scrolled.
- Horizontal scroll: shadow fades on left/right edges to show more content; never let the page itself scroll sideways.
- Numbers right-aligned, tabular, thousand separators with a thin space, 2 decimals for money, negative values in danger text with a minus sign (not parentheses), zero shown as "0,00" in gray-400.
- Two-line cells: primary text 14 px gray-900 600, secondary 12 px gray-500 (STIR under the name, date under the number). Long text truncates with ellipsis and full value in `title`.
- Sortable headers: chevron icon that appears on hover and stays when sorted; `aria-sort` set.
- Status cell: dot + text or a status badge (§5.8), never a bare colored circle without text (add visually hidden text if the design is dot-only).
- Footer: "1–10 / 24 ta hujjat" left, rows-per-page select center or left, pagination right.
- Totals row (payroll, bank turnover, depreciation): sticky at the bottom of the table, gray-50 background, 600 weight.
- Empty table: centered empty state inside the table body (§5.10), not a single "Ma’lumot yo‘q" cell.
- Loading: 5 skeleton rows with shimmer (§5.11) when content is fetched or the form is submitted.

### 5.8 Badges and status pills

- 22 px tall, `--r-full`, 12/16 600, 8 px horizontal padding, semantic `-bg` + `-text` + `-border`, optional leading 6 px dot.
- Define one mapping table in one place and use it everywhere:
  - Signed / Paid / Reconciled / Active → success
  - Waiting for signature / Pending / Draft submitted / On leave → warning
  - Rejected / Overdue / Mismatch / Dismissed → danger
  - Draft / Archived / Cancelled → neutral
  - Agent / Trusted person / Info → info
- Risk level (EHF): "Past" success, "O‘rta" warning, "Yuqori" danger, "Noma’lum" neutral.

### 5.9 Pagination

Rounded square buttons 32 px, current page primary-600 solid, neighbors gray-700 ghost, ellipsis for long ranges, previous/next chevrons with aria-labels, disabled at bounds.

### 5.10 Empty states

- 48 px icon in a 64 px circle (gray-100 bg, gray-500 icon), title 16/24 600, one-sentence description 14 px gray-500 max 40ch, primary action button when an action exists ("Birinchi hujjatni yarating", "Xodim qo‘shing", "Excel yuklang").
- Required on: EHF Shablonlar (empty by spec), EHF lists with no results ("Filtrga mos hujjat topilmadi" + "Filtrni tozalash" link), Excel upload history, HR archive, payroll sections with no rows, bank archive, inventory movements, notifications dropdown.

### 5.11 Loading and skeletons

- Skeleton blocks gray-100 with a 1.2 s shimmer gradient; disable shimmer for reduced motion.
- Page-level: thin 2 px primary progress bar at the very top of the viewport on navigation (`beforeunload` → show; small JS), like premium SaaS apps.
- File upload: progress text + disabled button while posting.

### 5.12 Icons

- One stroke icon set, 1.75 px stroke, 20 px in navigation, 16 px in buttons and inputs. Use an MIT-licensed set (Lucide or Tabler) copied as an **inline SVG sprite** in `templates/partials/icons.svg` (or `static/img/icons.svg`) and referenced with `<svg class="fa-icon"><use href="#i-file-text"></use></svg>`. Add a template include/tag `{% icon 'file-text' %}` for convenience.
- Required icons (at least): dashboard, building, receipt/tax, landmark/bank, credit-card, arrows-left-right (reconciliation), factory/assets, package/inventory, file-text (EHF), users (HR), inbox (incoming), send (outgoing), file-pen (drafts), bookmark (templates), file-spreadsheet (Excel), wallet (balance), plus, search, filter, download, upload, printer, calendar, chevron-down/left/right, check, x, alert-triangle, info, eye, pencil, trash, more-horizontal, bell, globe, log-out, user, phone, truck, copy, external-link.
- Replace **every emoji** in templates, labels, and tab names. Search: `rg "[\x{1F300}-\x{1FAFF}\x{2600}-\x{27BF}]" templates core ehf hr` and fix every hit.

### 5.13 Modals and drawers

- Modal: 520 px (sm) / 720 px (md) / 960 px (lg), `--r-xl`, `--sh-xl`, scrim `rgba(7,20,38,0.5)` with 4 px blur, header with title + close icon button, body scrolls, footer with actions. Open/close 180 ms fade + scale 0.98→1. Esc closes, focus trapped, focus returns to the trigger.
- Use the native `<dialog>` element with a tiny JS helper; no library.
- Replace `confirm()` browser dialogs (EHF draft cancel, HR dismiss, delete actions) with a styled confirm modal that names the object: "‘HF-000123’ hujjatini bekor qilasizmi?".
- Side drawer (right, 480 px) for record previews: EHF document preview, employee quick view, payment details.

### 5.14 Toasts and inline alerts

- Django `messages` render as toasts top-right (below topbar), 360 px, `--sh-lg`, semantic left icon, title + text, close button, auto-dismiss 5 s for success/info, sticky for errors.
- Inline alerts inside cards (validation summary, demo-mode notice, "Didox hali ulanmagan" notice): semantic `-bg`, `-border`, icon, 14 px text, optional action link.
- Demo/guest mode: one slim banner under the topbar in warning colors with an info icon ("Siz demo rejimdasiz — o‘zgarishlar saqlanmaydi"), dismissible per session.

### 5.15 File upload (EHF Excel, organization documents, HR documents)

- Drop zone: dashed gray-300 border, `--r-lg`, upload icon, "Faylni shu yerga tashlang yoki tanlang", accepted types and max size caption. Dragover state primary-50 + primary-400 border. After selection: file row with type icon (XLSX green, PDF red), name (ellipsis), size, remove button.
- Keep the real `<input type="file" name="file">` and its `accept` attribute; JS only enhances.

### 5.16 Stepper (HR e-contract wizard `hr/econtract/_stepper.html`, HR hire flow)

- Horizontal stepper on desktop: numbered 28 px circles, completed = primary solid with check, current = primary ring + number, upcoming = gray-300 border; connector lines fill as steps complete; labels 13 px under circles, truncated with tooltip.
- Vertical compact stepper on mobile (current step label + "3 / 12").
- Sticky footer with Back (secondary), Save draft (ghost), Next (primary).

### 5.17 Dropdown menus and row actions

- "⋯" icon button at the end of rows opens a menu (`--sh-lg`, `--r-md`, 8 px padding, 36 px items with icons, destructive items in danger text at the bottom after a hairline).
- Keyboard: arrow keys move, Enter activates, Esc closes.

### 5.18 Tooltips

- Dark gray-900 bubble, 12/16 500 white, 6 px radius, 8 px padding, 200 ms delay, arrow. Use on icon-only buttons, truncated cells, collapsed sidebar items, and abbreviations (STIR, JSHSHIR, INPS, QQS, JShDS).

### 5.19 Forms layout

- Two-column grid on desktop (≥ 1024 px) for short fields, full width for long text and tables of lines; one column on mobile.
- Group fields into titled sections with 13 px overline labels ("Tomonlar", "Shartnoma", "Tovarlar va xizmatlar", "Imzo") and 32 px between sections.
- Inline validation on blur, summary at the top on submit with links that scroll to each error.
- Line-item tables inside forms (EHF goods lines, payroll edits): add-row button as a dashed full-width row at the bottom, remove icon per row on hover, live totals in a right-aligned summary box (net, VAT, gross) in tabular numbers.

### 5.20 Charts (dashboard, bank turnover, payroll summary)

- Inline SVG or a tiny self-hosted chart script (no CDN). Gridlines gray-100, axes labels 12 px gray-500, series primary-500 and one neutral comparison series gray-300, tooltip card on hover, numbers formatted like tables.
- No 3D, no rainbow palettes, no pie charts with more than 5 slices.

## 6. PAGE-BY-PAGE REQUIREMENTS

Do every page below. For each, take a before screenshot, apply the components, take an after screenshot at 1440 px and 390 px.

### 6.1 Public site (`base_public.html`, `partials/navbar_public.html`, `core/home.html`, `partials/footer.html`)

- Navbar: transparent over the hero, becomes white with hairline and blur after 8 px scroll. Logo left, links center (Imkoniyatlar, Narxlar, Xavfsizlik, Aloqa), language switch + "Kirish" (secondary) + "Boshlash" (primary) right.
- Hero: left column with overline ("O‘zbekiston bizneslari uchun buxgalteriya"), display headline (max 2 lines), 18/28 subheadline in gray-600 (max 56ch), two CTAs (lg), trust row ("ERI orqali xavfsiz kirish · Soliq qo‘mitasi talablariga mos · Ma’lumotlar O‘zbekistonda saqlanadi") with small check icons. Right column: a real product screenshot of the dashboard or EHF list inside a browser frame with `--sh-xl`, slight perspective tilt (2–3°), and a soft primary radial glow behind it.
- Background: very light gray-25 with a subtle grid or dot pattern fading out, no stock photos.
- Logo strip ("Bizga ishonishadi"): grayscale partner/bank placeholders at 40% opacity, not colored.
- Feature grid: 6 cards, one per module (Soliqlar, Bank, To‘lovlar, Aktivlar, ЭСФ, HR), each with an icon in a primary-50 square, title, two-line description, "Batafsil →" link.
- Module deep-dive sections alternating image left/right with real screenshots.
- Metrics band on navy (e.g. "12 modul", "3 til", "24/7 kirish") in large tabular numbers.
- Security section: ERI, encryption, role access, audit log — icons + short copy.
- Pricing section (if present or planned): 3 tiers, middle highlighted with primary border and "Eng mashhur" badge.
- FAQ accordion with smooth height animation and +/− icons.
- Final CTA band and the four-column footer.

### 6.2 Authentication (`accounts/eri_login.html`, `accounts/register.html`, `accounts/admin_login.html`)

- Split layout: left 45% navy panel with brand mark, one strong product statement, three benefit bullets, and a subtle pattern; right 55% white form card (max 420 px) vertically centered.
- ERI login: certificate list as selectable cards (owner name, STIR/JSHSHIR, validity dates, organization) with radio selection, expired certificates disabled with a danger caption; primary "ERI bilan kirish" lg button; secondary links ("Ro‘yxatdan o‘tish", "Demo rejim"); clear error states when the E-IMZO plugin is not found, with a help link.
- Register: stepper (Tashkilot → Rahbar → Tasdiqlash), grouped fields, STIR input mask.
- Admin login: same layout, neutral palette, small "Administrator" badge; never reveal whether a username exists.
- Language switch on the top-right of auth pages.

### 6.3 Dashboard (`accounts/dashboard.html`)

- Greeting line ("Xayrli kun, Mehmon") with date in the user's language, organization pill.
- KPI row (4 tiles): Bank balance, Payables this month, Taxes due (with nearest deadline in warning), EHF waiting for signature (count, links to the filtered EHF list).
- Two-column area: Cash-flow chart (12 months) left (2/3), "Yaqinlashayotgan muddatlar" deadline list right (1/3) with date chips colored by urgency.
- Shortcuts grid: "Hujjat yaratish", "To‘lov yaratish", "Xodim qabul qilish", "Excel yuklash" as interactive cards with icons.
- Recent activity feed (last 8 events) with icons, relative time ("5 daqiqa oldin"), and links.

### 6.4 Organization (`organization/main.html`, `banks.html`, `documents.html`, `telegram.html`)

- Main: profile header card with company logo placeholder (initials on primary-100), name, STIR, legal form, status badge; below, definition-list layout (label 13 px gray-500 / value 14 px gray-900) in two columns, grouped into "Asosiy ma’lumotlar", "Rahbariyat", "Manzil va aloqa". Edit button opens edit mode with the same layout.
- Banks: each bank account as a card (bank logo placeholder, bank name, MFO, masked account `2020 8000 •••• 1234` with copy button, currency badge, "Asosiy" badge on the primary account).
- Documents: file list with type icons, size, uploaded date, uploader, preview drawer, drop-zone upload.
- Telegram: connection status card (connected = success badge with bot username, not connected = steps 1-2-3 with QR code placeholder and deep link button), notification preference switches.

### 6.5 Taxes (`tax/forms.html`, `tax/forming.html`, `tax/journal.html`)

- Forms: catalog of tax forms as rows/cards with form code badge (e.g. "QQS", "JShDS", "Mol-mulk"), period, deadline chip, status badge, actions.
- Forming: calculation screen with left input sections and right sticky summary card ("Hisoblangan soliq", "To‘lanadigan summa") in large tabular numbers; validation messages inline.
- Journal: data table (§5.7) with period filter segmented control and export buttons (XLSX, PDF) as secondary buttons with icons.
- Deadline calendar strip at the top of tax pages: next 3 deadlines as chips (danger if ≤ 3 days, warning if ≤ 10 days).

### 6.6 Bank (`bank/turnover.html`, `bank/auto_entries.html`, `bank/archive.html`)

- Account switcher (select with bank logo + masked number) and period picker at the top.
- Turnover: three KPI tiles (opening balance, inflow in success text, outflow in danger text, closing balance), daily chart, then the statement table with debit/credit columns right-aligned and a sticky totals row.
- Auto entries: matching rules as readable sentences ("Agar to‘lov maqsadida ‘ijara’ bo‘lsa → 6310 hisobiga") with toggle and edit actions.
- Archive: statements grouped by month with download icons, empty state if none.

### 6.7 Payments and reconciliation (`payments/create.html`, `history.html`, `recon_tax.html`, `recon_counterparties.html`)

- Create: payment-order form styled like a real bank document preview: two-column form left, live document preview card right (payer, recipient, amount in words, purpose) that updates as the user types.
- Amount field large (24 px) with "so‘m" suffix and amount-in-words caption below.
- History: table with status badges, filters as chips, row click opens a details drawer.
- Reconciliations: side-by-side comparison (Bizda / Kontragentda / Farq) with mismatch rows highlighted in danger-bg and a summary bar on top ("12 ta mos, 2 ta farq").

### 6.8 Fixed assets (`assets/registry.html`, `assets/depreciation.html`, `assets/inventory.html`)

- Registry: table with asset code, name, category badge, acquisition date, initial cost, accumulated depreciation, net book value (bold), status; optional thumbnail placeholder.
- Depreciation: period selector, method badge, schedule table with progress bars showing % depreciated, totals row.
- Inventory count: checklist-style table with found/not found toggles and a progress header ("48 / 60 tekshirildi").

### 6.9 Inventory / ТМЗ (`inventory/registry.html`, `movements.html`, `warehouses.html`, `inventory_check.html`)

- Registry: SKU, name, unit, warehouse, quantity (with low-stock warning badge), unit cost, total.
- Movements: direction icons (in = success arrow, out = danger arrow, transfer = info), document link, timeline-style grouping by date.
- Warehouses: cards with name, address, responsible person avatar, item count, total value, capacity bar.
- Inventory check: same pattern as 6.8 count, discrepancy column in danger/success.

### 6.10 ЭСФ / EHF (`ehf/_chrome.html`, `list.html`, `excel.html`, `form.html`, `balance.html`, `templates_page.html`, `_card_icon.html`)

- Chrome: page header pattern (§4.3) with icon tabs (Kiruvchi inbox, Chiquvchi send, Qoralama file-pen, Shablonlar bookmark, Excel yuklash file-spreadsheet, Balans wallet), "+ Yaratish" primary on the right, balance mini-pill ("Balans: 100 000 so‘m") next to it linking to Balans.
- Filter panel (already partly modernized): collapsible ("Filtr" header with chevron and an active-filter count badge "3"), remembers open/closed state, active filters also shown as removable chips above the table ("Hujjat turi: Hisob-faktura ×").
- List table: §5.7 with sticky header and sticky first column, status as badge with text (not only a colored dot), counterparty name + STIR two-line cell, amounts right-aligned, roaming id monospace 12 px with copy-on-click, row hover shows quick actions (preview, download PDF) on the right.
- Bulk bar: when rows are selected, a floating bar appears above the table bottom ("3 ta tanlandi · Yuklab olish · Bekor qilish") with `--sh-lg`.
- Excel page: the five upload cards (keep the current icon style), plus §5.15 drop zone behavior, history tab as a table with result badges (success count / skipped count).
- Create/Edit form: document-like layout — header strip with document type segmented control and number/date, two party cards side by side (Sotuvchi / Xaridor) with STIR lookup button, goods lines table with live totals box, sticky footer (Qoralamaga saqlash ghost, Yuborish primary). Show the "Didox hali ulanmagan — hujjat lokal saqlanadi" info alert once at the top.
- Balance: big balance KPI, three payment-method cards (Jismoniy karta, Yuridik shaxs, Korporativ karta) as selectable cards, card form with brand detection icon and masked input (store only brand + last4), transactions table with in/out badges.
- Shablonlar: §5.10 empty state.

### 6.11 HR — Kadrlar (`hr/payroll.html` shell, `_hr_mode_tabs.html`, `orders.html`, `archive.html`, `employee_card.html`, `personnel_card.html`, `workplace_form.html`, `workplace_detail.html`, `department_form.html`, `hire_start.html`, `hire_contract.html`, `hire_eform.html`, `document_view.html`, `document_verify.html`, `_doc_blocks.html`, `pit_social.html`)

- Organization tree: departments as an indented tree with expand/collapse chevrons, seat counts as small badges ("5 / 7"), vacant seats in a dashed outline style, selected node primary-50.
- Employee list: avatar with initials (deterministic color from name, from a 6-color muted palette), name + position two-line cell, department, hire date, salary (tabular), status badge.
- Employee card / personnel card: profile header (avatar 64 px, name, position, department, status), tabs (Shaxsiy, Ish joyi, Hujjatlar, Maosh, Tarix), definition lists, documents with preview drawer.
- Hire flow (`hire_start`, `hire_contract`, `hire_eform`): stepper §5.16, form sections §5.19, contract preview in a paper-like card (white, `--sh-lg`, 820 px wide, serif-free, 1.6 line-height).
- Orders: table with order type badges (Qabul, Bo‘shatish, Ta’til, O‘tkazish), number, date, employee, status.
- Document view / verify: paper document preview centered with a toolbar (print, download PDF, verify signature); verification result as a large success/danger panel with signer details.

### 6.12 HR — E-contract wizard (`hr/econtract/*.html`)

- All step templates (`step_general`, `step_general_seasonal`, `step_parties`, `step_worktime`, `step_schedule`, `step_schedule_remote`, `step_pay`, `step_pay_unit`, `step_vacation`, `step_emp_duties`, `step_er_duties`, `step_extra`, `step_extra_micro`, `step_extra_remote`, `step_extra_seasonal`, `step_requisites`, plus `_allowances`, `_day_rows`, `_duties_block`, `_extra_items`) share one layout: stepper on top, one form card max 960 px, section headers, sticky footer.
- Day rows (schedule): 7-column week grid with toggle chips per day and time inputs aligned; weekends visually muted.
- Duties blocks: list items with drag handle icon (visual only unless reordering exists), add/remove buttons styled consistently.
- `preview.html`: paper preview identical to 6.11 contract preview.

### 6.13 HR — Payroll (`hr/payroll/_chrome.html`, `_table_head.html`, `tabel.html`, `bonus.html`, `sick.html`, `leave.html`, `trip.html`, `aid.html`, `deduct.html`, `jshds.html`, `tax.html`, `calendar.html`, `summary.html`, `employee.html`, `archive.html`)

- Period header: month/year picker as a segmented "‹ Dekabr 2026 ›" control, period status badge (Ochiq / Yopilgan), "Davrni yopish" action.
- Section tiles per §5.6.
- Tabel: calendar-grid table (days as columns) with sticky employee column, day cells 32 px with codes (Я, В, Б, О …) colored by type using semantic `-bg` colors, weekend columns gray-25, legend chips above the table, totals columns at the right sticky.
- Money sections (bonus, aid, deduct, jshds, tax): right-aligned tabular amounts, editable cells look like plain text until hover/focus (inline edit style with a 1 px border on hover), changed cells marked with a small primary dot until saved.
- Aid section: the "Moddiy yordam turi" select styled per §5.2 with the coefficient shown as a caption under the select.
- Summary: KPI tiles (Hisoblangan, Ushlangan, To‘lanadigan, Soliqlar) + per-employee table with expandable rows for the breakdown.
- Employee payslip (`employee.html`): payslip-like paper card with company header, earnings/deductions two-column table, net pay highlighted, print button.
- Archive: year selector chips, months as cards with status and totals.
- Excel export (`hr/payroll_excel.py`): see §7.

## 7. DOCUMENTS, PDF, AND EXCEL OUTPUT

Expensive products are judged by what they print.

- **PDF (ReportLab in `hr/pdfgen.py`, `ehf/pdfs.py`)**: register Inter (or DejaVu Sans if Inter TTF is not available) for Latin, Latin-Ext, and Cyrillic; brand header band (logo mark + "FinAccount" + document title), organization block, thin gray-200 rules instead of heavy black borders, table header gray-50 with 600 weight, right-aligned tabular amounts, footer with page "1 / 3", generated date-time, and a verification QR/ID if the document has one. Margins 18 mm. Check `o‘`/`g‘` render.
- **Excel (`openpyxl` in `hr/payroll_excel.py`, `ehf/excel_io.py`)**: title row merged and bold 14 pt, metadata rows (organization, STIR, period) in gray, header row with fill `#EEF1F6`, bold, wrap text, borders thin gray, freeze panes below the header, autofilter on, number format `# ##0.00` for money, date format `DD.MM.YYYY`, sensible column widths, landscape print setup with fit-to-width. Templates for EHF upload get an "Instruction" sheet styled the same way.

## 8. CONTENT, FORMATTING, AND MICROCOPY

- Money: `1 250 000,00 so‘m` (UZ/RU) and `1,250,000.00 UZS` (EN) via one template filter used everywhere (extend the existing `money` filter rather than adding a second one).
- Dates: `07.12.2026` everywhere in tables; long form in headers ("7-dekabr, 2026" / "7 декабря 2026" / "7 December 2026").
- Relative time for activity feeds.
- Button labels are verbs: "Saqlash", "Yuborish", "Yuklab olish", not "OK" or "Davom".
- Error messages explain what to do: "STIR 9 ta raqamdan iborat bo‘lishi kerak" instead of "Noto‘g‘ri qiymat".
- No ALL CAPS sentences, no exclamation marks in UI copy.
- Consistent terminology per language (one glossary): Hisob-faktura / Счёт-фактура / Invoice; Kontragent / Контрагент / Counterparty; STIR / ИНН / TIN.

## 9. RESPONSIVENESS

Breakpoints: 390 (phone), 768 (tablet), 1024 (small laptop), 1280, 1440, 1920.

- No horizontal page scroll at any width. Wide tables scroll inside their own container.
- Filter panels collapse into a "Filtrlar (3)" button that opens a bottom sheet on phones.
- Page-header actions collapse into a primary button + "⋯" menu on phones.
- Sidebar → drawer under 1024 px.
- Tap targets ≥ 40 px on touch devices.
- Forms become single column under 768 px; sticky footers stay visible above the mobile keyboard where possible.

## 10. ACCESSIBILITY

- Semantic landmarks: `<header>`, `<nav aria-label>`, `<main>`, `<footer>`; one `<h1>` per page.
- Every input has a `<label for>`; icon buttons have `aria-label`; status dots have text.
- Focus-visible ring on every interactive element; skip-to-content link at the top of `base_app.html`.
- Tabs use `role="tablist"`/`aria-selected` when they switch content in-page; links when they navigate.
- Color is never the only signal (status badges have text, negative amounts have a minus sign).
- Run axe (browser extension or `@axe-core` in a manual pass) on one page per module and fix serious/critical issues.

## 11. PERFORMANCE (FAST FEELS EXPENSIVE)

- Self-hosted woff2 fonts with `preload` for the 400 and 600 weights.
- One CSS file (or a few concatenated imports) under ~120 KB uncompressed; remove dead rules left from old placeholder pages (e.g. old EHF `incoming/outgoing/drafts/contracts/archive` styles if any remain).
- SVG sprite cached; no icon fonts.
- `collectstatic` with `ManifestStaticFilesStorage` (or WhiteNoise compressed manifest if already used) so assets get cache-busting hashes in production; verify on PythonAnywhere that `/static/` is mapped.
- No layout shift: images and charts have fixed dimensions; skeletons match final sizes.
- Lighthouse (desktop) on dashboard, EHF list, payroll tabel: Performance ≥ 90, Accessibility ≥ 95, Best Practices ≥ 95.

## 12. OPTIONAL PHASE — DARK MODE (only after everything above is done)

- Implement via `[data-theme="dark"]` token overrides only (no component changes): background `#0b1220`, surfaces `#111a2e`, borders `rgba(255,255,255,0.08)`, text `#e6eaf2`, muted `#94a3b8`, primary-500 for actions.
- Toggle in the profile dropdown, persisted in `localStorage`, respects `prefers-color-scheme` by default.
- PDFs and Excel stay light.

## 13. DELIVERY PLAN (DO IT IN THIS ORDER)

1. **Audit.** Screenshot every page listed in §6 at 1440 px and 390 px in RU (and spot-check UZ and EN). Save to a local, git-ignored folder (`ui_audit/before/`). List every issue you see per page in `ui_audit/findings.md` (git-ignored).
2. **Tokens** (§3). Replace raw values in the existing CSS with tokens. Nothing should look different yet except the unified blue and neutrals.
3. **Fonts and icons** (§3.9, §5.12). Self-host Inter, add the SVG sprite and `{% icon %}` helper, replace every emoji.
4. **Shell** (§4). Sidebar groups, topbar, breadcrumb, page header pattern, toasts, demo banner.
5. **Core components** (§5.1–§5.11). Buttons, inputs, chips, cards, tabs, tables, badges, pagination, empty states, skeletons.
6. **Overlays** (§5.13–§5.18). Modals replacing `confirm()`, drawers, dropdowns, tooltips.
7. **Pages**, module by module, in this order: EHF → HR payroll → HR Kadrlar + e-contract → Bank → Payments → Taxes → Assets → Inventory → Organization → Dashboard → Auth → Public landing.
8. **Documents** (§7). PDF and Excel styling.
9. **Responsiveness and accessibility** pass (§9, §10).
10. **Performance** pass (§11).
11. **After screenshots** (`ui_audit/after/`) at the same sizes and languages; compare side by side.
12. Optional dark mode (§12) only if asked.

Commit after each numbered step with a message that says what the user will notice (for example "Unify buttons and inputs so every form has the same height and focus ring"). Do not push unless the user asks; when asked, push to `main`.

## 14. VERIFICATION CHECKLIST (EVERY ITEM MUST BE TRUE)

Shell and global
- [ ] No emoji anywhere in the app UI (sidebar, tabs, buttons, labels).
- [ ] Only token colors in component CSS (`rg "#[0-9a-fA-F]{3,6}" static/css` hits only the token block).
- [ ] Inter is self-hosted; no request to fonts.googleapis.com.
- [ ] `<html lang>` matches the active language; date inputs show dd.mm.yyyy in UZ/RU.
- [ ] Sidebar collapse persists; drawer works on mobile with Esc and scrim.
- [ ] Breadcrumb and page header pattern on every app page.
- [ ] Django messages appear as toasts.
- [ ] Demo banner visible in guest mode.

Components
- [ ] All controls are 32 / 40 / 48 px tall; no other heights.
- [ ] Every interactive element has hover, focus-visible, disabled states.
- [ ] Submit buttons show loading and block double submit.
- [ ] Every table has sticky header; wide tables have sticky first column and scroll shadows.
- [ ] Money is right-aligned, tabular, formatted by the shared filter.
- [ ] Every status shows a badge with text.
- [ ] Every list has a designed empty state.
- [ ] No `confirm()` / `alert()` left in templates.
- [ ] Native file inputs are enhanced drop zones; `name` and `accept` unchanged.

Pages
- [ ] Each page in §6 has before/after screenshots at 1440 and 390 px.
- [ ] EHF: filters, 13 columns, status tabs, Excel cards, create form, balance, templates empty state all present and working.
- [ ] HR: tree, seats, hire, e-contract steps, orders, archive, all payroll sections, payslip, Excel export all working.
- [ ] Bank, Payments, Taxes, Assets, Inventory, Organization, Dashboard, Auth, Landing restyled.

Language and content
- [ ] Every new string exists in UZ, RU, EN.
- [ ] `o‘` / `g‘` render correctly in UI, PDF, and Excel.
- [ ] No overlapping, clipped, or wrapped-mid-word labels at 1024, 1280, 1440 px (measure with `scrollWidth > clientWidth` in the browser for labels in filter rows, table headers, and tabs).

Quality
- [ ] `python manage.py test` passes (pre-existing failures listed separately).
- [ ] No horizontal page scroll at 390, 768, 1024, 1280, 1440 px.
- [ ] axe: no serious/critical issues on one page per module.
- [ ] Lighthouse targets in §11 met on the three named pages.
- [ ] No external API calls added; `DIDOX_API_BASE` still empty; no card numbers stored.
- [ ] `.env` and the excluded dev files are not committed.

## 15. REPORT BACK

When finished, reply with:

1. A one-paragraph summary of what changed visually, written for the business owner.
2. A table of modules × status (done / partial / not started) with one line on what remains.
3. The list of files changed, grouped by step.
4. Before/after screenshots for at least: landing hero, login, dashboard, EHF list, EHF create form, payroll tabel, employee card, bank turnover.
5. Test results, including any pre-existing failures.
6. Anything you could not do and why (for example a missing licensed icon, or a page that needs data to look right).

Do not claim a page is done unless you looked at it in a browser after the change.
