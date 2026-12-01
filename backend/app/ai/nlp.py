import re
from collections import Counter

# 16 major Madhya Pradesh districts with coordinates & regional metadata
MP_DISTRICTS = {
    "Bhopal": {"lat": 23.2599, "lng": 77.4126, "region": "Central MP", "blocks": ["Kolar Road", "Berasia", "TT Nagar", "Govindpura"]},
    "Indore": {"lat": 22.7196, "lng": 75.8577, "region": "Malwa", "blocks": ["Vijay Nagar", "Mhow", "Sanwer", "Rau"]},
    "Jabalpur": {"lat": 23.1815, "lng": 79.9864, "region": "Mahakoshal", "blocks": ["Adhartal", "Patan", "Sihora", "Ranjhi"]},
    "Gwalior": {"lat": 26.2183, "lng": 78.1828, "region": "Gird / Chambal", "blocks": ["Morar", "Dabra", "Lashkar", "Bhitarwar"]},
    "Ujjain": {"lat": 23.1765, "lng": 75.7885, "region": "Malwa", "blocks": ["Freeganj", "Nagda", "Barnagar", "Tarana"]},
    "Sagar": {"lat": 23.8388, "lng": 78.7378, "region": "Bundelkhand", "blocks": ["Makronia", "Bina", "Khurai", "Rehli"]},
    "Rewa": {"lat": 24.5362, "lng": 81.3037, "region": "Vindhya", "blocks": ["Huzur", "Mauganj", "Sirmour", "Teonthar"]},
    "Satna": {"lat": 24.6005, "lng": 80.8322, "region": "Vindhya", "blocks": ["Maihar", "Nagod", "Amarpatan", "Raghurajnagar"]},
    "Dewas": {"lat": 22.9676, "lng": 76.0534, "region": "Malwa", "blocks": ["Sonkatch", "Bagli", "Kannod", "Dewas Urban"]},
    "Ratlam": {"lat": 23.3315, "lng": 75.0367, "region": "Malwa", "blocks": ["Jaora", "Alot", "Sailana", "Ratlam Urban"]},
    "Chhindwara": {"lat": 22.0574, "lng": 78.9382, "region": "Mahakoshal", "blocks": ["Parasia", "Pandhurna", "Amarwara", "Sausar"]},
    "Morena": {"lat": 26.4947, "lng": 77.9940, "region": "Gird / Chambal", "blocks": ["Ambah", "Porsa", "Joura", "Sabalgarh"]},
    "Vidisha": {"lat": 23.5251, "lng": 77.8081, "region": "Central MP", "blocks": ["Basoda", "Sironj", "Kurwai", "Vidisha Urban"]},
    "Betul": {"lat": 21.9006, "lng": 77.9000, "region": "Central MP", "blocks": ["Multai", "Amla", "Bhainsdehi", "Shahpur"]},
    "Sehore": {"lat": 23.2030, "lng": 77.0844, "region": "Central MP", "blocks": ["Ashta", "Ichhawar", "Nasrullaganj", "Sehore Urban"]},
    "Khandwa": {"lat": 21.8245, "lng": 76.3526, "region": "Nimar", "blocks": ["Pandhana", "Harsud", "Punasa", "Khandwa Urban"]},
}

DEPARTMENTS = [
    "Public Health Engineering (Drinking Water)",
    "Energy (Electricity)",
    "Public Works (Roads)",
    "Public Health & Family Welfare (Healthcare)",
    "School Education",
    "Food & Civil Supplies (PDS)",
]

