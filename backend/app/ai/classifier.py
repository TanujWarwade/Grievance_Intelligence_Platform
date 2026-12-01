
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

from app.ai.nlp import normalize_bilingual_text

# Bilingual labeled seed corpus for supervised department & category classification
TRAINING_CORPUS = [
    # Drinking Water
    ("No drinking water supply in ward for 5 days, overhead tank valve broken", "Public Health Engineering (Drinking Water)", "Irregular Water Supply"),
    ("पिछले चार दिनों से नल में पीने का पानी नहीं आ रहा है, पाइपलाइन टूटी है", "Public Health Engineering (Drinking Water)", "Pipeline Leakage & Burst"),
    ("नल में गंदा पानी आ रहा है और पाइपलाइन से सीवर मिल रहा है", "Public Health Engineering (Drinking Water)", "Water Contamination"),
    ("Contaminated muddy drinking water coming from municipal tap causing illness", "Public Health Engineering (Drinking Water)", "Water Contamination"),
    ("Handpump and borewell motor non-functional since two weeks in village", "Public Health Engineering (Drinking Water)", "Handpump / Borewell Failure"),
    ("ग्रामीण बस्ती का हैंडपंप और बोरवेल खराब है, पानी नहीं निकलता", "Public Health Engineering (Drinking Water)", "Handpump / Borewell Failure"),
    ("Ganda paani aa raha hai nal me, peene layak nahi hai", "Public Health Engineering (Drinking Water)", "Water Contamination"),
    ("Low water pressure in colony, morning supply stops after 10 minutes", "Public Health Engineering (Drinking Water)", "Irregular Water Supply"),
    ("टंकी की सफाई नहीं हुई और मुख्य पाइपलाइन से पानी लीक हो रहा है", "Public Health Engineering (Drinking Water)", "Pipeline Leakage & Burst"),

    # Electricity
    ("Transformer burnt out three times this month, entire mohalla without electricity", "Energy (Electricity)", "Transformer Failure"),
    ("बार-बार बिजली कटौती और लो वोल्टेज से लोग परेशान हैं", "Energy (Electricity)", "Unscheduled Power Cuts"),
    ("Unscheduled 6 hour power cuts every night in feeder zone", "Energy (Electricity)", "Unscheduled Power Cuts"),
    ("Electric pole tilted dangerously with loose sparking wires near school", "Energy (Electricity)", "Faulty Lines & Poles"),
    ("झूलते बिजली के तार और खंभा झुकने से खतरा", "Energy (Electricity)", "Faulty Lines & Poles"),
    ("Excessive wrong electricity bill generated despite smart meter reading", "Energy (Electricity)", "Meter & Billing Dispute"),
    ("गलत बिजली बिल और खराब मीटर की शिकायत", "Energy (Electricity)", "Meter & Billing Dispute"),
    ("Bijli katauti rozana 6 ghante ho rahi hai, transformer jal gaya hai", "Energy (Electricity)", "Transformer Failure"),
    ("Frequent voltage fluctuation damaging domestic appliances and borewell pumps", "Energy (Electricity)", "Voltage Fluctuation"),
    ("लो वोल्टेज और वोल्टेज उतार चढ़ाव से मोटर जल गई", "Energy (Electricity)", "Voltage Fluctuation"),
    ("ट्रांसफार्मर खराब होने से 36 घंटे से विद्युत आपूर्ति बंद है", "Energy (Electricity)", "Transformer Failure"),

    # Roads
    ("Deep potholes on main link road causing daily two-wheeler accidents", "Public Works (Roads)", "Road Potholes & Surface Damage"),
    ("सड़क पर बड़े गड्ढे और नाली जाम होने से जलभराव हो गया है", "Public Works (Roads)", "Waterlogging & Drainage"),
    ("Stormwater drain blocked, sewage overflowing onto residential street", "Public Works (Roads)", "Waterlogging & Drainage"),
    ("Storm water drain cover broken and roadside gutter clogged on main road", "Public Works (Roads)", "Waterlogging & Drainage"),
    ("बारिश में सड़क पर जलभराव और नालियां बंद होने से यातायात ठप है", "Public Works (Roads)", "Waterlogging & Drainage"),
    ("Culvert bridge approach road washed out during rain, school buses stuck", "Public Works (Roads)", "Culvert & Bridge Repair"),
    ("पुलिया क्षतिग्रस्त होने से मुख्य मार्ग बंद है", "Public Works (Roads)", "Culvert & Bridge Repair"),
    ("Sadak ke gaddhe aur tooti naali ki marammat mahino se nahi hui", "Public Works (Roads)", "Road Potholes & Surface Damage"),
    ("Streetlights non-functional and damaged asphalt on arterial bypass", "Public Works (Roads)", "Road Potholes & Surface Damage"),
    ("मुख्य मार्ग पर डामर उखड़ गया है और गहरे गड्ढे हैं", "Public Works (Roads)", "Road Potholes & Surface Damage"),

    # Healthcare
    ("Primary health centre out of essential fever and blood pressure medicines", "Public Health & Family Welfare (Healthcare)", "Medicine Stockout"),
    ("सामुदायिक स्वास्थ्य केंद्र में डॉक्टर उपलब्ध नहीं हैं और दवाइयां खत्म हैं", "Public Health & Family Welfare (Healthcare)", "Doctor / Staff Shortage"),
    ("108 ambulance delayed by over two hours for emergency maternity case", "Public Health & Family Welfare (Healthcare)", "Ambulance & Emergency Delay"),
    ("आपातकालीन 108 एम्बुलेंस समय पर अस्पताल नहीं पहुंची", "Public Health & Family Welfare (Healthcare)", "Ambulance & Emergency Delay"),
    ("Hospital ward sanitation poor and diagnostic lab X-ray machine out of order", "Public Health & Family Welfare (Healthcare)", "Facility & Equipment Breakdown"),
    ("Maternity ward lacks nursing staff, oxygen supply and emergency doctor", "Public Health & Family Welfare (Healthcare)", "Doctor / Staff Shortage"),
    ("Aspatal me doctor nahi milte aur dawai bahar se leni padti hai", "Public Health & Family Welfare (Healthcare)", "Doctor / Staff Shortage"),
    ("Vaccination camp postponed twice in rural sub-centre without notice", "Public Health & Family Welfare (Healthcare)", "Medicine Stockout"),
    ("जिला अस्पताल में जांच उपकरण बंद हैं और मरीजों को लंबा इंतजार करना पड़ता है", "Public Health & Family Welfare (Healthcare)", "Facility & Equipment Breakdown"),

    # School Education
    ("Government middle school has only one teacher for four classes", "School Education", "Teacher Shortage"),
    ("Single teacher managing four primary classes in government school", "School Education", "Teacher Shortage"),
    ("सरकारी स्कूल में शिक्षक अनुपस्थित रहते हैं और पद रिक्त हैं", "School Education", "Teacher Shortage"),
    ("Mid-day meal quality poor and delayed grain supply at primary school", "School Education", "Mid-Day Meal & Nutrition"),
    ("विद्यालय में मध्याह्न भोजन की गुणवत्ता बहुत खराब है", "School Education", "Mid-Day Meal & Nutrition"),
    ("Scholarship portal verification pending for over four months for students", "School Education", "Scholarship & Textbook Delay"),
    ("Post-matric student scholarship KYC pending on education portal", "School Education", "Scholarship & Textbook Delay"),
    ("School building roof leaking during rain and classroom benches broken", "School Education", "School Infrastructure & Sanitation"),
    ("Skool me shikshak kam hain aur kitabein abhi tak nahi mili", "School Education", "Scholarship & Textbook Delay"),
    ("विद्यालय भवन की छत टपकती है और स्कूल शौचालय खराब है", "School Education", "School Infrastructure & Sanitation"),

    # PDS / Ration
    ("Fair price shop dealer refusing full wheat quota citing PoS biometric error", "Food & Civil Supplies (PDS)", "Biometric / PoS Machine Failure"),
    ("राशन दुकान पर अंगूठा नहीं लग रहा और बायोमेट्रिक मशीन खराब है", "Food & Civil Supplies (PDS)", "Biometric / PoS Machine Failure"),
    ("राशन दुकान पर गेहूं-चावल कम तौला जा रहा है", "Food & Civil Supplies (PDS)", "Short Weighing & Irregular Distribution"),
    ("Ration card KYC update stuck for three months, family denied monthly grain", "Food & Civil Supplies (PDS)", "Ration Card & KYC Pending"),
    ("राशनकार्ड ई-केवाईसी लंबित होने से अनाज नहीं मिल रहा", "Food & Civil Supplies (PDS)", "Ration Card & KYC Pending"),
    ("FPS shop remains closed on distribution days without prior schedule notice", "Food & Civil Supplies (PDS)", "Shop Closure & Schedule Violation"),
    ("Rashan dukan par biometric machine kharab hai aur anaaj kam mil raha hai", "Food & Civil Supplies (PDS)", "Biometric / PoS Machine Failure"),
    ("सरकारी कोटा दुकान से पिछले दो माह से राशन नहीं मिला है", "Food & Civil Supplies (PDS)", "Shop Closure & Schedule Violation"),
    ("Eligible BPL family name missing after e-KYC verification at food office", "Food & Civil Supplies (PDS)", "Ration Card & KYC Pending"),
    ("BPL family name missing from PDS portal and ration quota denied", "Food & Civil Supplies (PDS)", "Ration Card & KYC Pending"),
]


