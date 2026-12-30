# core/utils/gochar_year.py
"""
Yearly gochar: Rashifal <year> for the 12 Moon signs (/rashifal/<year>/...), the Shani, Guru and Rahu-Ketu gochar
pages (/gochar/...) and the Sade Sati checker (/sade-sati/). Owner's request, 8 Dec 2026.

Worked out from the sky with the same classical rules as the daily rashifal (rashifal.py), so the two never disagree:

  Astronomy   Swiss Ephemeris, sidereal, Lahiri (Chitrapaksha) ayanamsa, mean Rahu: the convention of almost every
              printed panchang and gochar article, so a reader comparing dates finds the same day. The true node is
              given beside it on the Rahu-Ketu page. Checked on 8 Dec 2026 against PanchangBodh, Astroyogi,
              Jagannatha Hora and Drik Panchang: Rahu into Capricorn 5 Dec 2026 22:32 IST, Jupiter into Cancer
              25 Jan 2027 and back to Leo 26 Jun, Saturn into Aries 3 Jun 2027, back to Pisces 20 Oct, into Aries
              again 23 Feb 2028 (the times of day differ by under an hour between ayanamsa variants; dates agree).
  Astrology   Results counted from the Moon sign (gochar phala, Phaladeepika ch. 26): Jupiter is favourable in the
              2nd, 5th, 7th, 9th and 11th; Saturn, Rahu and Ketu in the 3rd, 6th and 11th. Vedha: a favourable house
              is blocked while another slow graha sits in its vedha house (none between the Sun and Saturn).
              Exaltation and debilitation scale the result. Sade Sati is Saturn in the 12th, 1st and 2nd from the
              Moon; Dhaiya the 4th (Kantak) and 8th (Ashtama).
  Months      The daily rashifal's score without the Moon (which changes sign every 2.5 days), averaged over each
              month: Jupiter, Saturn, Rahu and Ketu set the base, the Sun, Mars, Mercury and Venus colour each month.
              Stars are spread over the year's 144 rashi-months (about 15% 2 stars, 35% 3, 35% 4, 15% 5).
  Wording     Written for this site; nothing taken from another source. Every entry is an (English, Hindi) pair.
              Owner's tone rule: reassure, never frighten; every hard placement comes with what to do; health
              lines always defer to the doctor. These are general readings for a Moon sign, not a kundali.
"""
from datetime import date, datetime, timedelta
from functools import lru_cache

import pytz
import swisseph as swe

from . import panchang_engine as pe
from . import rashifal as rf

IST = pytz.timezone("Asia/Kolkata")
YEAR_MIN, YEAR_MAX = 2025, 2035          # pages exist for these years (seo_years decides which are indexed)
SLOW = ("Jupiter", "Saturn", "Rahu", "Ketu")
FAST = ("Sun", "Mars", "Mercury", "Venus")
WEIGHT = {p: rf.WEIGHT[p] for p in SLOW}
GOOD = {p: rf.GOOD[p] for p in SLOW}
VEDHA = {p: rf.VEDHA[p] for p in SLOW}
VEDHA_BY = ("Jupiter", "Saturn")     # Phaladeepika's vedha table names the seven grahas; Rahu and Ketu block nothing
AREAS = ("career", "money", "family", "health", "studies")
MONTHS_EN = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
MONTHS_FULL = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
               "November", "December"]
MONTHS_HI = ["जनवरी", "फ़रवरी", "मार्च", "अप्रैल", "मई", "जून", "जुलाई", "अगस्त", "सितम्बर", "अक्टूबर", "नवम्बर", "दिसम्बर"]
PNAME = {"Jupiter": ("Guru (Jupiter)", "गुरु (बृहस्पति)"), "Saturn": ("Shani (Saturn)", "शनि"), "Rahu": ("Rahu", "राहु"),
         "Ketu": ("Ketu", "केतु"), "Sun": ("the Sun", "सूर्य"), "Mars": ("Mars", "मंगल"), "Mercury": ("Mercury", "बुध"),
         "Venus": ("Venus", "शुक्र")}
SHORT = {"Jupiter": ("Guru", "गुरु"), "Saturn": ("Shani", "शनि"), "Rahu": ("Rahu", "राहु"), "Ketu": ("Ketu", "केतु")}
PAGES = {"shani": ("Saturn",), "guru": ("Jupiter",), "rahu-ketu": ("Rahu", "Ketu")}     # /gochar/<slug>/<year>/
PAGE_OF = {"Saturn": "shani", "Jupiter": "guru", "Rahu": "rahu-ketu", "Ketu": "rahu-ketu"}

