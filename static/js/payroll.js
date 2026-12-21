/* HR payroll helpers (no dependencies).
 *
 * 1. [+] column slots:   <button type="button" class="slot-add" data-slot-add="GROUP">+</button>
 *      header (group) cell : <th class="grp" data-slot-head="GROUP" colspan="N">
 *      sub-header + body   : cells carrying data-slot-group="GROUP" data-slot="0|1|2..."
 *      inputs inside slot k are named  e<emp>__GROUP__<k>__field ; a click clones slot k -> k+1.
 * 2. "+ yana N ta":      <button type="button" class="more-link" data-more="ID">  toggles  <div class="more-lines" id="ID" hidden>
 * 3. <dialog class="payroll-dialog" id="X"> opened with  data-open-dialog="X"  and closed with  data-close-dialog.
 * 4. Tabel: data-auto-actual keeps "auto" flag (nothing to do here, server compares to auto_actual).
 */
(function () {
  'use strict';

  // Highest line index already used by any input of this group in the table (visible slots
  // *and* the hidden "+ yana N ta" popovers), so a new slot never reuses an existing name.
  function maxNameIndex(table, group) {
    var re = new RegExp('__' + group + '__(\\d+)__');
    var max = -1;
    table.querySelectorAll('[name]').forEach(function (el) {
      var m = re.exec(el.name);
      if (m) { max = Math.max(max, parseInt(m[1], 10)); }
    });
    return max;
  }

  function renameSlot(node, group, from, to) {
    var re = new RegExp('__' + group + '__\\d+__');
    node.querySelectorAll('[name]').forEach(function (el) {
      el.name = el.name.replace(re, '__' + group + '__' + to + '__');
      if (el.tagName === 'SELECT') { el.selectedIndex = 0; }
      else if (el.type === 'checkbox' || el.type === 'radio') { el.checked = false; }
      else if (el.type !== 'hidden') { el.value = ''; }
    });
  }

  function addSlot(group) {
    var table = document.querySelector('.payroll-table');
    if (!table) { return; }
    var cells = table.querySelectorAll('[data-slot-group="' + group + '"]');
    var last = -1;
    cells.forEach(function (c) { last = Math.max(last, parseInt(c.getAttribute('data-slot'), 10)); });
    if (last < 0) { return; }
    var next = last + 1;
    var nameIdx = Math.max(next, maxNameIndex(table, group) + 1);
    var rows = {};
    table.querySelectorAll('tr').forEach(function (tr) {
      var set = Array.prototype.filter.call(tr.children, function (c) {
        return c.getAttribute('data-slot-group') === group && parseInt(c.getAttribute('data-slot'), 10) === last;
      });
      if (!set.length) { return; }
      var anchor = set[set.length - 1];
      set.forEach(function (c) {
        var clone = c.cloneNode(true);
        clone.setAttribute('data-slot', String(next));
        renameSlot(clone, group, last, nameIdx);
        clone.querySelectorAll('.more-lines, .more-link').forEach(function (n) { n.remove(); });
        anchor.parentNode.insertBefore(clone, anchor.nextSibling);
        anchor = clone;
      });
      rows[tr] = true;
    });
    table.querySelectorAll('[data-slot-head="' + group + '"]').forEach(function (th) {
      var per = parseInt(th.getAttribute('data-slot-cols') || '4', 10);
      th.colSpan = (th.colSpan || per) + per;
    });
  }

  // "+ qator": clone the last row of one employee block (rows carry data-emp="<id>").
  // Prefix cells (T/R, name, ...) carry data-prefix and a rowspan on the first row.
  function addRow(empId) {
    var rows = Array.prototype.slice.call(document.querySelectorAll('tr[data-emp="' + empId + '"]'));
    if (!rows.length) { return; }
    var last = rows[rows.length - 1];
    var clone = last.cloneNode(true);
    clone.querySelectorAll('[data-prefix]').forEach(function (c) { c.remove(); });
    clone.querySelectorAll('[name]').forEach(function (el) {
      el.name = el.name.replace(/__(\d+)__/, function (m, n) { return '__' + (parseInt(n, 10) + 1) + '__'; });
      if (el.tagName === 'SELECT') { el.selectedIndex = 0; }
      else if (el.type === 'checkbox' || el.type === 'radio') { el.checked = false; }
      else if (el.type !== 'hidden') { el.value = ''; }
    });
    clone.querySelectorAll('[data-clear]').forEach(function (n) { n.textContent = ''; });
    last.parentNode.insertBefore(clone, last.nextSibling);
    rows[0].querySelectorAll('[data-prefix]').forEach(function (c) {
      c.rowSpan = (c.rowSpan || 1) + 1;
    });
  }

  document.addEventListener('click', function (ev) {
    var addr = ev.target.closest('[data-row-add]');
    if (addr) { ev.preventDefault(); addRow(addr.getAttribute('data-row-add')); return; }

    var add = ev.target.closest('[data-slot-add]');
    if (add) { ev.preventDefault(); addSlot(add.getAttribute('data-slot-add')); return; }

    var more = ev.target.closest('[data-more]');
    if (more) {
      ev.preventDefault();
      var box = document.getElementById(more.getAttribute('data-more'));
      if (box) { box.hidden = !box.hidden; }
      return;
    }

    var open = ev.target.closest('[data-open-dialog]');
    if (open) {
      ev.preventDefault();
      var dlg = document.getElementById(open.getAttribute('data-open-dialog'));
      if (dlg && dlg.showModal) { dlg.showModal(); } else if (dlg) { dlg.setAttribute('open', ''); }
      return;
    }
    var close = ev.target.closest('[data-close-dialog]');
    if (close) {
      ev.preventDefault();
      var d = close.closest('dialog');
      if (d && d.close) { d.close(); }
    }
  });

  // Open the approve dialog straight away when the server asks for it (?confirm=1).
  document.addEventListener('DOMContentLoaded', function () {
    var auto = document.querySelector('dialog[data-autoopen="1"]');
    if (auto && auto.showModal) { auto.showModal(); }
  });
})();
