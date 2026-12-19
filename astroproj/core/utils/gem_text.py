# core/utils/gem_text.py
"""
The written content of the gemstone pages, in English and Hindi: one essay per gem, and the guide's general sections
(judging a stone, size, reading a lab report, fakes, wearing, after wearing).

Rules the owner set for this text:
  - Say what the books say, and say plainly where they are silent (weight, time to effect, re-energising).
  - Quality before size. No body-weight formula: there is none in the texts.
  - Upratna are not mentioned: the texts name no planetary substitutes.
  - Prices are one dated snapshot (PRICE_DATE), from Indian price guides and listings, per carat; not reviewed on a
    schedule. Sources are listed in PRICE_SOURCES.
  - Write like an expert columnist, in full paragraphs, not one-line notes.
"""

P = lambda en, hi: (en, hi)  # noqa: E731

PRICE_DATE = P("December 2026", "दिसम्बर 2026")
PUBLISHED = "2026-12-19"          # first publication of the gem pages
UPDATED = "2026-12-19"            # change when the text or prices change
PRICE_SOURCES = [
    ("MyRatna: Pukhraj (yellow sapphire) price guide",
     "https://myratna.com/blogs/content/astrological-benefits-of-pukhraj-stone-yellow-sapphire"),
    ("GemPundit: Ceylon gomed prices", "https://www.gempundit.com/gemstones/ceylon-gomed"),
    ("MyRatna: Ceylon hessonite listing", "https://myratna.com/product/ceylon-hessonite-garnet-9-63-carat-rare-quality-hg-8195.html"),
    ("MyRatna: Ceylon cat's eye listing", "https://myratna.com/product/ceylon-cats-eye-ce-10657-prime-quality-2-65-carat.html"),
    ("Ratna Gems: hessonite listings", "https://ratnagems.com/hessonite-gomed/"),
    ("Muhuratam: ratti to carat conversion", "https://www.muhuratam.in/gemstone-ratti-calculator"),
]
PRICE_NOTE = P(
    "Approximate prices per carat for natural stones in the Indian market, as of December 2026, drawn from the price "
    "guides and listings of established Indian sellers. Two stones of the same weight and variety can differ ten times "
    "in price for colour and clarity alone, so treat these as a map of the market, not a rate card.",
    "भारतीय बाज़ार में प्राकृतिक रत्नों के प्रति कैरेट अनुमानित दाम, दिसम्बर 2026 के अनुसार, स्थापित भारतीय विक्रेताओं की "
    "मूल्य-सूचियों और लिस्टिंग से। एक ही वज़न और किस्म के दो रत्नों में केवल रंग और स्वच्छता के कारण दस गुना अन्तर हो सकता है, "
    "इसलिए इन्हें बाज़ार का नक्शा समझें, रेट कार्ड नहीं।")