# ---------------------------------------------------------------------------
# What each slow graha does from each house counted from the Moon sign.
# short: a few words for tables; text: the reading; areas: where it shows (weights, sign from good/bad).
# ---------------------------------------------------------------------------
THEMES = {
    "Jupiter": {
        1: (("Change and restlessness", "बदलाव और बेचैनी"), {"health": .3, "money": .3, "career": .3},
            ("Guru over your Moon sign tends to bring change: a move, a new role or a shift in routine, with a restless "
             "mind and higher spending. Keep plans simple and avoid big promises made in a hurry.",
             "चन्द्र राशि पर गुरु प्रायः बदलाव लाते हैं: स्थान, भूमिका या दिनचर्या में परिवर्तन, साथ में मन की बेचैनी और अधिक "
             "खर्च। योजनाएँ सरल रखें और जल्दबाज़ी में बड़े वादे न करें।")),
        2: (("Money and family", "धन और परिवार"), {"money": 1, "family": .7},
            ("Guru in the 2nd is one of its best places: income steadies, savings grow, family life is warm and your words "
             "carry weight. A good time to plan finances and family occasions.",
             "दूसरे भाव में गुरु अपने सबसे अच्छे स्थानों में हैं: आय स्थिर होती है, बचत बढ़ती है, परिवार में अपनापन रहता है "
             "और आपकी बात का मान बढ़ता है। धन की योजना और पारिवारिक आयोजनों के लिए अच्छा समय।")),
        3: (("Effort, slower reward", "मेहनत, धीमा फल"), {"career": .5},
            ("Guru in the 3rd asks for more effort than usual for the same result. Short trips and paperwork increase, and "
             "a role or place may change. Stay patient and keep good terms with siblings and colleagues.",
             "तीसरे भाव में गुरु एक ही फल के लिए सामान्य से अधिक मेहनत माँगते हैं। छोटी यात्राएँ और कागज़ी काम बढ़ते हैं, और "
             "भूमिका या स्थान बदल सकता है। धैर्य रखें और भाई-बहनों व सहकर्मियों से सम्बन्ध अच्छे रखें।")),
        4: (("Home and peace of mind", "घर और मन की शान्ति"), {"family": .6, "health": .2},
            ("Guru in the 4th turns attention to home, mother and property. Repairs, a move or family duties can unsettle "
             "your peace of mind. Decide property matters slowly and keep time to rest at home.",
             "चौथे भाव में गुरु ध्यान घर, माता और सम्पत्ति पर ले जाते हैं। मरम्मत, घर बदलना या पारिवारिक ज़िम्मेदारियाँ मन की "
             "शान्ति को डगमगा सकती हैं। सम्पत्ति के फ़ैसले धीरे-धीरे लें और घर पर विश्राम का समय रखें।")),
        5: (("Children, studies, good counsel", "संतान, शिक्षा, सही सलाह"), {"studies": 1, "family": .6, "money": .3},
            ("Guru in the 5th favours children, studies and clear thinking. Good news about children, success in exams and "
             "sound advice from elders are its traditional results. A good time to learn, teach and plan.",
             "पाँचवें भाव में गुरु संतान, पढ़ाई और स्पष्ट सोच को बल देते हैं। संतान से शुभ समाचार, परीक्षा में सफलता और बड़ों "
             "की अच्छी सलाह इसके पारम्परिक फल हैं। सीखने, सिखाने और योजना बनाने का अच्छा समय।")),
        6: (("Health, loans, disagreements", "स्वास्थ्य, ऋण, मतभेद"), {"health": .6, "money": .3, "career": .2},
            ("Guru in the 6th asks for care with health, loans and disagreements. Avoid lending or borrowing without papers "
             "and do not put off routine check-ups. Steady service work goes well.",
             "छठे भाव में गुरु स्वास्थ्य, ऋण और मतभेदों में सावधानी माँगते हैं। बिना लिखा-पढ़ी के उधार लेने-देने से बचें और "
             "नियमित जाँच न टालें। सेवा का स्थिर काम अच्छा चलता है।")),
        7: (("Marriage and partnership", "विवाह और साझेदारी"), {"family": 1, "career": .3},
            ("Guru in the 7th is the classic sign for marriage, engagement and partnership. Married life is supportive, and "
             "business partners and clients respond well. Travel with family is pleasant.",
             "सातवें भाव में गुरु विवाह, सगाई और साझेदारी के लिए पारम्परिक रूप से शुभ माने जाते हैं। दाम्पत्य जीवन में सहयोग "
             "रहता है, और व्यापारिक साझेदार व ग्राहक अच्छा साथ देते हैं। परिवार के साथ यात्रा सुखद रहती है।")),
        8: (("Delays, keep a reserve", "देरी, बचत सुरक्षित रखें"), {"health": .6, "money": .4},
            ("Guru in the 8th is a slower stretch: delays, unplanned expenses and fatigue are mentioned. Keep savings aside, "
             "avoid risky investments and look after your health. Study, research and spiritual practice go well.",
             "आठवें भाव में गुरु का समय धीमा रहता है: देरी, अनियोजित खर्च और थकान बताई जाती है। बचत अलग रखें, जोखिम भरे "
             "निवेश से बचें और स्वास्थ्य का ध्यान रखें। अध्ययन, शोध और साधना अच्छी चलती है।")),
        9: (("Fortune and blessings", "भाग्य और आशीर्वाद"), {"career": .5, "money": .5, "studies": .4},
            ("Guru in the 9th brings luck and the blessings of elders and teachers. Long journeys, pilgrimage and higher "
             "studies are favoured, and efforts made now tend to pay off.",
             "नौवें भाव में गुरु भाग्य और बड़ों व गुरुजनों का आशीर्वाद लाते हैं। लम्बी यात्रा, तीर्थ और उच्च शिक्षा के योग बनते "
             "हैं, और इस समय किया गया प्रयास फल देता है।")),
        10: (("More responsibility at work", "काम में ज़िम्मेदारी"), {"career": .7},
             ("Guru in the 10th brings more responsibility at work and, in the classical view, the chance of a change of post "
              "or a transfer. Keep your work visible and on record, and avoid quarrels with seniors.",
              "दसवें भाव में गुरु काम में ज़िम्मेदारी बढ़ाते हैं और शास्त्रीय मत में पद बदलने या स्थानान्तरण की सम्भावना बनती "
              "है। अपना काम दिखता और लिखित रखें, और वरिष्ठों से विवाद न करें।")),
        11: (("Gains and wishes fulfilled", "लाभ और इच्छापूर्ति"), {"money": 1, "career": .6},
             ("Guru in the 11th is its best place: income rises, long-held wishes are fulfilled, and friends and contacts "
              "help. A good time to ask for what you have earned.",
              "ग्यारहवें भाव में गुरु अपने सबसे शुभ स्थान पर होते हैं: आय बढ़ती है, लम्बे समय की इच्छाएँ पूरी होती हैं, और मित्र "
              "व परिचित मदद करते हैं। जो कमाया है उसे माँगने का अच्छा समय।")),
        12: (("Expenses and distance", "खर्च और दूरी"), {"money": .6, "health": .2},
             ("Guru in the 12th raises expenses, often on good causes, travel or family needs, and can take you away from "
              "home. Budget carefully; charity, pilgrimage and rest are well placed now.",
              "बारहवें भाव में गुरु खर्च बढ़ाते हैं, अक्सर अच्छे कामों, यात्रा या परिवार की ज़रूरतों पर, और घर से दूर ले जा सकते "
              "हैं। बजट सोच-समझकर बनाएँ; दान, तीर्थ और विश्राम के लिए यह समय उचित है।")),
    },
    "Saturn": {
        1: (("Sade Sati, peak phase", "साढ़े साती, शिखर चरण"), {"health": .7, "career": .4, "family": .4},
            ("Shani over your Moon sign is the peak of Sade Sati. Expect slower results, more responsibility and days of "
             "low energy. A steady routine, honest work and care for health carry you through; this phase rewards "
             "patience more than haste.",
             "चन्द्र राशि पर शनि साढ़े साती का शिखर चरण है। फल धीमे, ज़िम्मेदारियाँ अधिक और कभी-कभी ऊर्जा कम रह सकती है। "
             "नियमित दिनचर्या, ईमानदार मेहनत और स्वास्थ्य की देखभाल से यह समय पार होता है; यह चरण जल्दबाज़ी से अधिक धैर्य "
             "का फल देता है।")),
        2: (("Sade Sati, setting phase", "साढ़े साती, अवरोही चरण"), {"money": .6, "family": .5},
            ("Shani in the 2nd is the last phase of Sade Sati: money, savings, family and speech ask for care. Spend with a "
             "plan and speak gently at home, and you will see lost ground slowly recovered.",
             "दूसरे भाव में शनि साढ़े साती का अन्तिम चरण है: धन, बचत, परिवार और वाणी में सावधानी चाहिए। योजना से खर्च करें "
             "और घर में नम्रता से बोलें, धीरे-धीरे खोया हुआ वापस मिलता दिखेगा।")),
        3: (("Courage and success", "साहस और सफलता"), {"career": .8, "health": .4},
            ("Shani in the 3rd is one of its best places. Hard work pays, courage rises and long-pending tasks get done. "
             "Good for steady growth at work, new skills and facing competition.",
             "तीसरे भाव में शनि अपने सबसे अच्छे स्थानों में हैं। मेहनत का फल मिलता है, साहस बढ़ता है और लम्बे समय से अटके "
             "काम पूरे होते हैं। काम में स्थिर प्रगति, नए कौशल और प्रतियोगिता के लिए अच्छा।")),
        4: (("Dhaiya: Kantak Shani", "ढैया: कण्टक शनि"), {"family": .6, "health": .3},
            ("Shani in the 4th is Kantak Shani, a Dhaiya. Home, mother, property and vehicles need attention, and the mind "
             "can feel restless. Keep property papers in order and do not rush a house move or purchase.",
             "चौथे भाव में शनि कण्टक शनि यानी ढैया है। घर, माता, सम्पत्ति और वाहन पर ध्यान देना होगा, और मन अशान्त रह सकता "
             "है। सम्पत्ति के कागज़ ठीक रखें और घर बदलने या खरीदने में जल्दबाज़ी न करें।")),
        5: (("Children and studies need patience", "संतान और पढ़ाई में धैर्य"), {"studies": .5, "family": .5, "money": .3},
            ("Shani in the 5th asks for patience with children and studies, and caution with speculation and shares. "
             "Mental strain can build up; regular breaks and clear plans help.",
             "पाँचवें भाव में शनि संतान और पढ़ाई में धैर्य, और सट्टे व शेयर में सावधानी माँगते हैं। मानसिक दबाव बढ़ सकता है; "
             "नियमित विश्राम और स्पष्ट योजना मदद करती है।")),
        6: (("Obstacles clear", "बाधाएँ दूर"), {"health": .6, "career": .5, "money": .3},
            ("Shani in the 6th is excellent: disputes settle, competition eases, debts get cleared and health improves "
             "with discipline. A strong time for service jobs, legal paperwork and steady routines.",
             "छठे भाव में शनि बहुत शुभ हैं: विवाद सुलझते हैं, प्रतियोगिता का दबाव घटता है, ऋण चुकते हैं और अनुशासन से "
             "स्वास्थ्य सुधरता है। नौकरी, कानूनी कागज़ी काम और नियमित दिनचर्या के लिए मज़बूत समय।")),
        7: (("Partnerships move slowly", "साझेदारी में धीमापन"), {"family": .7, "career": .2},
            ("Shani in the 7th tests marriage and partnerships through distance, duty or delay. Give time to your spouse and "
             "partners, keep agreements in writing, and avoid tiring travel where you can.",
             "सातवें भाव में शनि दाम्पत्य और साझेदारी की परीक्षा दूरी, ज़िम्मेदारी या देरी से लेते हैं। जीवनसाथी और साझेदारों को "
             "समय दें, समझौते लिखित रखें, और जहाँ हो सके थकाने वाली यात्रा से बचें।")),
        8: (("Dhaiya: Ashtama Shani", "ढैया: अष्टम शनि"), {"health": .8, "money": .4},
            ("Shani in the 8th is Ashtama Shani, the stronger Dhaiya. Delays, sudden expenses and health matters are "
             "mentioned. Keep a reserve fund, follow medical advice promptly and stay away from risky ventures.",
             "आठवें भाव में शनि अष्टम शनि यानी बड़ा ढैया है। देरी, अचानक खर्च और स्वास्थ्य सम्बन्धी बातें बताई जाती हैं। आपात "
             "कोष रखें, डॉक्टर की सलाह समय पर मानें और जोखिम भरे कामों से दूर रहें।")),
        9: (("Luck feels slow", "भाग्य में धीमापन"), {"career": .3, "money": .3, "studies": .3},
            ("Shani in the 9th makes luck feel slow: help from elders or the father may need effort, and long journeys "
             "tire. Steady duty and respect for teachers keep things moving.",
             "नौवें भाव में शनि भाग्य को धीमा करते हैं: बड़ों या पिता से सहयोग के लिए प्रयास करना पड़ सकता है, और लम्बी "
             "यात्राएँ थकाती हैं। कर्तव्य में स्थिरता और गुरुजनों का सम्मान काम आगे बढ़ाता है।")),
        10: (("Heavy workload", "काम का बोझ"), {"career": .6},
             ("Shani in the 10th brings a heavy workload and close scrutiny at work. Results come, but late; keep your "
              "conduct clean and avoid disputes with those in authority.",
              "दसवें भाव में शनि काम का बोझ और कड़ी निगरानी लाते हैं। फल मिलता है, पर देर से; आचरण साफ़ रखें और अधिकारियों "
              "से विवाद न करें।")),
        11: (("Steady income and gains", "स्थिर आय और लाभ"), {"money": 1, "career": .5},
             ("Shani in the 11th is one of its best places: income grows steadily, efforts made over years begin to pay, and "
              "older contacts help. A good time to build long-term assets.",
              "ग्यारहवें भाव में शनि अपने सबसे अच्छे स्थानों में हैं: आय स्थिर रूप से बढ़ती है, वर्षों की मेहनत का फल मिलने "
              "लगता है, और पुराने परिचित मदद करते हैं। लम्बी अवधि की सम्पत्ति बनाने का अच्छा समय।")),
        12: (("Sade Sati, rising phase", "साढ़े साती, आरोही चरण"), {"money": .6, "health": .4},
             ("Shani in the 12th begins Sade Sati: expenses rise, sleep and rest may suffer, and you may live or work away "
              "from home. Budget carefully and protect your sleep; this phase prepares the ground for the next.",
              "बारहवें भाव में शनि साढ़े साती की शुरुआत है: खर्च बढ़ते हैं, नींद और विश्राम कम हो सकता है, और घर से दूर रहना "
              "या काम करना पड़ सकता है। बजट सोच-समझकर बनाएँ और नींद का ध्यान रखें; यह चरण आगे की तैयारी कराता है।")),
    },
    "Rahu": {
        1: (("Restless ambition, some confusion", "बेचैन महत्वाकांक्षा, कुछ भ्रम"), {"health": .5, "family": .3},
            ("Rahu over your Moon sign stirs restless ambition and some confusion. Check facts before acting, avoid "
             "shortcuts, and look after diet and sleep.",
             "चन्द्र राशि पर राहु बेचैन महत्वाकांक्षा और कुछ भ्रम पैदा करते हैं। कुछ करने से पहले तथ्य जाँचें, शॉर्टकट से "
             "बचें, और भोजन व नींद का ध्यान रखें।")),
        2: (("Money slips, careful speech", "धन फिसलता है, संभलकर बोलें"), {"money": .5, "family": .4},
            ("Rahu in the 2nd can make money slip away and words come out sharp. Keep accounts tidy, avoid harsh speech at "
             "home and take care with food habits.",
             "दूसरे भाव में राहु धन को हाथ से फिसलवा सकते हैं और बातों में कड़वाहट ला सकते हैं। हिसाब साफ़ रखें, घर में "
             "कठोर वाणी से बचें और खान-पान का ध्यान रखें।")),
        3: (("Bold moves succeed", "साहसी कदम सफल"), {"career": .6},
            ("Rahu in the 3rd gives courage and drive. Bold initiatives, media, sales, technology and short travel bring "
             "results.",
             "तीसरे भाव में राहु साहस और जोश देते हैं। साहसिक पहल, मीडिया, बिक्री, तकनीक और छोटी यात्राओं से परिणाम मिलते हैं।")),
        4: (("Unrest at home", "घर में अशान्ति"), {"family": .5, "health": .2},
            ("Rahu in the 4th can unsettle home life and peace of mind. Double-check property and vehicle decisions, and "
             "give time to your mother and family.",
             "चौथे भाव में राहु घर और मन की शान्ति को अस्थिर कर सकते हैं। सम्पत्ति और वाहन के फ़ैसले दोबारा जाँचें, और माता व "
             "परिवार को समय दें।")),
        5: (("Clouded judgement", "निर्णय में धुंधलापन"), {"studies": .4, "family": .3, "money": .3},
            ("Rahu in the 5th can cloud judgement in love, studies and investments. Avoid speculation, listen closely to "
             "children and get a second opinion on big choices.",
             "पाँचवें भाव में राहु प्रेम, पढ़ाई और निवेश में निर्णय को धुंधला कर सकते हैं। सट्टे से बचें, संतान की बात ध्यान से "
             "सुनें और बड़े फ़ैसलों पर दूसरी राय लें।")),
        6: (("Competition and illness eased", "प्रतियोगिता और रोग में राहत"), {"health": .4, "career": .5},
            ("Rahu in the 6th helps you do well in competition and recover from lingering illness. Good for exams, legal "
             "paperwork and service.",
             "छठे भाव में राहु प्रतियोगिता में अच्छा प्रदर्शन और पुरानी बीमारी से उबरने में मदद करते हैं। परीक्षा, कानूनी कागज़ी "
             "काम और नौकरी के लिए अच्छा।")),
        7: (("Misunderstandings with partners", "साथी से गलतफ़हमी"), {"family": .6},
            ("Rahu in the 7th can bring misunderstandings with your spouse or business partners. Be clear and open, and read "
             "every agreement carefully.",
             "सातवें भाव में राहु जीवनसाथी या व्यापारिक साझेदार से गलतफ़हमी ला सकते हैं। स्पष्ट और पारदर्शी रहें, और हर समझौता "
             "ध्यान से पढ़ें।")),
        8: (("Sudden turns", "अचानक बदलाव"), {"health": .6, "money": .3},
            ("Rahu in the 8th brings sudden turns and hidden matters to the surface. Drive carefully, keep insurance and "
             "health checks up to date, and avoid secret dealings.",
             "आठवें भाव में राहु अचानक बदलाव और छिपी बातें सामने लाते हैं। सावधानी से वाहन चलाएँ, बीमा और स्वास्थ्य जाँच "
             "समय पर रखें, और गुप्त सौदों से बचें।")),
        9: (("Beliefs questioned", "मान्यताओं पर प्रश्न"), {"career": .2, "studies": .2},
            ("Rahu in the 9th questions old beliefs and can strain ties with the father or teachers. Foreign travel or study "
             "abroad is possible; keep respect even in disagreement.",
             "नौवें भाव में राहु पुरानी मान्यताओं पर प्रश्न उठाते हैं और पिता या गुरुजनों से सम्बन्धों में खिंचाव ला सकते हैं। "
             "विदेश यात्रा या वहाँ पढ़ाई सम्भव है; मतभेद में भी सम्मान बनाए रखें।")),
        10: (("Ambition and change at work", "काम में महत्वाकांक्षा और बदलाव"), {"career": .3},
             ("Rahu in the 10th makes you ambitious at work: sudden openings and sudden changes both come. Grow on merit, "
              "stay out of office politics and keep your record clean.",
              "दसवें भाव में राहु काम में महत्वाकांक्षा बढ़ाते हैं: अचानक अवसर भी आते हैं और अचानक बदलाव भी। योग्यता से आगे "
              "बढ़ें, दफ़्तर की राजनीति से दूर रहें और अपना रिकॉर्ड साफ़ रखें।")),
        11: (("Gains and new contacts", "लाभ और नए सम्पर्क"), {"money": .8, "career": .3},
             ("Rahu in the 11th is its best place: gains, new networks and unexpected income. Wishes held for long can come "
              "true.",
              "ग्यारहवें भाव में राहु अपने सबसे शुभ स्थान पर हैं: लाभ, नए सम्पर्क और अप्रत्याशित आय। लम्बे समय की इच्छाएँ पूरी "
              "हो सकती हैं।")),
        12: (("Expenses and foreign links", "खर्च और विदेश से जुड़ाव"), {"money": .5, "health": .3},
             ("Rahu in the 12th raises expenses and may bring foreign travel or work. Guard against waste and fraud, and "
              "protect your sleep.",
              "बारहवें भाव में राहु खर्च बढ़ाते हैं और विदेश यात्रा या काम ला सकते हैं। फ़िज़ूलखर्ची और धोखे से बचें, और नींद "
              "पूरी लें।")),
    },
    "Ketu": {
        1: (("Detachment, low energy", "विरक्ति, कम ऊर्जा"), {"health": .5},
            ("Ketu over your Moon sign can bring detachment, low energy or puzzling small health complaints. Rest well, keep "
             "a simple routine and turn to meditation or prayer.",
             "चन्द्र राशि पर केतु विरक्ति, कम ऊर्जा या स्वास्थ्य की छोटी-छोटी अस्पष्ट शिकायतें ला सकते हैं। अच्छा विश्राम करें, "
             "सरल दिनचर्या रखें, और ध्यान या प्रार्थना का सहारा लें।")),
        2: (("Care with money and words", "धन और वाणी में सावधानी"), {"money": .4, "family": .3},
            ("Ketu in the 2nd asks for care with money and words, and you may feel distant from family for a while. Avoid "
             "bluntness and keep savings safe.",
             "दूसरे भाव में केतु धन और वाणी में सावधानी माँगते हैं, और कुछ समय परिवार से दूरी महसूस हो सकती है। रूखी बातों से "
             "बचें और बचत सुरक्षित रखें।")),
        3: (("Courage and quick wins", "साहस और जल्दी सफलता"), {"career": .5},
            ("Ketu in the 3rd gives courage and quick wins in tasks that need focus. Short travel and skilled work go well.",
             "तीसरे भाव में केतु साहस और एकाग्रता वाले कामों में जल्दी सफलता देते हैं। छोटी यात्राएँ और कौशल का काम अच्छा "
             "चलता है।")),
        4: (("Restless at home", "घर में बेचैनी"), {"family": .5},
            ("Ketu in the 4th can make you restless at home or detached from comforts. Spend calm time with your mother and "
             "family, and check property papers.",
             "चौथे भाव में केतु घर में बेचैनी या सुख-सुविधाओं से विरक्ति ला सकते हैं। माता और परिवार के साथ शान्त समय बिताएँ, "
             "और सम्पत्ति के कागज़ जाँच लें।")),
        5: (("Wandering mind, spiritual interest", "भटकता मन, आध्यात्मिक रुचि"), {"studies": .4, "family": .3},
            ("Ketu in the 5th can distract studies and bring worry about children, while deepening interest in spiritual "
             "learning. Keep study hours regular.",
             "पाँचवें भाव में केतु पढ़ाई में ध्यान भटका सकते हैं और संतान की चिन्ता दे सकते हैं, साथ ही आध्यात्मिक ज्ञान में रुचि "
             "बढ़ाते हैं। पढ़ाई का समय नियमित रखें।")),
        6: (("Health and steady progress", "स्वास्थ्य और स्थिर प्रगति"), {"health": .4, "career": .4},
            ("Ketu in the 6th helps you do well in competition and recover from illness. Good for clearing debts and "
             "focused, competitive work.",
             "छठे भाव में केतु प्रतियोगिता में अच्छा प्रदर्शन और बीमारी से उबरने में मदद करते हैं। ऋण चुकाने और एकाग्र, "
             "प्रतियोगी काम के लिए अच्छा।")),
        7: (("Distance in relationships", "सम्बन्धों में दूरी"), {"family": .5},
            ("Ketu in the 7th can create distance or indifference in marriage and partnerships. Talk openly and make time "
             "for your partner.",
             "सातवें भाव में केतु दाम्पत्य और साझेदारी में दूरी या उदासीनता ला सकते हैं। खुलकर बात करें और साथी के लिए समय "
             "निकालें।")),
        8: (("Inner change, health care", "आन्तरिक बदलाव, स्वास्थ्य में सावधानी"), {"health": .5},
            ("Ketu in the 8th turns the mind to research and spiritual depth, but asks for care with health and sudden "
             "events. Do not ignore small symptoms.",
             "आठवें भाव में केतु मन को शोध और आध्यात्मिक गहराई की ओर ले जाते हैं, पर स्वास्थ्य और अचानक घटनाओं में सावधानी "
             "माँगते हैं। छोटे लक्षणों को अनदेखा न करें।")),
        9: (("Pilgrimage, your own path", "तीर्थ, अपनी राह"), {"career": .2},
            ("Ketu in the 9th draws you to pilgrimage and your own spiritual path, sometimes at odds with tradition or "
             "elders. Keep respect while you explore.",
             "नौवें भाव में केतु तीर्थ और अपनी आध्यात्मिक राह की ओर खींचते हैं, कभी परम्परा या बड़ों से मतभेद के साथ। खोज करते "
             "हुए भी सम्मान बनाए रखें।")),
        10: (("Changes at work", "काम में बदलाव"), {"career": .4},
             ("Ketu in the 10th can bring a sudden change or a dip in interest at work. Think before quitting; a new "
              "direction works when it is planned.",
              "दसवें भाव में केतु काम में अचानक बदलाव या रुचि में कमी ला सकते हैं। छोड़ने से पहले सोचें; नई दिशा योजना से हो तो "
              "सफल होती है।")),
        11: (("Gains", "लाभ"), {"money": .6},
             ("Ketu in the 11th brings gains and fulfils wishes, often from unexpected sources.",
              "ग्यारहवें भाव में केतु लाभ देते हैं और इच्छाएँ पूरी करते हैं, अक्सर अनपेक्षित स्रोतों से।")),
        12: (("Inward turn, watch expenses", "भीतर की ओर, खर्च पर ध्यान"), {"money": .4, "health": .2},
             ("Ketu in the 12th turns you inward: meditation, pilgrimage and charity are favoured, while expenses and sleep "
              "need care.",
              "बारहवें भाव में केतु मन को भीतर की ओर ले जाते हैं: ध्यान, तीर्थ और दान अनुकूल हैं, जबकि खर्च और नींद पर ध्यान "
              "देना होगा।")),
    },
}