# Bilingual Hindi (Devanagari) + Hinglish -> canonical concept bridges for cross-lingual NLP
HINDI_CONCEPT_MAP = {
    # Drinking water
    "पानी": "water drinking_water",
    "पेयजल": "drinking_water water supply",
    "जल": "water supply",
    "नल": "tap pipeline water",
    "पाइपलाइन": "pipeline leak water",
    "टंकी": "overhead_tank water tank",
    "बोरवेल": "borewell handpump water",
    "हैंडपंप": "handpump borewell water",
    "गंदा": "contaminated dirty",
    "दूषित": "contaminated dirty",
    "पेय": "drinking",
    "paani": "water drinking_water",
    "pani": "water drinking_water",
    "nal": "tap pipeline water",
    "tanki": "overhead_tank water",
    "handpump": "handpump water",
    # Electricity
    "बिजली": "electricity power",
    "विद्युत": "electricity power",
    "कटौती": "power_cut outage",
    "ट्रांसफार्मर": "transformer fault",
    "फॉल्ट": "fault breakdown",
    "वोल्टेज": "voltage fluctuation",
    "मीटर": "meter billing",
    "खंभा": "electric_pole cable",
    "तार": "wire cable",
    "bijli": "electricity power",
    "transformer": "transformer fault",
    "katauti": "power_cut outage",
    # Roads
    "सड़क": "road highway",
    "गड्ढे": "potholes road damage",
    "गड्ढा": "pothole road damage",
    "नाली": "drainage waterlogging road",
    "नालियां": "drainage waterlogging road",
    "जाम": "blocked clogged drainage",
    "बारिश": "monsoon rain drainage",
    "जलभराव": "waterlogging drainage road",
    "पुलिया": "culvert bridge road",
    "मरम्मत": "repair maintenance",
    "डामर": "asphalt road",
    "sadak": "road highway",
    "gaddhe": "potholes road",
    "naali": "drainage waterlogging",
    "puliya": "culvert bridge road",
    # Healthcare
    "अस्पताल": "hospital clinic",
    "स्वास्थ्य": "health healthcare",
    "डॉक्टर": "doctor medical_officer",
    "दवा": "medicine pharmacy",
    "दवाई": "medicine pharmacy",
    "दवाइयां": "medicines stockout",
    "एम्बुलेंस": "ambulance 108 emergency",
    "टीका": "vaccine immunization",
    "मरीज": "patient treatment",
    "प्रसव": "maternity hospital",
    "aspatal": "hospital clinic",
    "dawai": "medicine stockout",
    # Education
    "स्कूल": "school classroom",
    "विद्यालय": "school classroom",
    "शिक्षक": "teacher faculty",
    "मास्टर": "teacher faculty",
    "मध्याह्न": "midday_meal school",
    "भोजन": "midday_meal food",
    "छात्रवृत्ति": "scholarship student",
    "किताबें": "textbooks school",
    "कमरा": "classroom building",
    "school": "school classroom",
    "skool": "school classroom",
    "shikshak": "teacher faculty",
    "chhatravritti": "scholarship student school",
    "kitabein": "textbooks school",
    # PDS / Ration
    "राशन": "ration pds food_grain",
    "पीडीएस": "pds ration_shop fair_price_shop",
    "दुकान": "ration_shop fair_price_shop",
    "कोटा": "ration_shop fair_price_shop",
    "डीलर": "ration_dealer fps",
    "गेहूं": "wheat grain ration",
    "चावल": "rice grain ration",
    "अनाज": "grain ration pds",
    "बायोमेट्रिक": "biometric pos_machine",
    "मशीन": "pos_machine biometric",
    "पर्ची": "ration_slip card",
    "राशनकार्ड": "ration card eligibility",
    "ई-केवाईसी": "ekyc kyc",
    "केवाईसी": "ekyc kyc",
    "लंबित": "pending delayed",
    "rashan": "ration pds",
    "kota": "ration_shop pds",
    # Urgency / repeat / general
    "खराब": "broken faulty damaged",
    "बंद": "stopped closed outage",
    "नहीं": "not missing unavailable",
    "बार-बार": "repeatedly recurring frequent",
    "लगातार": "continuous persistent repeated",
    "महीने": "months delayed",
    "हफ्ते": "weeks delayed",
    "सप्ताह": "weeks delayed",
    "तुरंत": "urgent immediate",
    "परेशान": "distressed severe",
    "शिकायत": "complaint grievance",
    "समस्या": "problem issue",
    "आपूर्ति": "supply delivery",
    "कम": "low shortage",
    "बकाया": "pending overdue",
}

STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "have", "has", "are", "was", "were",
    "been", "being", "into", "over", "after", "before", "since", "near", "here", "there",
    "very", "many", "days", "week", "last", "please", "kindly", "request", "department",
    "area", "ward", "block", "colony", "village", "district", "citizen", "facing", "issue",
    "problem", "complaint", "hai", "hain", "mein", "me", "ka", "ki", "ke", "ko", "se", "par",
    "nahi", "nhi", "bhi", "aur", "tak", "kar", "raha", "rahi", "rahe", "ho", "gaya", "gayi",
    "aa", "diya", "jata", "jati", "redacted", "phone", "email", "id",
    "में", "का", "की", "के", "को", "से", "पर", "है", "हैं", "था", "थी", "थे", "और", "भी", "हो",
    "रहा", "रही", "रहे", "गया", "गई", "किया", "जा", "नहीं", "हमें", "हमारे", "यहाँ", "पिछले",
    "आ", "हुई", "हुआ", "हूँ", "दिनों", "दिन", "माह", "महीने",
}

