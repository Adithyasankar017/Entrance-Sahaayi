import json
import os
from typing import Dict, Any, List, Optional

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(os.path.dirname(BASE_DIR), "data")
CUTOFFS_FILE = os.path.join(DATA_DIR, "college_cutoffs.json")
ALLOTMENT_CUTOFFS_FILE = os.path.join(DATA_DIR, "keam_allotment_cutoffs.json")

CATEGORIES = ["General", "OBC", "EWS", "SC", "ST"]
DOMICILE_OPTIONS = ["All", "Home State", "All India"]
GENDER_OPTIONS = ["Gender-Neutral", "Female-Only"]

EXAM_DISPLAY_LABELS = {
    "KEAM": "KEAM Engineering (Allotment PDFs)",
    "KEAM Architecture": "KEAM Architecture (Allotment PDFs)",
    "KEAM B.Pharm": "KEAM B.Pharm (Allotment PDFs)",
    "KEAM MBBS/BDS": "KEAM MBBS / BDS (Allotment PDFs)",
    "KEAM AYUSH/Allied": "KEAM AYUSH & Allied (Allotment PDFs)",
    "JEE Main": "JEE Main College Predictor",
    "GATE": "GATE College Predictor with PSU Chances",
    "NEET-UG": "NEET College Predictor",
    "NEET PG": "NEET PG College Predictor",
    "MHT CET": "MHT CET College Predictor",
    "TS EAMCET": "TS EAMCET College Predictor",
    "AP EAMCET": "AP EAMCET College Predictor",
    "CLAT": "CLAT College Predictor",
}

PREFERRED_EXAM_ORDER = [
    "KEAM", "KEAM Architecture", "KEAM B.Pharm", "KEAM MBBS/BDS", "KEAM AYUSH/Allied",
    "JEE Main", "GATE", "NEET-UG", "NEET PG", "MHT CET", "TS EAMCET", "AP EAMCET", "CLAT",
]


def load_college_cutoffs(file_path: Optional[str] = None) -> Dict[str, Any]:
    """
    Loads college cutoff data. When using the default path, automatically merges
    real extracted allotment cutoffs from `data/keam_allotment_cutoffs.json`
    (replacing older placeholder KEAM rows while preserving all other exams).
    """
    path = file_path or CUTOFFS_FILE
    base_data: Dict[str, Any] = {"metadata": {"disclaimer": "No cutoff dataset found."}, "colleges": []}
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            base_data = json.load(f)

    # If a custom file_path was passed (e.g., unit tests), do not mix in default allotment file
    if file_path is not None or not os.path.exists(ALLOTMENT_CUTOFFS_FILE):
        return base_data

    try:
        with open(ALLOTMENT_CUTOFFS_FILE, "r", encoding="utf-8") as f:
            allot_data = json.load(f)
        allot_colleges = allot_data.get("colleges", [])
        if not allot_colleges:
            return base_data

        allot_exams = {c.get("exam", "").lower() for c in allot_colleges if c.get("exam")}
        kept_base = [c for c in base_data.get("colleges", []) if c.get("exam", "").lower() not in allot_exams]
        merged = allot_colleges + kept_base

        merged_meta = dict(base_data.get("metadata", {}))
        allot_meta = allot_data.get("metadata", {})
        merged_meta["allotment_pdfs_active"] = True
        merged_meta["allotment_entries_count"] = len(allot_colleges)
        merged_meta["allotment_source_files"] = allot_meta.get("source_files", [])
        merged_meta["allotment_generated_at"] = allot_meta.get("generated_at", "")
        merged_meta["disclaimer"] = allot_meta.get("disclaimer") or merged_meta.get("disclaimer", "")
        return {"metadata": merged_meta, "colleges": merged}
    except Exception:
        return base_data


