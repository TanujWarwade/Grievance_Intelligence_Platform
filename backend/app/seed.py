import json
import random
from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session

from app.ai.classifier import classifier_service
from app.ai.nlp import MP_DISTRICTS, analyze_sentiment, detect_language, extract_keywords
from app.ai.recommender import build_interventions_from_clusters
from app.ai.root_cause import generate_root_cause_clusters
from app.models import AuditLog, Complaint, Intervention, RootCauseCluster, SystemSetting, User
from app.security import hash_password


# Realistic synthetic grievance templates across 6 MP departments (English + Hindi + Hinglish)
SCENARIO_TEMPLATES = [
    # Drinking water
    {
        "department": "Public Health Engineering (Drinking Water)",
        "category": "Irregular Water Supply",
        "weight_districts": ["Bhopal", "Sehore", "Dewas", "Ujjain", "Sagar"],
        "samples": [
            ("Irregular drinking water supply in residential ward", "Municipal tap water supply has been irregular for the past 9 days. Morning supply stops within 10 minutes at tail-end lanes."),
            ("पेयजल आपूर्ति अनियमित एवं कम दबाव की समस्या", "वार्ड में पिछले एक सप्ताह से सुबह पानी बहुत कम दबाव से आ रहा है और अंतिम छोर के घरों तक पानी नहीं पहुँच रहा।"),
            ("Overhead tank valve malfunction causing dry taps", "Despite overhead tank filling, distribution valve leakage leaves Block B without drinking water every alternate day."),
            ("Paani ki supply 4 din se band hai", "Colony me nalkoop aur pipeline pressure bilkul kam hai, peene ke paani ki gambhir samasya ho rahi hai."),
        ],
    },
    {
        "department": "Public Health Engineering (Drinking Water)",
        "category": "Water Contamination",
        "weight_districts": ["Indore", "Bhopal", "Gwalior", "Jabalpur"],
        "samples": [
            ("Muddy and foul-smelling drinking water from tap", "Contaminated murky water is coming through main supply line near drain crossing, raising health concerns for children."),
            ("नल से गंदा एवं बदबूदार पानी आने की शिकायत", "पिछले तीन दिनों से पाइपलाइन में नाली का गंदा पानी मिल रहा है, पेयजल दूषित हो गया है।"),
            ("Chlorination issue in municipal water supply", "Drinking water in sector has strong foul odor and sediment after pipeline repair work."),
        ],
    },
    {
        "department": "Public Health Engineering (Drinking Water)",
        "category": "Handpump / Borewell Failure",
        "weight_districts": ["Sagar", "Rewa", "Satna", "Betul", "Chhindwara"],
        "samples": [
            ("Community handpump non-functional in rural hamlet", "Public handpump near primary school has broken cylinder rod for 3 weeks; residents walk 1 km for drinking water."),
            ("ग्रामीण बस्ती का हैंडपंप एवं बोरवेल मोटर खराब", "पिछले दो सप्ताह से हैंडपंप बंद पड़ा है और बोरवेल मोटर जलने से पेयजल संकट गहराया है।"),
        ],
    },
    # Electricity
    {
        "department": "Energy (Electricity)",
        "category": "Transformer Failure",
        "weight_districts": ["Indore", "Gwalior", "Morena", "Ujjain", "Rewa"],
        "samples": [
            ("Repeated distribution transformer burnouts in feeder", "The 100 kVA transformer tripped and burnt twice in three weeks due to overload; entire sector has no power for 20 hours."),
            ("ट्रांसफार्मर बार-बार जलने से बिजली आपूर्ति ठप", "मोहल्ले का ट्रांसफार्मर पिछले महीने में दूसरी बार खराब हो गया है, 24 घंटे से विद्युत आपूर्ति बंद है।"),
            ("Bijli transformer overload se phir kharab ho gaya", "Transformer se tel leak ho raha hai aur rozana fault hone se bijli band rehti hai."),
        ],
    },
    {
        "department": "Energy (Electricity)",
        "category": "Unscheduled Power Cuts",
        "weight_districts": ["Morena", "Satna", "Vidisha", "Khandwa", "Gwalior"],
        "samples": [
            ("Frequent unscheduled 5-hour power cuts every evening", "Daily unannounced feeder tripping between 6 PM and 11 PM is affecting household water pumps and students."),
            ("अघोषित बिजली कटौती और लो वोल्टेज की समस्या", "पिछले 10 दिनों से हर शाम लगातार 4 से 5 घंटे बिजली कटौती हो रही है।"),
        ],
    },
    {
        "department": "Energy (Electricity)",
        "category": "Faulty Lines & Poles",
        "weight_districts": ["Jabalpur", "Chhindwara", "Bhopal"],
        "samples": [
            ("Leaning electric pole with sparking overhead cables", "A tilted 11kV pole near market chowk shows sparking wires during wind; urgent safety inspection needed."),
            ("झूलते बिजली के तार और टेढ़ा खंभा दुर्घटना का खतरा", "स्कूल मार्ग के पास विद्युत खंभा झुक गया है और तारों से चिंगारी निकलती है।"),
        ],
    },
    # Roads
    {
        "department": "Public Works (Roads)",
        "category": "Road Potholes & Surface Damage",
        "weight_districts": ["Jabalpur", "Bhopal", "Indore", "Gwalior", "Satna"],
        "samples": [
            ("Severe potholes on main arterial link road", "Deep potholes along the 2 km link road are causing daily two-wheeler skids and ambulance delays."),
            ("मुख्य सड़क पर बड़े गड्ढे एवं डामर उखड़ने की समस्या", "पिछले दो महीनों से सड़क की मरम्मत नहीं हुई है, गहरे गड्ढों से आए दिन दुर्घटनाएं हो रही हैं।"),
            ("Sadak par bade gaddhe aur tooti puliya", "Heavy truck traffic se main road poori tarah kharab ho gayi hai, school bus nikalna mushkil hai."),
        ],
    },
    {
        "department": "Public Works (Roads)",
        "category": "Waterlogging & Drainage",
        "weight_districts": ["Bhopal", "Indore", "Ujjain", "Ratlam"],
        "samples": [
            ("Blocked stormwater drain causing street waterlogging", "Silted roadside nalla overflows onto residential lane after light showers, damaging road surface."),
            ("नाली जाम होने से सड़क पर जलभराव एवं कीचड़", "मुख्य नाली की सफाई न होने से गंदा पानी सड़क पर बह रहा है और यातायात बाधित है।"),
        ],
    },
    # Healthcare
    {
        "department": "Public Health & Family Welfare (Healthcare)",
        "category": "Medicine Stockout",
        "weight_districts": ["Rewa", "Sagar", "Betul", "Chhindwara", "Khandwa"],
        "samples": [
            ("Essential medicine stockout at Primary Health Centre", "PHC dispensary is out of paracetamol, ORS, and hypertension tablets for two weeks; patients told to buy outside."),
            ("प्राथमिक स्वास्थ्य केंद्र में आवश्यक दवाइयों की भारी कमी", "अस्पताल में बुखार, शुगर और बच्चों की दवाइयां उपलब्ध नहीं हैं, मरीजों को बाहर से खरीदनी पड़ती हैं।"),
        ],
    },
    {
        "department": "Public Health & Family Welfare (Healthcare)",
        "category": "Doctor / Staff Shortage",
        "weight_districts": ["Betul", "Satna", "Morena", "Vidisha"],
        "samples": [
            ("Medical officer absent during OPD hours at CHC", "Community Health Centre lacks regular medical officer coverage after 1 PM, forcing emergency referrals to district hospital."),
            ("सामुदायिक स्वास्थ्य केंद्र में डॉक्टरों की कमी", "ओपीडी समय में डॉक्टर उपलब्ध न होने से ग्रामीण मरीजों को भारी कठिनाई का सामना करना पड़ रहा है।"),
        ],
    },
    {
        "department": "Public Health & Family Welfare (Healthcare)",
        "category": "Ambulance & Emergency Delay",
        "weight_districts": ["Chhindwara", "Rewa", "Khandwa"],
        "samples": [
            ("108 ambulance dispatch delay in remote block", "Emergency maternity ambulance took nearly 95 minutes to arrive from neighboring block due to vehicle breakdown."),
            ("आपातकालीन एम्बुलेंस सेवा में अत्यधिक देरी", "ब्लॉक क्षेत्र में 108 एम्बुलेंस खराब रहने से गंभीर मरीजों को समय पर अस्पताल नहीं पहुंचाया जा सका।"),
        ],
    },
    # School Education
    {
        "department": "School Education",
        "category": "Teacher Shortage",
        "weight_districts": ["Satna", "Rewa", "Morena", "Sagar", "Betul"],
        "samples": [
            ("Single teacher managing four classes at middle school", "Government middle school has two vacant math and science teacher posts since July, affecting board preparation."),
            ("सरकारी विद्यालय में शिक्षकों के पद रिक्त होने की शिकायत", "स्कूल में गणित और विज्ञान के शिक्षक नहीं हैं जिससे छात्रों की पढ़ाई प्रभावित हो रही है।"),
        ],
    },
    {
        "department": "School Education",
        "category": "School Infrastructure & Sanitation",
        "weight_districts": ["Vidisha", "Sehore", "Dewas", "Ratlam"],
        "samples": [
            ("Leaking classroom roof and non-functional school toilets", "Rainwater seeps into Class 5 and 6 rooms and girls' washroom lacks running water."),
            ("विद्यालय भवन की छत टपकना एवं शौचालय मरम्मत आवश्यकता", "स्कूल के कमरों में सीलन और टूटे फर्नीचर के कारण बच्चों को बैठने में परेशानी हो रही है।"),
        ],
    },
    {
        "department": "School Education",
        "category": "Scholarship & Textbook Delay",
        "weight_districts": ["Gwalior", "Jabalpur", "Bhopal"],
        "samples": [
            ("Pending student scholarship verification on portal", "Over 25 students in cluster have not received annual scholarship disbursement despite bank KYC submission."),
            ("छात्रवृत्ति एवं पाठ्यपुस्तक वितरण में विलंब", "नए सत्र के तीन माह बाद भी कई छात्रों को पोर्टल सत्यापन लंबित होने से छात्रवृत्ति नहीं मिली।"),
        ],
    },
    # PDS
    {
        "department": "Food & Civil Supplies (PDS)",
        "category": "Biometric / PoS Machine Failure",
        "weight_districts": ["Ratlam", "Dewas", "Morena", "Sagar", "Khandwa"],
        "samples": [
            ("e-PoS biometric authentication failing repeatedly at FPS", "Fair price shop PoS device fails to verify fingerprints due to weak network, turning away elderly beneficiaries."),
            ("राशन दुकान पर बायोमेट्रिक मशीन खराब होने से अनाज वितरण बाधित", "कोटा दुकान पर अंगूठा सत्यापन न होने से दर्जनों परिवारों को पिछले माह का राशन नहीं मिल पाया।"),
        ],
    },
    {
        "department": "Food & Civil Supplies (PDS)",
        "category": "Short Weighing & Irregular Distribution",
        "weight_districts": ["Morena", "Satna", "Ujjain", "Vidisha"],
        "samples": [
            ("Short weighing and irregular opening hours at ration shop", "Beneficiaries report receiving 2 kg less wheat per card and shop opening only twice a month without notice."),
            ("सरकारी राशन दुकान से कम तौल एवं अनियमित वितरण", "डीलर द्वारा निर्धारित मात्रा से कम गेहूं दिया जा रहा है और दुकान समय पर नहीं खुलती।"),
        ],
    },
]


