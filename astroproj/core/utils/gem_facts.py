# core/utils/gem_facts.py
"""
What a buyer meets in the market for each of the nine gems, and where the rules come from.

Sources (named on the page):
  - Jataka Parijata (Vaidyanatha Dikshita) 2.21: the planet -> gem verse (quoted in full below).
  - Brihat Samhita (Varahamihira, 6th century) ch. 80-83: ratna pariksha, pearls, rubies (padmaraga), emeralds.
  - Garuda Purana, Purva khanda, from ch. 68: ratna pariksha (origin, qualities and flaws of each gem).
  - Brihat Parashara Hora Shastra: house lordship (trikona lords good, 6/8/12 lords troublesome), the base of the
    Lagna rule in gemstones.py. The texts do not give a "wear this stone for this Lagna" table: that table is the
    later practice of applying BPHS lordship to the Jataka Parijata gems.
  - Mani Mala (S. M. Tagore, 1879-81): a compilation of the Sanskrit gem literature.
Market and lab facts (origins, treatments, ratti) are trade practice, not scripture, and are labelled so.
"""

P = lambda en, hi: (en, hi)  # noqa: E731

# Jataka Parijata 2.21 (public domain). Gem per planet, "su-jatyam amalam": well-born and flawless.
VERSE = ("माणिक्यं तरणेः सुजात्यममलं मुक्ताफलं शीतगोः\n"
         "माहेयस्य च विद्रुमं मरकतं सौम्यस्य गारुत्मतम्।\n"
         "देवेज्यस्य च पुष्परागमसुराचार्यस्य वज्रं शनेः\n"
         "नीलं निर्मलमन्ययोश्च गदिते गोमेदवैदूर्यके॥")
VERSE_MEANING = P(
    "For the Sun a ruby of good birth and without flaw; a pearl for the Moon; coral for Mars; emerald for Mercury; "
    "pushparaga (yellow sapphire) for Jupiter; diamond for Venus; a flawless blue sapphire for Saturn; and for the other "
    "two (Rahu and Ketu), gomed and vaidurya (cat's eye).",
    "सूर्य के लिए उत्तम जाति का निर्दोष माणिक्य, चन्द्रमा के लिए मोती, मंगल के लिए मूंगा, बुध के लिए पन्ना, गुरु के लिए "
    "पुखराज, शुक्र के लिए हीरा, शनि के लिए निर्मल नीलम, और शेष दो (राहु, केतु) के लिए गोमेद और वैदूर्य (लहसुनिया)।")

BOOKS = [
    (P("Jataka Parijata (Vaidyanatha Dikshita), ch. 2 verse 21",
       "जातक पारिजात (वैद्यनाथ दीक्षित), अध्याय 2 श्लोक 21"),
     P("Names the gem of each of the nine planets and asks that it be of good birth and flawless.",
       "नवग्रहों के रत्न बताता है और कहता है कि रत्न उत्तम जाति का और निर्दोष हो।")),
    (P("Brihat Samhita (Varahamihira), ch. 80 to 83", "बृहत् संहिता (वराहमिहिर), अध्याय 80 से 83"),
     P("Ratna pariksha: how to judge diamonds, pearls, rubies and emeralds. A good gem brings prosperity, a flawed "
       "one brings trouble.",
       "रत्न परीक्षा: हीरा, मोती, माणिक और पन्ने की परख। उत्तम रत्न समृद्धि देता है, दोषयुक्त रत्न कष्ट।")),
    (P("Garuda Purana, Purva khanda, from ch. 68", "गरुड़ पुराण, पूर्व खण्ड, अध्याय 68 से"),
     P("Ratna pariksha: the origin, qualities and flaws of each gem, and the need for an expert examiner.",
       "रत्न परीक्षा: हर रत्न की उत्पत्ति, गुण-दोष, और परखने के लिए जानकार की आवश्यकता।")),
    (P("Brihat Parashara Hora Shastra", "बृहत् पाराशर होरा शास्त्र"),
     P("House lordship: lords of the trikona (1, 5, 9) are good, lords of 6, 8, 12 troublesome. The Lagna-wise gem "
       "rule comes from applying this.",
       "भावेश का सिद्धान्त: त्रिकोण (1, 5, 9) के स्वामी शुभ, 6, 8, 12 के स्वामी कष्टकारी। लग्न अनुसार रत्न का नियम इसी से "
       "बनता है।")),
    (P("Mani Mala (S. M. Tagore, 1879-81)", "मणि माला (एस. एम. टैगोर, 1879-81)"),
     P("A compilation of the Sanskrit gem texts, with the planet-gem table.",
       "संस्कृत रत्न-ग्रन्थों का संकलन, ग्रह-रत्न सारणी सहित।")),
]

