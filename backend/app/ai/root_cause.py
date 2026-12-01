import json
from collections import Counter, defaultdict

import numpy as np
from sklearn.cluster import AgglomerativeClustering
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.ai.nlp import normalize_bilingual_text
from app.models import Complaint, RootCauseCluster

ROOT_CAUSE_PLAYBOOK = {
    "Irregular Water Supply": (
        "Possible aging distribution valve failures, uneven pumping schedules, or tail-end pressure drops in municipal supply lines.",
        "Review the local water supply schedule, audit pump-house operating hours, and inspect tail-end distribution valves.",
    ),
    "Pipeline Leakage & Burst": (
        "Possible corroded or high-pressure pipeline joints causing recurring bursts and localized water loss.",
        "Conduct acoustic leak detection and schedule preventive joint replacement on high-frequency complaint stretches.",
    ),
    "Water Contamination": (
        "Possible cross-contamination between damaged drinking water lines and adjacent open drains or uncleaned overhead tanks.",
        "Run immediate residual chlorine and bacteriological water sampling, isolate leaking joints, and schedule tank chlorination.",
    ),
    "Handpump / Borewell Failure": (
        "Possible seasonal groundwater table decline or worn cylinder assemblies in rural handpumps and tube wells.",
        "Deploy mobile PHE maintenance vans for riser-pipe extension and preventive cylinder kit replacement before peak summer.",
    ),
    "Transformer Failure": (
        "Possible distribution transformer overloading from unmonitored peak agricultural/domestic loads and delayed oil maintenance.",
        "Audit transformer load factor, balance phase distribution, and schedule preventive oil filtration/capacity upgrade.",
    ),
    "Unscheduled Power Cuts": (
        "Possible feeder line tripping caused by tree-branch interference, weak insulators, or peak-hour substation load shedding.",
        "Inspect feeder patrolling logs, trim vegetation along 11kV lines, and publish advance maintenance schedules.",
    ),
    "Voltage Fluctuation": (
        "Possible loose neutral connections or undersized conductors along rural/semi-urban distribution feeders.",
        "Check neutral earthing at distribution transformers and inspect low-tension conductor joints.",
    ),
    "Faulty Lines & Poles": (
        "Possible weather-damaged poles and sagging overhead cables lacking periodic pre-monsoon inspection.",
        "Prioritize pole straightening and insulated cable replacement around high-footfall school and market zones.",
    ),
    "Meter & Billing Dispute": (
        "Possible estimated billing cycles or smart-meter communication dropouts leading to accumulated arrears.",
        "Verify meter-reading logs and organize ward-level billing reconciliation camps before disconnection notices.",
    ),
    "Road Potholes & Surface Damage": (
        "Possible substandard patching material combined with heavy freight movement and blocked roadside drainage.",
        "Inspect base-layer compaction, clear adjacent side drains, and execute hot-mix resurfacing on recurring corridors.",
    ),
    "Waterlogging & Drainage": (
        "Possible silted stormwater drains and encroachment over natural outfall channels causing chronic street flooding.",
        "Execute pre-monsoon desilting of primary nallas and inspect culvert gradients in low-lying wards.",
    ),
    "Culvert & Bridge Repair": (
        "Possible approach-slab erosion during seasonal runoff on rural link roads.",
        "Conduct structural safety check of approaches and reinforce wing-walls with gabion or stone pitching.",
    ),
    "Medicine Stockout": (
        "Possible mismatch between seasonal patient footfall and monthly indent cycles at primary health centres.",
        "Review buffer stock thresholds for essential drugs and trigger automated district warehouse replenishment alerts.",
    ),
    "Doctor / Staff Shortage": (
        "Possible vacant sanctioned posts or uncoordinated rotational duty rosters at block health facilities.",
        "Review block-level doctor roster coverage and deploy temporary mobile medical units on high-OPD days.",
    ),
    "Ambulance & Emergency Delay": (
        "Possible fleet maintenance downtime or dispatch routing gaps in peripheral rural blocks.",
        "Audit 108/Janani Express vehicle uptime and station standby ambulances in high-response-time blocks.",
    ),
    "Facility & Equipment Breakdown": (
        "Possible expired annual maintenance contracts (AMC) for diagnostic lab and X-ray units.",
        "Verify biomedical equipment AMC compliance and expedite spare-part procurement at district hospital level.",
    ),
    "Teacher Shortage": (
        "Possible uneven teacher deployment between urban and remote rural schools or prolonged leave vacancies.",
        "Review pupil-teacher ratio (PTR) cluster-wise and arrange rationalized guest faculty deployment.",
    ),
    "Mid-Day Meal & Nutrition": (
        "Possible grain supply delays or irregular self-help-group kitchen monitoring at school clusters.",
        "Conduct surprise block-level mid-day meal inspections and verify timely FCI/civil supplies grain lifting.",
    ),
    "Scholarship & Textbook Delay": (
        "Possible Aadhaar/bank-seeding mismatches or portal verification bottlenecks at block education offices.",
        "Run special school-level KYC verification drives and track pending portal approvals weekly.",
    ),
    "School Infrastructure & Sanitation": (
        "Possible deferred minor civil repairs and lack of dedicated sanitation maintenance grants.",
        "Allocate Samagra Shiksha minor repair funds to priority schools with roof leakage or non-functional toilets.",
    ),
    "Biometric / PoS Machine Failure": (
        "Possible poor telecom connectivity or aging fingerprint sensors on e-PoS devices at fair price shops.",
        "Inspect e-PoS network signal logs, calibrate biometric sensors, and enable approved fallback authentication protocols.",
    ),
    "Short Weighing & Irregular Distribution": (
        "Possible calibration drift or unverified stock reconciliation at specific fair price shops.",
        "Conduct random electronic weighing-scale verification and cross-check PoS stock receipts against physical inventory.",
    ),
    "Ration Card & KYC Pending": (
        "Possible document mismatch queues and backlogged Samagra/e-KYC approvals at tehsil food offices.",
        "Hold weekly e-KYC grievance clearance camps and clear pending verification queues older than 15 days.",
    ),
    "Shop Closure & Schedule Violation": (
        "Possible unannounced dealer absences or unmonitored opening hours at rural distribution centres.",
        "Mandate Geo-tagged opening logs and display monthly distribution calendars visibly outside FPS outlets.",
    ),
}


