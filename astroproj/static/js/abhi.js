/* "अभी" card: what is running right now, from the day's windows (core/utils/abhi.py).
   <div data-abhi data-lang="hi|en"> with a <script type="application/json" id="abhi-data"> sibling. */
(function () {
  var box = document.querySelector("[data-abhi]");
  var src = document.getElementById("abhi-data");
  if (!box || !src) return;
  var rows = JSON.parse(src.textContent || "[]");
  var hi = box.dataset.lang === "hi", L = hi ? 1 : 0;
  var T = {
    red: ["Right now: do not start anything new", "अभी नया काम शुरू न करें"],
    amber: ["Right now: fine for routine work; keep new beginnings for later", "अभी रोज़ के काम करें; नई शुरुआत थोड़ी देर बाद"],
    green: ["Right now: a good time", "अभी शुभ समय है"],
    plain: ["Right now: an ordinary time", "अभी सामान्य समय है"],
    until: ["until", "तक"], from: ["from", "से"], next: ["Next", "आगे"],
    ended: ["Today's times are over. Open tomorrow's panchang.", "आज का समय पूरा हुआ। कल का पंचांग देखें।"]
  };
  var ICON = { good: "✓", avoid: "✕", neutral: "•", info: "" };
  var GROUP_ORDER = ["kaal", "caution", "muhurat", "yoga", "chog", "hora"];
  // Times on the city's own clock (a New York page read in India still shows New York time)
  var TZ = box.dataset.tz || undefined;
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
  function rank(r) { var i = GROUP_ORDER.indexOf(r.g); return (r.g === "caution" && r.k === "neutral") ? 99 : i; }
  function clockHtml(now) { return hm(now); }
  function el(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  var list = box.querySelector("[data-list]"), sum = box.querySelector("[data-sum]"), nxt = box.querySelector("[data-next]"),
      clock = box.querySelector("[data-clock]"), limbs = box.querySelector("[data-limbs]");

  function render() {
    var now = Date.now() / 1000;
    if (clock) clock.textContent = clockHtml(now);
    var live = rows.filter(function (r) { return r.s <= now && now < r.e; });
    if (!live.length && rows.length && now > rows[rows.length - 1].e) { sum.textContent = T.ended[L]; sum.className = "abhi-sum plain"; list.innerHTML = ""; return; }
    var hard = live.filter(function (r) { return r.k === "avoid" && (r.g === "kaal" || r.g === "caution"); });
    var good = live.filter(function (r) { return r.k === "good" && r.g !== "chog"; });
    var chog = live.filter(function (r) { return r.g === "chog"; })[0];
    var level = hard.length ? "red" : (chog && chog.k === "avoid") ? "amber" : (good.length || (chog && chog.k === "good")) ? "green" : "plain";
    sum.textContent = T[level][L];
    sum.className = "abhi-sum " + level;
    list.innerHTML = "";
    live.filter(function (r) { return r.g !== "limb"; })
      .sort(function (a, b) { return rank(a) - rank(b); })
      .forEach(function (r) {
        var li = el("li", "abhi-" + r.k);
        li.appendChild(el("span", "abhi-ic", ICON[r.k]));
        var body = el("span", "abhi-body");
        var top = el("span", "abhi-name", r.n[L]);
        body.appendChild(top);
        body.appendChild(el("span", "abhi-until", " · " + (hi ? hm(r.e) + " " + T.until[1] : T.until[0] + " " + hm(r.e))));
        if (r.w && r.w[L]) body.appendChild(el("span", "abhi-why", r.w[L]));
        li.appendChild(body);
        list.appendChild(li);
      });
    if (limbs) {
      limbs.textContent = live.filter(function (r) { return r.g === "limb"; })
        .map(function (r) { return r.n[L] + " (" + (hi ? hm(r.e) + " तक" : "until " + hm(r.e)) + ")"; }).join(" · ");
    }
    if (nxt) {
      var up = rows.filter(function (r) { return r.s > now && r.s - now < 4 * 3600 && r.g !== "limb" && r.g !== "hora" && r.k !== "neutral"; })
        .sort(function (a, b) { return a.s - b.s; })[0];
      nxt.textContent = up ? T.next[L] + ": " + up.n[L] + " " + (hi ? hm(up.s) + " " + T.from[1] : T.from[0] + " " + hm(up.s)) : "";
    }
  }
  render();
  setInterval(render, 20000);
  document.addEventListener("visibilitychange", function () { if (!document.hidden) render(); });
})();
