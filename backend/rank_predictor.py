import json
import os
from typing import Dict, Any, List, Optional, Tuple

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(os.path.dirname(BASE_DIR), "data")
ALLOTMENT_STATS_FILE = os.path.join(DATA_DIR, "keam_rank_stats.json")
ALLOTMENT_CUTOFFS_FILE = os.path.join(DATA_DIR, "keam_allotment_cutoffs.json")


def load_allotment_rank_stats() -> Dict[str, Any]:
    if not os.path.exists(ALLOTMENT_STATS_FILE):
        return {}
    try:
        with open(ALLOTMENT_STATS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def _count_matching_allotment_options(exam_name: str, rank_val: int, category: str = "General") -> Dict[str, Any]:
    if not os.path.exists(ALLOTMENT_CUTOFFS_FILE):
        return {}
    try:
        with open(ALLOTMENT_CUTOFFS_FILE, "r", encoding="utf-8") as f:
            payload = json.load(f)
        matched = 0
        colleges = set()
        for row in payload.get("colleges", []):
            if row.get("exam") != exam_name:
                continue
            cr = (row.get("closing_ranks") or {}).get(category) or (row.get("closing_ranks") or {}).get("General")
            if cr and rank_val <= int(cr):
                matched += 1
                colleges.add(row.get("college"))
        return {
            "matching_options": matched,
            "matching_colleges": len(colleges),
            "sample_colleges": sorted(colleges)[:4],
        }
    except Exception:
        return {}

EXAM_CONFIGS: List[Dict[str, Any]] = [
    {
        "id": "JEE Main",
        "label": "JEE Main Rank Predictor",
        "score_label": "Expected JEE Main Score (out of 300)",
        "max_score": 300,
        "min_score": -75,
        "supports_difficulty": True,
        "placeholder": "e.g. 165",
        "note": "Based on 300-mark CBT pattern (~13–14 Lakh unique candidates indicative baseline).",
    },
    {
        "id": "GATE",
        "label": "GATE Score Predictor",
        "score_label": "Expected GATE Marks (out of 100)",
        "max_score": 100,
        "min_score": 0,
        "supports_difficulty": True,
        "placeholder": "e.g. 58",
        "note": "Estimates normalized GATE Score (out of 1000) and indicative rank band across core papers.",
    },
    {
        "id": "NEET-UG",
        "label": "NEET Rank Predictor",
        "score_label": "Expected NEET-UG Score (out of 720)",
        "max_score": 720,
        "min_score": -180,
        "supports_difficulty": True,
        "placeholder": "e.g. 610",
        "note": "Based on 720-mark OMR pattern (200 questions, 180 to attempt; +4 / -1 marking).",
    },
    {
        "id": "NEET PG",
        "label": "NEET PG Rank Predictor",
        "score_label": "Expected NEET PG Score (out of 800)",
        "max_score": 800,
        "min_score": 0,
        "supports_difficulty": True,
        "placeholder": "e.g. 520",
        "note": "Based on 800-mark CBT pattern (~2 Lakh candidates indicative baseline).",
    },
    {
        "id": "KEAM",
        "label": "KEAM Rank Predictor",
        "score_label": "Expected KEAM Entrance Score (out of 300)",
        "max_score": 300,
        "min_score": 0,
        "supports_difficulty": False,
        "supports_board_pct": True,
        "placeholder": "e.g. 195",
        "note": "Applies the official 50:50 KEAM formula (50% entrance score + 50% Class 12 PCM marks).",
    },
]

DIFFICULTY_OFFSETS = {
    "easy": -10.0,     # Easy paper pushes cutoffs higher -> score behaves like slightly lower in normal year
    "moderate": 0.0,
    "tough": 12.0,     # Tough paper boosts percentile/rank for same raw marks
}

DISCLAIMER = (
    "Predicted ranks, percentiles, and GATE scores are indicative estimates based on previous-year "
    "score-vs-rank trends. Actual ranks depend on exam shift difficulty, statistical normalization, "
    "tie-breakers, and the total number of candidates appearing."
)


def _interpolate_table(value: float, table: List[Tuple[float, float]]) -> float:
    """Linearly interpolates value across descending-score (score, output) anchors."""
    if value >= table[0][0]:
        return table[0][1]
    if value <= table[-1][0]:
        return table[-1][1]
    for i in range(len(table) - 1):
        x1, y1 = table[i]
        x2, y2 = table[i + 1]
        if x1 >= value >= x2:
            if x1 == x2:
                return y1
            ratio = (x1 - value) / (x1 - x2)
            return y1 + ratio * (y2 - y1)
    return table[-1][1]


def get_rank_predictor_metadata() -> Dict[str, Any]:
    stats = load_allotment_rank_stats()
    streams = stats.get("streams", {})
    return {
        "exams": EXAM_CONFIGS,
        "difficulties": ["easy", "moderate", "tough"],
        "disclaimer": DISCLAIMER,
        "allotment_pdfs_active": bool(streams),
        "allotment_source": stats.get("source", ""),
        "allotment_generated_at": stats.get("generated_at", ""),
        "allotment_streams_summary": {
            k: {
                "exam": v.get("exam"),
                "phase": v.get("phase"),
                "total_allotted_rows": v.get("total_allotted_rows"),
                "unique_colleges": v.get("unique_colleges"),
                "max_rank": v.get("max_rank"),
            }
            for k, v in streams.items()
        },
    }


def _make_rank_band(mid_rank: int, spread_pct: float = 0.14, min_spread: int = 15) -> Tuple[int, int]:
    mid = max(1, int(round(mid_rank)))
    delta = max(min_spread, int(round(mid * spread_pct)))
    low = max(1, mid - delta)
    high = mid + delta
    return low, high


def predict_rank(
    exam: str,
    score: float,
    difficulty: str = "moderate",
    board_pcm_pct: Optional[float] = None,
    category: str = "General",
) -> Dict[str, Any]:
    exam_clean = (exam or "").strip()
    diff_clean = (difficulty or "moderate").strip().lower()
    if diff_clean not in DIFFICULTY_OFFSETS:
        diff_clean = "moderate"
    cat_clean = (category or "General").strip()

    if exam_clean.lower() == "jee main":
        if score < -75 or score > 300:
            raise ValueError("JEE Main score must be between -75 and 300.")
        adj_score = max(0.0, min(300.0, score + DIFFICULTY_OFFSETS[diff_clean]))
        # (score, estimated_percentile)
        pct_table = [
            (300, 100.00), (280, 99.98), (250, 99.90), (220, 99.72), (200, 99.50),
            (180, 99.10), (160, 98.40), (140, 97.40), (120, 95.80), (100, 93.20),
            (85, 90.00), (70, 85.00), (50, 75.00), (30, 58.00), (10, 32.00), (0, 15.00),
        ]
        est_pct = round(_interpolate_table(adj_score, pct_table), 2)
        total_candidates = 1350000
        mid_rank = max(1, int(round((100.0 - est_pct) / 100.0 * total_candidates)))
        low, high = _make_rank_band(mid_rank, spread_pct=0.14, min_spread=40)

        jee_adv_likely = est_pct >= 93.2 if cat_clean == "General" else est_pct >= 79.0
        insights = [
            f"Estimated Percentile: **{est_pct:.2f}%ile** (adjusted for *{diff_clean}* paper difficulty).",
            "Likely qualifies for **JEE Advanced** (top ~2.5 Lakh candidates)." if jee_adv_likely else "Borderline for JEE Advanced; consider strong State / Private engineering options and Session 2 improvement.",
            "Top NIT/IIIT Computer Science seats generally close at higher percentiles (98.5%+ for General OS).",
        ]
        return {
            "exam": "JEE Main",
            "input_score": score,
            "difficulty": diff_clean,
            "category": cat_clean,
            "estimated_rank_mid": mid_rank,
            "estimated_rank_low": low,
            "estimated_rank_high": high,
            "estimated_percentile": est_pct,
            "estimated_gate_score": None,
            "insights": insights,
            "college_predictor_exam": "JEE Main",
            "disclaimer": DISCLAIMER,
        }

    if exam_clean.lower() == "neet-ug" or exam_clean.lower() == "neet":
        if score < -180 or score > 720:
            raise ValueError("NEET-UG score must be between -180 and 720.")
        adj_score = max(0.0, min(720.0, score + (DIFFICULTY_OFFSETS[diff_clean] * 1.5)))
        # (score, indicative_mid_rank)
        rank_table = [
            (720, 1), (705, 180), (690, 1100), (670, 4800), (650, 12500),
            (630, 24000), (610, 40000), (580, 72000), (550, 110000), (500, 185000),
            (450, 275000), (400, 385000), (350, 520000), (250, 880000), (150, 1320000), (0, 2200000),
        ]
        mid_rank = max(1, int(round(_interpolate_table(adj_score, rank_table))))
        low, high = _make_rank_band(mid_rank, spread_pct=0.14, min_spread=25)
        est_pct = round(max(0.1, min(99.99, (1.0 - (mid_rank / 2300000.0)) * 100.0)), 2)

        if score >= 650:
            seat_outlook = "Strong competitiveness for top Government MBBS seats (AIQ / premier State GMCs)."
        elif score >= 600:
            seat_outlook = "Competitive for State Quota Government MBBS / top Government Dental (BDS) colleges."
        elif score >= 450:
            seat_outlook = "Good options across BDS, BAMS, B.Sc Nursing, and Private/Deemed MBBS merit seats."
        else:
            seat_outlook = "Consider Allied Health Sciences (BPT, MLT, Radiology, B.Pharm, Nursing) or a dedicated re-attempt."

        insights = [
            f"Estimated Percentile: **~{est_pct:.2f}%ile** (out of ~23 Lakh indicative candidates).",
            seat_outlook,
            "Remember: 15% AIQ is handled by MCC and 85% State Quota by your state counselling authority.",
        ]
        allot_stats = load_allotment_rank_stats().get("streams", {})
        mbbs_stats = allot_stats.get("mbbs_bds")
        ayush_stats = allot_stats.get("ayush_allied")
        if mbbs_stats:
            insights.append(
                f"Uploaded KEAM 2026 MBBS/BDS PDFs cover **{mbbs_stats.get('total_allotted_rows', 0):,}** Kerala allotments "
                f"(State ranks {mbbs_stats.get('min_rank')}–{mbbs_stats.get('max_rank'):,})."
            )
        if ayush_stats:
            insights.append(
                f"Uploaded AYUSH/Allied PDFs cover **{ayush_stats.get('total_allotted_rows', 0):,}** allotments across "
                f"**{ayush_stats.get('unique_colleges', 0)}** colleges (ranks up to {ayush_stats.get('max_rank'):,})."
            )
        return {
            "exam": "NEET-UG",
            "input_score": score,
            "difficulty": diff_clean,
            "category": cat_clean,
            "estimated_rank_mid": mid_rank,
            "estimated_rank_low": low,
            "estimated_rank_high": high,
            "estimated_percentile": est_pct,
            "estimated_gate_score": None,
            "insights": insights,
            "college_predictor_exam": "NEET-UG",
            "allotment_backed": bool(mbbs_stats or ayush_stats),
            "disclaimer": DISCLAIMER,
        }

    if exam_clean.lower() == "gate":
        if score < 0 or score > 100:
            raise ValueError("GATE marks must be between 0 and 100.")
        adj_score = max(0.0, min(100.0, score + (DIFFICULTY_OFFSETS[diff_clean] * 0.35)))
        # (marks, estimated_gate_score_out_of_1000)
        score_table = [
            (95, 1000), (85, 935), (75, 855), (65, 765), (55, 670),
            (45, 565), (35, 455), (28, 365), (20, 260), (0, 100),
        ]
        rank_table = [
            (95, 15), (85, 120), (75, 420), (65, 1100), (55, 2800),
            (45, 6500), (35, 14500), (28, 25000), (20, 48000), (0, 120000),
        ]
        est_gate_score = int(round(_interpolate_table(adj_score, score_table)))
        mid_rank = max(1, int(round(_interpolate_table(adj_score, rank_table))))
        low, high = _make_rank_band(mid_rank, spread_pct=0.18, min_spread=20)

        if est_gate_score >= 760:
            outlook = "Strong chance for **top IIT M.Tech** programs and shortlisting at **Maharatna PSUs** (ONGC, IOCL, NTPC, POWERGRID)."
        elif est_gate_score >= 620:
            outlook = "Good chance for **top NITs / IIITs / newer IITs** and select PSU roles depending on branch."
        elif est_gate_score >= 450:
            outlook = "Solid chance for **NITs / CFTIs via CCMT** and state M.Tech programs (with ₹12,400/month AICTE stipend eligibility where applicable)."
        else:
            outlook = "Focus on improving core subjects and mock test accuracy for a higher GATE score next cycle."

        insights = [
            f"Estimated Normalized GATE Score: **~{est_gate_score} / 1000**.",
            outlook,
            "Actual GATE Score varies significantly by branch (CS, EE, ME, EC, CE) because each paper has its own normalizing pool.",
        ]
        return {
            "exam": "GATE",
            "input_score": score,
            "difficulty": diff_clean,
            "category": cat_clean,
            "estimated_rank_mid": mid_rank,
            "estimated_rank_low": low,
            "estimated_rank_high": high,
            "estimated_percentile": None,
            "estimated_gate_score": est_gate_score,
            "insights": insights,
            "college_predictor_exam": "GATE",
            "disclaimer": DISCLAIMER,
        }

    if exam_clean.lower() == "neet pg":
        if score < 0 or score > 800:
            raise ValueError("NEET PG score must be between 0 and 800.")
        adj_score = max(0.0, min(800.0, score + (DIFFICULTY_OFFSETS[diff_clean] * 1.6)))
        rank_table = [
            (720, 5), (680, 180), (640, 1100), (600, 3200), (560, 7200),
            (520, 13800), (480, 23500), (420, 44000), (350, 78000), (250, 135000), (0, 215000),
        ]
        mid_rank = max(1, int(round(_interpolate_table(adj_score, rank_table))))
        low, high = _make_rank_band(mid_rank, spread_pct=0.16, min_spread=25)
        est_pct = round(max(0.1, min(99.99, (1.0 - (mid_rank / 220000.0)) * 100.0)), 2)

        if mid_rank <= 2500:
            outlook = "Competitive for top clinical specialties (MD Medicine, Radiodiagnosis, Dermatology, Pediatrics) in Govt colleges."
        elif mid_rank <= 15000:
            outlook = "Good options across MS Surgery, OBG, Orthopedics, Ophthalmology, and DNB / State PG seats."
        else:
            outlook = "Explore DNB, deemed/private PG colleges, para-clinical branches, or targeted preparation."

        insights = [
            f"Estimated Percentile: **~{est_pct:.2f}%ile** (out of ~2.2 Lakh indicative candidates).",
            outlook,
            "Check both MCC 50% AIQ and State PG counselling schedules for round-by-round specialty shifts.",
        ]
        return {
            "exam": "NEET PG",
            "input_score": score,
            "difficulty": diff_clean,
            "category": cat_clean,
            "estimated_rank_mid": mid_rank,
            "estimated_rank_low": low,
            "estimated_rank_high": high,
            "estimated_percentile": est_pct,
            "estimated_gate_score": None,
            "insights": insights,
            "college_predictor_exam": "NEET PG",
            "disclaimer": DISCLAIMER,
        }

    if exam_clean.lower() == "keam":
        if score < 0 or score > 300:
            raise ValueError("KEAM entrance score must be between 0 and 300.")
        pcm_pct = float(board_pcm_pct) if board_pcm_pct is not None else 85.0
        if pcm_pct < 0 or pcm_pct > 100:
            raise ValueError("Class 12 PCM percentage must be between 0 and 100.")
        # Official 50:50 weightage mapped onto a 600-point composite scale (300 entrance + 300 board PCM)
        board_component = (pcm_pct / 100.0) * 300.0
        composite_600 = round(score + board_component, 2)

        eng_stats = load_allotment_rank_stats().get("streams", {}).get("engineering")
        if eng_stats and eng_stats.get("percentiles") and eng_stats.get("max_rank"):
            p = eng_stats["percentiles"]
            max_r = int(eng_stats["max_rank"])
            # Calibrate score-vs-rank anchors against REAL uploaded KEAM 2026 Engineering allotment PDFs
            rank_table = [
                (590, max(1, int(eng_stats.get("min_rank", 5)))),
                (565, max(50, int(p.get("p1", 250)))),
                (535, int(p.get("p5", 1500))),
                (505, int(p.get("p10", 3000))),
                (455, int(p.get("p25", 8000))),
                (385, int(p.get("p50", 18000))),
                (315, int(p.get("p75", 34000))),
                (235, int(p.get("p90", 48000))),
                (170, int(p.get("p95", 56000))),
                (90, int(p.get("p99", int(max_r * 0.98)))),
                (0, max_r),
            ]
        else:
            rank_table = [
                (590, 5), (560, 120), (530, 520), (500, 1450), (470, 3100),
                (440, 5800), (410, 9600), (380, 14500), (340, 22500), (300, 32000),
                (250, 44000), (200, 56000), (0, 68000),
            ]

        mid_rank = max(1, int(round(_interpolate_table(composite_600, rank_table))))
        low, high = _make_rank_band(mid_rank, spread_pct=0.14, min_spread=25)

        insights = [
            f"Composite 50:50 Score: **{composite_600:.1f} / 600** ({score:.1f} entrance + {board_component:.1f} from {pcm_pct:.1f}% Class 12 PCM).",
            "Follows the official **KEAM 50:50 weightage formula** (actual scores are statistically normalized across CBSE, ICSE, and Kerala State boards).",
        ]
        allotment_summary = None
        if eng_stats:
            match_info = _count_matching_allotment_options("KEAM", mid_rank, cat_clean)
            allotment_summary = {
                "source_files": eng_stats.get("source_files", []),
                "phase": eng_stats.get("phase", ""),
                "total_allotted_rows": eng_stats.get("total_allotted_rows", 0),
                "max_rank": eng_stats.get("max_rank", 0),
                "matching_options": match_info.get("matching_options", 0),
                "matching_colleges": match_info.get("matching_colleges", 0),
                "sample_colleges": match_info.get("sample_colleges", []),
            }
            insights.append(
                f"Calibrated using uploaded **KEAM 2026 {eng_stats.get('phase', 'allotment')} PDF** "
                f"(**{eng_stats.get('total_allotted_rows', 0):,}** allotted seats across **{eng_stats.get('unique_colleges', 0)}** colleges, up to Rank {eng_stats.get('max_rank', 0):,})."
            )
            if match_info.get("matching_options", 0) > 0:
                insights.append(
                    f"At Rank ~{mid_rank:,} ({cat_clean}), **{match_info['matching_options']}** college–branch options across "
                    f"**{match_info['matching_colleges']}** colleges closed at or beyond this rank."
                )
        insights.append("Click **Use This Rank in College Predictor** below to see the exact matching colleges and branches from your uploaded allotment PDFs.")
        return {
            "exam": "KEAM",
            "input_score": score,
            "board_pcm_pct": pcm_pct,
            "composite_score": composite_600,
            "difficulty": diff_clean,
            "category": cat_clean,
            "estimated_rank_mid": mid_rank,
            "estimated_rank_low": low,
            "estimated_rank_high": high,
            "estimated_percentile": None,
            "estimated_gate_score": None,
            "insights": insights,
            "college_predictor_exam": "KEAM",
            "allotment_backed": bool(eng_stats),
            "allotment_summary": allotment_summary,
            "disclaimer": DISCLAIMER,
        }

    raise ValueError(f"Unsupported exam '{exam_clean}' for rank prediction.")
