/* Site-wide helpers (partials/action_bar.html):
   - WhatsApp share of this page with its heading
   - reminders sheet (calendar files, morning notification)
   - read aloud in Hindi or English with the phone's own voice (nothing is sent anywhere)
   - bigger text (three sizes, remembered on this phone)
   - tap a panchang word (तिथि, करण, भद्रा...) for a one-line meaning */
(function () {
  var hi = (document.documentElement.lang || "").slice(0, 2) === "hi", L = hi ? 0 : 1;
  function $(s, r) { return (r || document).querySelector(s); }
  function $$(s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); }
  function store(k, v) { try { localStorage.setItem(k, v); } catch (e) {} }
  function read(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }

  /* Share: the page heading + address */
  var wa = $("[data-vp-wa]");
  if (wa) {
    var h1 = $("h1"), canon = ($('link[rel="canonical"]') || {}).href || location.href.split("#")[0];
    var text = (h1 ? h1.textContent.replace(/\s+/g, " ").trim() : document.title) + "\n" + canon;
    wa.href = "https://wa.me/?text=" + encodeURIComponent(text);
  }

  /* Reminders sheet */
  var sheet = $("[data-vp-sheet]");
  function closeSheet() { if (sheet) sheet.hidden = true; }
  $$("[data-vp-remind]").forEach(function (b) { b.addEventListener("click", function () { sheet.hidden = !sheet.hidden; }); });
  $$("[data-vp-close]").forEach(function (b) { b.addEventListener("click", closeSheet); });
  document.addEventListener("keydown", function (e) { if (e.key === "Escape") { closeSheet(); hidePop(); } });

  /* Bigger text: normal -> 115% -> 130% */
  var SIZES = ["", "vp-big", "vp-bigger"], size = Math.max(0, SIZES.indexOf(read("vp-text") || ""));
  function applySize() { SIZES.forEach(function (c) { if (c) document.documentElement.classList.remove(c); });
                         if (SIZES[size]) document.documentElement.classList.add(SIZES[size]); }
  applySize();
  $$("[data-vp-text]").forEach(function (b) { b.addEventListener("click", function () {
    size = (size + 1) % SIZES.length; store("vp-text", SIZES[size]); applySize(); }); });

  /* Read aloud */
  var listen = $("[data-vp-listen]"), synth = window.speechSynthesis;
  if (listen && synth && window.SpeechSynthesisUtterance) {
    listen.hidden = false;
    var speaking = false;
    function label(on) { listen.querySelector("[data-label]").textContent = on ? listen.dataset.on : listen.dataset.off; speaking = on; }
    function pageText() {
      var root = $(".pg") || $("main") || document.body;
      var clone = root.cloneNode(true);
      $$("script, style, .breadcrumbs, nav, form, .location-bar, .ad-slot, .ad-side, .ad-inline, table, [hidden], .vp-bar, .vp-sheet, .wa-share, .app-promo, [data-mera-panel]", clone)
        .forEach(function (n) { n.remove(); });
      return clone.textContent.replace(/\s+/g, " ").trim().slice(0, 6000);
    }
    function chunks(text) {   // short pieces: long utterances stop early on some phones
      var parts = text.replace(/([।.!?])\s+/g, "$1\n").split("\n"), out = [], cur = "";
      parts.forEach(function (p) { if ((cur + " " + p).length > 220) { if (cur) out.push(cur); cur = p; } else cur = (cur + " " + p).trim(); });
      if (cur) out.push(cur); return out;
    }
    function voice() {
      var want = hi ? "hi" : "en-IN", vs = synth.getVoices();
      return vs.filter(function (v) { return v.lang.replace("_", "-").indexOf(want) === 0; })[0] ||
             (hi ? null : vs.filter(function (v) { return v.lang.indexOf("en") === 0; })[0]) || null;
    }
    listen.addEventListener("click", function () {
      if (speaking) { synth.cancel(); label(false); return; }
      var list = chunks(pageText()), v = voice();
      if (!list.length) return;
      label(true);
      list.forEach(function (c, i) {
        var u = new SpeechSynthesisUtterance(c);
        u.lang = hi ? "hi-IN" : "en-IN"; if (v) u.voice = v; u.rate = 0.95;
        if (i === list.length - 1) u.onend = function () { label(false); };
        u.onerror = function () { label(false); };
        synth.speak(u);
      });
    });
    window.addEventListener("pagehide", function () { synth.cancel(); });
  }

  /* Tap a word for its meaning: [Hindi meaning, English meaning] */
  var G = {
    "तिथि|Tithi": ["चन्द्र दिवस: चन्द्रमा सूर्य से हर 12° आगे बढ़ता है तो एक तिथि पूरी होती है। एक पक्ष में 15 तिथियाँ।",
                    "Lunar day: one tithi passes each time the Moon gains 12° on the Sun. 15 in each fortnight."],
    "नक्षत्र|Nakshatra": ["चन्द्रमा जिस तारा-समूह में है। आकाश के 27 बराबर भाग, हर एक 13°20′।",
                          "The star group the Moon is in: the sky split into 27 equal parts of 13°20′."],
    "योग|Yoga": ["सूर्य और चन्द्रमा के देशान्तर का योग; 27 योग, जैसे सिद्धि, शुभ, व्यतीपात।",
                 "From the Sun's and Moon's longitudes added together; 27 yogas such as Siddhi, Shubh, Vyatipata."],
    "करण|Karana": ["आधी तिथि। 11 करण हैं; विष्टि करण को ही भद्रा कहते हैं।",
                   "Half a tithi. There are 11; the Vishti karana is Bhadra."],
    "वार|Vaar": ["सप्ताह का दिन; पंचांग में वार सूर्योदय से बदलता है, आधी रात से नहीं।",
                 "Weekday; in the panchang it changes at sunrise, not at midnight."],
    "राहुकाल|राहु काल|Rahu Kaal": ["दिन का आठवाँ भाग जो राहु का माना जाता है। इसमें नया काम शुरू नहीं करते; चल रहा काम चलता रहे।",
                                    "One eighth of the day assigned to Rahu. New work is not started; ongoing work carries on."],
    "गुलिक काल|गुलिक|Gulika Kaal|Gulika": ["शनि-पुत्र गुलिक का समय। इसमें शुरू किया काम दोहराना पड़ता है, इसलिए शुभ काम टालते हैं।",
                                         "Gulika's time. What starts now tends to repeat, so auspicious work is avoided."],
    "यमगण्ड|Yamaganda": ["दिन का वह भाग जो यम का माना जाता है; नई शुरुआत और यात्रा टालें।",
                         "The part of the day assigned to Yama; avoid new beginnings and travel."],
    "अभिजीत मुहूर्त|अभिजित मुहूर्त|Abhijit Muhurat": ["दोपहर के आसपास का 48 मिनट का शुभ मुहूर्त; बुधवार को छोड़कर हर काम के लिए अच्छा।",
                                                      "The 48-minute window around midday; good for any work except on Wednesdays."],
    "ब्रह्म मुहूर्त|Brahma Muhurat": ["सूर्योदय से लगभग 96 मिनट पहले के 48 मिनट: पूजा, ध्यान, पढ़ाई के लिए सबसे अच्छे।",
                                      "48 minutes about 96 minutes before sunrise: best for puja, meditation and study."],
    "विजय मुहूर्त|Vijay Muhurat": ["दोपहर बाद का मुहूर्त; जीत वाले कामों (परीक्षा, मुक़दमा) के लिए शुभ।",
                                   "An afternoon muhurat, good for work where you want to win (exams, court)."],
    "प्रदोष काल|Pradosh Kaal": ["सूर्यास्त के बाद का समय; शिव पूजा और दीपदान के लिए।", "The time after sunset; for Shiva puja and lamps."],
    "चौघड़िया|Choghadiya": ["दिन और रात के आठ-आठ भाग। अमृत, शुभ, लाभ अच्छे; चर यात्रा के लिए; उद्वेग, रोग, काल में नया काम टालें।",
                            "Day and night split into eight parts each. Amrit, Shubh, Labh good; Char for travel; Udveg, Rog, Kaal avoid new work."],
    "होरा|Hora": ["दिन-रात के 24 घण्टे, हर एक किसी ग्रह का। काम उस ग्रह के स्वभाव से चुनते हैं।",
                  "24 hours of day and night, each ruled by a planet; work is chosen to suit that planet."],
    "भद्रा|Bhadra": ["विष्टि करण का नाम। इसमें शुभ काम, यात्रा और खरीदारी टालते हैं (होलिका दहन, राखी में खास ध्यान)।",
                     "The Vishti karana. Auspicious work, travel and purchases are avoided (watched closely for Holi and Rakhi)."],
    "पंचक|Panchak": ["चन्द्रमा कुम्भ-मीन में (धनिष्ठा के उत्तरार्ध से रेवती तक)। लकड़ी, छत डालना, दक्षिण यात्रा बिना उपाय के टालें।",
                     "Moon in Kumbha-Meena (second half of Dhanishta to Revati). Avoid wood, roofing and southward travel without remedy."],
    "दिशा शूल|Disha Shool": ["वार के अनुसार जिस दिशा की यात्रा अशुभ मानी जाती है; जाना हो तो उपाय करके निकलें।",
                             "The direction considered unlucky to travel on that weekday; if you must go, do the remedy first."],
    "चन्द्र राशि|Moon sign": ["इस समय चन्द्रमा जिस राशि में है (लगभग सवा दो दिन एक राशि में)।",
                              "The sign the Moon is in now (about 2¼ days in each)."],
    "पक्ष|Paksha": ["चन्द्र मास का आधा भाग: शुक्ल (बढ़ता चन्द्रमा) और कृष्ण (घटता चन्द्रमा)।",
                    "Half of the lunar month: Shukla (waxing) and Krishna (waning)."],
    "मास|Month": ["पूर्णिमान्त मास पूर्णिमा पर ख़त्म होता है (उत्तर भारत), अमान्त अमावस्या पर (महाराष्ट्र, गुजरात, दक्षिण)।",
                  "A purnimanta month ends at Purnima (North India), an amanta month at Amavasya (Maharashtra, Gujarat, South)."],
    "ऋतु|Ritu": ["छह ऋतुएँ, हर एक दो मास की: वसन्त, ग्रीष्म, वर्षा, शरद, हेमन्त, शिशिर।",
                 "Six seasons of two months each: Vasant, Grishma, Varsha, Sharad, Hemant, Shishir."],
    "इष्टकाल|Ishtkaal": ["सूर्योदय से अब तक बीता समय, घटी-पल-विपल में: पुरानी भारतीय घड़ी।",
                         "Time since sunrise in ghati, pal and vipal: the old Indian clock."],
    "दिनमान|Dinmaan": ["सूर्योदय से सूर्यास्त तक दिन की लम्बाई, घटी-पल में (1 घटी = 24 मिनट)।",
                       "Length of the day from sunrise to sunset, in ghati and pal (1 ghati = 24 minutes)."],
    "रात्रिमान|Ratrimaan": ["सूर्यास्त से अगले सूर्योदय तक रात की लम्बाई, घटी-पल में।",
                            "Length of the night from sunset to the next sunrise, in ghati and pal."],
    "संवत्|संवत|Samvat": ["वर्ष गिनने के भारतीय सम्वत्: विक्रम संवत् (ईस्वी + 57), शक (−78), कलियुग संवत्।",
                          "Indian eras: Vikram Samvat (AD + 57), Shaka (AD − 78), Kali Yuga era."],
    "चन्द्र बल|Chandra bal": ["आपकी जन्म-राशि से आज चन्द्रमा का स्थान। 1, 3, 6, 7, 10, 11वाँ हो तो अनुकूल।",
                              "Where today's Moon is counted from your Moon sign: 1, 3, 6, 7, 10 or 11 is favourable."],
    "तारा बल|Tara bal": ["आपके जन्म-नक्षत्र से आज के नक्षत्र की गिनती (9 के चक्र में)। सम्पत्, क्षेम, साधना, मित्र, परम मित्र अनुकूल।",
                         "Today's nakshatra counted from your birth nakshatra in cycles of 9. Sampat, Kshema, Sadhana, Mitra, Param Mitra are favourable."],
    "सर्वार्थ सिद्धि योग|Sarvartha Siddhi Yoga": ["वार और नक्षत्र का शुभ संयोग; अधिकांश कामों में सफलता बढ़ाने वाला।",
                                                 "A good weekday-nakshatra combination that helps most work succeed."],
    "अमृत सिद्धि योग|Amrit Siddhi Yoga": ["वार और नक्षत्र का अमृत संयोग; शुभ काम शुरू करने के लिए उत्तम।",
                                          "The nectar weekday-nakshatra combination; excellent for starting good work."],
    "रवि योग|Ravi Yoga": ["सूर्य और चन्द्र नक्षत्र की विशेष गिनती से बनता है; दिन के कई दोष कम करता है।",
                          "Formed by a count between the Sun's and Moon's nakshatras; said to reduce many doshas of the day."],
    "व्यतीपात|Vyatipata": ["27 योगों में से अशुभ योग; पूरे योग में शुभ काम टालते हैं (मुहूर्त चिन्तामणि)।",
                           "An inauspicious yoga; auspicious work is avoided for all of it (Muhurta Chintamani)."],
    "गण्ड मूल|Ganda Mool": ["अश्विनी, आश्लेषा, मघा, ज्येष्ठा, मूल, रेवती: इनमें जन्म हो तो मूल शान्ति करते हैं।",
                            "Ashwini, Ashlesha, Magha, Jyeshtha, Moola, Revati: a birth in these calls for Mool shanti."],
    "घटी|Ghati": ["24 मिनट। 60 घटी = एक दिन-रात।", "24 minutes; 60 ghati make a day and night."],
    "सूर्य नक्षत्र|Sun's nakshatra": ["सूर्य जिस नक्षत्र में है (लगभग 13-14 दिन एक नक्षत्र में); खेती और ऋतु इसी से।",
                                     "The nakshatra the Sun is in (about 13-14 days each); farming seasons follow it."]
  };
  var terms = [];
  Object.keys(G).forEach(function (k) { k.split("|").forEach(function (w) { terms.push([w, G[k]]); }); });
  terms.sort(function (a, b) { return b[0].length - a[0].length; });
  var pop = $("[data-vp-pop]");
  function hidePop() { if (pop) pop.hidden = true; }
  function match(text) {
    var t = text.replace(/\s+/g, " ").trim();
    if (!t || t.length > 40) return null;
    for (var i = 0; i < terms.length; i++) {
      var w = terms[i][0];
      if (t === w || t.indexOf(w + " ") === 0 || t.indexOf(w + ":") === 0 || t.indexOf(w + " (") === 0 || t.indexOf(w + " /") === 0) return terms[i];
    }
    return null;
  }
  if (pop) {
    $$(".pg td:first-child, .pg th, .pg dt, .pg .gyaan-kicker, .pg .abhi-name, .pg h3, .pg .ishtkaal-label").forEach(function (el) {
      if (el.closest(".vp-bar, .vp-sheet, [data-mera-panel]") || el.querySelector("a, input, select, button")) return;
      var m = match(el.textContent);
      if (!m) return;
      el.classList.add("vp-term"); el.tabIndex = 0; el.setAttribute("role", "button");
      el.dataset.meaning = m[1][L];
      el.dataset.term = m[0];
    });
    document.addEventListener("click", function (e) {
      var el = e.target.closest(".vp-term");
      if (!el) { if (!e.target.closest("[data-vp-pop]")) hidePop(); return; }
      pop.innerHTML = "";
      var b = document.createElement("strong"); b.textContent = el.dataset.term; pop.appendChild(b);
      pop.appendChild(document.createTextNode(" " + el.dataset.meaning));
      var r = el.getBoundingClientRect();
      pop.hidden = false;
      var top = window.scrollY + r.bottom + 6, left = Math.min(window.scrollX + r.left, window.scrollX + document.documentElement.clientWidth - pop.offsetWidth - 10);
      pop.style.top = top + "px"; pop.style.left = Math.max(10, left) + "px";
    });
    document.addEventListener("keydown", function (e) { if (e.key === "Enter" && e.target.classList && e.target.classList.contains("vp-term")) e.target.click(); });
    window.addEventListener("scroll", hidePop, {passive: true});
  }
})();
