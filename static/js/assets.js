(function () {
  function money(n) {
    return Math.round(n).toString().replace(/\B(?=(\d{3})+(?!\d))/g, ' ');
  }
  function num(value) {
    var text = String(value || '0').replace(/\s/g, '').replace(/\u00a0/g, '');
    if (text.indexOf(',') >= 0 && text.indexOf('.') >= 0) {
      if (text.lastIndexOf(',') > text.lastIndexOf('.')) text = text.replace(/\./g, '').replace(',', '.');
      else text = text.replace(/,/g, '');
    } else if (text.indexOf(',') >= 0) {
      text = text.replace(',', '.');
    }
    return Number(text) || 0;
  }

  document.querySelectorAll('[data-open]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var modal = document.getElementById(btn.getAttribute('data-open'));
      if (!modal) return;
      if (btn.hasAttribute('data-need-selection') && !document.querySelectorAll('input[name="ids"]:checked').length) {
        window.alert('Avval kamida bitta qatorni tanlang.');
        return;
      }
      modal.classList.add('open');
      modal.querySelectorAll('[data-fill]').forEach(function (el) {
        var key = el.getAttribute('data-fill');
        if (btn.dataset[key] !== undefined) el.textContent = money(num(btn.dataset[key]));
        if (el.tagName === 'INPUT' && btn.dataset[key] !== undefined) el.value = btn.dataset[key];
      });
      modal.querySelectorAll('[data-fill-text]').forEach(function (el) {
        var key = el.getAttribute('data-fill-text');
        if (btn.dataset[key] !== undefined) el.textContent = btn.dataset[key];
      });
      var form = modal.querySelector('form[data-action-template]');
      if (form && btn.dataset.action) form.action = btn.dataset.action;
      var title = modal.querySelector('[data-title]');
      if (title && btn.dataset.title) title.textContent = btn.dataset.title;
      if (modal.id === 'consModal') fillConservation(modal, btn);
      if (modal.id === 'modModal') fillModern(modal, btn);
      syncRequired(modal);
    });
  });
  function syncRequired(scope) {
    scope.querySelectorAll('[data-require-filled]').forEach(function (btn) {
      var form = btn.closest('form');
      if (!form) return;
      var empty = Array.prototype.some.call(form.querySelectorAll('[required]'), function (el) { return !String(el.value).trim(); });
      btn.disabled = empty;
    });
  }
  document.querySelectorAll('[data-require-filled]').forEach(function (btn) {
    var form = btn.closest('form');
    if (!form) return;
    form.addEventListener('input', function () { syncRequired(form); });
    syncRequired(form);
  });
  document.querySelectorAll('[data-close]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var modal = btn.closest('.av-modal');
      if (modal) modal.classList.remove('open');
    });
  });
  document.querySelectorAll('.av-modal').forEach(function (modal) {
    modal.addEventListener('click', function (e) {
      if (e.target === modal) modal.classList.remove('open');
    });
  });

  var checks = document.querySelectorAll('input[name="ids"]:not(:disabled)');
  document.querySelectorAll('[data-need-selection-submit]').forEach(function (btn) {
    btn.addEventListener('click', function (e) {
      if (!document.querySelectorAll('input[name="ids"]:checked').length) {
        e.preventDefault();
        window.alert('Avval kamida bitta qatorni tanlang.');
      }
    });
  });
  var counters = document.querySelectorAll('[data-selected-count]');
  var checkAll = document.querySelector('[data-check-all]');
  function refreshCount() {
    var n = document.querySelectorAll('input[name="ids"]:checked').length;
    counters.forEach(function (el) {
      var word = el.getAttribute('data-word') || 'ta tanlangan';
      el.textContent = n + ' ' + word;
    });
    if (checkAll) {
      checkAll.checked = checks.length > 0 && n === checks.length;
      checkAll.indeterminate = n > 0 && n < checks.length;
    }
  }
  checks.forEach(function (box) { box.addEventListener('change', refreshCount); });
  if (checkAll) {
    checkAll.addEventListener('change', function () {
      checks.forEach(function (box) { box.checked = checkAll.checked; });
      refreshCount();
    });
  }
  refreshCount();

  var lineChecks = document.querySelectorAll('input[name="line_id"]');
  var lineCount = document.querySelector('[data-line-count]');
  var lineAll = document.querySelector('[data-check-lines]');
  function refreshLines() {
    var n = document.querySelectorAll('input[name="line_id"]:checked').length;
    if (lineCount) lineCount.textContent = n + ' ta tanlandi';
    if (lineAll) {
      lineAll.checked = lineChecks.length > 0 && n === lineChecks.length;
      lineAll.indeterminate = n > 0 && n < lineChecks.length;
    }
  }
  lineChecks.forEach(function (box) { box.addEventListener('change', refreshLines); });
  if (lineAll) {
    lineAll.addEventListener('change', function () {
      lineChecks.forEach(function (box) { box.checked = lineAll.checked; });
      refreshLines();
    });
  }
  refreshLines();

  document.querySelectorAll('tr[data-book]').forEach(function (row) {
    var amount = row.querySelector('input[name$="_actual_amount"]');
    var chip = row.querySelector('.av-diff');
    if (!amount || !chip) return;
    amount.addEventListener('input', function () {
      var diff = Math.round(num(amount.value) - num(row.getAttribute('data-book')));
      chip.textContent = (diff > 0 ? '+' : '') + money(diff);
      chip.classList.toggle('neg', diff < 0);
      chip.classList.toggle('pos', diff > 0);
    });
  });

  document.querySelectorAll('select[multiple][data-chips]').forEach(function (sel) {
    var box = document.createElement('div');
    box.className = 'av-chips';
    sel.hidden = true;
    sel.after(box);
    function render() {
      box.innerHTML = '';
      var locked = sel.matches(':disabled');
      Array.from(sel.options).forEach(function (opt) {
        if (!opt.selected) return;
        var chip = document.createElement('span');
        chip.className = 'av-chip';
        chip.textContent = opt.text;
        if (!locked) {
          var x = document.createElement('button');
          x.type = 'button';
          x.textContent = '×';
          x.setAttribute('aria-label', opt.text);
          x.addEventListener('click', function () { opt.selected = false; render(); });
          chip.appendChild(x);
        }
        box.appendChild(chip);
      });
      if (locked) return;
      var add = document.createElement('select');
      add.className = 'av-chip-add';
      add.add(new Option('+ ' + sel.getAttribute('data-chips'), ''));
      Array.from(sel.options).forEach(function (opt, idx) {
        if (!opt.selected) add.add(new Option(opt.text, idx));
      });
      add.addEventListener('change', function () {
        if (add.value === '') return;
        sel.options[+add.value].selected = true;
        render();
      });
      if (add.options.length > 1) box.appendChild(add);
    }
    render();
  });

  document.querySelectorAll('[data-toggle]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var target = document.querySelector(btn.getAttribute('data-toggle'));
      if (!target) return;
      target.hidden = !target.hidden;
      var first = target.querySelector('input');
      if (!target.hidden && first) first.focus();
    });
  });

  var extras = [];
  function extraAdded(row) {
    var vat = Math.round(num(row.amount) * num(row.vat) / 100);
    return row.credit ? num(row.amount) : num(row.amount) + vat;
  }
  function renderExtras() {
    var list = document.querySelector('[data-extra-list]');
    var fields = document.querySelector('[data-extra-fields]');
    if (!list || !fields) return;
    list.innerHTML = '';
    fields.innerHTML = '';
    var total = 0;
    extras.forEach(function (row, idx) {
      var added = extraAdded(row);
      total += added;
      var item = document.createElement('li');
      item.textContent = row.type + ': ' + money(added) + ' so‘m';
      list.appendChild(item);
      [['extra_type', row.type], ['extra_amount', row.amount], ['extra_vat', row.vat], ['extra_credit', row.credit ? '1' : '0'], ['extra_doc', row.doc]].forEach(function (pair) {
        var input = document.createElement('input');
        input.type = 'hidden';
        input.name = pair[0];
        input.value = pair[1];
        fields.appendChild(input);
      });
    });
    var totalEl = document.querySelector('[data-extra-total]');
    if (totalEl) totalEl.textContent = money(total) + ' so‘m';
    var intake = document.getElementById('intakeForm');
    if (intake) intake.dataset.extra = String(total);
    if (intake) intake.dispatchEvent(new Event('input'));
  }

  var extraModal = document.getElementById('extraModal');
  if (extraModal) {
    function extraPreview() {
      var amount = num(extraModal.querySelector('[data-extra-amount]').value);
      var rate = num(extraModal.querySelector('[data-extra-vat]').value);
      var vat = Math.round(amount * rate / 100);
      var credit = extraModal.querySelector('[data-extra-credit]').checked;
      extraModal.querySelector('[data-extra-vat-sum]').textContent = money(vat) + ' so‘m';
      extraModal.querySelector('[data-extra-add]').textContent = money(credit ? amount : amount + vat) + ' so‘m';
      var type = extraModal.querySelector('[data-extra-type]').value;
      extraModal.querySelector('[data-extra-add-btn]').disabled = !type || amount <= 0;
    }
    extraModal.addEventListener('input', extraPreview);
    extraModal.addEventListener('change', extraPreview);
    extraModal.querySelector('[data-extra-add-btn]').addEventListener('click', function () {
      var type = extraModal.querySelector('[data-extra-type]').value;
      var amount = extraModal.querySelector('[data-extra-amount]').value;
      if (!type || !amount) return;
      extras.push({
        type: type,
        amount: amount,
        vat: extraModal.querySelector('[data-extra-vat]').value || '0',
        credit: extraModal.querySelector('[data-extra-credit]').checked,
        doc: extraModal.querySelector('[data-extra-doc]').value || '',
      });
      extraModal.classList.remove('open');
      ['[data-extra-type]', '[data-extra-doc]', '[data-extra-date]', '[data-extra-amount]'].forEach(function (sel) {
        extraModal.querySelector(sel).value = '';
      });
      extraModal.querySelector('[data-extra-vat]').value = '0';
      extraPreview();
      renderExtras();
    });
    extraPreview();
  }

  document.querySelectorAll('.av-file input[type="file"]').forEach(function (input) {
    input.addEventListener('change', function () {
      var label = input.parentNode.querySelector('[data-file-name]');
      if (label && input.files.length) label.textContent = input.files[0].name;
    });
  });

  document.querySelectorAll('[data-mxik-clear]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var field = document.getElementById('mxikField');
      if (field) field.value = '';
    });
  });
  document.querySelectorAll('[data-mxik-search]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var field = document.getElementById('mxikField');
      if (field) field.focus();
    });
  });

  var intake = document.getElementById('intakeForm');
  if (intake) {
    function recalc() {
      var net = num(intake.purchase_net.value);
      var rate = num(intake.vat_rate.value);
      var vat = Math.round(net * rate / 100);
      intake.querySelector('[data-vat]').textContent = money(vat) + ' so‘m';
      intake.querySelector('[data-gross]').textContent = money(net + vat) + ' so‘m';
      var mode = (intake.querySelector('input[name="vat_mode"]:checked') || {}).value;
      var extra = num(intake.dataset.extra);
      var base = net;
      if (mode === 'cost') base = net + vat;
      if (mode === 'proportional') {
        var cred = num(intake.credit_percent.value || 100) / 100;
        base = net + Math.round(vat * (1 - cred));
      }
      intake.querySelector('[data-initial]').textContent = money(base + extra) + ' so‘m';
      var prop = intake.querySelector('[data-prop]');
      if (prop) prop.hidden = mode !== 'proportional';
      var warehouse = intake.querySelector('input[name="place_mode"]:checked');
      var wh = warehouse && warehouse.value === 'warehouse';
      intake.querySelectorAll('[data-wh]').forEach(function (el) { el.hidden = !wh; });
      intake.querySelectorAll('[data-op]').forEach(function (el) { el.hidden = wh; });
      var saveWh = intake.querySelector('[data-save-wh]');
      var saveOp = intake.querySelector('[data-save-op]');
      if (saveWh) saveWh.disabled = !wh;
      if (saveOp) saveOp.disabled = wh;
    }
    intake.addEventListener('input', recalc);
    intake.addEventListener('change', recalc);
    recalc();
  }

  function fillModern(modal, btn) {
    modal.dataset.residual = btn.dataset.residual || '0';
    modal.dataset.months = btn.dataset.months || '0';
    var link = document.getElementById('histLink');
    if (link && btn.dataset.history) link.href = btn.dataset.history;
    var hist = modal.querySelector('[data-mod-history]');
    if (hist) {
      hist.innerHTML = '';
      var rows = [];
      try { rows = JSON.parse(btn.dataset.rows || '[]'); } catch (e) { rows = []; }
      rows.forEach(function (row) {
        var tr = document.createElement('tr');
        [row.date, row.name, money(num(row.amount)) + ' so‘m', row.months, row.act || '—'].forEach(function (val) {
          var td = document.createElement('td');
          td.textContent = val;
          tr.appendChild(td);
        });
        hist.appendChild(tr);
      });
      if (!rows.length) hist.innerHTML = '<tr><td colspan="5">Tarix yo‘q</td></tr>';
    }
    previewModern(modal);
  }
  function previewModern(modal) {
    if (!modal) return;
    var amount = 0;
    modal.querySelectorAll('input[name="mod_amount"]').forEach(function (el) { amount += num(el.value); });
    var months = num((modal.querySelector('input[name="added_months"]') || {}).value);
    var residual = num(modal.dataset.residual) + amount;
    var left = num(modal.dataset.months) + months;
    var resEl = modal.querySelector('[data-mod-residual]');
    var monEl = modal.querySelector('[data-mod-months]');
    if (resEl) resEl.textContent = money(num(modal.dataset.residual)) + ' + ' + money(amount) + ' = ' + money(residual);
    if (monEl) monEl.textContent = num(modal.dataset.months) + ' + ' + months + ' = ' + left;
  }
  var modModal = document.getElementById('modModal');
  if (modModal) {
    modModal.addEventListener('input', function () { previewModern(modModal); });
    var more = modModal.querySelector('[data-mod-more]');
    if (more) more.addEventListener('click', function () {
      var box = modModal.querySelector('[data-mod-rows]');
      var wrap = document.createElement('div');
      wrap.innerHTML = '<label>Modernizatsiya sanasi<input type="date" name="mod_date"></label><label>Modernizatsiya nomi<input name="mod_name"></label><label>Modernizatsiya summasi<input name="mod_amount" value="0"></label>';
      while (wrap.firstChild) box.appendChild(wrap.firstChild);
    });
  }

  function fillConservation(modal, btn) {
    var status = btn.dataset.status || '';
    var badge = modal.querySelector('[data-cons-badge]');
    if (badge) {
      badge.textContent = status === 'conserved' ? 'Konservatsiyada' : (status === 'finished' ? 'Eskirish tugagan' : 'Faol');
      badge.className = 'av-badge ' + (status === 'conserved' ? 'warn' : (status === 'finished' ? 'mute' : 'ok'));
    }
    function openChild(id) {
      modal.classList.remove('open');
      var child = document.getElementById(id);
      if (!child) return;
      child.classList.add('open');
      var form = child.querySelector('form[data-action-template]');
      if (form && btn.dataset.action) form.action = btn.dataset.action;
      var title = child.querySelector('[data-title]');
      if (title && btn.dataset.title) title.textContent = btn.dataset.title;
      syncRequired(child);
    }
    var ret = modal.querySelector('[data-cons-return]');
    if (ret) {
      ret.disabled = status !== 'conserved';
      ret.onclick = function () { openChild('returnModal'); };
    }
    var start = modal.querySelector('[data-cons-start]');
    if (start) {
      start.disabled = status !== 'active';
      start.onclick = function () { openChild('pauseModal'); };
    }
    var excel = modal.querySelector('[data-cons-excel]');
    if (excel && btn.dataset.excel) excel.href = btn.dataset.excel;
    var body = modal.querySelector('[data-cons-history]');
    if (body) {
      body.innerHTML = '';
      var events = [];
      try { events = JSON.parse(btn.dataset.events || '[]'); } catch (e) { events = []; }
      events.forEach(function (ev) {
        var tr = document.createElement('tr');
        tr.innerHTML = '<td>' + ev.date + '</td><td>' + ev.action + '</td><td>' + ev.order + '</td><td>' + ev.reason + '</td>';
        body.appendChild(tr);
      });
      if (!events.length) body.innerHTML = '<tr><td colspan="4">Tarix yo‘q</td></tr>';
    }
  }

  document.querySelectorAll('[data-lease-form]').forEach(function (form) {
    function sync() {
      var lessor = (form.querySelector('input[name="lessor_type"]:checked') || {}).value;
      form.querySelectorAll('[data-lessor]').forEach(function (el) {
        var on = el.getAttribute('data-lessor') === lessor;
        el.hidden = !on;
        el.querySelectorAll('input, select').forEach(function (inp) { inp.disabled = !on; });
        if (el.matches('input, select')) el.disabled = !on;
      });
      form.querySelectorAll('[data-lessor-label]').forEach(function (el) {
        el.hidden = el.getAttribute('data-lessor-label') !== lessor;
      });
      var ptype = form.property_type.value;
      form.querySelectorAll('[data-prop]').forEach(function (el) {
        var on = el.getAttribute('data-prop') === ptype;
        el.hidden = !on;
        el.querySelectorAll('input, select').forEach(function (inp) { inp.disabled = !on; });
      });
      form.querySelectorAll('[data-prop-not]').forEach(function (el) {
        var on = el.getAttribute('data-prop-not') !== ptype;
        el.hidden = !on;
        el.querySelectorAll('input, select').forEach(function (inp) { inp.disabled = !on; });
      });
      var propTitle = form.querySelector('[data-prop-title]');
      if (propTitle) propTitle.textContent = ptype === 'Transport vositasi' ? '(avtotransport)' : '';
      if (form.end_date) form.end_date.disabled = !!(form.indefinite && form.indefinite.checked);
      var eStatus = form.querySelector('[data-e-status]');
      if (eStatus) eStatus.classList.toggle('av-ok', eStatus.value === 'Ro‘yxatdan o‘tgan');
      if (form.indefinite && form.indefinite.checked && form.end_date) form.end_date.value = '';
      var yattSel = form.querySelector('[data-vat-yatt]');
      var companySel = form.querySelector('[data-vat-company]');
      var vatSel = lessor === 'yatt' ? yattSel : companySel;
      var vatPayer = !!vatSel && vatSel.value === '1';
      var person = lessor === 'person';
      form.querySelectorAll('[data-tax="vat"]').forEach(function (el) { el.hidden = person || !vatPayer; });
      form.querySelectorAll('[data-tax="jshds"]').forEach(function (el) { el.hidden = !person; });
      form.querySelectorAll('[data-tax="none"]').forEach(function (el) { el.hidden = person || vatPayer; });
      var amount = num(form.monthly_amount.value);
      if (form.free_use.checked) amount = 0;
      var tax = 0, payable = amount, base = amount;
      if (person) {
        var mode = (form.querySelector('input[name="calc_mode"]:checked') || {}).value;
        if (mode === 'netto') {
          payable = amount;
          base = Math.round(payable / 0.88);
          tax = base - payable;
        } else {
          tax = Math.round(amount * 0.12);
          payable = amount - tax;
        }
      } else if (vatPayer && form.vat_included && form.vat_included.value === '1') {
        tax = Math.round(amount * 0.12);
        payable = amount + tax;
      }
      var vatCase = !person && vatPayer;
      form.querySelectorAll('[data-tax-label]').forEach(function (el) {
        el.hidden = (el.getAttribute('data-tax-label') === 'vat') !== vatCase;
      });
      var labels = person
        ? ['Oylik ijara summasi', 'Ushlab qolinadigan JShDS (12%)', 'Egasiga o‘tkaziladigan summa']
        : (vatPayer ? ['Asosiy summa', 'QQS (12%)', 'Jami to‘lov'] : ['Oylik ijara summasi', 'Soliq ushlanmaydi', 'To‘lanadigan summa']);
      ['l1', 'l2', 'l3'].forEach(function (key, idx) {
        var el = form.querySelector('[data-lease-' + key + ']');
        if (el) el.textContent = labels[idx];
      });
      var baseEl = form.querySelector('[data-lease-base]');
      var taxEl = form.querySelector('[data-lease-tax]');
      var payEl = form.querySelector('[data-lease-pay]');
      if (baseEl) baseEl.textContent = money(base);
      if (taxEl) taxEl.textContent = money(tax);
      if (payEl) payEl.textContent = money(payable);
    }
    form.addEventListener('input', sync);
    form.addEventListener('change', sync);
    sync();
  });

  var archive = document.querySelector('[data-archive-form]');
  if (archive) {
    function lineTotal() {
      var names = archive.querySelectorAll('input[name="line_name"]');
      var qtys = archive.querySelectorAll('input[name="line_qty"]');
      var prices = archive.querySelectorAll('input[name="line_price"]');
      var total = 0;
      names.forEach(function (el, idx) {
        if (!el.value) return;
        total += num(qtys[idx] && qtys[idx].value) * num(prices[idx] && prices[idx].value);
      });
      archive.querySelectorAll('[data-line-total], [data-new-balance]').forEach(function (el) { el.textContent = money(total); });
      var life = archive.querySelector('[name="life_months"]');
      archive.querySelectorAll('[data-new-life]').forEach(function (el) { el.textContent = life ? (life.value || '0') : '0'; });
    }
    function recalcArchive() {
      var residual = num(archive.dataset.residual);
      var kind = archive.dataset.kind;
      var rateEl = archive.querySelector('[name="vat_rate"]');
      var rate = rateEl ? num(rateEl.value) : 12;
      if (kind === 'sale') {
        var price = num((archive.querySelector('[name="price"]') || {}).value);
        var vat = Math.round(price * rate / 100);
        var profit = price - residual;
        var vatEl = archive.querySelector('[data-sale-vat]');
        var totalEl = archive.querySelector('[data-sale-total]');
        var profitEl = archive.querySelector('[data-sale-profit]');
        var signEl = archive.querySelector('[data-sale-sign]');
        if (vatEl) vatEl.textContent = money(vat);
        if (totalEl) totalEl.textContent = money(price + vat);
        if (profitEl) profitEl.textContent = money(profit);
        if (signEl) signEl.textContent = profit >= 0 ? '(Foyda)' : '(Zarar)';
      }
      if (kind === 'free') {
        var market = num((archive.querySelector('[name="market"]') || {}).value || residual);
        var freeVat = Math.round(market * rate / 100);
        var freeVatEl = archive.querySelector('[data-free-vat]');
        var freeTotalEl = archive.querySelector('[data-free-total]');
        if (freeVatEl) freeVatEl.textContent = money(freeVat);
        if (freeTotalEl) freeTotalEl.textContent = money(market + freeVat);
      }
      lineTotal();
      var scrap = archive.querySelector('[name="scrap"]');
      var block = archive.querySelector('[data-scrap-block]');
      if (scrap && block) block.hidden = !scrap.checked;
    }
    var add = archive.querySelector('[data-add-line]');
    if (add) {
      add.addEventListener('click', function () {
        var grid = archive.querySelector('[data-line-grid]');
        if (!grid) return;
        ['line_name', 'line_unit', 'line_qty', 'line_price'].forEach(function (name, idx) {
          var input = document.createElement('input');
          input.name = name;
          if (idx === 1) input.value = 'dona';
          if (idx === 2) input.value = '1';
          if (idx === 3) input.value = '0';
          grid.appendChild(input);
        });
        recalcArchive();
      });
    }
    archive.addEventListener('input', recalcArchive);
    archive.addEventListener('change', recalcArchive);
    recalcArchive();
  }
})();
