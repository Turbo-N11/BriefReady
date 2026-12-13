"""Bilingual input support for BriefReady.

The user's request may be written in English, Hindi (Devanagari) or Hinglish
(Hindi words typed in Latin script, often mixed with English, e.g. "meko ye sab
chahiye project mai"). Everything the tool produces stays in English. This
module detects the language and builds an English-normalised *copy* of the text
so the existing English rules can parse it. The original text is never changed,
so verbatim quotes stay verbatim.
"""
import re

_DEVANAGARI_CHAR = re.compile(r"[\u0900-\u097F]")
_LATIN_CHAR = re.compile(r"[A-Za-z]")

# Romanised Hindi markers. Used only to recognise Hinglish input; never rewritten.
HINGLISH_MARKERS = re.compile(
    r"\b(?:chahiye|chaiye|chahiya|nahi|nahin|nai|hai|hain|hoga|hogi|honge|ka|ki|ke|ko|"
    r"aur|kuch|kucch|bahut|bohot|jaldi|jldi|turant|fatafat|banao|bana|banaao|banana|"
    r"banani|banwana|karna|karo|karenge|karega|karunga|krna|denge|dega|dunga|dungi|do|"
    r"bhejo|bhejna|bhejunga|bhejenge|mera|meri|mujhe|meko|mujhko|hum|hume|hame|humein|"
    r"aap|ye|yeh|wo|woh|mai|mein|raha|rahi|rahe|chal|sab|paisa|paison|paise|rupaye|rupay|"
    r"hazaar|hazar|lakh|lakhon|crore|mahina|mahine|hafte|hafta|din|saal|tareekh|tarikh|"
    r"sampark|dukaan|dukan|kharidna|kharidari|bechna|bikri|grahak|tasveer|rang|kal|aaj|"
    r"abhi|thoda|accha|achha|badhiya|badiya|mast|sundar|zarurat|zaroorat|jarurat|zaruri|"
    r"bina|bagair|vagairah|wala|wali|bhi|koi|naya|nayi|purana|bhasa|bhasha)\b",
    re.I,
)

