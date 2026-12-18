// The calendar PDF form (partials/calendar_pdf_form.html): "another town" box, default month names per city,
// at most three highlighted tithis.
(function () {
  var form = document.getElementById('calendar-pdf'); if (!form) return;
  var city = document.getElementById('pdf-city'), wrap = document.getElementById('pdf-town-wrap'),
      town = document.getElementById('pdf-town'), months = document.getElementById('pdf-months'),
      amanta = (form.dataset.amanta || '').split(' ');
  function sync() {
    var other = city.value === 'other';
    wrap.style.display = other ? '' : 'none';
    town.required = other;
    if (!other) { town.value = ''; document.getElementById('pdf-place-id').value = ''; }
  }
  city.addEventListener('change', function () {
    if (city.value !== 'other') months.value = amanta.indexOf(city.value) >= 0 ? 'amanta' : 'purnimanta';
    sync();
    if (city.value === 'other') town.focus();
  });
  sync();
  var boxes = form.querySelectorAll('input[name=mark]');
  function limit() {
    var n = 0; boxes.forEach(function (b) { if (b.checked) n++; });
    boxes.forEach(function (b) { b.disabled = !b.checked && n >= 3; });
  }
  boxes.forEach(function (b) { b.addEventListener('change', limit); });
})();
