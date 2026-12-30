(function () {
  function openModal(id) {
    var el = document.getElementById(id);
    if (el) el.classList.add('open');
  }
  function closeModal(el) {
    var modal = el.closest('.rc-modal');
    if (modal) modal.classList.remove('open');
  }
  function closeAddMenus(except) {
    document.querySelectorAll('.rc-add.open').forEach(function (wrap) {
      if (wrap === except) return;
      wrap.classList.remove('open');
      var toggle = wrap.querySelector('[data-add-menu]');
      if (toggle) toggle.setAttribute('aria-expanded', 'false');
    });
  }
  document.addEventListener('keydown', function (ev) {
    if (ev.key === 'Escape') closeAddMenus();
  });
  document.addEventListener('click', function (ev) {
    var addToggle = ev.target.closest('[data-add-menu]');
    if (addToggle) {
      var wrap = addToggle.closest('.rc-add');
      var willOpen = wrap && !wrap.classList.contains('open');
      closeAddMenus(willOpen ? wrap : null);
      if (wrap) {
        wrap.classList.toggle('open', willOpen);
        addToggle.setAttribute('aria-expanded', willOpen ? 'true' : 'false');
      }
      return;
    }
    if (!ev.target.closest('.rc-add')) closeAddMenus();
    var open = ev.target.closest('[data-open]');
    if (open) {
      closeAddMenus();
      openModal(open.getAttribute('data-open'));
    }
    if (ev.target.closest('[data-close]')) closeModal(ev.target);
    var chev = ev.target.closest('.rc-chev, .rc-expand');
    if (chev) {
      var id = chev.getAttribute('data-expand') || (chev.querySelector('[data-target]') || chev).getAttribute('data-target');
      var row = id && document.getElementById(id);
      if (row) row.classList.toggle('open');
    }
    var edit = ev.target.closest('[data-edit]');
    if (edit) {
      var tpl = document.getElementById('edit-' + edit.getAttribute('data-edit'));
      var slot = document.getElementById('edit-slot');
      if (tpl && slot) {
        slot.innerHTML = '';
        slot.appendChild(tpl.content.cloneNode(true));
        openModal('edit-party');
      }
    }
    var add = ev.target.closest('[data-add]');
    if (add) addRow(add.getAttribute('data-add'));
    var inv = ev.target.closest('[data-invoice]');
    if (inv) {
      document.getElementById('new-invoice-contract').value = inv.getAttribute('data-invoice');
      var fields = document.getElementById('new-invoice-fields');
      if (fields) fields.hidden = false;
    }
  });
  function addRow(tbodyId) {
    var body = document.getElementById(tbodyId);
    if (!body || !body.rows.length) return;
    var clone = body.rows[0].cloneNode(true);
    clone.querySelectorAll('input').forEach(function (input) {
      if (input.type !== 'hidden' && input.type !== 'radio') input.value = '';
    });
    body.appendChild(clone);
    Array.prototype.forEach.call(body.rows, function (row, idx) {
      if (row.cells[0]) row.cells[0].textContent = idx + 1;
    });
  }
  document.addEventListener('change', function (ev) {
    if (ev.target.matches('[data-subject]')) {
      var tax = ev.target.value === 'tax';
      document.getElementById('opening-tax').hidden = !tax;
      document.getElementById('opening-cp').hidden = tax;
      document.getElementById('import-subject').value = ev.target.value;
      var link = document.getElementById('opening-template');
      if (link) link.href = link.href.split('?')[0] + '?subject=' + ev.target.value;
    }
    if (ev.target.matches('[data-tax]')) {
      var code = ev.target.selectedOptions[0] && ev.target.selectedOptions[0].getAttribute('data-code');
      var input = ev.target.closest('tr').querySelector('[name="tax_code"]');
      if (input && code) input.value = code;
    }
    if (ev.target.matches('[data-residency]')) {
      var non = ev.target.value === 'nonresident';
      var stir = document.getElementById('stir-label');
      var tin = document.getElementById('tin-label');
      if (stir) stir.hidden = non;
      if (tin) tin.hidden = !non;
    }
    if (ev.target.name === 'side') {
      document.querySelectorAll('[name="row_side"]').forEach(function (el) { el.value = ev.target.value; });
      var label = document.querySelector('.rc-balance-label');
      if (label) label.textContent = ev.target.value === 'debitor' ? 'Ortiqcha to‘lov' : 'Qoldiq';
    }
    if (ev.target.classList && ev.target.classList.contains('rc-amount')) recount();
    if (ev.target.matches('[data-contract-filter]') && ev.target.form) ev.target.form.submit();
  });
  function recount() {
    var rows = document.querySelectorAll('#tax-rows tr');
    var sum = 0;
    rows.forEach(function (row) {
      var input = row.querySelector('[name="amount"]');
      sum += Number(String((input && input.value) || '0').replace(/\s/g, '')) || 0;
    });
    var count = document.getElementById('tax-count');
    var total = document.getElementById('tax-sum');
    if (count) count.textContent = rows.length;
    if (total) total.textContent = sum.toLocaleString('ru-RU');
  }
  var imported = document.getElementById('recon-import');
  if (imported) {
    try {
      var data = JSON.parse(imported.textContent);
      openModal('opening-modal');
      var subject = data.subject === 'cp' ? 'cp' : 'tax';
      var subjectSelect = document.querySelector('#opening-form [name="subject"]');
      if (subjectSelect) { subjectSelect.value = subject; subjectSelect.dispatchEvent(new Event('change', { bubbles: true })); }
      var rows = data.rows || [];
      if (subject === 'tax' && rows.length) {
        var body = document.getElementById('tax-rows');
        rows.forEach(function (row, idx) {
          if (idx > 0) addRow('tax-rows');
          var tr = body.rows[idx];
          if (!tr) return;
          var set = function (name, value) { var el = tr.querySelector('[name="' + name + '"]'); if (el) el.value = value || ''; };
          set('doc_date', row.date);
          set('doc_number', row.number);
          set('doc_kind', row.kind);
          set('tax_name', row.tax);
          set('tax_code', row.code);
          set('amount', row.amount);
          set('row_side', row.side);
        });
        recount();
      }
      if (subject === 'cp' && rows.length) {
        var first = rows[0];
        ['name', 'stir', 'director', 'phone', 'account', 'mfo'].forEach(function (key) {
          var el = document.querySelector('#opening-cp [name="' + key + '"]');
          if (el) el.value = first[key] || '';
        });
        rows.forEach(function (row, idx) {
          if (idx > 0) addRow('cp-rows');
          var tr = document.getElementById('cp-rows').rows[idx];
          if (!tr) return;
          var set = function (name, value) { var el = tr.querySelector('[name="' + name + '"]'); if (el) el.value = value || ''; };
          set('contract_number', row.contract);
          set('start', row.start);
          set('end', row.end);
          set('contract_amount', row.amount);
          set('ehf_number', row.ehf);
          set('ehf_date', row.ehf_date);
          set('ehf_amount', row.ehf_amount);
          set('paid', row.paid);
          set('balance', row.balance);
          set('row_side', row.side);
        });
      }
    } catch (err) {}
  }
})();