# canonical English term -> list of Hindi (Devanagari) / Hinglish spellings.
# English spellings are intentionally left out: English input passes through
# untouched.
VARIANT_MAP = {
    # --- project type -----------------------------------------------------------
    "website": [
        "वेबसाइट", "वेब साइट", "वेबसाईट", "साइट", "वेब पेज",
        "website chahiye", "website banani hai", "website banao", "website banwana hai",
        "website bana do", "site chahiye", "web site chahiye",
    ],
    "app": [
        "ऐप", "एप", "एप्लिकेशन", "मोबाइल ऐप", "मोबाइल एप",
        "app chahiye", "app banao", "app banani hai", "application chahiye",
        "mobile app chahiye", "mobile app banani hai",
    ],
    "service": ["सर्विस", "सेवा", "service chahiye", "kaam chahiye", "kaam karwana hai"],
    "mobile": ["मोबाइल", "mobile app"],
    # --- features ---------------------------------------------------------------
    "contact form": [
        "संपर्क फॉर्म", "संपर्क फ़ॉर्म", "संपर्क फार्म", "कॉन्टैक्ट फॉर्म", "कॉन्टेक्ट फॉर्म",
        "sampark form", "contact फॉर्म", "contact form chahiye", "sampark form chahiye",
    ],
    "form": ["फॉर्म", "फ़ॉर्म", "फार्म", "form chahiye"],
    "login": [
        "लॉगिन", "लॉग इन", "साइन इन", "साइनअप", "साइन अप", "खाता", "अकाउंट",
        "login chahiye", "login banana hai", "signup chahiye", "account chahiye", "khata chahiye",
    ],
    "payment": [
        "भुगतान", "पेमेंट", "पेमेंट्स", "पैसा", "पैसे",
        "payment chahiye", "online payment chahiye", "payment lena hai", "paise lene hai",
    ],
    "checkout": ["चेकआउट", "checkout chahiye"],
    "booking": [
        "बुकिंग", "अपॉइंटमेंट", "अपॉइंटमेंट्स", "कैलेंडर",
        "booking chahiye", "appointment chahiye", "calendar chahiye",
    ],
    "blog": ["ब्लॉग", "blog chahiye", "blog banana hai"],
    "search": ["खोज", "सर्च", "फ़िल्टर", "फिल्टर", "search chahiye", "filter chahiye"],
    "admin": ["एडमिन", "एडमिन पैनल", "एडमिन डैशबोर्ड", "admin chahiye", "admin panel chahiye"],
    "integration": ["इंटीग्रेशन", "एपीआई", "एपीआईज़", "api chahiye", "integration chahiye"],
    "portfolio": ["पोर्टफोलियो", "portfolio chahiye"],
    "e-commerce": [
        "ई-कॉमर्स", "ईकॉमर्स", "ऑनलाइन स्टोर", "ऑनलाइन दुकान", "दुकान", "शॉप", "खरीदारी",
        "shop chahiye", "dukaan chahiye", "dukan chahiye", "online store chahiye",
        "kharidari", "kharidna",
    ],
    "notification": [
        "नोटिफिकेशन", "नोटिफिकेशन्स", "सूचना", "सूचनाएं", "रिमाइंडर",
        "notification chahiye", "reminder chahiye",
    ],
    "dashboard": ["डैशबोर्ड", "dashboard chahiye"],
    "upload": ["अपलोड", "upload chahiye", "upload karna hai"],
    "chat": ["चैट", "मैसेजिंग", "मैसेज", "chat chahiye", "messaging chahiye"],
    "multilingual": [
        "बहुभाषी", "मल्टीलिंगुअल", "भाषाएं", "भाषाएँ", "दो भाषाएं", "bhasa chahiye",
        "bhasha chahiye", "do bhasha chahiye", "hindi aur english",
    ],
    "newsletter": ["न्यूज़लेटर", "न्यूजलेटर", "newsletter chahiye"],
    "map": ["नक्शा", "नक्शे", "मैप", "लोकेशन", "map chahiye", "location chahiye"],
    "animation": ["एनिमेशन", "animation chahiye"],
    # --- platforms --------------------------------------------------------------
    "ios": ["आईओएस", "आई ओएस", "ios app", "iphone app"],
    "android": ["एंड्रॉइड", "एन्ड्रॉइड", "एंड्रायड", "android app"],
    "web": ["वेब", "web app", "browser"],
    "pwa": ["पीडब्ल्यूए", "pwa app"],
    # --- contact channels -------------------------------------------------------
    "phone calls": [
        "फोन", "फ़ोन", "कॉल", "टेलीफोन", "फोन पर",
        "phone calls only", "phone chahiye", "call chahiye", "phone par", "call par",
    ],
    "email enquiries": ["ईमेल", "ई-मेल", "मेल", "email chahiye", "mail chahiye", "email par"],
    "whatsapp": ["व्हाट्सएप", "व्हाट्सऐप", "वॉट्सऐप", "whatsapp chahiye"],
    # --- content nouns ----------------------------------------------------------
    "text": ["टेक्स्ट", "text chahiye", "text likhna"],
    "content": ["कंटेंट", "सामग्री", "content chahiye", "content likhna"],
    "images": [
        "तस्वीरें", "तस्वीर", "फोटो", "फ़ोटो", "चित्र", "इमेज", "इमेजेस",
        "photo chahiye", "tasveer chahiye", "images chahiye",
    ],
    "logo": ["लोगो", "logo chahiye", "logo banao"],
    "video": ["वीडियो", "वीडियोज़", "video chahiye"],
    "translation": ["अनुवाद", "anuvad", "translation chahiye"],
    # --- who supplies content ---------------------------------------------------
    "I will provide": [
        "मैं भेजूंगा", "मैं भेज दूंगा", "मैं दूंगा", "मैं दूँगा", "मैं प्रोवाइड करूंगा",
        "मैं प्रदान करूंगा", "हम भेजेंगे", "हम देंगे",
        "mai bhej dunga", "mai bhejunga", "mai dunga", "mai de dunga", "mujhe dena hai",
        "main bhej dunga", "main bhejunga", "main dunga", "main de dunga",
        "hum bhejenge", "hum denge", "hum de denge",
    ],
    "you will provide": ["आप भेजेंगे", "आप देंगे", "aap bhejenge", "aap denge", "aap de denge"],
    "client will provide": ["क्लाइंट देगा", "क्लाइंट भेजेगा", "client dega", "client bhejega"],
    # pronouns + verbs help the responsibility / content-owner checks
    "I": ["meko", "mujhe", "mujhko"],
    "we": ["hum", "hume", "hame", "humein"],
    "you": ["aap", "tum"],
    "client": ["kliant"],
    "will send": ["bhej dunga", "bhejunga", "bhejenge", "bhej do", "bhej dena", "bhejna", "bhejo"],
    "will provide": ["de dunga", "de denge", "dunga", "dungi", "denge", "dega", "dena"],
    # --- exclusions: map the whole phrase to "no <noun>" -------------------------
    "no login": [
        "लॉगिन नहीं चाहिए", "लॉग इन नहीं चाहिए", "login नहीं चाहिए", "login nahi chahiye",
        "login nahi", "login ki zarurat nahi", "login ki jarurat nahi", "लॉगिन नहीं चाहिये",
        "login ki zaroorat nahi",
    ],
    "no payments": [
        "पेमेंट नहीं चाहिए", "भुगतान नहीं चाहिए", "payment नहीं चाहिए", "payment nahi chahiye",
        "payment nahi", "payments nahi chahiye", "भुगतान की जरूरत नहीं", "payment ki zarurat nahi",
    ],
    "no blog": ["ब्लॉग नहीं चाहिए", "blog नहीं चाहिए", "blog nahi chahiye", "blog nahi", "ब्लॉग की जरूरत नहीं"],
    "no cms": ["सीएमएस नहीं चाहिए", "cms नहीं चाहिए", "cms nahi chahiye", "cms nahi"],
    "no shop": [
        "दुकान नहीं चाहिए", "शॉप नहीं चाहिए", "shop nahi chahiye", "shop nahi",
        "dukaan nahi chahiye", "dukaan nahi", "ऑनलाइन स्टोर नहीं चाहिए",
    ],
    "no contact form": [
        "संपर्क फॉर्म नहीं चाहिए", "contact form नहीं चाहिए", "contact form nahi chahiye",
        "contact form nahi", "sampark form nahi chahiye",
    ],
    "no phone calls": [
        "फोन कॉल नहीं चाहिए", "फोन नहीं चाहिए", "phone call nahi chahiye", "call nahi chahiye",
        "phone nahi chahiye", "call nahi",
    ],
    "no backend": ["बैकएंड नहीं चाहिए", "backend nahi chahiye", "backend nahi"],
    "no database": ["डेटाबेस नहीं चाहिए", "database nahi chahiye", "database nahi"],
    "no seo": ["एसईओ नहीं चाहिए", "seo nahi chahiye", "seo nahi"],
    "no hosting": ["होस्टिंग नहीं चाहिए", "hosting nahi chahiye", "hosting nahi"],
    "no maintenance": ["मेंटेनेंस नहीं चाहिए", "maintenance nahi chahiye", "maintenance nahi"],
    "no analytics": ["एनालिटिक्स नहीं चाहिए", "analytics nahi chahiye", "analytics nahi"],
    "no mobile app": ["मोबाइल ऐप नहीं चाहिए", "mobile app nahi chahiye", "mobile app nahi"],
    "no ios": ["आईओएस नहीं चाहिए", "ios nahi chahiye", "ios nahi"],
    "no android": ["एंड्रॉइड नहीं चाहिए", "android nahi chahiye", "android nahi"],
    # --- negation / vagueness ---------------------------------------------------
    "not needed": [
        "नहीं चाहिए", "नहीं चाहिये", "nahi chahiye", "nahin chahiye", "nai chahiye",
        "ki zarurat nahi", "की जरूरत नहीं", "zarurat nahi", "zaroorat nahi",
        "ज़रूरत नहीं", "जरूरत नहीं",
    ],
    "no": ["नहीं", "nahi", "nahin", "nai"],
    "without": ["बिना", "बगैर", "bina", "bagair"],
    "none": ["कोई नहीं", "koi nahi"],
    "modern": ["आधुनिक", "aadhunik", "aadunik", "naya", "nayi", "new look"],
    "simple": ["सरल", "saral", "आसान", "aasan", "easy", "simple rakho"],
    "clean": ["साफ", "saaf", "स्वच्छ", "swachh", "clean rakho"],
    "good": ["अच्छा", "अच्छी", "अच्छे", "accha", "achha", "badhiya", "badiya", "mast", "मस्त", "सुंदर", "sundar", "mazedaar"],
    "premium": ["प्रीमियम"],
    "professional": ["प्रोफेशनल", "प्रोफ़ेशनल", "professional dikhna chahiye"],
    "user friendly": [
        "उपयोग में आसान", "उपयोगकर्ता के अनुकूल", "upayog mein aasan",
        "use karna aasan", "istamal karna aasan", "istamaal karna aasan",
    ],
    "fast": ["तेज़", "तेज", "tez", "fast hona chahiye"],
    "scalable": ["स्केलेबल"],
    "quickly": ["जल्दी", "जल्द", "तुरंत", "turant", "jaldi", "jldi", "fatafat", "फटाफट"],
    "soon": ["जल्द ही", "jald hi", "thodi der mai"],
    "asap": ["जल्द से जल्द", "jald se jald", "jaldi se jaldi", "जितनी जल्दी हो सके"],
    "basic": ["बेसिक", "साधारण", "sadharan"],
    "something": ["कुछ", "kuch", "kucch"],
    "anything": ["कुछ भी", "kuch bhi"],
    "stuff": ["सामान", "samaan"],
    "etc": ["वगैरह", "vagairah", "इत्यादि", "ityadi", "आदि"],
    "and more": ["और भी", "aur bhi"],
    "a few": ["कुछ ही", "थोड़े", "thode"],
    "several": ["कई", "kai"],
    "a couple of": ["दो-तीन", "do-teen", "do teen"],
    "whatever": ["जो भी", "jo bhi"],
    # --- money ------------------------------------------------------------------
    "rupees": ["रुपये", "रुपए", "रूपये", "रुपयों", "rupaye", "rupay", "rupee"],
    "lakh": ["लाख", "लाखों", "lakh", "lakhs"],
    "crore": ["करोड़", "करोड़ों", "crore", "crores"],
    "thousand": ["हज़ार", "हजार", "hazaar", "hazar", "thousand"],
    "budget": ["बजट", "kharcha", "kharch", "kharche", "lagat"],
    "cost": ["लागत", "खर्च"],
    # --- dates and time ---------------------------------------------------------
    "January": ["जनवरी"], "February": ["फरवरी", "फ़रवरी"], "March": ["मार्च"], "April": ["अप्रैल"],
    "May": ["मई"], "June": ["जून"], "July": ["जुलाई"], "August": ["अगस्त"],
    "September": ["सितंबर", "सितम्बर"], "October": ["अक्टूबर", "अक्तूबर"],
    "November": ["नवंबर", "नवम्बर"], "December": ["दिसंबर", "दिसम्बर"],
    "week": ["हफ्ता", "हफ़्ता", "हफ्ते", "सप्ताह", "hafte", "hafta"],
    "month": ["महीना", "महीने", "mahina", "mahine"],
    "day": ["दिन", "din", "dino"],
    "year": ["साल", "वर्ष", "saal"],
    "date": ["तारीख", "तारीख़", "tareekh", "tarikh", "last date"],
    "next": ["अगले", "अगला", "agle", "agla"],
    "this": ["इस"],
    "tomorrow": ["कल", "kal"],
    "today": ["आज", "aaj"],
    "delivery": ["डिलीवरी", "delivery kab", "kab tak", "kabtak"],
    "this week": ["is hafte", "is hafta", "is week"],
    "this month": ["is mahine", "is mahina", "is month"],
    "next week": ["agle hafte", "agle hafta", "agle week"],
    "next month": ["agle mahine", "agle mahina", "agle month"],
    # --- pages and quantities ---------------------------------------------------
    "page": ["पेज", "पृष्ठ", "safha"],
    "screen": ["स्क्रीन"],
    "section": ["सेक्शन"],
    "product": ["प्रोडक्ट", "उत्पाद", "product chahiye"],
    "item": ["आइटम", "item chahiye"],
    "package": ["पैकेज", "package chahiye"],
    "option": ["विकल्प"],
    "room": ["कमरा", "कमरे"],
    "article": ["लेख", "article chahiye"],
    "post": ["पोस्ट", "post chahiye"],
    # --- page names -------------------------------------------------------------
    "home": ["होम", "मुख्य पृष्ठ", "मुख्य पेज"],
    "about": ["हमारे बारे में", "हमारे बारे", "बारे में"],
    "services": ["सेवाएं", "सेवाएँ", "services page"],
    "pricing": ["कीमत", "मूल्य", "प्राइसिंग", "price page"],
    "faq": ["सवाल", "सवालात", "एफएक्यू", "faq page"],
    "team": ["टीम", "team page"],
    "gallery": ["गैलरी", "gallery page"],
    # --- design -----------------------------------------------------------------
    "design": ["डिज़ाइन", "डिजाइन", "design chahiye", "design banao"],
    "brand": ["ब्रांड", "branding"],
    "color": ["रंग", "रंगों", "colour", "colors"],
    "font": ["फ़ॉन्ट", "फॉन्ट"],
    # --- goals and audience -----------------------------------------------------
    "audience": ["दर्शक", "ऑडियंस", "kaun dekhega"],
    "sell": [
        "बेचना", "बेचें", "बिक्री", "bechna", "bikri", "बेचना है",
        "bechna hai", "sell karna hai", "online bechna",
    ],
    "leads": ["लीड", "लीड्स", "ग्राहक", "grahak", "customer chahiye", "naye customer"],
    # --- number words (page / item counts) --------------------------------------
    "one": ["एक"], "two": ["दो"], "three": ["तीन"], "four": ["चार"], "five": ["पांच", "पाँच"],
    "six": ["छह", "छः"], "seven": ["सात"], "eight": ["आठ"], "nine": ["नौ"], "ten": ["दस"],
    "twelve": ["बारह"], "fifteen": ["पंद्रह"], "twenty": ["बीस"],
}