# Each gem: "intro" (what the texts say and why the stone matters), "judge" (how to judge it), "varieties" (what the
# market sells, with a price band per carat), "fakes" (how it is faked or treated, and what the report must say).
GEM_TEXT = {
    "Sun": {
        "intro": P(
            "Manikya, called padmaraga in Sanskrit, is the gem of the Sun, and the classical texts set strict standards "
            "for its quality. *Jataka Parijata* asks for a ruby that is sujatya and amala, of good origin and free of "
            "flaws. *Brihat Samhita*, the 6th-century encyclopaedia of the astronomer Varahamihira, likens the finest "
            "padmaraga to the petal of a red lotus: a clear, glowing red, neither dull nor brownish. Ruby is a variety "
            "of corundum, the mineral that also gives neelam and pukhraj, and is hard enough to wear every day for a "
            "lifetime.",
            "माणिक्य, जिसे संस्कृत में पद्मराग कहते हैं, सूर्य का रत्न है, और शास्त्र इसकी गुणवत्ता के कड़े मानदण्ड रखते हैं। "
            "*जातक पारिजात* 'सुजात्य' और 'अमल' माणिक्य माँगता है, यानी उत्तम उत्पत्ति का और निर्दोष। छठी शताब्दी के खगोलविद् "
            "वराहमिहिर का विश्वकोश *बृहत् संहिता* श्रेष्ठ पद्मराग की तुलना लाल कमल की पंखुड़ी से करता है: साफ़, दमकता लाल, न फीका, "
            "न भूरा। माणिक कोरंडम की एक किस्म है, वही खनिज जिससे नीलम और पुखराज बनते हैं, और इतना कठोर है कि जीवन भर रोज़ "
            "पहना जा सके।"),
        "judge": P(
            "Colour decides most of a ruby's value. The ideal is a pure, saturated red with a slight bluish undertone, "
            "the shade the trade calls 'pigeon's blood'. Pinkish and brownish stones are genuine rubies too, but are "
            "priced lower. Viewed at arm's length, a good ruby appears bright and luminous throughout, while a weaker "
            "one darkens towards the centre. Small inclusions are normal in natural ruby; a large, flawless-looking "
            "ruby offered at a low price deserves closer scrutiny.",
            "माणिक की कीमत का बड़ा हिस्सा रंग तय करता है। आदर्श है शुद्ध, गहरा लाल जिसमें हल्की नीली आभा हो, जिसे व्यापारी "
            "'पिजन ब्लड' कहते हैं। गुलाबी या भूरेपन वाले माणिक भी असली होते हैं, पर उनकी कीमत कम होती है। रत्न को हाथ भर दूर "
            "रखकर देखें: अच्छा माणिक पूरा उजला और दमकता दिखता है, कमज़ोर माणिक बीच में गहरा पड़ जाता है। प्राकृतिक माणिक में "
            "छोटे अन्दरूनी निशान सामान्य हैं; कम दाम पर मिल रहा बड़ा, बिल्कुल बेदाग़ माणिक ध्यान से जाँचने योग्य है।"),
        "varieties": [
            (P("Burmese (Mogok)", "बर्मी (मोगोक)"),
             P("Deep red with a strong glow; the benchmark, often unheated", "दमकता गहरा लाल; बाज़ार का पैमाना, अक्सर बिना गर्म किया"),
             P("₹60,000 to ₹6,00,000 and more", "₹60,000 से ₹6,00,000 और अधिक")),
            (P("Mozambique", "मोज़ाम्बिक"),
             P("Today's main source; good red, usually heated", "आज का मुख्य स्रोत; अच्छा लाल, अधिकतर गर्म किया हुआ"),
             P("₹15,000 to ₹1,00,000", "₹15,000 से ₹1,00,000")),
            (P("Thai, Tanzanian, other African", "थाई, तंज़ानियाई, अन्य अफ़्रीकी"),
             P("Darker or brownish red; the everyday market", "गहरा या भूरापन लिए लाल; आम बाज़ार"),
             P("₹2,000 to ₹15,000", "₹2,000 से ₹15,000")),
        ],
        "fakes": P(
            "The most common misrepresentation is lead-glass-filled ruby: low-grade, fractured corundum filled with glass "
            "so that it looks clean and bright. It is often sold as 'natural manik', and the glass can be damaged by heat "
            "or even lemon juice. Synthetic ruby, red garnet and red spinel are also passed off as manik. The lab report should name "
            "the stone 'Natural Ruby' and state any treatment; the words 'lead glass filled' or 'composite ruby' mean "
            "you are not buying a ruby in the ordinary sense.",
            "सबसे आम गलतबयानी है लेड-ग्लास भरा माणिक: घटिया, दरारों वाला कोरंडम जिसे काँच में डुबोकर साफ़ और चमकीला बना दिया जाता है। "
            "इसे सस्ते में 'प्राकृतिक माणिक' कहकर बेचा जाता है, और इसका काँच गर्मी या नींबू के रस से भी खराब हो सकता है। कृत्रिम "
            "माणिक, लाल गार्नेट और लाल स्पिनेल भी माणिक बताकर बेचे जाते हैं। लैब रिपोर्ट में रत्न का नाम 'Natural Ruby' और हर "
            "उपचार लिखा होना चाहिए; 'lead glass filled' या 'composite ruby' लिखा हो तो समझिए आप सामान्य अर्थ में माणिक नहीं खरीद रहे।"),
    },
    "Moon": {
        "intro": P(
            "Mukta, the pearl, is the gem of the Moon and the only one of the nine that grows inside a living creature. "
            "Varahamihira devotes more verses of *Brihat Samhita* to pearls than to any other gem. The *Garuda Purana* "
            "classifies pearls into eight kinds by source, from Sri Lanka to Saurashtra, and states plainly that a "
            "pearl's price should rest on its shape, size and lustre, not on where it came from.",
            "मुक्ता, यानी मोती, चन्द्रमा का रत्न है और नवरत्नों में अकेला ऐसा जो किसी जीवित प्राणी के भीतर बनता है। वराहमिहिर ने "
            "*बृहत् संहिता* में मोतियों पर किसी भी रत्न से अधिक श्लोक लिखे हैं। *गरुड़ पुराण* स्रोत के अनुसार मोतियों की आठ जातियाँ "
            "बताता है, श्रीलंका से सौराष्ट्र तक, और स्पष्ट कहता है कि मोती की कीमत उसके आकार, नाप और चमक से तय हो, उत्पत्ति के "
            "स्थान से नहीं।"),
        "judge": P(
            "Lustre comes first: a good pearl shows a crisp reflection on its surface, like a soft mirror, while a poor "
            "one looks chalky. Then shape, with round the rarest, then surface, with fewer spots and dents being better, "
            "and then colour, where a clean white with a faint rosy or cream tone is the classic choice for Chandra. "
            "Almost every pearl sold today is cultured: a farmer places a small nucleus inside an oyster, which coats it "
            "with layers of nacre, the material that forms a pearl. Natural pearls formed without such help are rare and "
            "expensive, and only a laboratory with X-ray equipment can tell the two apart.",
            "सबसे पहले चमक (लस्टर): अच्छे मोती की सतह पर कोमल आईने जैसा साफ़ प्रतिबिम्ब दिखता है, घटिया मोती खड़िया जैसा लगता है। "
            "फिर आकार, जिसमें गोल सबसे दुर्लभ है; फिर सतह, जिसमें कम धब्बे और गड्ढे बेहतर; और फिर रंग, जहाँ हल्की गुलाबी या "
            "क्रीम आभा वाला साफ़ सफ़ेद चन्द्रमा के लिए पारम्परिक पसन्द है। आज बिकने वाले लगभग सभी मोती कल्चर्ड हैं: किसान सीप के "
            "भीतर एक छोटा केन्द्रक (न्यूक्लियस) रखता है, और सीप उस पर नैकर की परतें चढ़ाती है, वही पदार्थ जिससे मोती बनता है। बिना "
            "ऐसी सहायता के बने प्राकृतिक मोती दुर्लभ और महँगे हैं, और दोनों का अन्तर केवल एक्स-रे वाली लैब बता सकती है।"),
        "varieties": [
            (P("Basra (natural, Persian Gulf)", "बसरा (प्राकृतिक, फ़ारस की खाड़ी)"),
             P("The old natural pearl of Indian tradition; rare, often irregular", "भारतीय परम्परा का पुराना प्राकृतिक मोती; दुर्लभ, अक्सर बेडौल"),
             P("₹9,000 to ₹1,00,000", "₹9,000 से ₹1,00,000")),
            (P("South Sea (cultured)", "साउथ सी (कल्चर्ड)"),
             P("Large white or golden pearls from Australia and Indonesia; the popular choice", "ऑस्ट्रेलिया-इंडोनेशिया के बड़े सफ़ेद या सुनहरे मोती; सबसे प्रचलित"),
             P("₹800 to ₹5,000", "₹800 से ₹5,000")),
            (P("Freshwater (cultured, mostly China)", "मीठे पानी के (कल्चर्ड, अधिकतर चीन)"),
             P("Cheapest; often sold under grander names", "सबसे सस्ते; अक्सर बड़े नामों से बिकते"),
             P("₹50 to ₹500", "₹50 से ₹500")),
        ],
        "fakes": P(
            "The simplest imitations are glass or plastic beads coated to look like pearl. Rubbed gently against the "
            "edge of the teeth, a real pearl feels slightly gritty and an imitation feels smooth, though this only "
            "separates pearls from imitations. A more serious form of misrepresentation is selling cultured or "
            "freshwater pearls as 'Basra'. Dyed and bleached pearls are common too. The report should say 'Natural Pearl' or 'Cultured Pearl' "
            "in plain words, and mention any dye.",
            "सबसे सरल नकल है मोती जैसी परत चढ़े काँच या प्लास्टिक के मनके। दाँत के किनारे पर हल्के से रगड़ने पर असली मोती थोड़ा "
            "खुरदुरा और नकली चिकना लगता है, पर यह परीक्षण केवल मोती और नकल का अन्तर बताता है। अधिक गम्भीर गलतबयानी है कल्चर्ड "
            "या मीठे पानी के मोती को 'बसरा' कहकर बेचना। रंगे और ब्लीच किए मोती भी आम हैं। रिपोर्ट में साफ़ शब्दों में 'Natural "
            "Pearl' या 'Cultured Pearl' लिखा हो, और रंग (dye) हो तो उसका उल्लेख हो।"),
    },
    "Mars": {
        "intro": P(
            "Vidruma or pravala, red coral, is the gem of Mangal. Like the pearl it is organic: the skeleton of a tiny "
            "sea creature that grows in branches on the sea floor, which is why it is softer than the crystal gems and "
            "is usually cut as a smooth cabochon, triangle or capsule rather than faceted. The tradition prefers an "
            "even, sindoori red, without white patches, holes or cracks.",
            "विद्रुम या प्रवाल, यानी मूंगा, मंगल का रत्न है। मोती की तरह यह भी जैविक है: समुद्र तल पर शाखाओं में बढ़ने वाले एक "
            "छोटे समुद्री जीव का कंकाल। इसीलिए यह क्रिस्टल रत्नों से नरम है और इसे पहलूदार (फ़ैसेट) काटने की जगह चिकने कैबोशॉन, "
            "त्रिकोण या कैप्सूल आकार में तराशा जाता है। परम्परा एकसार सिन्दूरी लाल को पसन्द करती है, बिना सफ़ेद धब्बे, छेद या दरार के।"),
        "judge": P(
            "Look for an even colour across the whole stone, a good polish, and no white spots or pits on the surface. "
            "A few fine natural growth lines are normal and are actually a sign of real coral. Deeper red costs more; "
            "pale orange and pinkish coral cost less. Because coral is soft, check the edges for chips before you buy.",
            "पूरे रत्न में एकसार रंग, अच्छी पॉलिश, और सतह पर सफ़ेद धब्बे या गड्ढे न हों, यह देखें। कुछ महीन प्राकृतिक रेखाएँ "
            "सामान्य हैं और असली मूंगे की पहचान भी हैं। गहरा लाल महँगा, हल्का नारंगी या गुलाबी सस्ता होता है। मूंगा नरम है, "
            "इसलिए खरीदने से पहले किनारों पर टूट-फूट देख लें।"),
        "varieties": [
            (P("Italian (Mediterranean)", "इटालियन (भूमध्य सागर)"),
             P("Orange-red to red; the usual good astrological coral", "नारंगी-लाल से लाल; ज्योतिष के लिए आम अच्छा मूंगा"),
             P("₹1,000 to ₹6,000", "₹1,000 से ₹6,000")),
            (P("Japanese", "जापानी"),
             P("Deep 'oxblood' red; the costliest", "गहरा 'ऑक्सब्लड' लाल; सबसे महँगा"),
             P("₹5,000 to ₹15,000 and more", "₹5,000 से ₹15,000 और अधिक")),
            (P("Algerian, Tunisian", "अल्जीरियन, ट्यूनीशियन"),
             P("Mediterranean coral sold under these names", "इन नामों से बिकने वाला भूमध्य सागरीय मूंगा"),
             P("₹1,000 to ₹5,000", "₹1,000 से ₹5,000")),
        ],
        "fakes": P(
            "Dyed bamboo coral and dyed white coral are sold as red coral; a cotton bud with a little acetone often "
            "picks up the dye. 'Reconstituted' coral is coral powder pressed with resin, and it looks too even, like "
            "plastic. Glass and plastic imitations are lighter and warmer in the hand. The report should read 'Natural "
            "Coral' and say whether it is dyed.",
            "रंगा हुआ बाँस-मूंगा और रंगा सफ़ेद मूंगा लाल मूंगा बताकर बेचा जाता है; थोड़े एसिटोन वाली रुई अक्सर रंग उठा लेती है। "
            "'रीकॉन्स्टिट्यूटेड' मूंगा, मूंगे का चूरा रेज़िन के साथ दबाकर बनाया जाता है, और प्लास्टिक जैसा बहुत एकसार दिखता है। "
            "काँच और प्लास्टिक की नकल हाथ में हल्की और गरम लगती है। रिपोर्ट में 'Natural Coral' और रंगा है या नहीं, यह लिखा हो।"),
    },
    "Mercury": {
        "intro": P(
            "Marakata, the emerald, is the gem of Mercury (Budh). *Brihat Samhita* describes the best emeralds as green like a parrot's "
            "feather, young bamboo leaves or the shirisha flower, and the *Garuda Purana* says a pure emerald is worth more "
            "than a ruby of the same weight. Emerald is beryl coloured by chromium, and nature almost never grows it "
            "clean: the inclusions inside are so typical that gem dealers call them the 'jardin', the garden.",
            "मरकत, यानी पन्ना, बुध का रत्न है। *बृहत् संहिता* श्रेष्ठ पन्ने का रंग तोते के पंख, बाँस की कोमल पत्तियों या शिरीष के फूल "
            "जैसा बताती है, और *गरुड़ पुराण* कहता है कि शुद्ध पन्ना उतने ही वज़न के माणिक से अधिक मूल्यवान है। पन्ना क्रोमियम से रंगा "
            "बेरिल है, और प्रकृति इसे लगभग कभी साफ़ नहीं बनाती: इसके भीतर के निशान इतने आम हैं कि जौहरी उन्हें 'जार्डिन' यानी "
            "बगीचा कहते हैं।"),
        "judge": P(
            "Colour matters most: a lively, medium-dark green, pure or with a slight blue tint, is valued above both "
            "pale green and very dark green. Accept the garden inside, but not large cracks that reach the surface, "
            "because emerald is brittle and those cracks can open with a knock. Ask how much oil or resin has been used: "
            "'minor' is normal, 'significant' lowers the value a great deal.",
            "सबसे अधिक महत्व रंग का है: जीवन्त, मध्यम-गहरा हरा, शुद्ध या हल्के नीलेपन के साथ, हल्के हरे और बहुत गहरे हरे दोनों से "
            "बेहतर माना जाता है। भीतर का 'बगीचा' स्वीकार करें, पर सतह तक पहुँची बड़ी दरारें नहीं, क्योंकि पन्ना भंगुर है और ठोकर से "
            "दरार खुल सकती है। पूछें कि कितना तेल या रेज़िन भरा गया है: 'माइनर' सामान्य है, 'सिग्निफ़िकेंट' कीमत बहुत घटा देता है।"),
        "varieties": [
            (P("Colombian", "कोलम्बियाई"),
             P("Bright green with a blue tint; the world's benchmark", "नीलेपन लिए चमकीला हरा; दुनिया का पैमाना"),
             P("₹50,000 to ₹10,00,000", "₹50,000 से ₹10,00,000")),
            (P("Zambian", "ज़ाम्बियाई"),
             P("Deeper, bluish green; the best value for most buyers", "गहरा, नीलापन लिए हरा; अधिकतर खरीदारों के लिए सबसे उचित"),
             P("₹3,000 to ₹40,000", "₹3,000 से ₹40,000")),
            (P("Brazilian", "ब्राज़ीलियाई"),
             P("Lighter green; the budget end", "हल्का हरा; कम बजट वाला"),
             P("₹1,000 to ₹20,000", "₹1,000 से ₹20,000")),
        ],
        "fakes": P(
            "Glass, green quartz and synthetic emerald are the usual substitutes; synthetic emerald looks almost too "
            "clean and too evenly coloured. The quieter problem is heavy filling: cracked emeralds soaked in coloured "
            "oil or hardened resin so that they look greener and cleaner than they are. The report should say 'Natural "
            "Emerald' and give the degree of clarity enhancement, from 'none' through 'minor' and 'moderate' to "
            "'significant'.",
            "काँच, हरा क्वार्ट्ज़ और कृत्रिम पन्ना आम विकल्प हैं; कृत्रिम पन्ना ज़रूरत से ज़्यादा साफ़ और एकसार रंग का दिखता है। "
            "चुपचाप होने वाली समस्या है भारी भराव: दरारों वाले पन्ने रंगीन तेल या सख़्त रेज़िन में डुबोए जाते हैं ताकि वे असल से "
            "हरे और साफ़ दिखें। रिपोर्ट में 'Natural Emerald' और भराव (clarity enhancement) की मात्रा लिखी हो: none, minor, "
            "moderate या significant।"),
    },
    "Jupiter": {
        "intro": P(
            "Pushparaga, the pukhraj, is the gem of Jupiter (Guru), and it is the most asked-for stone in Indian homes. In the gem "
            "trade it is yellow sapphire: corundum coloured by iron. The word to hold on to is 'sapphire', because the "
            "market is full of yellow stones that are not sapphire at all, and the tradition's pushparaga is the "
            "corundum.",
            "पुष्पराग, यानी पुखराज, गुरु का रत्न है, और भारतीय घरों में सबसे अधिक माँगा जाने वाला रत्न। रत्न-व्यापार में इसे पीला "
            "नीलम (येलो सैफ़ायर) कहते हैं: लोहे से रंगा कोरंडम। याद रखने का शब्द है 'सैफ़ायर', क्योंकि बाज़ार ऐसे पीले पत्थरों से "
            "भरा है जो सैफ़ायर हैं ही नहीं, और परम्परा का पुष्पराग यही कोरंडम है।"),
        "judge": P(
            "A clear, bright yellow, the shade traders call 'canary' or 'lemon', is the classic pukhraj; deep golden "
            "stones are prized too. Avoid stones with a green or brown cast, and look straight down through the top: a "
            "good cut shows sparkle across the whole face, while a poor one shows a dull 'window' in the middle. Most "
            "yellow sapphire is heated to improve its colour, which is accepted when disclosed; 'unheated' stones cost "
            "much more and that word must appear on the report.",
            "साफ़, चमकीला पीला, जिसे व्यापारी 'कैनरी' या 'लेमन' कहते हैं, पारम्परिक पुखराज है; गहरे सुनहरे पुखराज भी मूल्यवान हैं। "
            "हरी या भूरी झलक वाले पत्थर से बचें, और ऊपर से सीधे भीतर देखें: अच्छी कटाई पूरे चेहरे पर चमक देती है, खराब कटाई बीच में "
            "एक फीकी 'खिड़की' छोड़ देती है। अधिकतर पुखराज रंग सुधारने के लिए गर्म किए जाते हैं, जो बताया जाए तो स्वीकार्य है; "
            "'अनहीटेड' पुखराज बहुत महँगा होता है और यह शब्द रिपोर्ट में लिखा होना चाहिए।"),
        "varieties": [
            (P("Ceylon (Sri Lanka)", "सीलोनी (श्रीलंका)"),
             P("Bright canary to golden; the most sought after", "चमकीला कैनरी से सुनहरा; सबसे अधिक माँग"),
             P("₹12,000 to ₹40,000; fine unheated stones far more", "₹12,000 से ₹40,000; उत्तम अनहीटेड इससे कहीं अधिक")),
            (P("Madagascar", "मेडागास्कर"),
             P("Light to medium yellow; good value", "हल्का से मध्यम पीला; कीमत के हिसाब से अच्छा"),
             P("₹5,000 to ₹20,000", "₹5,000 से ₹20,000")),
            (P("Bangkok (Thai trade)", "बैंकॉक (थाई व्यापार)"),
             P("Deeper golden-orange, almost always heated", "गहरा सुनहरा-नारंगी, लगभग हमेशा गर्म किया"),
             P("₹2,000 to ₹5,000", "₹2,000 से ₹5,000")),
        ],
        "fakes": P(
            "Yellow topaz and citrine (sunela) are the classic substitutes: pretty, cheap stones that are simply not "
            "sapphire. Glass and synthetic sapphire are common, and so is 'beryllium-diffused' sapphire, where pale "
            "stones are heated with beryllium to turn them a strong yellow or orange. The report should name the "
            "species 'Natural Corundum' and the variety 'Yellow Sapphire', and state 'heated', 'no indications of "
            "heating' or 'beryllium diffused'.",
            "पीला टोपाज़ और सुनैला (सिट्रीन) पारम्परिक विकल्प हैं: सुन्दर, सस्ते पत्थर जो सैफ़ायर हैं ही नहीं। काँच और कृत्रिम सैफ़ायर "
            "आम हैं, और 'बेरिलियम डिफ़्यूज़्ड' सैफ़ायर भी, जिसमें हल्के पत्थरों को बेरिलियम के साथ गर्म करके गहरा पीला या नारंगी बना "
            "दिया जाता है। रिपोर्ट में प्रजाति 'Natural Corundum', किस्म 'Yellow Sapphire', और 'heated', 'no indications of "
            "heating' या 'beryllium diffused' में से जो सही हो, लिखा हो।"),
    },
    "Venus": {
        "intro": P(
            "Vajra, the diamond, is the gem of Venus (Shukra). *Brihat Samhita* and the *Garuda Purana* both begin "
            "their chapters on gems with it; the *Garuda Purana* calls it the most brilliant of all stones and warns "
            "that a flawed diamond brings misfortune rather than fortune. Diamonds are worn far smaller than the other eight gems, both "
            "because of their price and because even a small, well-cut diamond is full of light.",
            "वज्र, यानी हीरा, शुक्र का रत्न है, और *बृहत् संहिता* तथा *गरुड़ पुराण* दोनों रत्नों के अध्याय इसी से शुरू करते हैं। "
            "*गरुड़ पुराण* इसे सबसे तेजस्वी रत्न कहता है और चेताता है कि दोषयुक्त हीरा सौभाग्य नहीं, दुर्भाग्य लाता है। हीरा बाकी आठ रत्नों से "
            "बहुत छोटा पहना जाता है, कीमत के कारण भी और इसलिए भी कि छोटा, अच्छा तराशा हीरा भी रोशनी से भरा होता है।"),
        "judge": P(
            "Diamonds are graded by the four Cs. Colour runs from D (completely colourless) down the alphabet as a yellow "
            "tint appears; G to J looks white to most eyes. Clarity runs from FL and IF (no inclusions) through VVS and "
            "VS to SI and I; a VS stone looks clean to the naked eye. Cut decides the sparkle, and is worth more than a "
            "little extra size. Carat is the weight. A natural diamond and a lab-grown diamond are the same material, so "
            "only the report can tell you which you are holding.",
            "हीरे को चार C से परखा जाता है। रंग (Colour) D (पूर्णतः रंगहीन) से शुरू होकर अक्षरों के साथ पीलापन बढ़ता जाता है; G से "
            "J तक अधिकतर आँखों को सफ़ेद लगता है। स्वच्छता (Clarity) FL और IF (कोई अन्दरूनी निशान नहीं) से VVS, VS होते हुए SI और "
            "I तक जाती है; VS हीरा नंगी आँख से साफ़ दिखता है। कटाई (Cut) चमक तय करती है और थोड़े बड़े आकार से अधिक मूल्यवान है। "
            "कैरेट वज़न है। प्राकृतिक और लैब में बना हीरा एक ही पदार्थ हैं, इसलिए कौन सा आपके हाथ में है, यह केवल रिपोर्ट बता सकती है।"),
        "varieties": [
            (P("Natural, around 1 carat", "प्राकृतिक, लगभग 1 कैरेट"),
             P("Price per carat rises steeply with size and grade", "आकार और ग्रेड के साथ प्रति कैरेट दाम तेज़ी से बढ़ता है"),
             P("₹80,000 to ₹6,00,000 per carat", "₹80,000 से ₹6,00,000 प्रति कैरेट")),
            (P("Natural, small (0.25 to 0.5 carat)", "प्राकृतिक, छोटे (0.25 से 0.5 कैरेट)"),
             P("The usual size for an astrological ring", "ज्योतिषीय अंगूठी का आम आकार"),
             P("₹30,000 to ₹1,00,000 per stone", "₹30,000 से ₹1,00,000 प्रति रत्न")),
            (P("Lab-grown (CVD, HPHT)", "लैब में बने (CVD, HPHT)"),
             P("Real diamond material made in a factory; must be declared", "कारखाने में बना असली हीरा-पदार्थ; बताना अनिवार्य"),
             P("₹20,000 to ₹1,20,000 per carat", "₹20,000 से ₹1,20,000 प्रति कैरेट")),
        ],
        "fakes": P(
            "Cubic zirconia and moissanite are the familiar look-alikes; a jeweller's diamond tester separates them in "
            "seconds. The real risk today is lab-grown diamond sold as natural, because it is chemically the same and "
            "costs a fraction of the price. Buy natural diamonds only with a report from an established diamond lab, and "
            "check that the report number is laser-inscribed on the girdle of the stone.",
            "क्यूबिक ज़िरकोनिया और मोइसानाइट जाने-पहचाने हमशक्ल हैं; जौहरी का डायमंड टेस्टर इन्हें कुछ ही सेकण्ड में पकड़ लेता है। आज "
            "असली जोखिम है लैब में बने हीरे को प्राकृतिक बताकर बेचना, क्योंकि रासायनिक रूप से वह वही है और कीमत में कहीं सस्ता। "
            "प्राकृतिक हीरा केवल किसी स्थापित डायमंड लैब की रिपोर्ट के साथ लें, और देखें कि रिपोर्ट नम्बर हीरे के किनारे (गर्डल) पर "
            "लेज़र से खुदा हो।"),
    },
    "Saturn": {
        "intro": P(
            "Indranila, the neelam, is the gem of Saturn (Shani), and no stone is approached with more caution in the "
            "tradition. *Jataka Parijata* "
            "asks specifically for a 'nirmala' neelam, a spotless one. Neelam is blue sapphire, corundum coloured by "
            "iron and titanium, and the custom of keeping a new neelam close for a few days before wearing it for good "
            "reflects the respect this stone commands.",
            "इन्द्रनील, यानी नीलम, शनि का रत्न है, और परम्परा में किसी रत्न के साथ इतनी सावधानी नहीं जुड़ी। *जातक पारिजात* विशेष रूप "
            "से 'निर्मल' नीलम माँगता है, यानी बेदाग़। नीलम ब्लू सैफ़ायर है, लोहे और टाइटेनियम से रंगा कोरंडम, और नए नीलम को पक्का "
            "पहनने से पहले कुछ दिन पास रखकर परखने का रिवाज़ इसी सम्मान से आया है जो यह रत्न पाता है।"),
        "judge": P(
            "The finest neelam is a velvety, medium blue that stays blue in lamplight, the 'cornflower' of the trade. "
            "'Royal blue' is deeper and also prized. Stones that look inky or nearly black indoors, or greyish, are "
            "worth much less. Look for even colour without strong stripes, and clarity good enough that nothing catches "
            "your eye at arm's length. As with all corundum, heating is common and acceptable if disclosed.",
            "सबसे उत्तम नीलम मखमली, मध्यम नीला होता है जो दीपक की रोशनी में भी नीला रहे, जिसे व्यापारी 'कॉर्नफ़्लावर' कहते हैं। "
            "'रॉयल ब्लू' गहरा होता है और वह भी मूल्यवान है। जो नीलम घर के अन्दर स्याही जैसा या लगभग काला, या धूसर दिखे, उसकी कीमत "
            "बहुत कम है। एकसार रंग देखें, तेज़ धारियों के बिना, और इतनी स्वच्छता कि हाथ भर दूर से कुछ खटके नहीं। सभी कोरंडम की "
            "तरह गर्म करना आम है और बताया जाए तो स्वीकार्य है।"),
        "varieties": [
            (P("Kashmir", "कश्मीरी"),
             P("Velvety cornflower blue; mines closed in the 1930s, extremely rare", "मखमली कॉर्नफ़्लावर नीला; खानें 1930 के दशक में बन्द, अत्यन्त दुर्लभ"),
             P("₹1,00,000 to several lakh", "₹1,00,000 से कई लाख")),
            (P("Burmese", "बर्मी"),
             P("Deep royal blue", "गहरा रॉयल ब्लू"),
             P("₹50,000 to ₹1,00,000 and more", "₹50,000 से ₹1,00,000 और अधिक")),
            (P("Ceylon (Sri Lanka)", "सीलोनी (श्रीलंका)"),
             P("Light to medium bright blue; the common good neelam", "हल्का से मध्यम चमकीला नीला; आम अच्छा नीलम"),
             P("₹15,000 to ₹70,000", "₹15,000 से ₹70,000")),
            (P("Bangkok, African, Australian", "बैंकॉक, अफ़्रीकी, ऑस्ट्रेलियाई"),
             P("Dark, inky blue; the budget end", "गहरा, स्याही जैसा नीला; कम बजट वाला"),
             P("₹2,000 to ₹10,000", "₹2,000 से ₹10,000")),
        ],
        "fakes": P(
            "Glass, synthetic sapphire and glass-filled sapphire are common, and so are tanzanite, iolite, blue spinel "
            "and kyanite sold as 'neelam'. Some stones are 'diffused': only the surface skin has been coloured blue, and "
            "a re-polish leaves them pale. The report should say 'Natural Corundum, Blue Sapphire' and name any "
            "treatment, including 'heated' or 'diffusion'.",
            "काँच, कृत्रिम सैफ़ायर और काँच भरा सैफ़ायर आम हैं, और तंज़ानाइट, आयोलाइट, नीला स्पिनेल और कायनाइट भी 'नीलम' बताकर बेचे "
            "जाते हैं। कुछ नीलम 'डिफ़्यूज़्ड' होते हैं: केवल ऊपरी परत नीली रंगी होती है, और दोबारा घिसने पर वे फीके पड़ जाते हैं। "
            "रिपोर्ट में 'Natural Corundum, Blue Sapphire' और हर उपचार, 'heated' या 'diffusion' सहित, लिखा हो।"),
    },
    "Rahu": {
        "intro": P(
            "Gomeda, the hessonite garnet, is the gem of Rahu. The tradition likes the colour of 'gomutra', a clear honey to "
            "cognac brown, and that is exactly the colour of the finest Ceylon hessonite. It is one of the more "
            "affordable of the nine, and for the same reason one of the most often imitated.",
            "गोमेद, यानी हेसोनाइट गार्नेट, राहु का रत्न है। परम्परा में 'गोमूत्र' जैसा रंग, साफ़ शहद से कॉन्यैक जैसा भूरा, उत्तम माना "
            "गया है, और ठीक यही रंग सबसे अच्छे सीलोनी गोमेद का होता है। यह नवरत्नों में सस्ते रत्नों में से है, और इसीलिए सबसे अधिक "
            "नकल किए जाने वालों में भी।"),
        "judge": P(
            "Look for a clean honey or cinnamon colour without muddy brown or black patches. Under a jeweller's loupe, "
            "real hessonite shows a swirly, 'treacle' or 'whisky in water' look inside, and that swirl is a sign of a "
            "genuine stone, not a defect. Very dark, reddish-brown stones are cheaper.",
            "मटमैले भूरे या काले धब्बों के बिना साफ़ शहद या दालचीनी जैसा रंग देखें। जौहरी के लेंस से देखने पर असली गोमेद के भीतर "
            "लहरदार, 'शीरे' या 'पानी में घुली व्हिस्की' जैसा रूप दिखता है, और यह लहर असली होने की पहचान है, दोष नहीं। बहुत गहरे, "
            "लाल-भूरे गोमेद सस्ते होते हैं।"),
        "varieties": [
            (P("Ceylon (Sri Lanka)", "सीलोनी (श्रीलंका)"),
             P("Honey to cognac, clean; the preferred gomed", "शहद से कॉन्यैक जैसा, साफ़; पसन्दीदा गोमेद"),
             P("₹1,200 to ₹5,000", "₹1,200 से ₹5,000")),
            (P("African", "अफ़्रीकी"),
             P("Darker, reddish brown", "गहरा, लाल-भूरा"),
             P("₹300 to ₹2,000", "₹300 से ₹2,000")),
        ],
        "fakes": P(
            "Brown glass and synthetic cubic zirconia in gomed colours are sold widely and cheaply. A real hessonite is "
            "a garnet, so the report should read 'Natural Garnet, Hessonite (Grossular)'.",
            "गोमेद के रंग का भूरा काँच और कृत्रिम क्यूबिक ज़िरकोनिया बहुत सस्ते में खूब बिकते हैं। असली गोमेद गार्नेट है, इसलिए रिपोर्ट "
            "में 'Natural Garnet, Hessonite (Grossular)' लिखा होना चाहिए।"),
    },
    "Ketu": {
        "intro": P(
            "Vaidurya, the lehsunia or cat's eye, is the gem of Ketu, and the *Garuda Purana* gives it a chapter of its "
            "own. Its defining feature is a single bright line of light, the 'eye', that glides across the dome of the stone as you turn it, "
            "made by countless fine needles lying parallel inside. Only one mineral gives the true lehsunia: "
            "chrysoberyl.",
            "वैदूर्य, यानी लहसुनिया, केतु का रत्न है, और *गरुड़ पुराण* इसे एक पूरा अध्याय देता है। इसकी पहचान है रोशनी की एक चमकीली "
            "धारी, 'आँख', जो रत्न घुमाने पर उसके गुम्बद पर फिसलती है, और जो भीतर समानान्तर पड़ी असंख्य महीन सुइयों से बनती है। "
            "असली लहसुनिया केवल एक खनिज से बनता है: क्राइसोबेरिल।"),
        "judge": P(
            "Judge the eye first: it should be sharp, narrow and straight, run right across the middle of the stone, "
            "and open and close as you turn it under a single light. Lit from one side, the best stones show a 'milk and "
            "honey' effect, one half milky and the other half golden. Honey, greenish-yellow and grey-green body colours "
            "are all traditional; the sharpness of the eye matters more than the colour.",
            "पहले आँख परखें: वह तीखी, पतली और सीधी हो, रत्न के ठीक बीच से गुज़रे, और एक रोशनी के नीचे घुमाने पर खुले और बन्द हो। "
            "एक ओर से रोशनी डालने पर सबसे अच्छे लहसुनिया 'दूध-शहद' का रूप दिखाते हैं, आधा भाग दूधिया और आधा सुनहरा। शहद, "
            "हरापन लिए पीला और धूसर-हरा, सभी रंग पारम्परिक हैं; रंग से अधिक महत्व आँख के तीखेपन का है।"),
        "varieties": [
            (P("Ceylon (Sri Lanka)", "सीलोनी (श्रीलंका)"),
             P("Honey to greenish, sharp eye; the costliest", "शहद से हरापन लिए, तीखी आँख; सबसे महँगा"),
             P("₹1,800 to ₹25,000 and more", "₹1,800 से ₹25,000 और अधिक")),
            (P("Indian (Odisha, Kerala)", "भारतीय (ओडिशा, केरल)"),
             P("Good stones at lower prices, often greyish", "कम कीमत में अच्छे, अक्सर धूसर रंग"),
             P("₹500 to ₹3,000", "₹500 से ₹3,000")),
        ],
        "fakes": P(
            "Fibre-optic glass makes a convincing fake, with a striking eye and often a honeycomb pattern visible from "
            "the side. Quartz cat's eye is real quartz but not chrysoberyl, and it is much cheaper. The report should "
            "read 'Natural Chrysoberyl, Cat's Eye'.",
            "फ़ाइबर-ऑप्टिक काँच विश्वसनीय नकल बनाता है, आकर्षक आँख के साथ, और बगल से देखने पर अक्सर मधुमक्खी के छत्ते जैसा पैटर्न "
            "दिखता है। क्वार्ट्ज़ कैट्स आई असली क्वार्ट्ज़ है पर क्राइसोबेरिल नहीं, और बहुत सस्ता है। रिपोर्ट में 'Natural "
            "Chrysoberyl, Cat's Eye' लिखा होना चाहिए।"),
    },
}