DIGNITY_NOTE = {
    "exalted": ("{p} is exalted in {sign}, so its results are stronger than usual: more good where it is well placed, and "
                "softer trouble where it is not.",
                "{p} {sign} में उच्च के हैं, इसलिए फल सामान्य से अधिक मज़बूत हैं: जहाँ शुभ हैं वहाँ अधिक शुभ, और जहाँ अशुभ हैं "
                "वहाँ कष्ट हल्का।"),
    "debilitated": ("{p} is debilitated in {sign}, so its results are weaker and less steady: good results come with more "
                    "effort, and hard ones press a little more.",
                    "{p} {sign} में नीच के हैं, इसलिए फल कमज़ोर और कम स्थिर हैं: शुभ फल अधिक प्रयास से मिलते हैं, और कठिन फल "
                    "थोड़ा अधिक दबाव डालते हैं।"),
    "own": ("{p} is in its own sign, {sign}, where it is steady and gives its results clearly.",
            "{p} अपनी राशि {sign} में हैं, जहाँ वे स्थिर रहते हैं और अपना फल स्पष्ट देते हैं।"),
}

AREA_NAME = {"career": ("Work and career", "काम और करियर"), "money": ("Money", "धन"),
             "family": ("Family, love and marriage", "परिवार, प्रेम और विवाह"), "health": ("Health", "स्वास्थ्य"),
             "studies": ("Studies and children", "पढ़ाई और संतान")}
AREA_ICON = {"career": "💼", "money": "💰", "family": "❤️", "health": "🌿", "studies": "📚"}
AREA_TEXT = {
    "career": {"good": ("A good year for work: effort is noticed and new openings come.",
                        "काम के लिए अच्छा वर्ष: मेहनत पर ध्यान जाता है और नए अवसर आते हैं।"),
               "mixed": ("Work moves at a steady pace, with good stretches and slower ones.",
                         "काम स्थिर गति से चलता है, कुछ अच्छे और कुछ धीमे दौर के साथ।"),
               "care": ("Work asks for patience: more load, slower reward. Stay steady and avoid hasty changes.",
                        "काम में धैर्य चाहिए: बोझ अधिक, फल धीमा। स्थिर रहें और जल्दबाज़ी में बदलाव न करें।")},
    "money": {"good": ("Income and savings get support; a good year to build reserves.",
                       "आय और बचत को सहारा मिलता है; भण्डार बनाने का अच्छा वर्ष।"),
              "mixed": ("Money stays steady if you plan; keep big purchases for the better months.",
                        "योजना से चलें तो धन स्थिर रहता है; बड़ी खरीद अच्छे महीनों के लिए रखें।"),
              "care": ("Expenses can run ahead of income; budget carefully and stay away from risky bets.",
                       "खर्च आय से आगे निकल सकता है; सोच-समझकर बजट बनाएँ और जोखिम से दूर रहें।")},
    "family": {"good": ("Family life, marriage and relationships are well supported.",
                        "परिवार, विवाह और सम्बन्धों को अच्छा सहारा है।"),
               "mixed": ("Family life is mostly calm; give time and listen, especially in the slower months.",
                         "पारिवारिक जीवन अधिकतर शान्त रहता है; समय दें और सुनें, खासकर धीमे महीनों में।"),
               "care": ("Relationships need extra patience and clear, kind talk this year.",
                        "इस वर्ष सम्बन्धों में अधिक धैर्य और स्पष्ट, विनम्र बातचीत की ज़रूरत है।")},
    "health": {"good": ("Health and energy are supported; a good year to build healthy habits.",
                        "स्वास्थ्य और ऊर्जा को सहारा है; अच्छी आदतें बनाने का अच्छा वर्ष।"),
               "mixed": ("Health is fine with routine care; do not skip rest.",
                         "नियमित देखभाल से स्वास्थ्य ठीक रहता है; विश्राम न छोड़ें।"),
               "care": ("Give health extra attention: regular check-ups, sleep and diet. Always follow your doctor.",
                        "स्वास्थ्य पर अधिक ध्यान दें: नियमित जाँच, नींद और भोजन। हमेशा अपने डॉक्टर की सलाह मानें।")},
    "studies": {"good": ("Studies, exams and learning new skills go well; children's matters are supported.",
                         "पढ़ाई, परीक्षा और नए कौशल सीखना अच्छा चलता है; संतान के मामलों को सहारा है।"),
                "mixed": ("Studies need steady effort; results follow regular practice.",
                          "पढ़ाई में निरन्तर प्रयास चाहिए; नियमित अभ्यास से परिणाम आता है।"),
                "care": ("Concentration may waver; a fixed timetable and fewer distractions help.",
                         "एकाग्रता डगमगा सकती है; तय समय-सारणी और कम व्यवधान मदद करते हैं।")},
}
LEVEL = {"good": ("Good", "अच्छा"), "mixed": ("Mixed", "मिश्रित"), "care": ("Go gently", "सावधानी")}
AREA_REASON = {
    True: ("Most support comes from {p} in your {n} house{when}.", "सबसे अधिक सहारा आपके {n} भाव में {p} से है{when}।"),
    False: ("The main load comes from {p} in your {n} house{when}.", "मुख्य दबाव आपके {n} भाव में {p} से है{when}।"),
}
TONE = {
    "strong": ("{year} is a strongly supportive year for {name}.", "{name} राशि के लिए {year} बहुत सहायक वर्ष है।"),
    "good": ("{year} is a supportive year for {name}, with more help than hurdles.",
             "{name} राशि के लिए {year} सहायक वर्ष है, जिसमें बाधाओं से अधिक सहारा है।"),
    "mixed": ("{year} is a mixed year for {name}: good stretches alternate with slower ones.",
              "{name} राशि के लिए {year} मिला-जुला वर्ष है: अच्छे दौर और धीमे दौर बारी-बारी से आते हैं।"),
    "demanding": ("{year} asks more of {name} than it gives at first, and it rewards steady effort.",
                  "{name} राशि से {year} पहले अधिक माँगता है, और निरन्तर प्रयास का फल देता है।"),
}
BEST_SUPPORT = ("The biggest support comes from {p} in your {n} house{when}: {short}.",
                "सबसे बड़ा सहारा आपके {n} भाव में {p} से है{when}: {short}।")