# Nakshatras in Vimshottari order: the lord of nakshatra i is NAK_LORDS[i % 9].
NAK_LORDS = ("Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury")
DAY_OF = {"Sun": 0, "Moon": 1, "Mars": 2, "Mercury": 3, "Jupiter": 4, "Venus": 5, "Saturn": 6, "Rahu": 6, "Ketu": 2}
RIKTA = (4, 9, 14)

FACTS = {
    "Sun": {
        "sanskrit": "माणिक्य, पद्मराग",
        "origins": [
            P("Myanmar (Burma), Mogok: the classic 'Burmese ruby', deep red with a glow; the costliest",
              "म्यांमार (बर्मा), मोगोक: प्रसिद्ध 'बर्मी माणिक', गहरा लाल और दमकता हुआ; सबसे महँगा"),
            P("Mozambique: the main source today; good red, usually heated", "मोज़ाम्बिक: आज का मुख्य स्रोत; अच्छा लाल, अधिकतर गर्म किया"),
            P("Thailand / Cambodia: darker, brownish red", "थाईलैंड / कम्बोडिया: गहरा, भूरापन लिए लाल"),
            P("Sri Lanka (Ceylon): lighter pinkish red", "श्रीलंका (सीलोन): हल्का, गुलाबी लाल"),
            P("Madagascar, Tanzania, Afghanistan: varied", "मेडागास्कर, तंज़ानिया, अफ़ग़ानिस्तान: मिला-जुला"),
        ],
        "colour": P("Trade names: 'pigeon's blood' (pure deep red), 'Burmese red'. Pinkish or brownish stones cost less. "
                    "Brihat Samhita praises a ruby like the red lotus.",
                    "बाज़ार के नाम: 'पिजन ब्लड' (शुद्ध गहरा लाल), 'बर्मी लाल'। गुलाबी या भूरेपन वाले माणिक सस्ते। बृहत् संहिता लाल "
                    "कमल जैसे माणिक की प्रशंसा करती है।"),
        "weight": (3, 6),
    },
    "Moon": {
        "sanskrit": "मुक्ता, मौक्तिक",
        "origins": [
            P("Basra (Persian Gulf): old natural pearls; very rare and costly today",
              "बसरा (फ़ारस की खाड़ी): पुराने प्राकृतिक मोती; आज बहुत दुर्लभ और महँगे"),
            P("South Sea (Australia, Indonesia): large white or golden, cultured", "साउथ सी (ऑस्ट्रेलिया, इंडोनेशिया): बड़े सफ़ेद या सुनहरे, कल्चर्ड"),
            P("Akoya (Japan): round, bright, cultured", "अकोया (जापान): गोल, चमकीले, कल्चर्ड"),
            P("Freshwater (China): cheapest, cultured; often sold as 'Basra'",
              "मीठे पानी के (चीन): सबसे सस्ते, कल्चर्ड; अक्सर 'बसरा' बताकर बिकते"),
        ],
        "colour": P("Look for a white body with a soft glow (lustre) and a round shape. The Garuda Purana says a pearl's "
                    "place of origin should not set its price: judge its shape, size and lustre.",
                    "सफ़ेद रंग, कोमल चमक (लस्टर) और गोल आकार देखें। गरुड़ पुराण कहता है कि मोती की कीमत उसकी उत्पत्ति के स्थान "
                    "से नहीं, आकार, नाप और चमक से तय हो।"),
        "weight": (4, 8),
    },
    "Mars": {
        "sanskrit": "विद्रुम, प्रवाल",
        "origins": [
            P("Italian (Mediterranean): orange-red to red; the common good quality",
              "इटालियन (भूमध्य सागर): नारंगी-लाल से लाल; आम अच्छी गुणवत्ता"),
            P("Japanese: deep 'oxblood' red; costliest", "जापानी: गहरा 'ऑक्सब्लड' लाल; सबसे महँगा"),
            P("Algerian, Tunisian: Mediterranean coral sold under these names", "अल्जीरियन, ट्यूनीशियन: भूमध्य सागर का मूंगा इन नामों से"),
        ],
        "colour": P("Usually cut as a triangle or oval. Tradition prefers an even red (sindoori) colour without "
                    "white patches or holes.",
                    "अधिकतर त्रिकोण या अण्डाकार कटाई। परम्परा में एकसार लाल (सिन्दूरी) रंग, बिना सफ़ेद धब्बे या छेद, उत्तम।"),
        "weight": (6, 9),
    },
    "Mercury": {
        "sanskrit": "मरकत, गारुत्मत",
        "origins": [
            P("Colombia: bright green with a blue tint; the costliest", "कोलम्बिया: नीलापन लिए चमकीला हरा; सबसे महँगा"),
            P("Zambia: deeper, bluish green; good value", "ज़ाम्बिया: गहरा, नीलापन लिए हरा; कीमत के हिसाब से अच्छा"),
            P("Brazil: lighter green", "ब्राज़ील: हल्का हरा"),
            P("Afghanistan (Panjshir), Russia: fine but fewer", "अफ़ग़ानिस्तान (पंजशीर), रूस: अच्छे पर कम"),
        ],
        "colour": P("Almost every emerald has inclusions (the 'jardin', garden); a stone that looks perfectly clean is "
                    "either costly or suspect. Brihat Samhita praises the green of a parrot or of young bamboo leaves.",
                    "लगभग हर पन्ने के अन्दर जाला ('जार्डिन') होता है; बिल्कुल साफ़ दिखने वाला पन्ना या तो बहुत महँगा है या संदिग्ध। "
                    "बृहत् संहिता तोते या बाँस की कोमल पत्ती जैसे हरे की प्रशंसा करती है।"),
        "weight": (3, 6),
    },
    "Jupiter": {
        "sanskrit": "पुष्पराग",
        "origins": [
            P("Sri Lanka (Ceylon): canary to golden yellow, bright; the most asked-for",
              "श्रीलंका (सीलोन): कैनरी से सुनहरा पीला, चमकीला; सबसे अधिक माँगा जाने वाला"),
            P("Thailand (Bangkok): deeper golden-orange; 'Bangkok pukhraj' is usually heated",
              "थाईलैंड (बैंकॉक): गहरा सुनहरा-नारंगी; 'बैंकॉक पुखराज' अधिकतर गर्म किया हुआ"),
            P("Madagascar: light to medium yellow; good value", "मेडागास्कर: हल्का से मध्यम पीला; कीमत के हिसाब से अच्छा"),
            P("Myanmar (Burma), Tanzania, Australia: varied", "म्यांमार (बर्मा), तंज़ानिया, ऑस्ट्रेलिया: मिला-जुला"),
        ],
        "colour": P("Trade terms: 'canary', 'lemon', 'golden'. 'Unheated' or 'no heat' costs much more and should be "
                    "written on the lab report. Yellow topaz and citrine are different, cheaper stones, not pukhraj.",
                    "बाज़ार के नाम: 'कैनरी', 'लेमन', 'गोल्डन'। 'अनहीटेड' (बिना गर्म किया) बहुत महँगा है और यह लैब रिपोर्ट में लिखा "
                    "होना चाहिए। पीला टोपाज़ और सुनैला अलग, सस्ते पत्थर हैं, पुखराज नहीं।"),
        "weight": (3, 7),
    },
    "Venus": {
        "sanskrit": "वज्र, हीरक",
        "origins": [
            P("Botswana, South Africa, Russia, Canada, Australia: most mined diamonds today",
              "बोत्सवाना, दक्षिण अफ़्रीका, रूस, कनाडा, ऑस्ट्रेलिया: आज के अधिकतर हीरे"),
            P("Golconda (India): the historic source, now only in old stones", "गोलकुण्डा (भारत): ऐतिहासिक स्रोत, अब केवल पुराने हीरों में"),
            P("Surat, India: where most of the world's diamonds are cut", "सूरत, भारत: जहाँ दुनिया के अधिकतर हीरे तराशे जाते हैं"),
        ],
        "colour": P("Graded by the 4 Cs: colour (D is colourless, lower letters are more yellow), clarity (IF, VVS, VS, "
                    "SI), cut and carat. Diamonds are worn far smaller than other gems.",
                    "4C से परखा जाता है: रंग (D रंगहीन, आगे के अक्षर अधिक पीले), स्पष्टता (IF, VVS, VS, SI), कटाई और कैरेट। "
                    "हीरा बाकी रत्नों से बहुत छोटा पहना जाता है।"),
        "weight": None,
        "weight_note": P("Usually 0.25 to 1 carat; the body-weight rule is not used for diamond.",
                         "आमतौर पर 0.25 से 1 कैरेट; हीरे के लिए शरीर के वज़न का नियम नहीं लगता।"),
    },
    "Saturn": {
        "sanskrit": "इन्द्रनील, नीलम",
        "origins": [
            P("Kashmir: velvety cornflower blue; mines closed since the 1930s, extremely rare",
              "कश्मीर: मखमली 'कॉर्नफ़्लावर' नीला; खानें 1930 के दशक से बन्द, अत्यन्त दुर्लभ"),
            P("Sri Lanka (Ceylon): light to medium bright blue; the most common good neelam",
              "श्रीलंका (सीलोन): हल्का से मध्यम चमकीला नीला; सबसे आम अच्छा नीलम"),
            P("Myanmar (Burma): deep 'royal blue'", "म्यांमार (बर्मा): गहरा 'रॉयल ब्लू'"),
            P("Madagascar: good blue, often heated", "मेडागास्कर: अच्छा नीला, अधिकतर गर्म किया"),
            P("Thailand (Bangkok), Australia: dark, inky blue; cheaper", "थाईलैंड (बैंकॉक), ऑस्ट्रेलिया: गहरा, स्याही जैसा नीला; सस्ता"),
        ],
        "colour": P("Trade terms: 'cornflower', 'royal blue', 'peacock' (blue-green). Very dark or greyish stones cost "
                    "less. Tradition advises keeping a new neelam with you for a few days (or under the pillow for three "
                    "nights) before wearing it for good.",
                    "बाज़ार के नाम: 'कॉर्नफ़्लावर', 'रॉयल ब्लू', 'पीकॉक' (नीला-हरा)। बहुत गहरे या धूसर नीलम सस्ते। परम्परा में नया "
                    "नीलम पक्का पहनने से पहले कुछ दिन पास रखकर (या तीन रात तकिये के नीचे रखकर) परखने की सलाह है।"),
        "weight": (3, 6),
    },
    "Rahu": {
        "sanskrit": "गोमेद",
        "origins": [
            P("Sri Lanka (Ceylon): honey to cognac colour, clean; the preferred 'Ceylon gomed'",
              "श्रीलंका (सीलोन): शहद से कॉन्यैक जैसा रंग, साफ़; पसन्दीदा 'सीलोनी गोमेद'"),
            P("Africa (Tanzania, Kenya): darker, reddish brown; cheaper", "अफ़्रीका (तंज़ानिया, केन्या): गहरा, लाल-भूरा; सस्ता"),
            P("India (Odisha): found, lighter", "भारत (ओडिशा): मिलता है, हल्का"),
        ],
        "colour": P("The tradition likes the colour of cow's urine (gomutra), a clear honey brown. Real gomed shows a "
                    "swirly, 'treacle' look inside under a lens.",
                    "परम्परा में गोमूत्र जैसा रंग, साफ़ शहद-भूरा, उत्तम माना गया। असली गोमेद लेंस से देखने पर अन्दर लहरदार, "
                    "'शीरे' जैसा दिखता है।"),
        "weight": (5, 8),
    },
    "Ketu": {
        "sanskrit": "वैदूर्य, लहसुनिया",
        "origins": [
            P("Sri Lanka (Ceylon): honey to greenish, sharp line; the costliest", "श्रीलंका (सीलोन): शहद से हरापन लिए, तीखी धारी; सबसे महँगा"),
            P("India (Odisha, Kerala): good stones at lower prices", "भारत (ओडिशा, केरल): कम कीमत में अच्छे"),
            P("Brazil, Madagascar, Tanzania: varied", "ब्राज़ील, मेडागास्कर, तंज़ानिया: मिला-जुला"),
        ],
        "colour": P("Judged by the 'eye': one sharp line of light that moves across the stone as you turn it, and the "
                    "'milk and honey' look when lit from one side. Only chrysoberyl is true lehsunia.",
                    "'आँख' से परखा जाता है: रोशनी की एक तीखी धारी जो रत्न घुमाने पर चलती है, और एक ओर से रोशनी डालने पर "
                    "'दूध-शहद' जैसा रूप। केवल क्राइसोबेरिल ही असली लहसुनिया है।"),
        "weight": (3, 6),
    },
}