# ---------------------------------------------------------------- the guide's general sections
QUALITY = P(
    "Every text that discusses gems asks first for quality. *Jataka Parijata* wants each planet's gem 'flawless'. "
    "*Brihat Samhita* and the *Garuda Purana* spend their chapters on how to examine colour, clarity, lustre and flaws, and "
    "say the examination needs someone learned in the subject. What none of them asks for is size. A smaller stone of "
    "good colour and clarity is, by the books' own standard, a better ratna than a large, dull or cracked one.",
    "रत्नों की चर्चा करने वाला हर ग्रन्थ सबसे पहले गुणवत्ता माँगता है। *जातक पारिजात* हर ग्रह का रत्न 'निर्दोष' चाहता है। "
    "*बृहत् संहिता* और *गरुड़ पुराण* अपने अध्याय यह समझाने में लगाते हैं कि रंग, स्वच्छता, चमक और दोषों को कैसे परखा जाए, और कहते हैं कि "
    "यह परख किसी जानकार से करानी चाहिए। उनमें से कोई भी आकार नहीं माँगता। अच्छे रंग और स्वच्छता वाला छोटा रत्न, शास्त्रों की "
    "अपनी कसौटी पर, बड़े, फीके या दरार वाले रत्न से बेहतर रत्न है।")