def seed_database_if_empty(db: Session) -> None:
    if db.query(User).count() == 0:
        demo_users = [
            User(
                username="state.nodal",
                full_name="Dr. Arvind Deshmukh (IAS)",
                email="state.nodal@mp.gov.in",
                hashed_password=hash_password("MpGov@2026"),
                role="state_admin",
                assigned_district="All MP Districts",
                assigned_department="State Public Grievance Cell",
            ),
            User(
                username="collector.bhopal",
                full_name="Smt. Kavita Verma",
                email="collector.bhopal@mp.gov.in",
                hashed_password=hash_password("Bhopal@2026"),
                role="district_officer",
                assigned_district="Bhopal",
                assigned_department="District Administration",
            ),
            User(
                username="analyst.phe",
                full_name="Rohan Tiwari",
                email="analyst.phe@mp.gov.in",
                hashed_password=hash_password("Analyst@2026"),
                role="department_analyst",
                assigned_district="All MP Districts",
                assigned_department="Public Health Engineering (Drinking Water)",
            ),
            User(
                username="auditor.gov",
                full_name="Meera Kulkarni",
                email="auditor.gov@mp.gov.in",
                hashed_password=hash_password("Audit@2026"),
                role="governance_auditor",
                assigned_district="All MP Districts",
                assigned_department="Governance & Compliance Wing",
            ),
        ]
        db.add_all(demo_users)
        db.commit()

    if db.query(SystemSetting).count() == 0:
        defaults = [
            SystemSetting(
                key="duplicate_similarity_threshold",
                value="0.45",
                description="Cosine similarity cutoff for flagging potential duplicate complaints",
            ),
            SystemSetting(
                key="cluster_min_size",
                value="3",
                description="Minimum grouped complaints required to surface an AI root-cause cluster",
            ),
            SystemSetting(
                key="auto_pii_redaction",
                value="true",
                description="Automatically mask phone numbers, 12-digit IDs, and emails in grievance text",
            ),
            SystemSetting(
                key="human_in_the_loop_required",
                value="true",
                description="Prohibit automated disciplinary action; require officer verification on AI hypotheses",
            ),
        ]
        db.add_all(defaults)
        db.commit()

    if db.query(Complaint).count() > 0:
        existing = db.query(Complaint).order_by(Complaint.id.asc()).limit(180).all()
        classifier_service.retrain_with_records(
            [(f"{c.title} {c.description}", c.department, c.category) for c in existing]
        )
        return

    rng = random.Random(202611)
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    district_names = list(MP_DISTRICTS.keys())

    # Generate 230 realistic synthetic complaints over the past 6 months (plus current month),
    # with rising trends in Drinking Water, Electricity, and PDS to make forecasting rich and realistic.
    complaints_to_create: list[Complaint] = []
    # Anchor first complaint codes for repeat linkage
    anchor_by_key: dict[tuple[str, str], str] = {}

    total_records = 230
    for i in range(1, total_records + 1):
        # Bias slightly toward recent months so predictive trend analysis detects emerging spikes
        month_bucket = rng.choices([6, 5, 4, 3, 2, 1, 0], weights=[8, 10, 12, 14, 16, 19, 21])[0]
        day_offset = rng.randint(0, 27)
        submitted_at = (now - timedelta(days=month_bucket * 30 + day_offset, hours=rng.randint(1, 20)))

        # Pick scenario; give extra recent weight to Drinking Water, Transformer Failure, and PDS Biometric
        if month_bucket <= 1 and rng.random() < 0.42:
            scenario = rng.choice(SCENARIO_TEMPLATES[:4] + SCENARIO_TEMPLATES[-2:])
        else:
            scenario = rng.choice(SCENARIO_TEMPLATES)

        dept = scenario["department"]
        cat = scenario["category"]

        if rng.random() < 0.72:
            district = rng.choice(scenario["weight_districts"])
        else:
            district = rng.choice(district_names)

        block_ward = f"Block/Ward {rng.choice(MP_DISTRICTS[district]['blocks'])}"
        title, desc = rng.choice(scenario["samples"])

        # Add subtle realistic variation so TF-IDF similarity is realistic rather than 100% identical strings
        suffix_variants = [
            f" Reported near {block_ward}, {district}.",
            f" Multiple households in {block_ward} affected.",
            f" Follow-up filed for {block_ward} area.",
            "",
        ]
        full_desc = f"{desc}{rng.choice(suffix_variants)}"

        lang = detect_language(f"{title} {full_desc}")
        sent_label, sent_score = analyze_sentiment(full_desc)
        keywords = extract_keywords(f"{title} {full_desc}")
        pred = classifier_service.predict(f"{title} {full_desc}", sent_label)

        # Older complaints have higher resolution probability than newest month
        if month_bucket >= 3:
            status = rng.choices(["Resolved", "In Progress", "Pending", "Escalated"], weights=[72, 12, 10, 6])[0]
        elif month_bucket >= 1:
            status = rng.choices(["Resolved", "In Progress", "Pending", "Escalated"], weights=[48, 22, 22, 8])[0]
        else:
            status = rng.choices(["Resolved", "In Progress", "Pending", "Escalated"], weights=[22, 28, 36, 14])[0]

        resolved_at = (
            submitted_at + timedelta(days=rng.randint(2, 18))
            if status == "Resolved"
            else None
        )
        if resolved_at and resolved_at > now:
            resolved_at = now - timedelta(hours=3)

        priority = pred["suggested_priority"]
        if status == "Escalated" and priority not in ("Critical", "High"):
            priority = "High"

        code = f"MP-2026-{i:04d}"
        key = (district, cat)
        is_repeat = False
        dup_of = None
        sim_score = None
        if key in anchor_by_key and rng.random() < 0.58:
            is_repeat = True
            dup_of = anchor_by_key[key]
            sim_score = round(rng.uniform(0.64, 0.91), 2)
        elif key not in anchor_by_key:
            anchor_by_key[key] = code

        complaints_to_create.append(
            Complaint(
                complaint_code=code,
                citizen_ref=f"CIT-SYNTH-{1000 + i}",
                title=title,
                description=full_desc,
                language=lang,
                district=district,
                block_ward=block_ward,
                department=dept,
                category=cat,
                status=status,
                priority=priority,
                is_repeat=is_repeat,
                duplicate_of_code=dup_of,
                similarity_score=sim_score,
                sentiment_label=sent_label,
                sentiment_score=sent_score,
                ai_predicted_department=pred["predicted_department"],
                ai_predicted_category=pred["predicted_category"],
                ai_confidence=pred["confidence"],
                keywords_json=json.dumps(keywords, ensure_ascii=False),
                submitted_at=submitted_at,
                resolved_at=resolved_at,
                updated_at=resolved_at or submitted_at,
            )
        )

    db.add_all(complaints_to_create)
    db.commit()

    # Retrain classifier slightly with seeded domain records
    all_complaints = db.query(Complaint).order_by(Complaint.id.asc()).all()
    classifier_service.retrain_with_records(
        [(f"{c.title} {c.description}", c.department, c.category) for c in all_complaints[:180]]
    )

    # Run Root Cause Clustering
    clusters, comp_to_cluster = generate_root_cause_clusters(all_complaints, min_cluster_size=3)
    db.add_all(clusters)
    db.commit()

    # Link complaints to persisted cluster IDs
    persisted_clusters = db.query(RootCauseCluster).order_by(RootCauseCluster.id.asc()).all()
    for comp in all_complaints:
        c_idx = comp_to_cluster.get(comp.id)
        if c_idx is not None and c_idx < len(persisted_clusters):
            comp.cluster_id = persisted_clusters[c_idx].id
    db.commit()

    # Seed AI Recommendations / Interventions
    interventions = build_interventions_from_clusters(persisted_clusters)
    db.add_all(interventions)
    db.commit()

    # Initial governance audit logs
    audit_entries = [
        AuditLog(
            actor_username="system.bootstrap",
            actor_role="state_admin",
            action="SYNTHETIC_DATASET_SEEDED",
            resource_type="Complaint",
            resource_id="BATCH-230",
            details="Loaded 230 anonymized synthetic MP citizen grievances across 16 districts and 6 departments.",
        ),
        AuditLog(
            actor_username="system.bootstrap",
            actor_role="department_analyst",
            action="AI_ROOT_CAUSE_CLUSTERING",
            resource_type="RootCauseCluster",
            resource_id=f"{len(persisted_clusters)}-CLUSTERS",
            details="Generated explainable AI root-cause hypotheses with officer verification flags.",
        ),
        AuditLog(
            actor_username="collector.bhopal",
            actor_role="district_officer",
            action="INTERVENTION_VERIFIED",
            resource_type="Intervention",
            resource_id="INT-2026-001",
            details="Reviewed AI water-supply hypothesis and logged completed valve & schedule intervention.",
        ),
    ]
    db.add_all(audit_entries)
    db.commit()