def _key(text):
    return re.sub(r"\s+", " ", text.strip().lower())


def _compile():
    pairs = [(variant, canonical) for canonical, variants in VARIANT_MAP.items() for variant in variants]
    pairs.sort(key=lambda item: len(item[0]), reverse=True)
    lookup = {}
    alternatives = []
    for variant, canonical in pairs:
        if _key(variant) in lookup:
            continue  # first (longest) definition wins
        lookup[_key(variant)] = canonical
        body = r"\s+".join(re.escape(part) for part in variant.split())
        alternatives.append(body)
    # Devanagari danda (U+0964/0965) is punctuation, so keep it out of the word
    # class; otherwise "लाख।" would fail to match.
    word = r"[\w\u0900-\u0963\u0966-\u097F]"
    pattern = re.compile(
        rf"(?<!{word})(?:" + "|".join(alternatives) + rf")(?!{word})",
        re.IGNORECASE,
    )
    return pattern, lookup


_PATTERN, _LOOKUP = _compile()


def normalize(text):
    """Return an English-normalised mirror of ``text`` for rule detection.

    Only Hindi/Hinglish tokens are swapped for their English equivalents; the
    structure, numbers and punctuation stay in place. The caller keeps the
    original text for quotes and display.
    """
    if not text:
        return text or ""
    return _PATTERN.sub(lambda match: _LOOKUP.get(_key(match.group(0)), match.group(0)), text)


def detect_language(text):
    """Return 'en', 'hi' (Devanagari) or 'hinglish' (romanised / mixed)."""
    if not text or not text.strip():
        return "en"
    devanagari = len(_DEVANAGARI_CHAR.findall(text))
    latin = len(_LATIN_CHAR.findall(text))
    if devanagari:
        ratio = devanagari / (devanagari + latin) if (devanagari + latin) else 1.0
        return "hi" if ratio >= 0.4 else "hinglish"
    if HINGLISH_MARKERS.search(text):
        return "hinglish"
    return "en"


def is_english(text):
    return detect_language(text) == "en"