SIZE = P(
    "There is no rule in the texts linking a stone's weight to the wearer's body weight. The books weigh gems only "
    "to price them. The popular formula of one ratti for every ten or twelve kilos is a market custom. In practice, "
    "size comes down to three things: your budget, how the ring looks on your hand, and fashion. What the tradition "
    "does insist on is that the stone touch the skin, so ask the jeweller for an open-back setting.",
    "ग्रन्थों में ऐसा कोई नियम नहीं जो रत्न के वज़न को पहनने वाले के शरीर के वज़न से जोड़े। शास्त्र रत्न को केवल उसका मूल्य तय करने के "
    "लिए तौलते हैं। हर दस-बारह किलो पर एक रत्ती का प्रचलित सूत्र बाज़ार की परम्परा है। व्यवहार में आकार तीन बातों पर आता है: आपका "
    "बजट, अंगूठी हाथ पर कैसी लगती है, और फ़ैशन। परम्परा जिस बात पर ज़ोर देती है वह है कि रत्न त्वचा को छुए, इसलिए जौहरी से नीचे "
    "से खुली (ओपन-बैक) जड़ाई माँगें।")

RATTI = P(
    "Shops in India still quote weight in ratti. The 'pakki' ratti used for gems is 0.91 carat (182 mg); one carat is "
    "200 mg. Some sellers quote the lighter 'kachchi' ratti, about 0.61 carat, which makes a stone sound heavier than "
    "it is, so always ask for the weight in carats, as printed on the lab report.",
    "भारत में दुकानें अब भी वज़न रत्ती में बताती हैं। रत्नों की 'पक्की' रत्ती 0.91 कैरेट (182 मिलीग्राम) है; एक कैरेट 200 "
    "मिलीग्राम है। कुछ विक्रेता हल्की 'कच्ची' रत्ती, लगभग 0.61 कैरेट, बताते हैं जिससे रत्न असल से भारी लगता है, इसलिए वज़न हमेशा "
    "कैरेट में पूछें, जैसा लैब रिपोर्ट में छपा है।")