# How fakes and treated stones are sold, in general (each gem's own trick is in gemstones.GEMS[...]["check"]).
FAKES = [
    P("Glass or plastic: the cheapest fake. Bubbles inside, a warm touch, and soft facet edges give it away.",
      "काँच या प्लास्टिक: सबसे सस्ती नकल। अन्दर बुलबुले, छूने पर गरम, और किनारे घिसे हुए दिखें तो सावधान।"),
    P("Synthetic (lab-made): the same mineral grown in a factory. Looks perfect and cheap; only a lab can tell.",
      "कृत्रिम (लैब में बना): वही खनिज कारखाने में बनाया गया। बिल्कुल साफ़ और सस्ता दिखता है; केवल लैब पहचान सकती है।"),
    P("Doublet or triplet: a thin real top glued on glass. Look at the stone from the side for a join line.",
      "डबलेट या ट्रिपलेट: काँच पर असली पत्थर की पतली परत चिपकी। बगल से देखें, जोड़ की रेखा दिखेगी।"),
    P("Wrong name: topaz or citrine sold as pukhraj, garnet as manik, glass or quartz as lehsunia, cheap sapphire as "
      "'Ceylon'. A lab report names the mineral.",
      "गलत नाम: टोपाज़ या सुनैला को पुखराज, गार्नेट को माणिक, काँच या क्वार्ट्ज़ को लहसुनिया, सस्ते नीलम को 'सीलोनी' कहना। "
      "लैब रिपोर्ट खनिज का असली नाम बताती है।"),
    P("Treatment hidden: heating is common and accepted if disclosed. Glass filling, dyeing, beryllium diffusion and "
      "oiling must be written on the report; an undisclosed treatment is a cheat.",
      "उपचार छिपाना: गर्म करना आम है और बताया जाए तो स्वीकार्य। काँच भरना, रंगना, बेरिलियम डिफ़्यूज़न और तेल भरना रिपोर्ट "
      "में लिखा होना चाहिए; छिपाया गया उपचार धोखा है।"),
    P("Fake report: a printed 'certificate' from an unknown lab, or a QR code that opens the seller's own page. Type the "
      "report number on the lab's own website yourself.",
      "नकली रिपोर्ट: किसी अनजान लैब का छपा 'सर्टिफ़िकेट', या ऐसा QR कोड जो विक्रेता का ही पेज खोले। रिपोर्ट नम्बर लैब की अपनी "
      "वेबसाइट पर स्वयं डालकर देखें।"),
    P("Ratti trick: quoting a 'kachchi' ratti (about 0.61 carat) instead of the standard 'pakki' ratti (0.91 carat), so a "
      "stone sounds heavier. Ask for the weight in carats.",
      "रत्ती की चाल: मानक 'पक्की' रत्ती (0.91 कैरेट) की जगह 'कच्ची' रत्ती (लगभग 0.61 कैरेट) बताना, ताकि रत्न भारी लगे। वज़न "
      "कैरेट में पूछें।"),
    P("Origin story: 'Burma', 'Ceylon', 'Kashmir' raise the price. Only an origin report from a major lab proves it; "
      "for astrological use the texts ask for a good, flawless stone, not a country.",
      "उत्पत्ति की कहानी: 'बर्मा', 'सीलोन', 'कश्मीर' कहकर कीमत बढ़ाना। इसे केवल बड़ी लैब की ओरिजिन रिपोर्ट साबित करती है; "
      "ज्योतिष के लिए शास्त्र उत्तम, निर्दोष रत्न माँगते हैं, कोई देश नहीं।"),
]