class GrievanceClassifier:
    def __init__(self) -> None:
        self.dept_vectorizer = TfidfVectorizer(ngram_range=(1, 2), min_df=1, sublinear_tf=True)
        self.dept_model = LogisticRegression(max_iter=1000, C=2.2)

        self.cat_vectorizer = TfidfVectorizer(ngram_range=(1, 2), min_df=1, sublinear_tf=True)
        self.cat_model = LogisticRegression(max_iter=1000, C=2.5)

        self._fit_base_corpus()

    def _fit_base_corpus(self, extra_samples: list[tuple[str, str, str]] | None = None) -> None:
        samples = list(TRAINING_CORPUS)
        if extra_samples:
            samples.extend(extra_samples)

        texts = [normalize_bilingual_text(t) for t, _, _ in samples]
        depts = [d for _, d, _ in samples]
        cats = [c for _, _, c in samples]

        X_dept = self.dept_vectorizer.fit_transform(texts)
        self.dept_model.fit(X_dept, depts)

        X_cat = self.cat_vectorizer.fit_transform(texts)
        self.cat_model.fit(X_cat, cats)

    def retrain_with_records(self, records: list[tuple[str, str, str]]) -> None:
        if records:
            self._fit_base_corpus(records[:300])

    def predict(self, text: str, sentiment_label: str = "Negative") -> dict:
        norm = normalize_bilingual_text(text)
        X_d = self.dept_vectorizer.transform([norm])
        dept_probs = self.dept_model.predict_proba(X_d)[0]
        best_dept_idx = int(np.argmax(dept_probs))
        predicted_department = str(self.dept_model.classes_[best_dept_idx])
        dept_conf = float(dept_probs[best_dept_idx])

        X_c = self.cat_vectorizer.transform([norm])
        cat_probs = self.cat_model.predict_proba(X_c)[0]
        # Prefer categories compatible with predicted department if close
        dept_category_map = {
            "Public Health Engineering (Drinking Water)": {
                "Irregular Water Supply", "Pipeline Leakage & Burst", "Water Contamination", "Handpump / Borewell Failure"
            },
            "Energy (Electricity)": {
                "Transformer Failure", "Unscheduled Power Cuts", "Faulty Lines & Poles", "Meter & Billing Dispute", "Voltage Fluctuation"
            },
            "Public Works (Roads)": {
                "Road Potholes & Surface Damage", "Waterlogging & Drainage", "Culvert & Bridge Repair"
            },
            "Public Health & Family Welfare (Healthcare)": {
                "Medicine Stockout", "Doctor / Staff Shortage", "Ambulance & Emergency Delay", "Facility & Equipment Breakdown"
            },
            "School Education": {
                "Teacher Shortage", "Mid-Day Meal & Nutrition", "Scholarship & Textbook Delay", "School Infrastructure & Sanitation"
            },
            "Food & Civil Supplies (PDS)": {
                "Biometric / PoS Machine Failure", "Short Weighing & Irregular Distribution", "Ration Card & KYC Pending", "Shop Closure & Schedule Violation"
            },
        }
        allowed_cats = dept_category_map.get(predicted_department, set())
        classes = list(self.cat_model.classes_)
        best_cat_idx = int(np.argmax(cat_probs))
        if allowed_cats:
            filtered = [(i, float(p)) for i, (c, p) in enumerate(zip(classes, cat_probs, strict=True)) if c in allowed_cats]
            if filtered:
                best_cat_idx = max(filtered, key=lambda x: x[1])[0]
        predicted_category = str(classes[best_cat_idx])

        # Priority heuristic combining sentiment & critical service risk
        lower = text.lower()
        if sentiment_label == "Urgent" or any(
            k in lower for k in ("contaminated", "contaminated", "दूषित", "accident", "ambulance", "sparking", "starving", "denied", "emergency")
        ):
            priority = "Critical"
        elif sentiment_label == "Negative" or any(k in lower for k in ("days", "weeks", "months", "repeated", "बार-बार", "लगातार", "transformer")):
            priority = "High"
        else:
            priority = "Medium"

        return {
            "predicted_department": predicted_department,
            "predicted_category": predicted_category,
            "confidence": round(min(0.98, max(0.45, dept_conf * 1.15)), 2),
            "suggested_priority": priority,
        }


classifier_service = GrievanceClassifier()