# The sample report and its explanation. The sample is our own drawing of a typical layout, not a real lab's report.
CERT_NOTE = P(
    "Below is a sample drawn by us to show what a typical Indian lab report contains; it is not a report from any real "
    "laboratory. Some labs print less than this, some more. Whatever the design, the lines explained underneath are "
    "the ones to read.",
    "नीचे हमारा बनाया एक नमूना है जो दिखाता है कि भारत की एक सामान्य लैब रिपोर्ट में क्या होता है; यह किसी असली लैब की रिपोर्ट "
    "नहीं। कुछ लैब इससे कम छापती हैं, कुछ अधिक। डिज़ाइन जो भी हो, नीचे समझाई गई पंक्तियाँ ही पढ़ने लायक हैं।")

# (field label, value shown on the sample, explanation). Explanations are full paragraphs.
CERT_FIELDS = [
    (P("Report number and date", "रिपोर्ट नम्बर और तारीख"), "SGL-2612-0451 · 19-12-2026",
     P("Every genuine report has a unique number. Type it yourself on the lab's own website, never through a link or QR "
       "code the seller gives you, and check that the result shows the same weight, measurements and photo as the stone "
       "in your hand. An old date is fine; stones do not change, though treatments discovered later may.",
       "हर असली रिपोर्ट का एक अलग नम्बर होता है। इसे विक्रेता के दिए लिंक या QR से नहीं, स्वयं लैब की अपनी वेबसाइट पर डालें, और "
       "देखें कि परिणाम में वही वज़न, नाप और फ़ोटो दिखे जो आपके हाथ के रत्न का है। पुरानी तारीख में कोई समस्या नहीं; रत्न नहीं "
       "बदलता।")),
    (P("Weight", "वज़न"), "5.12 ct",
     P("Always in carats (1 carat = 200 mg, about 1.1 pakki ratti), usually to two decimals. Ask the shop to weigh the "
       "stone on its scale in front of you; it should match to the second decimal. A mismatch usually means the report "
       "belongs to a different stone.",
       "हमेशा कैरेट में (1 कैरेट = 200 मिलीग्राम, लगभग 1.1 पक्की रत्ती), प्रायः दशमलव के दो अंकों तक। दुकान पर अपने सामने "
       "तौलवाएँ; दूसरे दशमलव तक मिलना चाहिए। अन्तर का अर्थ प्रायः यह है कि रिपोर्ट किसी दूसरे रत्न की है।")),
    (P("Mounted or unmounted", "जड़ा हुआ या खुला"), "Unmounted",
     P("A loose (unmounted) stone can be tested fully. A stone already set in a ring cannot be weighed exactly and some "
       "tests are limited, so get the report before the stone goes into the ring.",
       "खुले रत्न की पूरी जाँच हो सकती है। अंगूठी में जड़े रत्न का ठीक वज़न नहीं हो पाता और कुछ जाँचें सीमित रहती हैं, इसलिए "
       "रिपोर्ट अंगूठी बनवाने से पहले लें।")),
    (P("Shape and cut", "आकार और कटाई"), "Oval, mixed cut",
     P("Shape is the outline: oval, cushion, round, pear, octagon (emerald cut), heart, marquise or trillion. Cut is how "
       "the facets are arranged: brilliant (many triangular facets, most sparkle), step (long rectangular facets, shows "
       "colour and clarity plainly), mixed (brilliant top, step bottom; most common for coloured gems), or cabochon "
       "(smooth dome, no facets). Cabochon is normal for coral, pearl and cat's eye. For ruby, neelam and pukhraj a "
       "cabochon usually means the material was not clear enough to facet, and it costs less. Avoid stones cut very "
       "shallow (a dull 'window' in the centre) or very deep (a heavy belly that adds weight you pay for but cannot see), "
       "and check the edge (girdle) for chips.",
       "आकार यानी बाहरी रूप: अण्डाकार (ओवल), कुशन, गोल, नाशपाती (पियर), अष्टकोण (एमरल्ड कट), दिल, मार्क्वीज़ या त्रिकोण। "
       "कटाई यानी पहलुओं की बनावट: ब्रिलियंट (बहुत से त्रिकोणीय पहलू, सबसे अधिक चमक), स्टेप (लम्बे आयताकार पहलू, रंग और "
       "स्वच्छता साफ़ दिखती है), मिक्स्ड (ऊपर ब्रिलियंट, नीचे स्टेप; रंगीन रत्नों में सबसे आम), या कैबोशॉन (चिकना गुम्बद, बिना "
       "पहलू)। मूंगा, मोती और लहसुनिया के लिए कैबोशॉन सामान्य है। माणिक, नीलम और पुखराज में कैबोशॉन का अर्थ प्रायः यह है कि "
       "पत्थर इतना साफ़ नहीं था कि पहलू काटे जाएँ, और वह सस्ता होता है। बहुत उथली कटाई (बीच में फीकी 'खिड़की') या बहुत गहरी "
       "कटाई (नीचे भारी पेट, जिसका वज़न आप चुकाते हैं पर दिखता नहीं) से बचें, और किनारे (गर्डल) पर टूट-फूट देखें।")),
    (P("Dimensions", "नाप"), "11.02 × 8.95 × 5.61 mm",
     P("Length × width × depth. Two stones of the same weight can look very different in size; the dimensions pin down "
       "your stone and let you check it with a simple gauge.",
       "लम्बाई × चौड़ाई × गहराई। एक ही वज़न के दो रत्न आकार में बहुत अलग दिख सकते हैं; नाप आपके रत्न को पक्का पहचानता है और "
       "साधारण गेज से जाँचा जा सकता है।")),
    (P("Colour", "रंग"), "Yellow",
     P("A plain description, not a grade. Words like 'vivid', 'canary' or 'royal blue' usually come from the seller, "
       "not from the lab.",
       "सादा वर्णन, ग्रेड नहीं। 'विविड', 'कैनरी' या 'रॉयल ब्लू' जैसे शब्द प्रायः विक्रेता के होते हैं, लैब के नहीं।")),
    (P("Identification", "पहचान"), "NATURAL CORUNDUM · Yellow Sapphire",
     P("The most important result. It names the species (the mineral: corundum, beryl, chrysoberyl, garnet, diamond) "
       "and the variety (the trade name: ruby, emerald, yellow sapphire). The word 'natural' must be there. "
       "'Synthetic', 'laboratory-grown', 'imitation', 'glass' or 'composite' here means it is not the natural gem.",
       "सबसे ज़रूरी परिणाम। इसमें प्रजाति (खनिज: कोरंडम, बेरिल, क्राइसोबेरिल, गार्नेट, हीरा) और किस्म (व्यापारिक नाम: माणिक, "
       "पन्ना, पीला सैफ़ायर) लिखी होती है। 'Natural' शब्द अवश्य होना चाहिए। यहाँ 'Synthetic', 'Laboratory-grown', "
       "'Imitation', 'Glass' या 'Composite' लिखा हो तो रत्न प्राकृतिक नहीं।")),
    (P("Tests performed: RI and SG", "जाँचें: RI और SG"), "RI 1.762 – 1.770 · SG 4.00",
     P("Refractive index (how much the stone bends light) and specific gravity (how heavy it is for its size) identify "
       "the mineral. They are not quality grades: a higher number does not mean a better or costlier stone. What matters "
       "is that the numbers fit the gem you are buying, as in the table below. Note that a synthetic gem has the same RI "
       "and SG as the natural one, which is why the microscope and instruments listed alongside (UV, spectroscopy, "
       "EDXRF) are needed to call a stone natural.",
       "अपवर्तनांक (रत्न रोशनी को कितना मोड़ता है) और आपेक्षिक घनत्व (अपने आकार के हिसाब से कितना भारी है) से खनिज पहचाना जाता "
       "है। ये गुणवत्ता के ग्रेड नहीं: बड़ी संख्या का अर्थ बेहतर या महँगा रत्न नहीं। देखने की बात यह है कि संख्याएँ उसी रत्न से "
       "मेल खाएँ जो आप खरीद रहे हैं, जैसा नीचे की सारणी में है। ध्यान रहे, कृत्रिम रत्न का RI और SG प्राकृतिक जैसा ही होता है, "
       "इसीलिए प्राकृतिक कहने के लिए माइक्रोस्कोप और साथ लिखी जाँचें (UV, स्पेक्ट्रोस्कोपी, EDXRF) ज़रूरी हैं।")),
    (P("Magnification", "आवर्धन (माइक्रोस्कोप)"), "Natural inclusions: silk, fingerprints",
     P("What the gemmologist saw under the microscope. Expected in natural stones: fine needles called 'silk' in ruby "
       "and sapphire, healed cracks that look like fingerprints, tiny included crystals, the 'jardin' in emerald, "
       "parallel needles in cat's eye, growth lines in coral. Warning signs: round or flattened gas bubbles (glass or "
       "glass filling), curved colour bands (flame-fusion synthetic), wispy flux residue (flux-grown synthetic), a "
       "coloured 'flash' inside cracks (glass or resin filling), and dye concentrated in cracks.",
       "माइक्रोस्कोप में रत्नविद् ने क्या देखा। प्राकृतिक रत्नों में अपेक्षित: माणिक-नीलम में 'सिल्क' कहलाने वाली महीन सुइयाँ, "
       "उँगलियों के निशान जैसी भरी हुई दरारें, छोटे अन्दरूनी क्रिस्टल, पन्ने का 'जार्डिन', लहसुनिया की समानान्तर सुइयाँ, मूंगे की "
       "बढ़त-रेखाएँ। खतरे के संकेत: गोल या चपटे गैस के बुलबुले (काँच या काँच भराई), घुमावदार रंग-पट्टियाँ (फ़्लेम-फ़्यूज़न "
       "कृत्रिम), धुएँ जैसे फ़्लक्स अवशेष (फ़्लक्स से बना कृत्रिम), दरारों के भीतर रंगीन 'चमक' (काँच या रेज़िन भराई), और दरारों "
       "में जमा रंग।")),
    (P("Comments: treatment", "टिप्पणी: उपचार"), "Indications of heating",
     P("This line decides the value. See the treatment ladder below: 'no indications of heating' is the most valuable, "
       "'heated' is normal and accepted, and diffusion or glass filling cut the value drastically.",
       "यह पंक्ति मूल्य तय करती है। नीचे उपचार की सीढ़ी देखें: 'no indications of heating' सबसे मूल्यवान, 'heated' सामान्य और "
       "स्वीकार्य, और डिफ़्यूज़न या काँच भराई मूल्य को बहुत घटा देते हैं।")),
    (P("Origin", "उत्पत्ति"), "Not requested",
     P("Given only when the buyer pays for an origin opinion, and only by labs with the reference collections to judge "
       "it. If a seller says 'Ceylon' or 'Burma' and the report is silent, that is the seller's claim alone.",
       "केवल तब दी जाती है जब खरीदार उत्पत्ति की राय के लिए भुगतान करे, और केवल उन लैबों द्वारा जिनके पास तुलना का संग्रह हो। "
       "विक्रेता 'सीलोनी' या 'बर्मी' कहे और रिपोर्ट चुप हो, तो यह केवल विक्रेता का दावा है।")),
    (P("Photo, QR, hologram and signature", "फ़ोटो, QR, होलोग्राम और हस्ताक्षर"), "",
     P("The photo should match your stone. The QR code should open a page on the lab's own website address. Many labs "
       "add a numbered hologram sticker and an embossed seal; they help, but can be copied, so never rely on them alone. "
       "The report should be signed by a named gemmologist with a qualification such as FGA, GG or DGA.",
       "फ़ोटो आपके रत्न से मिलनी चाहिए। QR कोड लैब की अपनी वेबसाइट के पते पर पेज खोले। कई लैब नम्बर वाला होलोग्राम स्टिकर और "
       "उभरी मुहर लगाती हैं; ये सहायक हैं पर नकल हो सकती है, इसलिए केवल इन पर भरोसा न करें। रिपोर्ट पर किसी नामित रत्नविद् के "
       "हस्ताक्षर हों, FGA, GG या DGA जैसी योग्यता के साथ।")),
]