# The wearing vidhi, as customarily done. The texts give the gem; the steps below are the common practice.
VIDHI = [
    P("Choose the muhurat: the planet's day, in Shukla paksha, avoiding Rikta tithis (4, 9, 14) and Amavasya; best when "
      "the Moon is in one of the planet's own nakshatras. The dates below are worked out this way.",
      "मुहूर्त चुनें: ग्रह का वार, शुक्ल पक्ष, रिक्ता तिथि (4, 9, 14) और अमावस्या छोड़कर; चन्द्रमा ग्रह के अपने नक्षत्र में हो तो "
      "सबसे अच्छा। नीचे की तारीखें इसी तरह निकाली गई हैं।"),
    P("Time: within the first hora after sunrise, which on the planet's own day belongs to that planet.",
      "समय: सूर्योदय के बाद पहली होरा में, जो ग्रह के अपने वार को उसी ग्रह की होती है।"),
    P("Shuddhi: wash the ring in raw milk or panchamrit, then Gangajal, the evening before or that morning.",
      "शुद्धि: अंगूठी को कच्चे दूध या पंचामृत में, फिर गंगाजल में धोएँ, एक रात पहले या उसी सुबह।"),
    P("Puja and prana pratishtha: place it on a cloth of the planet's colour, offer flowers, incense and a lamp, and "
      "chant the planet's mantra, at least 108 times. A pandit does this with the full prana pratishtha mantras; at home "
      "the mantra with faith is the customary minimum.",
      "पूजा और प्राण प्रतिष्ठा: ग्रह के रंग के वस्त्र पर रखें, पुष्प, धूप, दीप अर्पित करें, और ग्रह का मंत्र कम से कम 108 बार "
      "जपें। पण्डित पूरे प्राण प्रतिष्ठा मंत्रों से यह करते हैं; घर पर श्रद्धा से मंत्र जप प्रचलित न्यूनतम विधि है।"),
    P("Wear it on the right hand (custom), on the finger given, and give the planet's daan the same day.",
      "दाहिने हाथ (प्रचलन) की बताई उंगली में पहनें, और उसी दिन ग्रह का दान दें।"),
    P("For the full japa, the counts most often given are: Sun 7,000, Moon 11,000, Mars 10,000, Mercury 9,000, "
      "Jupiter 19,000, Venus 16,000, Saturn 23,000, Rahu 18,000, Ketu 17,000. Counts differ between traditions; this is "
      "usually done by a pandit over several days.",
      "पूर्ण जप के लिए सबसे प्रचलित संख्या: सूर्य 7,000, चन्द्र 11,000, मंगल 10,000, बुध 9,000, गुरु 19,000, शुक्र 16,000, "
      "शनि 23,000, राहु 18,000, केतु 17,000। परम्पराओं में संख्या अलग है; यह प्रायः पण्डित कई दिनों में करते हैं।"),
]