def get_predictor_metadata(file_path: Optional[str] = None) -> Dict[str, Any]:
    data = load_college_cutoffs(file_path)
    colleges = data.get("colleges", [])
    raw_exams = {c["exam"] for c in colleges if c.get("exam")}
    exams = [e for e in PREFERRED_EXAM_ORDER if e in raw_exams] + sorted(raw_exams - set(PREFERRED_EXAM_ORDER))
    branches_by_exam: Dict[str, List[str]] = {}
    types_by_exam: Dict[str, List[str]] = {}

    for exam in exams:
        exam_rows = [c for c in colleges if c.get("exam") == exam]
        branches_by_exam[exam] = sorted({c["branch"] for c in exam_rows if c.get("branch")})
        types_by_exam[exam] = sorted({c["type"] for c in exam_rows if c.get("type")})

    meta = data.get("metadata", {})
    return {
        "exams": exams,
        "exam_labels": EXAM_DISPLAY_LABELS,
        "categories": CATEGORIES,
        "domiciles": DOMICILE_OPTIONS,
        "genders": GENDER_OPTIONS,
        "branches_by_exam": branches_by_exam,
        "types_by_exam": types_by_exam,
        "disclaimer": meta.get("disclaimer", ""),
        "total_entries": len(colleges),
        "allotment_pdfs_active": bool(meta.get("allotment_pdfs_active", False)),
        "allotment_entries_count": int(meta.get("allotment_entries_count", 0)),
        "allotment_source_files": meta.get("allotment_source_files", []),
        "allotment_generated_at": meta.get("allotment_generated_at", ""),
    }


def _classify_admission_chance(rank: int, closing_rank: int) -> Optional[Dict[str, str]]:
    """
    Classifies admission probability comparing student rank against an indicative closing rank.
    Lower rank number is better.
    """
    if closing_rank <= 0:
        return None
    ratio = rank / closing_rank
    if ratio <= 0.85:
        return {
            "tier": "safe",
            "label": "High Chance (Safe)",
            "advice": "Comfortably within the indicative closing rank. Great backup / secure option."
        }
    if ratio <= 1.10:
        return {
            "tier": "target",
            "label": "Moderate Chance (Target)",
            "advice": "Close to the indicative closing rank. Good chance in Phase 2 / later rounds."
        }
    if ratio <= 1.35:
        return {
            "tier": "reach",
            "label": "Ambitious (Reach)",
            "advice": "Slightly beyond the typical closing rank. Worth placing higher as a dream option."
        }
    return None