# Typical identification values (standard gemmological references). Synthetics share the natural values.
RI_SG = [
    (P("Ruby, neelam, pukhraj (corundum)", "माणिक, नीलम, पुखराज (कोरंडम)"), "1.762 – 1.770", "3.99 – 4.01"),
    (P("Emerald (beryl)", "पन्ना (बेरिल)"), "1.565 – 1.590", "2.67 – 2.78"),
    (P("Cat's eye (chrysoberyl)", "लहसुनिया (क्राइसोबेरिल)"), "1.746 – 1.755", "3.71 – 3.75"),
    (P("Gomed (hessonite garnet)", "गोमेद (हेसोनाइट गार्नेट)"), "1.73 – 1.75", "3.57 – 3.73"),
    (P("Diamond", "हीरा"), "2.417", "3.52"),
    (P("Pearl", "मोती"), "1.53 – 1.69", "2.60 – 2.85"),
    (P("Red coral", "मूंगा"), "1.48 – 1.66", "2.60 – 2.70"),
    (P("Yellow topaz (sold as pukhraj)", "पीला टोपाज़ (पुखराज बताकर)"), "1.61 – 1.64", "3.49 – 3.57"),
    (P("Citrine, quartz (sold as pukhraj, lehsunia)", "सुनैला, क्वार्ट्ज़ (पुखराज, लहसुनिया बताकर)"), "1.544 – 1.553", "2.65"),
    (P("Glass (any colour)", "काँच (किसी भी रंग का)"), P("1.48 – 1.70, varies", "1.48 – 1.70, बदलता है"),
     P("2.3 – 4.5, varies", "2.3 – 4.5, बदलता है")),
]