URGENT_TERMS = {
    "emergency", "critical", "urgent", "immediately", "accident", "contaminated", "sewage",
    "hospital", "ambulance", "collapsed", "sparking", "short circuit", "no water", "weeks",
    "months", "repeated", "again", "starving", "denied", "pregnant", "children", "danger",
    "तुरंत", "खतरनाक", "आपात", "गंदा", "दूषित", "एम्बुलेंस", "मरीज", "लगातार", "बार-बार",
    "बंद", "फॉल्ट", "दुर्घटना",
}

NEGATIVE_TERMS = {
    "broken", "damaged", "delay", "delayed", "shortage", "irregular", "low", "missing",
    "absent", "outage", "leakage", "overflow", "pothole", "potholes", "dirty", "unclean",
    "fault", "failure", "pending", "poor", "blocked", "stopped", "unavailable", "less",
    "खराब", "टूटी", "गड्ढे", "कटौती", "कमी", "परेशान", "समस्या", "अनिश्चित", "बकाया",
}

POSITIVE_NEUTRAL_TERMS = {
    "resolved", "restored", "improved", "working", "completed", "request", "clarification",
    "update", "schedule", "information", "inquiry",
}

_DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")
_TOKEN_RE = re.compile(r"[a-zA-Z\u0900-\u097F0-9_]+")


def detect_language(text: str) -> str:
    cleaned = re.sub(r"\[REDACTED-[A-Z]+\]", " ", text)
    has_devanagari = bool(_DEVANAGARI_RE.search(cleaned))
    has_latin = bool(re.search(r"[a-zA-Z]{2,}", cleaned))
    hinglish_markers = {"paani", "pani", "bijli", "sadak", "rashan", "dawai", "shikshak", "nahi", "hai", "hain", "katauti"}
    tokens = {t.lower() for t in _TOKEN_RE.findall(cleaned)}
    if has_devanagari and has_latin:
        return "mixed"
    if has_devanagari:
        return "hi"
    if tokens & hinglish_markers:
        return "mixed"
    return "en"


def normalize_bilingual_text(text: str) -> str:
    """Expand Devanagari & Hinglish tokens into bilingual concept tokens for scikit-learn TF-IDF."""
    cleaned = re.sub(r"\[REDACTED-[A-Z]+\]", " ", text)
    tokens = _TOKEN_RE.findall(cleaned.lower())
    expanded = []
    for tok in tokens:
        if tok in STOPWORDS or len(tok) <= 1:
            continue
        expanded.append(tok)
        if tok in HINDI_CONCEPT_MAP:
            # Repeat canonical English domain bridge twice so bilingual text strongly aligns with English corpus
            bridge = HINDI_CONCEPT_MAP[tok].split()
            expanded.extend(bridge)
            expanded.extend(bridge)
    return " ".join(expanded)


def extract_keywords(text: str, top_k: int = 6) -> list[str]:
    tokens = _TOKEN_RE.findall(text.lower())
    candidates = []
    for tok in tokens:
        if len(tok) <= 2 or tok in STOPWORDS or tok.isdigit():
            continue
        if tok in HINDI_CONCEPT_MAP:
            canonical = HINDI_CONCEPT_MAP[tok].split()[0].replace("_", " ")
            candidates.append(f"{tok} ({canonical})" if _DEVANAGARI_RE.search(tok) else canonical)
        else:
            candidates.append(tok.replace("_", " "))
    counts = Counter(candidates)
    return [word for word, _ in counts.most_common(top_k)]


def analyze_sentiment(text: str) -> tuple[str, float]:
    norm = normalize_bilingual_text(text)
    tokens = set(norm.split())
    raw_lower = text.lower()

    urgent_hits = sum(1 for term in URGENT_TERMS if term in raw_lower or term in tokens)
    neg_hits = sum(1 for term in NEGATIVE_TERMS if term in raw_lower or term in tokens)
    pos_hits = sum(1 for term in POSITIVE_NEUTRAL_TERMS if term in raw_lower or term in tokens)

    # Heuristic bilingual sentiment score in [-1.0, 1.0]
    raw_score = -0.22 * neg_hits - 0.28 * urgent_hits + 0.18 * pos_hits
    if urgent_hits >= 2 or ("!" in text and neg_hits >= 1):
        score = max(-0.98, min(-0.55, raw_score if raw_score < -0.55 else -0.72))
        return "Urgent", round(score, 2)
    if urgent_hits >= 1 or neg_hits >= 1:
        score = max(-0.92, min(-0.20, raw_score if raw_score < -0.2 else -0.38))
        label = "Urgent" if score <= -0.65 else "Negative"
        return label, round(score, 2)
    return "Neutral", round(max(-0.15, min(0.45, raw_score)), 2)