UPRATNA_NOTE = P(
    "Upratna are not in Jataka Parijata or the Puranas' gem chapters; the substitutes come from later practice and the "
    "gem trade, and lists differ. We give only the one most commonly agreed for each planet.",
    "उपरत्न जातक पारिजात या पुराणों के रत्न अध्यायों में नहीं हैं; ये बाद की परम्परा और रत्न व्यापार से आए हैं, और सूचियाँ "
    "अलग-अलग हैं। हमने हर ग्रह का सबसे अधिक माना जाने वाला उपरत्न ही दिया है।")

WEIGHT_NOTE = P(
    "Weight is trade custom, not scripture: about 1 ratti for every 10 to 12 kg of body weight, not below the minimum "
    "for that gem. 1 ratti (pakki) = 0.91 carat = 182 mg. A cleaner, better-coloured stone matters more than a bigger "
    "one; the texts ask for quality, not size.",
    "वज़न शास्त्र नहीं, व्यापार की परम्परा है: शरीर के हर 10 से 12 किलो पर लगभग 1 रत्ती, पर उस रत्न के न्यूनतम से कम नहीं। "
    "1 रत्ती (पक्की) = 0.91 कैरेट = 182 मिलीग्राम। बड़े से अधिक ज़रूरी है साफ़ और अच्छे रंग का रत्न; शास्त्र गुण माँगते हैं, आकार "
    "नहीं।")