MAIN_CARE = ("The main thing to manage is {p} in your {n} house{when}: {short}.",
             "सबसे अधिक ध्यान आपके {n} भाव में {p} पर देना है{when}: {short}।")
TURN = ("The picture changes on {date}, when {p} moves into your {n} house.",
        "{date} को चित्र बदलता है, जब {p} आपके {n} भाव में आते हैं।")
TURN_AGAIN = ("It changes again on {date}, when {p} moves into your {n} house.",
              "{date} को चित्र फिर बदलता है, जब {p} आपके {n} भाव में आते हैं।")
VEDHA_LINE = ("Its good results are partly held back while {q} sits in your {n} house (vedha){when}.",
              "जब तक {q} आपके {n} भाव में हैं, इसके शुभ फल कुछ रुकते हैं (वेध){when}।")
SADE_LINE = {
    "some": ("Shani for {name} in {year}: {items}.", "{year} में {name} के लिए शनि: {items}।"),
    "none": ("There is no Sade Sati or Dhaiya for {name} in {year}.", "{year} में {name} पर न साढ़े साती है न ढैया।"),
}
FAST_GOOD = {
    "Sun": ("The Sun in your {n} house helps your standing and dealings with seniors.",
            "आपके {n} भाव में सूर्य मान-सम्मान और वरिष्ठों से व्यवहार में मदद करते हैं।"),
    "Mars": ("Mars in your {n} house gives energy to finish pending work.",
             "आपके {n} भाव में मंगल अटके काम पूरे करने की ऊर्जा देते हैं।"),
    "Mercury": ("Mercury in your {n} house favours studies, paperwork and trade.",
                "आपके {n} भाव में बुध पढ़ाई, कागज़ी काम और व्यापार में साथ देते हैं।"),
    "Venus": ("Venus in your {n} house brings comfort, pleasant company and small gains.",
              "आपके {n} भाव में शुक्र सुख-सुविधा, अच्छी संगत और छोटे लाभ लाते हैं।"),
}
FAST_BAD = {
    "Sun": ("The Sun in your {n} house can bring friction with seniors or tiredness.",
            "आपके {n} भाव में सूर्य वरिष्ठों से मनमुटाव या थकान दे सकते हैं।"),
    "Mars": ("Mars in your {n} house asks for care in arguments and on the road.",
             "आपके {n} भाव में मंगल बहस और सड़क पर सावधानी माँगते हैं।"),
    "Mercury": ("Mercury in your {n} house asks you to read papers twice before signing.",
                "आपके {n} भाव में बुध कहते हैं कि हस्ताक्षर से पहले कागज़ दो बार पढ़ें।"),
    "Venus": ("Venus in your {n} house asks for restraint in spending and in matters of the heart.",
              "आपके {n} भाव में शुक्र खर्च और भावनाओं में संयम माँगते हैं।"),
}
EVENT = {
    "ingress": ("{date}: {p} moves into your {n} house.", "{date}: {p} आपके {n} भाव में आते हैं।"),
    "retro": ("{date}: {p} turns retrograde.", "{date}: {p} वक्री होते हैं।"),
    "direct": ("{date}: {p} turns direct.", "{date}: {p} मार्गी होते हैं।"),
    "eclipse": ("{date}: {kind} in your {n} house.", "{date}: {kind} आपके {n} भाव में।"),
}
REMEDY = {
    "Saturn": ("For Shani: light a sesame-oil lamp on Saturday evenings, recite the Hanuman Chalisa, help workers and the "
               "elderly, and keep your promises.",
               "शनि के लिए: शनिवार शाम तिल के तेल का दीपक जलाएँ, हनुमान चालीसा पढ़ें, श्रमिकों और बुज़ुर्गों की मदद करें, और "
               "अपने वचन निभाएँ।"),
    "Jupiter": ("For Guru: on Thursdays honour teachers and elders, give turmeric, chana dal or a yellow cloth to someone in "
                "need, and read or listen to the Vishnu Sahasranama.",
                "गुरु के लिए: गुरुवार को गुरुजनों और बड़ों का सम्मान करें, किसी ज़रूरतमन्द को हल्दी, चने की दाल या पीला वस्त्र दें, "
                "और विष्णु सहस्रनाम पढ़ें या सुनें।"),
    "Rahu": ("For Rahu: worship Maa Durga, stay away from shortcuts and intoxicants, and give to those in need on Saturdays.",
             "राहु के लिए: माँ दुर्गा की उपासना करें, शॉर्टकट और नशे से दूर रहें, और शनिवार को ज़रूरतमन्दों को दान दें।"),
    "Ketu": ("For Ketu: worship Shri Ganesha, keep a few minutes of meditation each day, and feed stray dogs.",
             "केतु के लिए: श्री गणेश की पूजा करें, रोज़ कुछ मिनट ध्यान करें, और बेसहारा कुत्तों को भोजन दें।"),
}
REMEDY_NOTE = ("These are simple traditional practices. None of them needs money spent on a paid puja.",
               "ये सरल पारम्परिक उपाय हैं। इनमें से किसी के लिए भी पैसे देकर पूजा कराने की ज़रूरत नहीं।")
ECLIPSE_KIND = {"solar": ("Surya Grahan (solar eclipse)", "सूर्य ग्रहण"), "lunar": ("Chandra Grahan (lunar eclipse)", "चन्द्र ग्रहण")}


# ---------------------------------------------------------------------------
# Astronomy
# ---------------------------------------------------------------------------

def _setup():
    if pe.EPHE_PATH:
        swe.set_ephe_path(pe.EPHE_PATH)
    swe.set_sid_mode(swe.SIDM_LAHIRI)


def _lon(jd, planet, node="mean"):
    """(sidereal longitude, speed) by Lahiri; Rahu/Ketu by the mean node unless node="true"."""
    swe.set_sid_mode(swe.SIDM_LAHIRI)
    body = {"Jupiter": swe.JUPITER, "Saturn": swe.SATURN, "Sun": swe.SUN, "Mars": swe.MARS, "Mercury": swe.MERCURY,
            "Venus": swe.VENUS}.get(planet) or (swe.TRUE_NODE if node == "true" else swe.MEAN_NODE)
    p = swe.calc_ut(jd, body, swe.FLG_SWIEPH | swe.FLG_SIDEREAL | swe.FLG_SPEED)[0]
    lon = p[0] % 360
    return ((lon + 180) % 360 if planet == "Ketu" else lon), p[3]