# Value of the common treatments, most valuable first (corundum; emerald has its own scale).
TREAT_LADDER = [
    P("No indications of heating (unheated): the rarest and most valuable.",
      "No indications of heating (बिना गर्म किया): सबसे दुर्लभ और सबसे मूल्यवान।"),
    P("Heated: the normal state of most ruby and sapphire on the market. Accepted worldwide when disclosed; priced "
      "below unheated.",
      "Heated (गर्म किया): बाज़ार के अधिकतर माणिक-नीलम-पुखराज की सामान्य स्थिति। बताया जाए तो दुनिया भर में स्वीकार्य; "
      "बिना गर्म किए से कम दाम।"),
    P("Heated with residue (flux-healed fissures): cracks partly sealed during heating; priced lower again.",
      "Heated with residue: गर्म करते समय दरारें आंशिक रूप से भरी गईं; दाम और कम।"),
    P("Diffusion (beryllium or titanium): colour added by heating with chemicals, sometimes only in a surface layer; "
      "worth a small fraction of a natural-colour stone.",
      "Diffusion (बेरिलियम या टाइटेनियम): रसायनों के साथ गर्म करके रंग डाला गया, कभी केवल ऊपरी परत में; प्राकृतिक रंग वाले "
      "रत्न के मूल्य का छोटा-सा अंश।"),
    P("Lead-glass filled, also called 'composite': low-grade, fractured corundum filled with glass. It is not a "
      "synthetic, but it is not a fine natural ruby either: it is worth a tiny fraction of one, can be damaged by heat "
      "and household chemicals, and cannot meet the texts' demand for a flawless gem.",
      "Lead-glass filled, जिसे 'composite' भी कहते हैं: घटिया, दरारों वाला कोरंडम जिसमें काँच भरा गया। यह कृत्रिम नहीं, पर "
      "उत्तम प्राकृतिक माणिक भी नहीं: इसका मूल्य उसका अत्यन्त छोटा अंश है, गर्मी और घरेलू रसायनों से खराब हो सकता है, और "
      "शास्त्रों की निर्दोष रत्न की शर्त पूरी नहीं करता।"),
]
TREAT_EMERALD = P(
    "Emerald is graded separately by the amount of oil or resin in its fissures: none, minor, moderate, significant. "
    "None and minor hold their value; significant lowers it sharply.",
    "पन्ने को उसकी दरारों में भरे तेल या रेज़िन की मात्रा से अलग परखा जाता है: none, minor, moderate, significant। None "
    "और minor का मूल्य बना रहता है; significant उसे तेज़ी से घटाता है।")

REPORT_GENUINE = [
    P("Verify online yourself: type the lab's address in your browser and enter the report number. The weight, "
      "dimensions and photo must match.",
      "स्वयं ऑनलाइन जाँचें: लैब का पता अपने ब्राउज़र में टाइप करें और रिपोर्ट नम्बर डालें। वज़न, नाप और फ़ोटो मिलने चाहिए।"),
    P("Check that the report is for this stone: some sellers reuse one report for several similar stones. Weigh and "
      "measure the stone in front of you.",
      "देखें कि रिपोर्ट इसी रत्न की है: कुछ विक्रेता मिलते-जुलते कई रत्नों के लिए एक ही रिपोर्ट चलाते हैं। रत्न को अपने सामने "
      "तौलें और नापें।"),
    P("Look at the paper: an embossed seal, a numbered hologram, a named and qualified gemmologist's signature, the "
      "lab's address and phone, and terms printed on the back. Missing details are a warning; present details are not "
      "proof on their own.",
      "कागज़ देखें: उभरी मुहर, नम्बर वाला होलोग्राम, नामित और योग्य रत्नविद् के हस्ताक्षर, लैब का पता और फ़ोन, और पीछे छपी शर्तें। "
      "इनका न होना चेतावनी है; इनका होना अपने-आप में प्रमाण नहीं।"),
    P("If in doubt, call the lab with the number, or have the stone re-tested. A seller confident in the stone will not "
      "object.",
      "संदेह हो तो नम्बर लेकर लैब को फ़ोन करें, या रत्न की दोबारा जाँच कराएँ। जिस विक्रेता को अपने रत्न पर भरोसा है, उसे आपत्ति "
      "नहीं होगी।"),
]

OTHER_LABS = P(
    "India has many gem labs besides the four named above, and a report from another lab is not automatically "
    "worthless. Check four things. Is the lab independent of the seller, or is it the seller's own 'certificate'? Is "
    "it accredited: in India, testing labs are accredited by NABL to the ISO/IEC 17025 standard, and you can ask for "
    "the accreditation number and confirm that gem testing is in its scope. Can its reports be verified online on its "
    "own website? Does it name a qualified gemmologist and a physical address? If the answers are unclear, have the "
    "stone re-tested at a recognised lab before you pay in full; GIA in India, for example, lists coloured stone "
    "reports from about ₹5,400 per stone in its 2026 fee schedule.",
    "भारत में ऊपर बताई चार लैबों के अलावा भी बहुत सी रत्न-लैब हैं, और किसी दूसरी लैब की रिपोर्ट अपने-आप बेकार नहीं। चार बातें "
    "जाँचें। क्या लैब विक्रेता से स्वतंत्र है, या यह विक्रेता का अपना 'सर्टिफ़िकेट' है? क्या वह मान्यता प्राप्त है: भारत में जाँच "
    "प्रयोगशालाओं को NABL, ISO/IEC 17025 मानक पर मान्यता देता है, और आप मान्यता नम्बर माँगकर देख सकते हैं कि रत्न-परीक्षण "
    "उसके दायरे में है। क्या उसकी रिपोर्ट उसकी अपनी वेबसाइट पर ऑनलाइन जाँची जा सकती है? क्या उसमें योग्य रत्नविद् का नाम और "
    "भौतिक पता है? उत्तर स्पष्ट न हों तो पूरा भुगतान करने से पहले किसी मान्य लैब में दोबारा जाँच कराएँ; उदाहरण के लिए GIA "
    "भारत में अपनी 2026 की शुल्क-सूची में रंगीन रत्न की रिपोर्ट लगभग ₹5,400 प्रति रत्न से बताता है।")