def ratti_for(kg, planet):
    """(low, high) ratti for a body weight, clamped to the gem's usual range; None for diamond."""
    w = FACTS[planet]["weight"]
    if not w or not kg:
        return None
    lo, hi = max(w[0], round(kg / 12, 1)), max(w[0], round(kg / 10, 1))
    return (min(lo, w[1] + 2), min(hi, w[1] + 2))


def wearing_dates(planet, place, start, count=3, months=4):
    """The next good dates to first wear the gem: the planet's weekday, Shukla paksha, not Rikta tithi or Amavasya;
    "best" when the Moon's nakshatra at sunrise is one of the planet's own. [{"date", "best", "nakshatra", "tithi",
    "sunrise", "hora_end"}], best ones first within the window, then by date."""
    from datetime import timedelta
    from .calendar_data import month
    from .constants import NAKSHATRA_NAMES
    want = DAY_OF[planet]
    own = {n for i, n in enumerate(NAKSHATRA_NAMES) if NAK_LORDS[i % 9] == planet}
    out = []
    y, m = start.year, start.month
    for _ in range(months):
        for d in month(y, m, place)["days"]:
            if d["date"] < start or d["weekday"] != want or d["paksha"] != "Shukla":
                continue
            if d["tithi_no"] in RIKTA or d["amavasya"] or d["grahan"]:
                continue
            hora = (d["sunset"] - d["sunrise"]) / 12
            out.append({"date": d["date"], "best": d["nakshatra"] in own, "nakshatra": d["nakshatra"],
                        "tithi": d["tithi"], "sunrise": d["sunrise"], "hora_end": d["sunrise"] + hora})
        m += 1
        if m == 13:
            y, m = y + 1, 1
    best = [x for x in out if x["best"]][:1]
    rest = [x for x in out if x not in best][:count - len(best)]
    return sorted(best + rest, key=lambda x: x["date"])[:count] if out else []
