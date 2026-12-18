/* "Aaj ka panchang" as a 1080x1920 image for WhatsApp Status, drawn in the browser (the phone shapes Hindi
   correctly, and the server does no work). Shared with the phone's share sheet, or downloaded where that is missing. */
(function () {
  var btn = document.querySelector("[data-status-card]"), src = document.getElementById("status-card-data");
  if (!btn || !src) return;
  var all = JSON.parse(src.textContent), lang = btn.dataset.lang === "hi" ? "hi" : "en", D = all[lang];
  var FONT = getComputedStyle(document.body).fontFamily || "sans-serif";
  var W = 1080, H = 1920, MAROON = "#7a1f1f", GOLD = "#e8a33d", INK = "#2b1d14";

  function wrap(ctx, text, maxW) {
    var words = String(text).split(" "), lines = [], cur = "";
    words.forEach(function (w) { var t = cur ? cur + " " + w : w; if (ctx.measureText(t).width > maxW && cur) { lines.push(cur); cur = w; } else cur = t; });
    if (cur) lines.push(cur); return lines;
  }
  function draw() {
    var c = document.createElement("canvas"); c.width = W; c.height = H;
    var x = c.getContext("2d");
    var g = x.createLinearGradient(0, 0, 0, H); g.addColorStop(0, "#fff8ec"); g.addColorStop(1, "#fbe9cf");
    x.fillStyle = g; x.fillRect(0, 0, W, H);
    x.fillStyle = MAROON; x.fillRect(0, 0, W, 300);
    x.fillStyle = GOLD; x.fillRect(0, 300, W, 12);
    x.fillStyle = "#fff"; x.textAlign = "center";
    x.font = "bold 92px " + FONT; x.fillText(D.title, W / 2, 140);
    x.font = "48px " + FONT; x.fillText(D.date, W / 2, 225);
    x.fillStyle = MAROON; x.font = "bold 56px " + FONT; x.fillText("📍 " + D.city, W / 2, 410);
    if (D.samvat) { x.fillStyle = "#7a5200"; x.font = "40px " + FONT; x.fillText(D.samvat, W / 2, 475); }
    var y = 560;
    if (D.fest) {
      x.fillStyle = "#fff4dc"; x.fillRect(60, y - 60, W - 120, 100);
      x.fillStyle = "#7a5200"; x.font = "bold 50px " + FONT; x.fillText(D.fest, W / 2, y + 8); y += 120;
    }
    x.textAlign = "left";
    y += 20;
    D.rows.forEach(function (r) {
      x.fillStyle = "rgba(122,31,31,.15)"; x.fillRect(60, y, W - 120, 2);
      x.fillStyle = MAROON; x.font = "bold 44px " + FONT; x.fillText(r[0], 80, y + 72);
      x.fillStyle = INK; x.font = "46px " + FONT;
      var lines = wrap(x, r[1], W - 540);
      lines.forEach(function (l, i) { x.fillText(l, 470, y + 72 + i * 58); });
      y += 110 + (lines.length - 1) * 58;
    });
    if (D.tips && D.tips.length) {
      y += 30;
      x.fillStyle = MAROON; x.font = "bold 46px " + FONT; x.fillText(D.tips_h, 80, y + 40); y += 70;
      x.fillStyle = INK; x.font = "42px " + FONT;
      D.tips.forEach(function (t) {
        wrap(x, t, W - 160).forEach(function (l) { if (y < H - 230) { x.fillText(l, 80, y + 40); y += 54; } });
        y += 14;
      });
    }
    x.fillStyle = MAROON; x.fillRect(0, H - 170, W, 170);
    x.fillStyle = "#fff"; x.textAlign = "center"; x.font = "bold 50px " + FONT;
    x.fillText("varanasipanchang.com", W / 2, H - 95);
    x.font = "36px " + FONT; x.fillText(lang === "hi" ? "काशी के नियमों से · निःशुल्क" : "By Kashi rules · Free", W / 2, H - 42);
    return c;
  }
  btn.addEventListener("click", function () {
    var c = draw();
    c.toBlob(function (blob) {
      var file = new File([blob], "aaj-ka-panchang.png", {type: "image/png"});
      var text = D.title + " · " + D.date + "\n" + location.origin + location.pathname;
      if (navigator.canShare && navigator.canShare({files: [file]})) {
        navigator.share({files: [file], text: text}).catch(function () {});
      } else {
        var a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = "aaj-ka-panchang.png";
        document.body.appendChild(a); a.click(); setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 1000);
      }
    }, "image/png");
  });
  window.__vpStatusCard = draw;   // for testing
})();