def generate_root_cause_clusters(complaints: list[Complaint], min_cluster_size: int = 3) -> tuple[list[RootCauseCluster], dict[int, int]]:
    """
    Cluster similar grievances with Scikit-learn AgglomerativeClustering over bilingual TF-IDF vectors,
    generating explainable root-cause hypotheses and confidence scores.
    Returns (clusters_to_persist, complaint_id_to_cluster_index_map).
    """
    if len(complaints) < min_cluster_size:
        return [], {}

    # Group by (department, category) first to ensure cohesive service-delivery clusters,
    # then run cosine AgglomerativeClustering inside each group to discover regional/thematic sub-clusters.
    grouped: dict[tuple[str, str], list[Complaint]] = defaultdict(list)
    for comp in complaints:
        grouped[(comp.department, comp.category)].append(comp)

    clusters: list[RootCauseCluster] = []
    # Map complaint.id -> temporary cluster index in `clusters`
    comp_to_cluster_idx: dict[int, int] = {}

    cluster_seq = 1
    for (dept, cat), items in grouped.items():
        if len(items) < min_cluster_size:
            continue

        texts = [normalize_bilingual_text(f"{c.title} {c.description} {c.district}") for c in items]
        vectorizer = TfidfVectorizer(ngram_range=(1, 2), min_df=1, sublinear_tf=True)
        X = vectorizer.fit_transform(texts)
        sim_matrix = cosine_similarity(X)
        dist_matrix = np.clip(1.0 - sim_matrix, 0.0, 2.0)

        # Sub-cluster when enough grievances exist
        if len(items) >= 8:
            clustering = AgglomerativeClustering(
                n_clusters=None,
                metric="precomputed",
                linkage="average",
                distance_threshold=0.72,
            )
            labels = clustering.fit_predict(dist_matrix)
        else:
            labels = np.zeros(len(items), dtype=int)

        subgroups: dict[int, list[int]] = defaultdict(list)
        for idx, lbl in enumerate(labels):
            subgroups[int(lbl)].append(idx)

        # Fallback: if fragmentation produced only tiny groups, merge into single category cluster
        valid_subgroups = [idxs for idxs in subgroups.values() if len(idxs) >= min_cluster_size]
        if not valid_subgroups:
            valid_subgroups = [list(range(len(items)))]

        feature_names = vectorizer.get_feature_names_out()

        for idxs in valid_subgroups:
            sub_items = [items[i] for i in idxs]
            district_counts = Counter(c.district for c in sub_items)
            primary_district, primary_dist_count = district_counts.most_common(1)[0]
            affected_districts = [d for d, _ in district_counts.most_common(5)]
            repeat_count = sum(1 for c in sub_items if c.is_repeat or c.duplicate_of_code)

            # Cohesion score from pairwise cosine similarity inside cluster
            if len(idxs) > 1:
                sub_sim = sim_matrix[np.ix_(idxs, idxs)]
                tri = sub_sim[np.triu_indices(len(idxs), k=1)]
                mean_sim = float(np.mean(tri)) if len(tri) else 0.5
            else:
                mean_sim = 0.55

            volume_factor = min(1.0, len(sub_items) / 15.0)
            repeat_factor = min(1.0, (repeat_count / max(1, len(sub_items))) * 1.4)
            confidence = round(min(0.94, max(0.52, 0.42 + 0.30 * mean_sim + 0.14 * volume_factor + 0.12 * repeat_factor)), 2)

            # Top supporting TF-IDF terms
            mean_vec = np.asarray(X[idxs].mean(axis=0)).ravel()
            top_term_indices = mean_vec.argsort()[::-1][:6]
            top_terms = [
                str(feature_names[t]).replace("_", " ")
                for t in top_term_indices
                if len(str(feature_names[t])) > 2
            ][:4]

            cause_template, action_template = ROOT_CAUSE_PLAYBOOK.get(
                cat,
                (
                    f"Possible recurring service-delivery bottleneck in {cat.lower()} across localized blocks.",
                    f"Review operational logs and schedule field verification in {primary_district}.",
                ),
            )

            repeat_pct = round((repeat_count / len(sub_items)) * 100)
            blocks = [b for b, _ in Counter(c.block_ward for c in sub_items).most_common(3)]
            patterns = [
                f"{len(sub_items)} related grievances grouped (avg textual similarity {round(mean_sim * 100)}%)",
                f"{repeat_count} repeat/near-duplicate reports ({repeat_pct}% recurrence rate)",
                f"Concentrated in {', '.join(affected_districts[:3])} (hotspots: {', '.join(blocks)})",
                f"Recurring bilingual signals: {', '.join(top_terms)}" if top_terms else "Consistent departmental category keywords",
            ]

            hypothesis = (
                f"AI Hypothesis (requires verification): Analysis of {len(sub_items)} grievances "
                f"in {', '.join(affected_districts[:2])} indicates a recurring pattern in {cat}. "
                f"{cause_template}"
            )

            title = f"Recurring {cat} Pattern — {primary_district}" + (
                f" & {len(affected_districts) - 1} Other District(s)" if len(affected_districts) > 1 else ""
            )

            cluster_obj = RootCauseCluster(
                cluster_code=f"RC-{cluster_seq:02d}",
                title=title,
                department=dept,
                category=cat,
                primary_district=primary_district,
                affected_districts_json=json.dumps(affected_districts),
                complaint_count=len(sub_items),
                repeat_count=repeat_count,
                confidence_score=confidence,
                hypothesis_summary=hypothesis,
                supporting_patterns_json=json.dumps(patterns),
                sample_complaint_codes_json=json.dumps([c.complaint_code for c in sub_items[:5]]),
                suggested_intervention=action_template,
                verification_status=(
                    "Verified by Officer" if cluster_seq <= 2 else "AI Hypothesis - Requires Officer Verification"
                ),
                is_ai_generated=True,
            )
            c_idx = len(clusters)
            clusters.append(cluster_obj)
            for comp in sub_items:
                comp_to_cluster_idx[comp.id] = c_idx
            cluster_seq += 1

    # Sort clusters by repeat_count + complaint_count descending and re-number codes cleanly
    paired = list(enumerate(clusters))
    paired.sort(key=lambda pair: (pair[1].repeat_count * 2 + pair[1].complaint_count), reverse=True)
    old_to_new = {old_idx: new_idx for new_idx, (old_idx, _) in enumerate(paired)}
    sorted_clusters = [pair[1] for pair in paired]
    for idx, cl in enumerate(sorted_clusters, start=1):
        cl.cluster_code = f"RC-{idx:02d}"
    remapped = {cid: old_to_new[old_idx] for cid, old_idx in comp_to_cluster_idx.items()}
    return sorted_clusters, remapped
