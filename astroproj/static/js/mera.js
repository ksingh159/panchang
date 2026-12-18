/* /mera-panchang/: show the cards the visitor chose, in their order (kept in localStorage, never sent anywhere),
   plus the Chandra/Tara bal card, the Ishtkaal clock and the running choghadiya. */
(function () {
  var KEY = "vp-mera-cards", BAL = "vp-mera-bal";
  var wrap = document.querySelector("[data-mera]");
  if (!wrap) return;
  var hi = document.documentElement.lang === "hi";
  function read(k) { try { return JSON.parse(localStorage.getItem(k) || "null"); } catch (e) { return null; } }
  function write(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} }
  var defaults = (wrap.dataset.default || "").split(",");
  function cards() { return Array.prototype.slice.call(wrap.querySelectorAll(":scope > [data-card]")); }

  function apply(order) {
    var all = cards(), byKey = {};
    all.forEach(function (c) { byKey[c.dataset.card] = c; c.hidden = true; });
    order.forEach(function (k) { var c = byKey[k]; if (c) { c.hidden = false; wrap.appendChild(c); } });
    all.forEach(function (c) { if (c.hidden) wrap.appendChild(c); });
  }
  var order = read(KEY) || defaults;
  apply(order);

  // Customise panel
  var panel = document.querySelector("[data-mera-panel]"), list = document.querySelector("[data-mera-list]");
  function fillPanel() {
    var items = Array.prototype.slice.call(list.children), byKey = {};
    items.forEach(function (li) { byKey[li.dataset.key] = li; });
    order.forEach(function (k) { if (byKey[k]) list.appendChild(byKey[k]); });
    items.forEach(function (li) { if (order.indexOf(li.dataset.key) < 0) list.appendChild(li); });
    Array.prototype.forEach.call(list.children, function (li) { li.querySelector("input").checked = order.indexOf(li.dataset.key) >= 0; });
  }
  document.querySelector("[data-mera-edit]").addEventListener("click", function () {
    panel.hidden = !panel.hidden; if (!panel.hidden) { fillPanel(); panel.scrollIntoView({behavior: "smooth", block: "start"}); }
  });
  list.addEventListener("click", function (e) {
    var b = e.target.closest("button"); if (!b) return;
    var li = b.closest("li");
    if (b.hasAttribute("data-up") && li.previousElementSibling) list.insertBefore(li, li.previousElementSibling);
    if (b.hasAttribute("data-down") && li.nextElementSibling) list.insertBefore(li.nextElementSibling, li);
  });
  document.querySelector("[data-mera-save]").addEventListener("click", function () {
    order = Array.prototype.filter.call(list.children, function (li) { return li.querySelector("input").checked; })
      .map(function (li) { return li.dataset.key; });
    write(KEY, order); apply(order); panel.hidden = true; window.scrollTo({top: wrap.offsetTop - 80, behavior: "smooth"});
  });
  document.querySelector("[data-mera-reset]").addEventListener("click", function () {
    try { localStorage.removeItem(KEY); } catch (e) {}
    order = defaults; apply(order); fillPanel();
  });

  // Chandra bal and Tara bal from a chosen Moon sign / nakshatra (or a name's first syllable)
  var bal = document.querySelector("[data-bal]");
  var moon = JSON.parse((document.getElementById("bal-moon") || {}).textContent || "{}");
  var names = JSON.parse((document.getElementById("bal-names") || {}).textContent || "{}");
  if (bal && moon.moon_sign) {
    var selR = bal.querySelector("[data-bal-rashi]"), selN = bal.querySelector("[data-bal-nak]"), out = bal.querySelector("[data-bal-out]");
    var GOOD_TARA = [2, 4, 6, 8, 9], GOOD_HOUSE = [1, 3, 6, 7, 10, 11];
    var TARA_HI = ["जन्म", "सम्पत्", "विपत्", "क्षेम", "प्रत्यरि", "साधना", "नैधन", "मित्र", "परम मित्र"];
    function at(spans, now) { for (var i = 0; i < spans.length; i++) if (spans[i][1] <= now && now < spans[i][2]) return spans[i]; return spans[0]; }
    var TZ = (document.querySelector("[data-abhi]") || {dataset: {}}).dataset.tz || undefined;
    function parts(ts) {
      var o = {};
      try {
        new Intl.DateTimeFormat("en-GB", {timeZone: TZ, year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", hourCycle: "h23"})
          .formatToParts(new Date(ts * 1000)).forEach(function (p) { o[p.type] = p.value; });
      } catch (e) { var d = new Date(ts * 1000); o = {year: d.getFullYear(), month: d.getMonth() + 1, day: d.getDate(), hour: ("0" + d.getHours()).slice(-2), minute: ("0" + d.getMinutes()).slice(-2)}; }
      return o;
    }
    function hm(ts) {
      var p = parts(ts), n = parts(Date.now() / 1000), t = p.hour + ":" + p.minute;
      var days = Math.round((Date.UTC(p.year, p.month - 1, p.day) - Date.UTC(n.year, n.month - 1, n.day)) / 86400000);
      if (days === 0) return t;
      if (days === 1) return (hi ? "कल " : "tomorrow ") + t;
      return (+p.day) + "/" + (+p.month) + " " + t;
    }
    function line(ok, text) { var p = document.createElement("p"); p.className = "bal-line " + (ok ? "ok" : "no"); p.textContent = (ok ? "✓ " : "✕ ") + text; return p; }
    function show() {
      var saved = read(BAL) || {}, now = Date.now() / 1000;
      if (saved.r != null) selR.value = saved.r; if (saved.n != null) selN.value = saved.n;
      out.innerHTML = "";
      var m = at(moon.moon_sign, now), nk = at(moon.nakshatra, now);
      if (selR.value !== "") {
        var h = ((m[0] - (+selR.value)) % 12 + 12) % 12 + 1, ok = GOOD_HOUSE.indexOf(h) >= 0;
        var moonName = names.rashi[m[0]][hi ? 1 : 0];
        out.appendChild(line(ok, hi ? "चन्द्र बल: " + (ok ? "अनुकूल" : "कमज़ोर") + " — चन्द्रमा " + moonName + " में, आपकी राशि से " + h + "वाँ (" + hm(m[2]) + " तक)"
                                    : "Chandra bal: " + (ok ? "favourable" : "weak") + " — Moon in " + moonName + ", " + h + " from your sign (until " + hm(m[2]) + ")"));
      }
      if (selN.value !== "") {
        var t = ((nk[0] - (+selN.value)) % 27 + 27) % 27 % 9 + 1, ok2 = GOOD_TARA.indexOf(t) >= 0;
        var tn = hi ? TARA_HI[t - 1] : names.tara[t - 1];
        out.appendChild(line(ok2, hi ? "तारा बल: " + tn + " तारा — " + (ok2 ? "अनुकूल" : (t === 1 ? "मिश्रित" : "प्रतिकूल")) + " (" + hm(nk[2]) + " तक)"
                                     : "Tara bal: " + tn + " tara — " + (ok2 ? "favourable" : (t === 1 ? "mixed" : "unfavourable")) + " (until " + hm(nk[2]) + ")"));
      }
      if (!out.children.length) out.textContent = hi ? "ऊपर राशि या नक्षत्र चुनें।" : "Choose your sign or nakshatra above.";
    }
    function save() { write(BAL, {r: selR.value, n: selN.value}); show(); }
    selR.addEventListener("change", save); selN.addEventListener("change", save);
    bal.querySelector("[data-bal-fromname]").addEventListener("click", function () {
      var name = bal.querySelector("[data-bal-name]").value.trim(); if (!name) return;
      fetch("/api/naam-rashi/?name=" + encodeURIComponent(name), {credentials: "same-origin"}).then(function (r) { return r.json(); })
        .then(function (j) {
          if (!j.ok) { out.textContent = hi ? "इस नाम से राशि नहीं मिली; राशि चुनें।" : "Could not read that name; please choose the sign."; return; }
          selR.value = j.rashi; selN.value = j.nak; save();
        });
    });
    show(); setInterval(show, 60000);
  }

  // Ishtkaal clock (ghati-pal-vipal since sunrise)
  var box = document.getElementById("ishtkaal");
  if (box) {
    var rise = +box.dataset.sunrise, next = +box.dataset.next, u = {};
    ["g", "p", "v"].forEach(function (k) { u[k] = box.querySelector('[data-u="' + k + '"]'); });
    var tick = function () {
      var now = Date.now() / 1000, from = rise;
      if (now < rise) from = rise - 86400; else if (now >= next) from = next;
      var s = Math.max(0, now - from);
      u.g.textContent = Math.floor(s / 1440); u.p.textContent = Math.floor((s % 1440) / 24); u.v.textContent = Math.floor((s % 24) / 0.4);
    };
    tick(); setInterval(tick, 400);
  }

  // Mark the running choghadiya
  function markChog() {
    var now = Date.now() / 1000;
    Array.prototype.forEach.call(document.querySelectorAll(".chog-rows li"), function (li) {
      li.classList.toggle("now", +li.dataset.s <= now && now < +li.dataset.e);
    });
  }
  markChog(); setInterval(markChog, 30000);
})();
