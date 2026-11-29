/* Turns <input data-dateselect> (value "dd.mm.yyyy") into Kun / Oy / Yil dropdowns.
   The original input stays in the form (hidden) so the server keeps receiving dd.mm.yyyy. */
(function () {
  var MONTHS = ['Yanvar', 'Fevral', 'Mart', 'Aprel', 'May', 'Iyun', 'Iyul', 'Avgust', 'Sentabr', 'Oktabr', 'Noyabr', 'Dekabr'];

  function option(value, label, selected) {
    var o = document.createElement('option');
    o.value = value;
    o.textContent = label;
    if (selected) o.selected = true;
    return o;
  }

  function build(input) {
    if (input.dataset.dsReady) return;
    input.dataset.dsReady = '1';
    var now = new Date().getFullYear();
    var back = parseInt(input.dataset.yearsBack || '5', 10);
    var fwd = parseInt(input.dataset.yearsForward || '1', 10);
    var m = /^(\d{1,2})\.(\d{1,2})\.(\d{4})$/.exec((input.value || '').trim());
    var cur = m ? { d: +m[1], m: +m[2], y: +m[3] } : { d: 0, m: 0, y: 0 };

    var wrap = document.createElement('span');
    wrap.className = 'ds-wrap';
    var day = document.createElement('select');
    var mon = document.createElement('select');
    var year = document.createElement('select');
    day.appendChild(option('', 'Kun'));
    for (var d = 1; d <= 31; d++) day.appendChild(option(d, d, d === cur.d));
    mon.appendChild(option('', 'Oy'));
    MONTHS.forEach(function (name, i) { mon.appendChild(option(i + 1, name, i + 1 === cur.m)); });
    year.appendChild(option('', 'Yil'));
    for (var y = now + fwd; y >= now - back; y--) year.appendChild(option(y, y, y === cur.y));
    [day, mon, year].forEach(function (s) { wrap.appendChild(s); });

    function sync() {
      if (day.value && mon.value && year.value) {
        var dd = ('0' + day.value).slice(-2);
        var mm = ('0' + mon.value).slice(-2);
        input.value = dd + '.' + mm + '.' + year.value;
      } else {
        input.value = '';
      }
    }
    [day, mon, year].forEach(function (s) { s.addEventListener('change', sync); });
    input.hidden = true;
    input.parentNode.insertBefore(wrap, input.nextSibling);
  }

  function init() {
    document.querySelectorAll('input[data-dateselect]').forEach(build);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