WEAR = [
    P("Choose the day. The dates shown with each stone follow the usual rule: the planet's own weekday, in Shukla "
      "paksha (the waxing fortnight), avoiding the Rikta tithis (the 'empty' lunar days: Chaturthi, Navami and "
      "Chaturdashi), Amavasya and eclipse days, and best when the Moon is in one of the planet's own nakshatras (lunar "
      "mansions). The time given is the first hora (planetary hour) after sunrise, which on the planet's own day "
      "belongs to that planet.",
      "दिन चुनें। हर रत्न के साथ दी गई तारीखें प्रचलित नियम से निकाली गई हैं: ग्रह का अपना वार, शुक्ल पक्ष, रिक्ता तिथियाँ "
      "(चतुर्थी, नवमी, चतुर्दशी), अमावस्या और ग्रहण के दिन छोड़कर, और सबसे अच्छा तब जब चन्द्रमा ग्रह के अपने नक्षत्र में हो। "
      "दिया गया समय सूर्योदय के बाद की पहली होरा है, जो ग्रह के अपने वार को उसी ग्रह की होती है।"),
    P("The basic puja at home: bathe, wash the ring in raw milk or panchamrit and then Gangajal, place it on a clean "
      "cloth before your deity, offer a flower, incense and a lamp, and chant the planet's mantra 108 times with a "
      "mala. Then wear it on the given finger, and give the planet's daan (charitable offering) the same day.",
      "घर पर सामान्य पूजा: स्नान करें, अंगूठी को कच्चे दूध या पंचामृत और फिर गंगाजल से धोएँ, अपने इष्ट के सामने साफ़ वस्त्र पर "
      "रखें, पुष्प, धूप और दीप अर्पित करें, और माला से ग्रह का मंत्र 108 बार जपें। फिर बताई उंगली में पहनें और उसी दिन ग्रह का "
      "दान दें।"),
    P("For the full Vedic procedure, with the correct pronunciation of the mantras and the complete japa, invite a "
      "learned pandit. Mantras depend on correct uchcharan, and that is a pandit's craft.",
      "पूर्ण वैदिक विधि के लिए, मंत्रों के शुद्ध उच्चारण और पूरे जप के साथ, किसी विद्वान पण्डित को बुलाएँ। मंत्र शुद्ध उच्चारण पर "
      "निर्भर हैं, और यह पण्डित का कौशल है।"),
]

AFTER = P(
    "How long before a stone shows its effect, and whether it must be 're-energised' later, are questions the "
    "classical texts do not answer. The figures you will hear, thirty days for one stone or three years for another, "
    "come from sellers and individual astrologers, not from the books. In Jyotish, results are read through the "
    "dasha (planetary period) and gochar (transit) of the planet concerned. For care, keep the ring clean with mild soapy water and a soft brush, "
    "take it off for heavy work, and have the prongs checked once a year so the stone is never lost. Many families "
    "repeat the planet's mantra on its weekday; that is devotion, and needs no seller's kit.",
    "रत्न का असर कितने समय में दिखता है, और क्या बाद में उसे दोबारा 'ऊर्जित' करना पड़ता है, इन प्रश्नों का उत्तर शास्त्रीय ग्रन्थ "
    "नहीं देते। जो संख्याएँ आप सुनेंगे, किसी रत्न के लिए तीस दिन या किसी के लिए तीन साल, वे विक्रेताओं और अलग-अलग ज्योतिषियों से "
    "आती हैं, ग्रन्थों से नहीं। ज्योतिष में फल उस ग्रह की दशा और गोचर से पढ़ा जाता है। देखभाल के लिए अंगूठी को हल्के साबुन वाले "
    "पानी और नरम ब्रश से साफ़ रखें, भारी काम के समय उतार दें, और साल में एक बार पकड़ (प्रॉन्ग) जँचवा लें ताकि रत्न कभी खोए "
    "नहीं। बहुत से परिवार ग्रह के वार को उसका मंत्र दोहराते हैं; यह श्रद्धा है, और इसके लिए किसी विक्रेता की किट की ज़रूरत नहीं।")

FAKES = [
    P("Glass and plastic. The simplest imitation. Look for round gas bubbles inside, facet edges that look soft or "
      "rounded, and a stone that warms quickly in your hand.",
      "काँच और प्लास्टिक। सबसे सरल नकल। भीतर गोल बुलबुले, घिसे या गोल किनारे, और हाथ में जल्दी गरम होने वाला पत्थर, ये "
      "पहचान हैं।"),
    P("Synthetics. The same mineral grown in a factory, with the same hardness and much the same look. They are often "
      "too clean and too evenly coloured for their price, and only a lab can confirm them.",
      "कृत्रिम (सिंथेटिक)। कारखाने में उगाया गया वही खनिज, वही कठोरता और लगभग वही रूप। अक्सर अपनी कीमत के हिसाब से ज़रूरत से "
      "ज़्यादा साफ़ और एकसार रंग के होते हैं, और इनकी पुष्टि केवल लैब कर सकती है।"),
    P("Doublets and triplets. A thin slice of real stone glued onto glass or a cheaper stone. Turn the stone sideways "
      "under a light and look for a join line around the middle.",
      "डबलेट और ट्रिपलेट। असली पत्थर की पतली परत काँच या सस्ते पत्थर पर चिपकी हुई। रत्न को रोशनी में बगल से घुमाकर देखें, "
      "बीच में जोड़ की रेखा दिखेगी।"),
    P("A cheaper stone sold under a valued name. Topaz sold as pukhraj, garnet as manik, tanzanite as neelam, quartz as "
      "lehsunia. The species line on a lab report settles the question.",
      "प्रसिद्ध नाम से बिकता सस्ता पत्थर। टोपाज़ को पुखराज, गार्नेट को माणिक, तंज़ानाइट को नीलम, क्वार्ट्ज़ को लहसुनिया कहना। "
      "लैब रिपोर्ट की 'प्रजाति' वाली पंक्ति इसे स्पष्ट कर देती है।"),
    P("Hidden treatment. Heating is accepted if declared. Glass filling, dyeing, beryllium diffusion and heavy oiling "
      "are not, unless they are written on the report and priced accordingly.",
      "छिपाया गया उपचार। गर्म करना बताया जाए तो स्वीकार्य है। काँच भरना, रंगना, बेरिलियम डिफ़्यूज़न और भारी तेल भराई नहीं, जब तक "
      "वे रिपोर्ट में न लिखे हों और उसी हिसाब से दाम न हो।"),
    P("Fake or weak reports. A glossy certificate from a lab no one can find, or a QR code that opens the seller's own "
      "page. Rely only on reports you can verify by typing the number on the lab's own website.",
      "नकली या कमज़ोर रिपोर्ट। किसी ऐसी लैब का चमकदार सर्टिफ़िकेट जिसे कोई ढूँढ न पाए, या ऐसा QR कोड जो विक्रेता का ही पेज खोले। "
      "केवल वही रिपोर्ट मानें जिसका नम्बर आप लैब की अपनी वेबसाइट पर स्वयं डालकर जाँच सकें।"),
]

# Wikimedia Commons photos: cropped, background removed (rembg) and set on white. Credit is shown under each photo.
PHOTOS = {
    "ruby": ("Ruby gem.JPG", "Humanfeather", "CC BY 3.0", "https://commons.wikimedia.org/wiki/File:Ruby_gem.JPG"),
    "pearl": ("Circle south sea pearls.JPG", "Auadtbk", "CC BY-SA 3.0",
              "https://commons.wikimedia.org/wiki/File:Circle_south_sea_pearls.JPG"),
    "red-coral": ("Corallium rubrum (polished precious red coral) 1.jpg", "James St. John", "CC BY 2.0",
                  "https://commons.wikimedia.org/wiki/File:Corallium_rubrum_(polished_precious_red_coral)_1.jpg"),
    "emerald": ("Natural Pear Cut Zambian Emerald Gemstone.jpg", "Gems International", "CC BY 4.0",
                "https://commons.wikimedia.org/wiki/File:Natural_Pear_Cut_Zambian_Emerald_Gemstone.jpg"),
    "yellow-sapphire": ("Yellow sapphire oval gemstone.JPG", "Gemsphoto", "CC BY-SA 3.0",
                        "https://commons.wikimedia.org/wiki/File:Yellow_sapphire_oval_gemstone.JPG"),
    "diamond": ("Round Brilliant Cut Diamond.jpg", "Petragems", "CC BY-SA 4.0",
                "https://commons.wikimedia.org/wiki/File:Round_Brilliant_Cut_Diamond.jpg"),
    "blue-sapphire": ("Sapphire oval, untreated 2.25cts.jpg", "Wiener Edelstein Zentrum", "CC BY-SA 3.0",
                      "https://commons.wikimedia.org/wiki/File:Sapphire_oval,_untreated_2.25cts.jpg"),
    "hessonite": ("Hessonit-G-EmpireTheWorldOfGems.jpg", "DonGuennie (G-Empire The World Of Gems)", "CC BY-SA 4.0",
                  "https://commons.wikimedia.org/wiki/File:Hessonit-G-EmpireTheWorldOfGems.jpg"),
    "cats-eye": ("Cymophane.jpg", "Gemshare", "CC BY-SA 3.0", "https://commons.wikimedia.org/wiki/File:Cymophane.jpg"),
}