def predict_colleges(
    exam: str,
    rank: int,
    category: str = "General",
    branch: Optional[str] = "All",
    college_type: Optional[str] = "All",
    domicile: Optional[str] = "All",
    gender: Optional[str] = "Gender-Neutral",
    file_path: Optional[str] = None,
) -> Dict[str, Any]:
    if not exam or not exam.strip():
        raise ValueError("Please select an entrance exam.")
    if rank is None or int(rank) < 1:
        raise ValueError("Please enter a valid positive rank (1 or greater).")

    rank_val = int(rank)
    exam_clean = exam.strip()
    cat_clean = category.strip() if category and category.strip() in CATEGORIES else "General"
    branch_clean = (branch or "All").strip()
    type_clean = (college_type or "All").strip()
    domicile_clean = (domicile or "All").strip()
    gender_clean = (gender or "Gender-Neutral").strip()
    if domicile_clean not in DOMICILE_OPTIONS:
        domicile_clean = "All"
    if gender_clean not in GENDER_OPTIONS:
        gender_clean = "Gender-Neutral"

    data = load_college_cutoffs(file_path)
    colleges = data.get("colleges", [])

    predictions: List[Dict[str, Any]] = []
    safe_count = 0
    target_count = 0
    reach_count = 0

    for entry in colleges:
        if entry.get("exam", "").lower() != exam_clean.lower():
            continue
        if branch_clean.lower() != "all" and entry.get("branch", "").lower() != branch_clean.lower():
            continue
        if type_clean.lower() != "all" and entry.get("type", "").lower() != type_clean.lower():
            continue

        quota_lower = entry.get("quota", "").lower()
        if domicile_clean == "Home State":
            if not any(k in quota_lower for k in ["home", "state", "hs", "sm", "ts", "ap", "ms"]):
                continue
        elif domicile_clean == "All India":
            if not any(k in quota_lower for k in ["all india", "aiq", "air", "os", "deemed", "psu", "ccmt"]):
                continue

        closing_map = entry.get("closing_ranks", {})
        base_closing_rank = closing_map.get(cat_clean)
        if base_closing_rank is None:
            base_closing_rank = closing_map.get("General")
        if not base_closing_rank:
            continue

        effective_closing_rank = int(base_closing_rank)
        adjustment_note = ""
        # Indicative female supernumerary pool adjustment for eligible engineering/central seats
        if gender_clean == "Female-Only" and entry.get("type") in ["Central Institute", "Government", "Govt-Aided"] and exam_clean in ["JEE Main", "KEAM", "MHT CET", "TS EAMCET", "AP EAMCET"]:
            effective_closing_rank = int(round(effective_closing_rank * 1.18))
            adjustment_note = "Includes indicative ~18% Female-Only pool relaxation"

        # Indicative Home State slight advantage on dual Home/All-India entries
        if domicile_clean == "Home State" and "home" in quota_lower and "all india" in quota_lower:
            effective_closing_rank = int(round(effective_closing_rank * 1.15))
            adjustment_note = (adjustment_note + "; " if adjustment_note else "") + "Includes indicative Home State advantage"

        chance = _classify_admission_chance(rank_val, effective_closing_rank)
        if not chance:
            continue

        if chance["tier"] == "safe":
            safe_count += 1
        elif chance["tier"] == "target":
            target_count += 1
        else:
            reach_count += 1

        predictions.append({
            "id": entry["id"],
            "exam": entry["exam"],
            "college": entry["college"],
            "location": entry["location"],
            "type": entry["type"],
            "branch": entry["branch"],
            "quota": entry["quota"],
            "fee_estimate": entry["fee_estimate"],
            "category": cat_clean,
            "domicile": domicile_clean,
            "gender": gender_clean,
            "opening_rank": entry.get("opening_rank"),
            "closing_rank": effective_closing_rank,
            "allotted_count": entry.get("allotted_count"),
            "phase": entry.get("phase", ""),
            "source_file": entry.get("source_file", ""),
            "from_uploaded_pdf": bool(entry.get("from_uploaded_pdf", False)),
            "rank_gap": effective_closing_rank - rank_val,
            "adjustment_note": adjustment_note,
            "chance_tier": chance["tier"],
            "chance_label": chance["label"],
            "chance_advice": chance["advice"],
        })

    # Order for counselling clarity: Ambitious (top picks) -> Target -> Safe (backups)
    tier_order = {"reach": 0, "target": 1, "safe": 2}
    predictions.sort(key=lambda item: (tier_order.get(item["chance_tier"], 3), item["closing_rank"]))

    counselling_tip = (
        "Option Registration Tip: Place your preferred Ambitious choices at the top, "
        "followed by Moderate (Target) choices, and keep High Chance (Safe) colleges at the bottom as reliable backups."
    )
    exam_upper = exam_clean.upper()
    if exam_upper.startswith("KEAM"):
        counselling_tip += " On the CEE Kerala CAP portal, always submit options strictly in order of your true preference — you are allotted the highest-ranked choice available for your rank."
    elif exam_upper == "JEE MAIN":
        counselling_tip += " In JoSAA / CSAB counselling, check both Home State (HS), Other State (OS), and Female-Only supernumerary seat closing ranks before locking your preference list."
    elif exam_upper in ["NEET-UG", "NEET PG"]:
        counselling_tip += " Compare fees carefully between Government (AIQ / State Quota) and Private / Deemed colleges before finalizing your MCC or State preference order."
    elif exam_upper == "GATE":
        counselling_tip += " PSU shortlisting (ONGC, IOCL, NTPC, POWERGRID) typically opens separately from CCMT/COAP M.Tech admissions — apply to each PSU portal directly using your GATE score/rank."
    elif exam_upper == "CLAT":
        counselling_tip += " Verify state domicile seat reservations at each NLU (for example Kerala domicile at NUALS Kochi) during the Consortium of NLUs preference window."

    return {
        "query": {
            "exam": exam_clean,
            "rank": rank_val,
            "category": cat_clean,
            "branch": branch_clean,
            "college_type": type_clean,
            "domicile": domicile_clean,
            "gender": gender_clean,
        },
        "summary": {
            "total": len(predictions),
            "safe_count": safe_count,
            "target_count": target_count,
            "reach_count": reach_count,
        },
        "predictions": predictions,
        "counselling_tip": counselling_tip,
        "disclaimer": data.get("metadata", {}).get("disclaimer", ""),
    }