def _sign(jd, planet, node="mean"):
    return int(_lon(jd, planet, node)[0] // 30)


def _jd_ist(y, m, d, h=0.0):
    return swe.julday(y, m, d, h - 5.5)


def to_ist(jd):
    y, m, d, h = swe.revjul(jd)
    return IST.localize(datetime(y, m, d) + timedelta(hours=h + 5.5)).replace(second=0, microsecond=0)


def _bisect(jd_a, jd_b, same):
    while jd_b - jd_a > 1 / 1440:
        mid = (jd_a + jd_b) / 2
        if same(mid):
            jd_a = mid
        else:
            jd_b = mid
    return jd_b


@lru_cache(maxsize=128)
def events(planet, year, node="mean"):
    """Sign changes and stations of a slow graha during the year (IST), oldest first:
    [{"kind": "ingress"|"retro"|"direct", "at": datetime, "sign": sign after (ingress) or the sign it stations in}]."""
    _setup()
    jd, jd_end = _jd_ist(year, 1, 1), _jd_ist(year + 1, 1, 1)
    step = 0.5
    s, sp = _sign(jd, planet, node), _lon(jd, planet, node)[1]
    out = []
    while jd < jd_end:
        nxt = min(jd + step, jd_end)
        s2, sp2 = _sign(nxt, planet, node), _lon(nxt, planet, node)[1]
        if s2 != s:
            at = _bisect(jd, nxt, lambda x, s=s: _sign(x, planet, node) == s)
            out.append({"kind": "ingress", "at": to_ist(at), "sign": s2, "from": s, "jd": at})
            s = s2
        if planet in ("Jupiter", "Saturn") and (sp > 0) != (sp2 > 0):
            at = _bisect(jd, nxt, lambda x, sp=sp: (_lon(x, planet)[1] > 0) == (sp > 0))
            out.append({"kind": "retro" if sp > 0 else "direct", "at": to_ist(at), "sign": _sign(at, planet), "jd": at})
        sp = sp2
        jd = nxt
    return tuple(out)


@lru_cache(maxsize=256)
def entered(planet, sign, jd, node="mean"):
    """When the graha last entered `sign` before jd (walking back day by day), as an IST datetime."""
    _setup()
    x = jd
    for _ in range(3 * 366):
        prev = x - 1
        if _sign(prev, planet, node) != sign:
            return to_ist(_bisect(prev, x, lambda t: _sign(t, planet, node) != sign))
        x = prev
    return None


@lru_cache(maxsize=256)
def leaves(planet, sign, jd, node="mean"):
    """When the graha next leaves `sign` after jd (ignoring nothing: a retrograde exit counts), as an IST datetime."""
    _setup()
    x = jd
    for _ in range(4 * 366):
        nxt = x + 1
        if _sign(nxt, planet, node) != sign:
            return to_ist(_bisect(x, nxt, lambda t: _sign(t, planet, node) == sign))
        x = nxt
    return None


@lru_cache(maxsize=64)
def stays(planet, year, node="mean"):
    """The graha's sign stays overlapping the year: [{"sign", "start", "end", "days"}] with the real entry and exit
    dates (which may fall outside the year) and "days" = days of the stay inside the year."""
    _setup()
    y0, y1 = _jd_ist(year, 1, 1), _jd_ist(year + 1, 1, 1)
    ingress = [e for e in events(planet, year, node) if e["kind"] == "ingress"]
    out, cur, start_jd = [], _sign(y0, planet, node), y0
    starts = [(cur, y0, entered(planet, cur, y0, node))] + [(e["sign"], e["jd"], e["at"]) for e in ingress]
    for i, (sign, jd_a, real_start) in enumerate(starts):
        jd_b = starts[i + 1][1] if i + 1 < len(starts) else y1
        real_end = to_ist(jd_b) if i + 1 < len(starts) else leaves(planet, sign, y1 - 0.01, node)
        out.append({"sign": sign, "start": real_start, "end": real_end, "days": round(jd_b - jd_a, 1),
                    "jd_a": jd_a, "jd_b": jd_b})
    return tuple(out)


def house(sign, rashi):
    return (sign - rashi) % 12 + 1


# Each year holds 365 days of detailed scores for 12 signs (~3 MiB).
# Keep the adjacent years hot; older reports can reuse the smaller monthly summaries.
@lru_cache(maxsize=3)
def _daily(year):
    """Noon IST of every day of the year: the slow grahas' signs (Lahiri, mean node) and the daily rashifal's
    score for each rashi without the Moon's share."""
    _setup()
    rows = []
    d = date(year, 1, 1)
    while d.year == year:
        jd = _jd_ist(d.year, d.month, d.day, 12)
        slow = {p: _sign(jd, p) for p in SLOW}
        sky = rf.sky_at(jd)
        scores = []
        for r in range(12):
            sc = rf.score(r, sky)
            no_moon = sc["total"] - sc["parts"]["Moon"]["score"] - sc["moon_q"]
            fast = {p: (sc["parts"][p]["score"], sc["parts"][p]["house"]) for p in FAST}
            scores.append((no_moon, fast))
        rows.append((d, slow, scores))
        d += timedelta(days=1)
    return rows


# ---------------------------------------------------------------------------
# Astrology: one rashi's year
# ---------------------------------------------------------------------------

def _fmt(dt, hindi, year=None, with_year=None):
    """'25 Jan' / '25 जनवरी', with the year when it is not `year`."""
    if dt is None:
        return ""
    show_year = with_year if with_year is not None else (year is None or dt.year != year)
    if hindi:
        return f"{dt.day} {MONTHS_HI[dt.month - 1]}" + (f" {dt.year}" if show_year else "")
    return f"{dt.day} {MONTHS_EN[dt.month - 1]}" + (f" {dt.year}" if show_year else "")


def _span(seg, year):
    """(' (25 Jan to 26 Jun)', ' (25 जनवरी से 26 जून)'), or ('', '') for a stay covering the whole year."""
    if seg["end"] is None:
        return (f" (from {_fmt(seg['start'], False, year)})", f" ({_fmt(seg['start'], True, year)} से)")
    en = f" ({_fmt(seg['start'], False, year)} to {_fmt(seg['end'], False, year)})"
    hi = f" ({_fmt(seg['start'], True, year)} से {_fmt(seg['end'], True, year)} तक)"
    return (en, hi)


def _lower(text):
    """Lower-case the first letter for use mid-sentence, unless it starts a proper name (Sade Sati, Dhaiya)."""
    return text if text.split(" ")[0].rstrip(",:") in ("Sade", "Dhaiya", "Kantak", "Ashtama") else text[:1].lower() + text[1:]


def _sign_name(sign):
    s = rf.SIGNS[sign]
    return (f"{s[1][0]} ({s[2]})", s[1][1])


def _pair(t, **kw):
    """Fill an (English, Hindi) template; keyword values may be pairs."""
    def pick(i):
        return {k: (v[i] if isinstance(v, tuple) else v) for k, v in kw.items()}
    return (t[0].format(**pick(0)), t[1].format(**pick(1)))


def _segments(rashi, year):
    """Every slow graha's stays in the year, read for this rashi."""
    days = _daily(year)
    out = []
    for p in SLOW:
        for seg in stays(p, year):
            h = house(seg["sign"], rashi)
            good = h in GOOD[p]
            blocked, blocker = 0, {}
            if good and h in VEDHA[p]:
                vh = VEDHA[p][h]
                for d, slow, _sc in days:
                    jd = _jd_ist(d.year, d.month, d.day, 12)
                    if not (seg["jd_a"] <= jd < seg["jd_b"]):
                        continue
                    for q in VEDHA_BY:
                        if q != p and house(slow[q], rashi) == vh and frozenset({p, q}) not in rf.NO_VEDHA:
                            blocked += 1
                            blocker[q] = blocker.get(q, 0) + 1
                            break
            n_days = max(seg["days"], 0.0)
            share = blocked / n_days if n_days else 0
            dig, m = rf._dignity(p, seg["sign"])
            base = (1.0 if good else -0.5)
            if good:
                base *= (1 - share)
            val = WEIGHT[p] * (base * m if base > 0 else base * (2 - m)) * n_days / 365
            short, areas, text = THEMES[p][h]
            out.append({"planet": p, "sign": seg["sign"], "house": h, "good": good, "start": seg["start"],
                        "end": seg["end"], "days": n_days, "value": val, "dignity": dig, "vedha_share": share,
                        "vedha_by": max(blocker, key=blocker.get) if blocker else None,
                        "vedha_house": VEDHA[p].get(h) if good else None,
                        "short": short, "areas": areas, "text": text, "jd_a": seg["jd_a"], "jd_b": seg["jd_b"]})
    return out


def _when(seg, year):
    return _span(seg, year)


@lru_cache(maxsize=8)
def _month_scores(year):
    """{rashi: [(mean score, {fast planet: (mean part, most common house)})] x 12} and the year's star cuts."""
    days = _daily(year)
    out = {}
    for r in range(12):
        months = []
        for m in range(1, 13):
            rows = [x for x in days if x[0].month == m]
            mean = sum(x[2][r][0] for x in rows) / len(rows)
            fast = {}
            for p in FAST:
                parts = [x[2][r][1][p] for x in rows]
                mean_p = sum(s for s, _h in parts) / len(parts)
                # the house named in the month's line is the one on the days that give the month its sign
                hs = [h for s, h in parts if (s > 0) == (mean_p > 0) and s != 0] or [h for _s, h in parts]
                fast[p] = (mean_p, max(set(hs), key=hs.count))
            months.append((mean, fast))
        out[r] = months
    allv = sorted(v for r in out for v, _f in out[r])
    n = len(allv)
    cuts = (allv[int(n * .15)], allv[int(n * .50)], allv[int(n * .85)])
    return out, cuts


def _stars(v, cuts):
    a, b, c = cuts
    return 2 if v < a else 3 if v < b else 4 if v < c else 5


def _eclipses(year):
    from . import grahan
    try:
        return grahan.eclipses_in_year(year)
    except Exception:       # the yearly page must not fail because of the eclipse cache
        return []


# Calibrated on every rashi and year 2020-2035 (calibrate()): classical gochar has more unfavourable houses than
# favourable ones (Shani, Rahu and Ketu help from only 3 of 12), so raw totals lean negative; the labels are spread
# instead: tone about 20% strong, 30% good, 30% mixed, 20% demanding; each area about 30% good, 40% mixed, 30% care.
TONE_CUTS = (-1.18, -0.42, 0.48)
AREA_CUTS = {"career": (-0.33, 0.27), "money": (-0.45, 0.23), "family": (-0.61, -0.04), "health": (-0.79, -0.17),
             "studies": (-0.1, 0.0)}


def _year_tone(total):
    a, b, c = TONE_CUTS
    return "strong" if total >= c else "good" if total >= b else "mixed" if total >= a else "demanding"


def _area_level(area, v):
    lo, hi = AREA_CUTS[area]
    return "good" if v > hi else "care" if v < lo else "mixed"


def calibrate(years=range(2020, 2036)):
    """Print the quantiles behind TONE_CUTS and AREA_CUTS. Run by hand (clear year_reading's cache first)."""
    tot, ar = [], {a: [] for a in AREAS}
    for y in years:
        for r in range(12):
            x = year_reading(r, y)
            tot.append(x["total"])
            for a in x["areas"]:
                ar[a["key"]].append(a["value"])

    def q(v, ps):
        v = sorted(v)
        return [round(v[int(len(v) * p)], 2) for p in ps]
    print("tone 20/50/80:", q(tot, (.2, .5, .8)))
    for a, v in ar.items():
        print(a, "30/70:", q(v, (.3, .7)))


@lru_cache(maxsize=32)
def year_reading(rashi, year):
    """Everything the /rashifal/<year>/<sign>/ page shows for one rashi. All texts are (English, Hindi) pairs."""
    slug, names, western, lord, symbol = rf.SIGNS[rashi]
    name = names
    segs = _segments(rashi, year)
    total = sum(s["value"] for s in segs)
    tone = _year_tone(total)

    # graha sections, in reading order
    sections = []
    for p in ("Saturn", "Jupiter", "Rahu", "Ketu"):
        rows = []
        for s in [x for x in segs if x["planet"] == p]:
            when = _when(s, year)
            lines = [s["text"]]
            if s["dignity"] in DIGNITY_NOTE:
                lines.append(_pair(DIGNITY_NOTE[s["dignity"]], p=SHORT[p], sign=_sign_name(s["sign"])))
            if s["vedha_by"] and s["vedha_share"] >= .25:
                lines.append(_pair(VEDHA_LINE, q=SHORT[s["vedha_by"]], n=rf.ORDINAL[s["vedha_house"]], when=("", "")))
            rows.append({"house": s["house"], "n": rf.ORDINAL[s["house"]], "sign": _sign_name(s["sign"]),
                         "good": s["good"], "short": s["short"], "lines": lines, "start": s["start"], "end": s["end"],
                         "when": when, "days": s["days"],
                         "label": _pair(("{p} in your {n} house{when}", "आपके {n} भाव में {p}{when}"),
                                        p=SHORT[p], n=rf.ORDINAL[s["house"]], when=when)})
        rows = [r for r in rows if r["days"] >= 1]
        sections.append({"planet": p, "name": PNAME[p], "rows": rows, "page": PAGE_OF[p]})

    # Sade Sati / Dhaiya this year (from Saturn's stays)
    shani = []
    for s in [x for x in segs if x["planet"] == "Saturn" and x["days"] >= 1]:
        kind = {12: "sade", 1: "sade", 2: "sade", 4: "kantak", 8: "ashtama"}.get(s["house"])
        if kind:
            shani.append({"kind": kind, "house": s["house"], "when": _when(s, year), "short": s["short"]})
    if shani:
        items = []
        for s in [x for x in segs if x["planet"] == "Saturn" and x["days"] >= 1]:
            w = _when(s, year)
            if s["house"] in (12, 1, 2, 4, 8):
                items.append((f"{s['short'][0]}{w[0]}", f"{s['short'][1]}{w[1]}"))
            else:
                items.append((f"a break from both{w[0]}", f"दोनों से राहत{w[1]}"))
        sade_line = _pair(SADE_LINE["some"], year=str(year), name=name,
                          items=("; ".join(i[0] for i in items), "; ".join(i[1] for i in items)))
    else:
        sade_line = _pair(SADE_LINE["none"], name=name, year=str(year))

    # areas
    areas = []
    for a in AREAS:
        contrib = []
        for s in segs:
            w = s["areas"].get(a, 0)
            if not w:
                continue
            sign = (1 - s["vedha_share"]) if s["good"] else -1
            contrib.append((WEIGHT[s["planet"]] * w * sign * s["days"] / 365, s))
        v = sum(c for c, _s in contrib)
        lvl = _area_level(a, v)
        reason = None
        if contrib:
            c, s = (max(contrib, key=lambda x: x[0]) if lvl != "care" else min(contrib, key=lambda x: x[0]))
            if (c > 0) == (lvl != "care") and abs(c) > .05:
                reason = _pair(AREA_REASON[c > 0], p=SHORT[s["planet"]], n=rf.ORDINAL[s["house"]],
                               when=_when(s, year))
        areas.append({"key": a, "name": AREA_NAME[a], "icon": AREA_ICON[a], "level": lvl, "level_label": LEVEL[lvl],
                      "text": AREA_TEXT[a][lvl], "reason": reason, "value": round(v, 2)})

    # months
    mscores, cuts = _month_scores(year)
    life = _life_areas(rashi, year, segs, None, mscores[rashi])
    karma = _karma(rashi, year, segs, name)
    ecl = _eclipses(year)
    months = []
    for m in range(1, 13):
        v, fast = mscores[rashi][m - 1]
        dated = []
        for p in SLOW[:3]:
            for e in events(p, year):
                if e["at"].month != m:
                    continue
                dt = (_fmt(e["at"], False, year), _fmt(e["at"], True, year))
                if e["kind"] == "ingress":
                    dated.append((e["at"], _pair(EVENT["ingress"], date=dt, p=SHORT[p],
                                                 n=rf.ORDINAL[house(e["sign"], rashi)])))
                    if p == "Rahu":
                        dated.append((e["at"], _pair(EVENT["ingress"], date=dt, p=SHORT["Ketu"],
                                                     n=rf.ORDINAL[house((e["sign"] + 6) % 12, rashi)])))
                elif p in ("Jupiter", "Saturn"):
                    dated.append((e["at"], _pair(EVENT[e["kind"]], date=dt, p=SHORT[p])))
        for e in ecl:
            at = to_ist(e["jd"])
            if at.month == m:
                dated.append((at, _pair(EVENT["eclipse"], date=(_fmt(at, False, year), _fmt(at, True, year)),
                                        kind=ECLIPSE_KIND[e["kind"]], n=rf.ORDINAL[house(e["rashi_index"], rashi)])))
        lines = [t for _at, t in sorted(dated, key=lambda x: x[0])]
        best = max(FAST, key=lambda p: fast[p][0])
        worst = min(FAST, key=lambda p: fast[p][0])
        if fast[best][0] > 0:
            lines.append(_pair(FAST_GOOD[best], n=rf.ORDINAL[fast[best][1]]))
        if fast[worst][0] < 0 and worst != best:
            lines.append(_pair(FAST_BAD[worst], n=rf.ORDINAL[fast[worst][1]]))
        months.append({"m": m, "name": (MONTHS_FULL[m - 1], MONTHS_HI[m - 1]), "stars": _stars(v, cuts),
                       "score": round(v, 2), "lines": lines})
    ranked = sorted(months, key=lambda x: x["score"], reverse=True)
    best_months = sorted(ranked[:3], key=lambda x: x["m"])
    care_months = sorted([x for x in ranked[-2:] if x["stars"] <= 3], key=lambda x: x["m"])

    # overview
    long_segs = [s for s in segs if s["days"] >= 45]
    pos = [s for s in long_segs if s["value"] > 0]
    neg = [s for s in long_segs if s["value"] < 0]
    overview = [_pair(TONE[tone], year=str(year), name=name)]
    if pos:
        s = max(pos, key=lambda x: x["value"])
        overview.append(_pair(BEST_SUPPORT, p=SHORT[s["planet"]], n=rf.ORDINAL[s["house"]], when=_when(s, year),
                              short=(_lower(s["short"][0]), s["short"][1])))
    if neg:
        s = min(neg, key=lambda x: x["value"])
        overview.append(_pair(MAIN_CARE, p=SHORT[s["planet"]], n=rf.ORDINAL[s["house"]], when=_when(s, year),
                              short=(_lower(s["short"][0]), s["short"][1])))
    overview.append(sade_line)
    # the biggest turning point: the ingress after which the rashi's slow-graha picture changes most
    turns = []
    for p in ("Jupiter", "Saturn"):
        for e in events(p, year):
            if e["kind"] == "ingress":
                h_new, h_old = house(e["sign"], rashi), house(e["from"], rashi)
                delta = (1 if h_new in GOOD[p] else -.5) - (1 if h_old in GOOD[p] else -.5)
                turns.append((abs(delta) * WEIGHT[p], e, p, h_new))
    turns = [t for t in turns if t[0] > 0]
    if turns:           # the biggest turning point, or the two biggest when they weigh the same, in date order
        top = max(t[0] for t in turns)
        for i, (_w, e, p, h_new) in enumerate(sorted([t for t in turns if t[0] >= .9 * top], key=lambda t: t[1]["at"])[:2]):
            overview.append(_pair(TURN if i == 0 else TURN_AGAIN, date=(_fmt(e["at"], False, year, True), _fmt(e["at"], True, year, True)),
                                  p=SHORT[p], n=rf.ORDINAL[h_new]))

    remedies = []
    for p in ("Saturn", "Jupiter", "Rahu", "Ketu"):
        v = sum(s["value"] for s in segs if s["planet"] == p)
        if v < 0:
            remedies.append(REMEDY[p])

    return {"slug": slug, "name": name, "western": western, "symbol": symbol, "lord": lord, "rashi": rashi,
            "year": year, "tone": tone, "total": round(total, 2), "overview": overview, "sections": sections,
            "areas": areas, "life": life, "karma": karma, "months": months, "best_months": best_months, "care_months": care_months,
            "sade": shani, "sade_line": sade_line, "remedies": remedies, "remedy_note": REMEDY_NOTE}


# ---------------------------------------------------------------------------
# Life areas (owner, 8 Dec 2026: career, money, love, marriage, education, property, travel, health). Each is read
# from its own houses counted from the Moon sign, the classical aspects (drishti) of Guru (5th, 7th, 9th) and Shani
# (3rd, 7th, 10th) on its main house, and the months when its karaka among the faster grahas is well placed.
# ---------------------------------------------------------------------------
HOUSE_MEANING = {
    1: ("self, body and confidence", "स्वयं, शरीर और आत्मविश्वास"),
    2: ("money, family and speech", "धन, परिवार और वाणी"),
    3: ("effort, courage, short journeys and siblings", "प्रयास, साहस, छोटी यात्राओं और भाई-बहनों"),
    4: ("home, mother, property and peace of mind", "घर, माता, सम्पत्ति और मन की शान्ति"),
    5: ("love, children, studies and intelligence", "प्रेम, संतान, पढ़ाई और बुद्धि"),
    6: ("daily health, loans, competition and service", "दैनिक स्वास्थ्य, ऋण, प्रतियोगिता और सेवा"),
    7: ("marriage, partnership and dealings with others", "विवाह, साझेदारी और दूसरों से व्यवहार"),
    8: ("sudden events, longevity and hidden matters", "अचानक घटनाओं, आयु और गुप्त बातों"),
    9: ("fortune, father, teachers, higher learning and long journeys",
        "भाग्य, पिता, गुरुजनों, उच्च शिक्षा और लम्बी यात्राओं"),
    10: ("career, status and public life", "करियर, पद और सार्वजनिक जीवन"),
    11: ("income, gains, friends and wishes", "आय, लाभ, मित्रों और इच्छाओं"),
    12: ("expenses, foreign lands, sleep and the inner life", "खर्च, विदेश, नींद और आन्तरिक जीवन"),
}
# key, name, houses (main first), month karaka (None: the month's overall rating), object, icon
LIFE = (
    ("career", ("Career and work", "करियर और काम"), (10, 6, 11), "Sun", ("your work and position", "आपके काम और पद"), "💼"),
    ("money", ("Money and savings", "धन और बचत"), (11, 2), None, ("your income and savings", "आपकी आय और बचत"), "💰"),
    ("love", ("Love and relationships", "प्रेम और सम्बन्ध"), (5, 7), "Venus", ("love and romance", "प्रेम और रोमांस"), "💞"),
    ("marriage", ("Marriage and family", "विवाह और परिवार"), (7, 2, 4), "Venus",
     ("marriage and family harmony", "विवाह और पारिवारिक मेल"), "💍"),
    ("education", ("Education and studies", "शिक्षा और पढ़ाई"), (5, 9, 4), "Mercury",
     ("studies, exams and learning", "पढ़ाई, परीक्षा और सीखने"), "📚"),
    ("property", ("Property, home and vehicles", "सम्पत्ति, घर और वाहन"), (4, 11), "Mars",
     ("home, land and vehicle matters", "घर, भूमि और वाहन के मामलों"), "🏠"),
    ("travel", ("Travel and time away", "यात्रा और प्रवास"), (9, 12, 3), None,
     ("journeys and time away from home", "यात्राओं और घर से दूर रहने"), "🧳"),
    ("health", ("Health and energy", "स्वास्थ्य और ऊर्जा"), (1, 6, 8), "Sun", ("your health and energy", "आपके स्वास्थ्य और ऊर्जा"), "🌿"),
)
LIFE_KEYS = tuple(x[0] for x in LIFE)
ASPECTS = {"Jupiter": (5, 7, 9), "Saturn": (3, 7, 10)}       # Parashari special aspects, counted from the graha
VERB = {"good": ("supports", "को सहारा देते हैं"), "Jupiter": ("asks for care with", "में सावधानी माँगते हैं"),
        "Saturn": ("slows and tests", "को धीमा करते और परखते हैं"), "Rahu": ("can unsettle", "को अस्थिर कर सकते हैं"),
        "Ketu": ("can bring some distance to", "में कुछ दूरी ला सकते हैं")}
AREA_SEG = ("{p} in your {n} house{when} {verb} {obj}, as this house governs {meaning}.",
            "आपके {n} भाव में {p}{when} {obj} {verb}, क्योंकि यह भाव {meaning} का है।")
AREA_NONE = ("No slow graha moves through the houses of this area in {year}, so it follows the general tone of the year "
             "and your own dasha.",
             "{year} में इस क्षेत्र के भावों से कोई धीमा ग्रह नहीं गुज़रता, इसलिए यह वर्ष के सामान्य स्वर और आपकी अपनी दशा के "
             "अनुसार चलता है।")
ASPECT_LINE = {
    "Jupiter": ("Guru also casts its aspect on your {n} house{when}, which classically protects {obj}.",
                "गुरु{when} आपके {n} भाव को दृष्टि भी देते हैं, जो शास्त्रीय रूप से {obj} की रक्षा करती है।"),
    "Saturn": ("Shani's aspect on your {n} house{when} adds delay, so give {obj} more time.",
               "आपके {n} भाव पर शनि की दृष्टि{when} देरी जोड़ती है, इसलिए {obj} को अधिक समय दें।"),
}
AREA_MONTHS = ("Best months for this: {best}. Go slower in {slow}.", "इसके लिए सबसे अच्छे महीने: {best}। {slow} में धीमे चलें।")
LIFE_LEVEL = {
    "career": {"good": ("{year} is a good year for your work: effort gets noticed, and openings come through people "
                        "who already know your worth.",
                        "{year} आपके काम के लिए अच्छा वर्ष है: मेहनत पर ध्यान जाता है, और अवसर उन लोगों से आते हैं जो "
                        "आपकी योग्यता पहले से जानते हैं।"),
               "mixed": ("Work moves at a steady pace in {year}, with stretches that flow and stretches that ask for "
                         "patience.", "{year} में काम स्थिर गति से चलता है, कुछ दौर सहज और कुछ धैर्य माँगने वाले।"),
               "care": ("Work asks for patience in {year}: the load is heavier and the reward slower, but steady work "
                        "is remembered.", "{year} में काम धैर्य माँगता है: बोझ अधिक और फल धीमा, पर स्थिर मेहनत याद रखी "
                        "जाती है।")},
    "money": {"good": ("Money has good support in {year}: income steadies and savings can grow.",
                       "{year} में धन को अच्छा सहारा है: आय स्थिर होती है और बचत बढ़ सकती है।"),
              "mixed": ("Money stays steady in {year} if you plan; income and expenses both move.",
                        "{year} में योजना से चलें तो धन स्थिर रहता है; आय और खर्च दोनों चलते रहते हैं।"),
              "care": ("Money needs a firm plan in {year}: expenses can run ahead of income.",
                       "{year} में धन के लिए पक्की योजना चाहिए: खर्च आय से आगे निकल सकता है।")},
    "love": {"good": ("Love and relationships are warm in {year}; feelings are easier to express and to return.",
                      "{year} में प्रेम और सम्बन्धों में गर्माहट है; भावनाएँ कहना और लौटाना आसान है।"),
             "mixed": ("Love life in {year} has its warm months and its quiet ones; patience keeps it steady.",
                       "{year} में प्रेम जीवन के कुछ महीने गर्मजोशी के और कुछ शान्त हैं; धैर्य इसे स्थिर रखता है।"),
             "care": ("Love asks for gentleness in {year}: misunderstandings come easily, so slow down before reacting.",
                      "{year} में प्रेम नरमी माँगता है: गलतफ़हमी जल्दी होती है, इसलिए प्रतिक्रिया से पहले रुकें।")},
    "marriage": {"good": ("Marriage and family life are well supported in {year}; for those seeking marriage, this "
                          "is a year to move ahead.",
                          "{year} में विवाह और पारिवारिक जीवन को अच्छा सहारा है; विवाह चाहने वालों के लिए आगे बढ़ने का वर्ष।"),
                 "mixed": ("Marriage and family move steadily in {year}; give time and listen, especially in the slower "
                           "months.", "{year} में विवाह और परिवार स्थिर चलते हैं; समय दें और सुनें, खासकर धीमे महीनों में।"),
                 "care": ("Marriage and family need extra patience in {year}; for those seeking marriage, take time to "
                          "decide.", "{year} में विवाह और परिवार अधिक धैर्य माँगते हैं; विवाह चाहने वाले निर्णय में समय लें।")},
    "education": {"good": ("Studies go well in {year}: concentration is good and exams favour steady preparation.",
                           "{year} में पढ़ाई अच्छी चलती है: एकाग्रता अच्छी है और परीक्षा में निरन्तर तैयारी का फल मिलता है।"),
                  "mixed": ("Studies in {year} reward regular practice more than last-minute effort.",
                            "{year} में पढ़ाई आखिरी समय की मेहनत से अधिक नियमित अभ्यास का फल देती है।"),
                  "care": ("Concentration may waver in {year}; a fixed timetable and fewer distractions make the "
                           "difference.", "{year} में एकाग्रता डगमगा सकती है; तय समय-सारणी और कम व्यवधान फ़र्क लाते हैं।")},
    "property": {"good": ("Property and home matters have support in {year}: a good time for planned purchases, "
                          "repairs and paperwork.",
                          "{year} में सम्पत्ति और घर के मामलों को सहारा है: योजनाबद्ध खरीद, मरम्मत और कागज़ी काम के लिए अच्छा समय।"),
                 "mixed": ("Property matters in {year} move if the papers are clear; avoid rushing.",
                           "{year} में कागज़ साफ़ हों तो सम्पत्ति के मामले आगे बढ़ते हैं; जल्दबाज़ी से बचें।"),
                 "care": ("Property and home ask for caution in {year}: check every paper and avoid hasty deals.",
                          "{year} में सम्पत्ति और घर सावधानी माँगते हैं: हर कागज़ जाँचें और जल्दबाज़ी के सौदों से बचें।")},
    "travel": {"good": ("Travel is well supported in {year}, whether pilgrimage, study or work away from home.",
                        "{year} में यात्रा को अच्छा सहारा है, चाहे तीर्थ हो, पढ़ाई हो या घर से दूर काम।"),
               "mixed": ("Travel in {year} goes well when it is planned; keep some margin in time and money.",
                         "{year} में योजना से की गई यात्रा अच्छी रहती है; समय और पैसे में कुछ गुंजाइश रखें।"),
               "care": ("Travel in {year} can tire you or cost more than planned; keep journeys purposeful.",
                        "{year} में यात्रा थका सकती है या योजना से अधिक खर्च करा सकती है; यात्रा सोद्देश्य रखें।")},
    "health": {"good": ("Health and energy are supported in {year}; a good year to build healthy habits.",
                        "{year} में स्वास्थ्य और ऊर्जा को सहारा है; अच्छी आदतें बनाने का अच्छा वर्ष।"),
               "mixed": ("Health stays fine in {year} with routine care; do not skip rest.",
                         "{year} में नियमित देखभाल से स्वास्थ्य ठीक रहता है; विश्राम न छोड़ें।"),
               "care": ("Health deserves extra attention in {year}: regular check-ups, sleep and diet.",
                        "{year} में स्वास्थ्य पर अधिक ध्यान दें: नियमित जाँच, नींद और भोजन।")},
}
LIFE_TIPS = {
    "career": {"good": ("Ask for the role or raise you have earned, and take on visible work.",
                        "जिस भूमिका या वेतन वृद्धि के आप हक़दार हैं उसे माँगें, और दिखने वाला काम हाथ में लें।"),
               "mixed": ("Finish what is on your desk before taking on more, and keep your work on record.",
                         "नया लेने से पहले हाथ का काम पूरा करें, और अपना काम लिखित रखें।"),
               "care": ("Avoid quitting or switching in haste; build skills and keep good terms with seniors.",
                        "जल्दबाज़ी में नौकरी न छोड़ें या न बदलें; कौशल बढ़ाएँ और वरिष्ठों से अच्छे सम्बन्ध रखें।")},
    "money": {"good": ("Put part of every gain into savings or a long-term plan before spending.",
                       "हर लाभ का कुछ हिस्सा खर्च से पहले बचत या लम्बी योजना में डालें।"),
              "mixed": ("Keep big purchases for the better months and keep an emergency fund.",
                        "बड़ी खरीद अच्छे महीनों के लिए रखें और आपात कोष बनाए रखें।"),
              "care": ("Write down expenses, avoid lending without papers and stay away from risky schemes.",
                       "खर्च लिखें, बिना लिखा-पढ़ी के उधार न दें और जोखिम भरी योजनाओं से दूर रहें।")},
    "love": {"good": ("Say what you feel; plans made together now tend to last.",
                      "जो महसूस करते हैं वह कहें; अभी साथ बनाई योजनाएँ टिकती हैं।"),
             "mixed": ("Make time for each other in the busy months, not only in the easy ones.",
                       "व्यस्त महीनों में भी एक-दूसरे के लिए समय निकालें, केवल आसान महीनों में नहीं।"),
             "care": ("Listen fully before answering, and keep family elders out of small quarrels.",
                      "उत्तर देने से पहले पूरी बात सुनें, और छोटी बातों में परिवार के बड़ों को न घसीटें।")},
    "marriage": {"good": ("Families who are looking for a match can move ahead with talks and engagements.",
                          "जो परिवार रिश्ता खोज रहे हैं वे बातचीत और सगाई में आगे बढ़ सकते हैं।"),
                 "mixed": ("Share duties at home fairly and plan family events for the better months.",
                           "घर की ज़िम्मेदारियाँ बराबर बाँटें और पारिवारिक आयोजन अच्छे महीनों में रखें।"),
                 "care": ("Before a match is fixed, meet more than once and match kundalis carefully.",
                          "रिश्ता तय करने से पहले एक से अधिक बार मिलें और कुण्डली ध्यान से मिलाएँ।")},
    "education": {"good": ("Aim higher: competitive exams and new courses suit this year.",
                           "ऊँचा लक्ष्य रखें: प्रतियोगी परीक्षाएँ और नए पाठ्यक्रम इस वर्ष के अनुकूल हैं।"),
                  "mixed": ("Revise weekly and keep one subject or skill as your daily focus.",
                            "हर सप्ताह दोहराएँ और एक विषय या कौशल को रोज़ का केन्द्र रखें।"),
                  "care": ("Study at the same hour every day and keep the phone in another room.",
                           "रोज़ एक ही समय पढ़ें और फ़ोन दूसरे कमरे में रखें।")},
    "property": {"good": ("Plan a purchase or registration for the better months, with a lawyer's check.",
                          "खरीद या रजिस्ट्री अच्छे महीनों में रखें, वकील से जाँच कराकर।"),
                 "mixed": ("Settle any pending property paperwork before starting something new.",
                           "नया शुरू करने से पहले सम्पत्ति का कोई अधूरा कागज़ी काम निपटा लें।"),
                 "care": ("Do not sign under pressure; repair and maintain rather than buy this year.",
                          "दबाव में हस्ताक्षर न करें; इस वर्ष खरीदने से अधिक मरम्मत और रखरखाव करें।")},
    "travel": {"good": ("A pilgrimage or a long-planned journey suits this year.", "तीर्थ या लम्बे समय से सोची यात्रा इस वर्ष के अनुकूल है।"),
               "mixed": ("Book early and keep documents ready for any travel abroad.",
                         "पहले से बुकिंग करें और विदेश यात्रा के लिए कागज़ तैयार रखें।"),
               "care": ("Travel for a clear purpose, keep valuables safe and rest after long journeys.",
                        "स्पष्ट उद्देश्य से यात्रा करें, कीमती सामान सुरक्षित रखें और लम्बी यात्रा के बाद विश्राम करें।")},
    "health": {"good": ("Start the exercise or diet you have been putting off; it will stick this year.",
                        "जो व्यायाम या भोजन नियम टाल रहे थे वह शुरू करें; इस वर्ष वह टिकेगा।"),
               "mixed": ("Keep sleep regular and do not ignore small symptoms.", "नींद नियमित रखें और छोटे लक्षणों को अनदेखा न करें।"),
               "care": ("Keep check-ups on time and always follow your doctor; astrology is no substitute for medical care.",
                        "जाँच समय पर कराएँ और हमेशा अपने डॉक्टर की सलाह मानें; ज्योतिष चिकित्सा का विकल्प नहीं है।")},
}
# 30% / 70% quantiles over every rashi and year 2020-2035 (calibrate_life()): about 30% care, 40% mixed, 30% good
LIFE_CUTS = {"career": (-0.17, 0.36), "money": (0.0, 0.58), "love": (-0.18, 0.2), "marriage": (-0.27, 0.16),
             "education": (-0.3, 0.11), "property": (-0.18, 0.27), "travel": (-0.2, 0.24), "health": (-0.38, 0.02)}

# Karma rectifier (owner, 8 Dec 2026: instead of a lucky colour or number, the conduct that strengthens the graha
# that needs most help this year). Classical idea: a graha is strengthened by living out its own qualities.
KARMA = {
    "Saturn": (("Steady duty and fairness to those who serve", "स्थिर कर्तव्य और सेवा करने वालों के प्रति न्याय"),
               ("Saturday", "शनिवार"),
               (("Pay every worker, helper and driver in full and on time, and never hold back what is due.",
                 "हर श्रमिक, सहायक और चालक को पूरा और समय पर भुगतान करें; किसी का हक़ न रोकें।"),
                ("Keep one small daily routine you never skip, such as waking at the same hour.",
                 "एक छोटी दैनिक दिनचर्या रखें जिसे कभी न छोड़ें, जैसे रोज़ एक ही समय उठना।"),
                ("Once a week, give time or help to an elderly person or someone who does hard physical work.",
                 "सप्ताह में एक बार किसी बुज़ुर्ग या कड़ी शारीरिक मेहनत करने वाले को समय या मदद दें।"))),
    "Jupiter": (("Honest advice and respect for learning", "सच्ची सलाह और ज्ञान का सम्मान"), ("Thursday", "गुरुवार"),
                (("Teach or guide someone younger for free, even for a few minutes a week.",
                  "किसी छोटे को निःशुल्क सिखाएँ या मार्गदर्शन दें, चाहे सप्ताह में कुछ मिनट ही।"),
                 ("Give advice only when it is true and in the other person's interest, never for your own gain.",
                  "सलाह तभी दें जब वह सच्ची और सामने वाले के हित में हो, अपने लाभ के लिए कभी नहीं।"),
                 ("Thank a teacher, an elder or your father, and keep the promises you made to them.",
                  "किसी गुरु, बड़े या पिता को धन्यवाद दें, और उनसे किए वादे निभाएँ।"))),
    "Rahu": (("Clean means and a clear head", "साफ़ साधन और स्पष्ट मन"), ("Saturday", "शनिवार"),
             (("Refuse every shortcut that needs a lie, a bribe or hidden terms, online or offline.",
               "हर वह शॉर्टकट मना करें जिसमें झूठ, रिश्वत या छिपी शर्तें हों, ऑनलाइन हो या ऑफ़लाइन।"),
              ("Keep away from intoxicants and late-night screen habits that cloud the mind.",
               "नशे और देर रात तक स्क्रीन की उन आदतों से दूर रहें जो मन को धुंधला करती हैं।"),
              ("Check facts and read the fine print before you forward, invest or sign.",
               "कुछ भी आगे भेजने, निवेश करने या हस्ताक्षर से पहले तथ्य जाँचें और बारीक शर्तें पढ़ें।"))),
    "Ketu": (("Finish what you start, and serve quietly", "शुरू किया काम पूरा करें, और चुपचाप सेवा करें"), ("Tuesday", "मंगलवार"),
             (("Finish one pending task each week before starting anything new.",
               "कुछ नया शुरू करने से पहले हर सप्ताह एक अधूरा काम पूरा करें।"),
              ("Feed or care for animals, especially stray dogs, without expecting anything back.",
               "बिना किसी अपेक्षा के पशुओं, खासकर बेसहारा कुत्तों को भोजन दें या उनकी देखभाल करें।"),
              ("Sit in silence or meditate for ten minutes every day.", "रोज़ दस मिनट मौन बैठें या ध्यान करें।"))),
}
KARMA_NEED = ("In {year}, {p} needs the most help for {name}: it is in your {n} house{when}, which governs {meaning}. "
              "The classical way to strengthen a graha is to live out its own qualities, so practise this all year, "
              "and especially on {day}s.",
              "{year} में {name} के लिए {p} को सबसे अधिक सहारे की ज़रूरत है: वे आपके {n} भाव में हैं{when}, जो {meaning} "
              "का भाव है। किसी ग्रह को बल देने का शास्त्रीय तरीका उसके गुणों को जीना है, इसलिए यह पूरे वर्ष, और विशेष रूप "
              "से {day} को, अपनाएँ।")
KARMA_KEEP = ("No graha weighs heavily on {name} in {year}. {p}, in your {n} house{when}, is the one to keep strong, and "
              "the classical way is to live out its own qualities, especially on {day}s.",
              "{year} में {name} पर कोई ग्रह भारी नहीं है। आपके {n} भाव में {p}{when} को मज़बूत रखना है, और इसका शास्त्रीय "
              "तरीका उनके गुणों को जीना है, विशेष रूप से {day} को।")
KARMA_NOTE = ("Karma here means conduct, not ritual: none of it costs money, and anyone can practise it.",
              "यहाँ कर्म का अर्थ आचरण है, कर्मकाण्ड नहीं: इसमें कोई खर्च नहीं, और इसे कोई भी अपना सकता है।")


def _aspects(planet, h):
    return {(h - 1 + a - 1) % 12 + 1 for a in ASPECTS.get(planet, ())}


def _join_when(whens):
    whens = [w for w in whens if w[0]]
    if not whens:
        return ("", "")
    if len(whens) == 1:
        return whens[0]
    en = " (" + " and ".join(w[0].strip(" ()") for w in whens) + ")"
    hi = " (" + " और ".join(w[1].strip(" ()") for w in whens) + ")"
    return (en, hi)


def _life_value(key, houses, segs):
    v = 0.0
    for s in segs:
        if s["house"] in houses:
            v += s["value"] * (1.0 if s["house"] == houses[0] else 0.6)
        if s["planet"] in ASPECTS and houses[0] in _aspects(s["planet"], s["house"]):
            v += WEIGHT[s["planet"]] * (0.4 if s["planet"] == "Jupiter" else -0.3) * s["days"] / 365
    return v


def _life_areas(rashi, year, segs, months, mscores):
    out = []
    for key, name, houses, karaka, obj, icon in LIFE:
        v = _life_value(key, houses, segs)
        lo, hi = LIFE_CUTS[key]
        lvl = "good" if v > hi else "care" if v < lo else "mixed"
        paras = [_pair(LIFE_LEVEL[key][lvl], year=str(year))]
        groups = {}
        for s in segs:
            if s["house"] in houses and s["days"] >= 20:
                groups.setdefault((s["planet"], s["house"]), []).append(s)
        # supportive placements first, then the ones that ask for care ("At the same time, ...")
        ordered = sorted(groups.items(), key=lambda kv: (not kv[1][0]["good"], kv[1][0]["start"]))
        had_good = False
        for (p, h), ss in ordered:
            good = ss[0]["good"]
            line = _pair(AREA_SEG, p=SHORT[p], n=rf.ORDINAL[h], when=_join_when([_when(x, year) for x in ss]),
                         verb=VERB["good" if good else p], obj=obj, meaning=HOUSE_MEANING[h])
            if not good and had_good:
                line = ("At the same time, " + line[0], "साथ ही, " + line[1])      # starts with a graha's name
                had_good = False             # once is enough
            elif good:
                had_good = True
            paras.append(line)
        if not groups:
            paras.append(_pair(AREA_NONE, year=str(year)))
        for p in ("Jupiter", "Saturn"):
            ss = [s for s in segs if s["planet"] == p and s["days"] >= 30 and houses[0] in _aspects(p, s["house"])]
            if ss:
                paras.append(_pair(ASPECT_LINE[p], n=rf.ORDINAL[houses[0]], obj=obj,
                                   when=_join_when([_when(x, year) for x in ss])))
        # the area's own karaka among the faster grahas leads; the month's overall rating breaks ties
        ranked = sorted(range(12), key=lambda m: -((4 * mscores[m][1][karaka][0] if karaka else 0) + mscores[m][0]))
        best = sorted(ranked[:3])
        slow = sorted(ranked[-2:])
        paras.append(_pair(AREA_MONTHS, best=(", ".join(MONTHS_FULL[m] for m in best), ", ".join(MONTHS_HI[m] for m in best)),
                           slow=(" and ".join(MONTHS_FULL[m] for m in slow), " और ".join(MONTHS_HI[m] for m in slow))))
        paras.append(LIFE_TIPS[key][lvl])
        out.append({"key": key, "name": name, "icon": icon, "level": lvl, "level_label": LEVEL[lvl], "value": round(v, 2),
                    "paras": paras, "lead": paras[0]})
    return out


def _karma(rashi, year, segs, name):
    totals = {p: sum(s["value"] for s in segs if s["planet"] == p) for p in SLOW}
    p = min(totals, key=totals.get)
    by_house = {}
    for s in segs:
        if s["planet"] == p:
            by_house.setdefault(s["house"], []).append(s)
    h, ss = max(by_house.items(), key=lambda kv: sum(x["days"] for x in kv[1]))      # its longest house this year
    title, day, actions = KARMA[p]
    intro = _pair(KARMA_NEED if totals[p] < 0 else KARMA_KEEP, year=str(year), p=SHORT[p], name=name,
                  n=rf.ORDINAL[h], when=_join_when([_when(x, year) for x in ss]), meaning=HOUSE_MEANING[h], day=day)
    return {"planet": p, "pname": PNAME[p], "title": title, "intro": intro, "actions": list(actions), "note": KARMA_NOTE}


def calibrate_life(years=range(2020, 2036)):
    """Print the 30%/70% quantiles of each life area over every rashi and year (the source of LIFE_CUTS)."""
    vals = {k: [] for k in LIFE_KEYS}
    for y in years:
        for r in range(12):
            segs = _segments(r, y)
            for key, _n, houses, *_rest in LIFE:
                vals[key].append(_life_value(key, houses, segs))
    for k, v in vals.items():
        v = sorted(v)
        print(f'"{k}": ({round(v[int(len(v) * .3)], 2)}, {round(v[int(len(v) * .7)], 2)}),')


def all_readings(year):
    return [year_reading(r, year) for r in range(12)]


# ---------------------------------------------------------------------------
# Gochar pages: one slow graha (or the Rahu-Ketu axis) through a year
# ---------------------------------------------------------------------------

@lru_cache(maxsize=32)
def gochar(slug, year):
    """Data for /gochar/<slug>/<year>/: the stays, stations and each rashi's house in every stay."""
    planets = PAGES[slug]
    main = planets[0]
    st = [s for s in stays(main, year) if s["days"] >= 1]
    stations = [e for e in events(main, year) if e["kind"] in ("retro", "direct")]
    rows = []
    for s in st:
        dig, _m = rf._dignity(main, s["sign"])
        note = _pair(DIGNITY_NOTE[dig], p=SHORT[main], sign=_sign_name(s["sign"])) if dig in DIGNITY_NOTE else None
        row = {"sign": _sign_name(s["sign"]), "sign_index": s["sign"], "start": s["start"], "end": s["end"],
               "days": s["days"], "note": note, "when": _span(s, year)}
        if slug == "rahu-ketu":
            row["ketu_sign"] = _sign_name((s["sign"] + 6) % 12)
        rows.append(row)
    true_dates = []
    if slug == "rahu-ketu":
        for e in events("Rahu", year, "true"):
            if e["kind"] == "ingress":
                true_dates.append({"at": e["at"], "sign": _sign_name(e["sign"])})
    # each rashi in each stay of at least 30 days (shorter ones are noted in the stays table)
    main_stays = [s for s in st if s["days"] >= 30] or st
    rashis = []
    for r in range(12):
        cells = []
        for s in main_stays:
            for p in planets:
                sign = s["sign"] if p == main else (s["sign"] + 6) % 12
                h = house(sign, r)
                cells.append({"planet": p, "house": h, "n": rf.ORDINAL[h], "good": h in GOOD[p],
                              "short": THEMES[p][h][0], "text": THEMES[p][h][2]})
        sade = None
        if main == "Saturn":
            sade = [{12: "sade", 1: "sade", 2: "sade", 4: "kantak", 8: "ashtama"}.get(c["house"]) for c in cells]
            if not any(sade):
                sade = []
        unique, seen = [], set()           # the reading of each placement once (Shani's return to Pisces repeats one)
        for c in cells:
            if (c["planet"], c["house"]) not in seen:
                seen.add((c["planet"], c["house"]))
                unique.append(c)
        rashis.append({"slug": rf.SIGNS[r][0], "name": rf.SIGNS[r][1], "western": rf.SIGNS[r][2],
                       "symbol": rf.SIGNS[r][4], "cells": cells, "unique": unique, "sade": sade})
    return {"slug": slug, "year": year, "planets": planets, "names": [PNAME[p] for p in planets], "stays": rows,
            "main_stays": [{"sign": _sign_name(s["sign"]), "when": _span(s, year),
                            "ketu_sign": _sign_name((s["sign"] + 6) % 12)} for s in main_stays],
            "stations": [{"kind": e["kind"], "at": e["at"], "sign": _sign_name(e["sign"])} for e in stations],
            "true_dates": true_dates, "rashis": rashis, "remedies": [REMEDY[p] for p in planets],
            "remedy_note": REMEDY_NOTE}


def now_positions(when=None):
    """Where the slow grahas are now: [{"planet", "sign", "since", "until", "retro"}]."""
    _setup()
    when = when or datetime.now(IST)
    jd = swe.julday(when.year, when.month, when.day, when.hour + when.minute / 60 - 5.5)
    out = []
    for p in SLOW:
        lon, sp = _lon(jd, p)
        s = int(lon // 30)
        out.append({"planet": p, "name": PNAME[p], "sign": _sign_name(s), "since": entered(p, s, round(jd, 2)),
                    "until": leaves(p, s, round(jd, 2)), "retro": sp < 0 and p in ("Jupiter", "Saturn"),
                    "page": PAGE_OF[p]})
    return out


# ---------------------------------------------------------------------------
# Sade Sati checker
# ---------------------------------------------------------------------------

def moon_sign_on(d, hh=None, mm=None):
    """Moon sign(s) for a birth date in India (IST). With a time: [sign]. Without one: the signs the Moon was in
    during that day ([one] or [two] when it changed sign)."""
    _setup()

    def at(h):
        return int(_moon_lon(_jd_ist(d.year, d.month, d.day, h)) // 30)
    if hh is not None:
        return [at(hh + (mm or 0) / 60)]
    a, b = at(0), at(23.99)
    return [a] if a == b else [a, b]


def _moon_lon(jd):
    swe.set_sid_mode(swe.SIDM_LAHIRI)
    return swe.calc_ut(jd, swe.MOON, swe.FLG_SWIEPH | swe.FLG_SIDEREAL)[0][0] % 360


def sade_sati_periods(moon_sign, birth=None, years=100):
    """shani.lifetime() for a Moon sign: from birth (a date) when given, else from 1980, for `years`."""
    from . import shani
    start = birth or date(1980, 1, 1)
    birth_utc = datetime(start.year, start.month, start.day, 6, 30)
    return shani.lifetime(birth_utc, moon_sign, years)
