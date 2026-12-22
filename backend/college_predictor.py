import json
import os
from typing import Dict, Any, List, Optional

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(os.path.dirname(BASE_DIR), "data")
CUTOFFS_FILE = os.path.join(DATA_DIR, "college_cutoffs.json")

CATEGORIES = ["General", "OBC", "EWS", "SC", "ST"]


def load_college_cutoffs(file_path: Optional[str] = None) -> Dict[str, Any]:
    path = file_path or CUTOFFS_FILE
    if not os.path.exists(path):
        return {"metadata": {"disclaimer": "No cutoff dataset found."}, "colleges": []}
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def get_predictor_metadata(file_path: Optional[str] = None) -> Dict[str, Any]:
    data = load_college_cutoffs(file_path)
    colleges = data.get("colleges", [])
    exams = sorted({c["exam"] for c in colleges if c.get("exam")})
    branches_by_exam: Dict[str, List[str]] = {}
    types_by_exam: Dict[str, List[str]] = {}

    for exam in exams:
        exam_rows = [c for c in colleges if c.get("exam") == exam]
        branches_by_exam[exam] = sorted({c["branch"] for c in exam_rows if c.get("branch")})
        types_by_exam[exam] = sorted({c["type"] for c in exam_rows if c.get("type")})

    return {
        "exams": exams,
        "categories": CATEGORIES,
        "branches_by_exam": branches_by_exam,
        "types_by_exam": types_by_exam,
        "disclaimer": data.get("metadata", {}).get("disclaimer", ""),
        "total_entries": len(colleges),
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

        closing_map = entry.get("closing_ranks", {})
        closing_rank = closing_map.get(cat_clean)
        if closing_rank is None:
            closing_rank = closing_map.get("General")
        if not closing_rank:
            continue

        chance = _classify_admission_chance(rank_val, int(closing_rank))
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
            "closing_rank": int(closing_rank),
            "rank_gap": int(closing_rank) - rank_val,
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
    if exam_clean.upper() == "KEAM":
        counselling_tip += " On the CEE Kerala CAP portal, always submit options strictly in order of your true preference — you are allotted the highest-ranked choice available for your rank."
    elif exam_clean.upper() == "JEE MAIN":
        counselling_tip += " In JoSAA / CSAB counselling, check both Home State (HS) and Other State (OS) closing ranks before locking your preference list."
    elif exam_clean.upper() == "NEET-UG":
        counselling_tip += " Compare fees carefully between Government (15% AIQ / 85% State) and Private / Deemed colleges before finalizing your MCC or State preference order."

    return {
        "query": {
            "exam": exam_clean,
            "rank": rank_val,
            "category": cat_clean,
            "branch": branch_clean,
            "college_type": type_clean,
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
