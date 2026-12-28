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
    {
        "id": "JEE Advanced",
        "label": "JEE Advanced Rank Predictor",
        "score_label": "Expected JEE Advanced Score (out of 360)",
        "max_score": 360,
        "min_score": -50,
        "supports_difficulty": True,
        "placeholder": "e.g. 160",
        "note": "Indicative AIR band based on 360-mark Paper 1 + Paper 2 combined pattern for IIT admissions.",
    },
    {
        "id": "BITSAT",
        "label": "BITSAT Score & Campus Predictor",
        "score_label": "Expected BITSAT Score (out of 390)",
        "max_score": 390,
        "min_score": 0,
        "supports_difficulty": True,
        "placeholder": "e.g. 285",
        "note": "Indicative merit band across BITS Pilani, Goa, and Hyderabad campuses (pure merit, no reservation).",
    },
    {
        "id": "MHT CET",
        "label": "MHT CET Rank Predictor",
        "score_label": "Expected MHT CET PCM Score (out of 200)",
        "max_score": 200,
        "min_score": 0,
        "supports_difficulty": True,
        "placeholder": "e.g. 142",
        "note": "Estimates percentile and Maharashtra State rank band for COEP, VJTI, SPIT, and PICT.",
    },
    {
        "id": "KCET",
        "label": "KCET Rank Predictor",
        "score_label": "Expected KCET PCM Score (out of 180)",
        "max_score": 180,
        "min_score": 0,
        "supports_difficulty": False,
        "supports_board_pct": True,
        "placeholder": "e.g. 122",
        "note": "Applies Karnataka's 50:50 formula (50% KCET PCM + 50% Class 12 PCM marks).",
    },
    {
        "id": "COMEDK UGET",
        "label": "COMEDK UGET Rank Predictor",
        "score_label": "Expected COMEDK Score (out of 180)",
        "max_score": 180,
        "min_score": 0,
        "supports_difficulty": True,
        "placeholder": "e.g. 118",
        "note": "Indicative All India rank for Karnataka private engineering colleges (RVCE, BMSCE, MSRIT).",
    },
    {
        "id": "TS EAMCET",
        "label": "TS EAMCET Rank Predictor",
        "score_label": "Expected TS EAMCET / TG EAPCET Score (out of 160)",
        "max_score": 160,
        "min_score": 0,
        "supports_difficulty": True,
        "placeholder": "e.g. 98",
        "note": "Based on 160-mark CBT pattern (no negative marking) for Telangana engineering admissions.",
    },
    {
        "id": "AP EAMCET",
        "label": "AP EAMCET Rank Predictor",
        "score_label": "Expected AP EAMCET / AP EAPCET Score (out of 160)",
        "max_score": 160,
        "min_score": 0,
        "supports_difficulty": True,
        "placeholder": "e.g. 102",
        "note": "Based on 160-mark CBT pattern (no negative marking) for Andhra Pradesh engineering admissions.",
    },
    {
        "id": "WBJEE",
        "label": "WBJEE Rank Predictor",
        "score_label": "Expected WBJEE Score (out of 200)",
        "max_score": 200,
        "min_score": 0,
        "supports_difficulty": True,
        "placeholder": "e.g. 108",
        "note": "Indicative GMR rank band for Jadavpur University and West Bengal engineering colleges.",
    },
    {
        "id": "CUSAT CAT",
        "label": "CUSAT CAT Rank Predictor",
        "score_label": "Expected CUSAT CAT Score (out of 675)",
        "max_score": 675,
        "min_score": -225,
        "supports_difficulty": True,
        "placeholder": "e.g. 340",
        "note": "Based on 225-MCQ pattern (+3 / -1 marking) for SOE Thrikkakara and CUCEK campuses.",
    },
    {
        "id": "CLAT",
        "label": "CLAT Rank Predictor",
        "score_label": "Expected CLAT UG Score (out of 120)",
        "max_score": 120,
        "min_score": -30,
        "supports_difficulty": True,
        "placeholder": "e.g. 88",
        "note": "Indicative All India Rank across 24 National Law Universities (120 passage-based MCQs).",
    },
    {
        "id": "CAT",
        "label": "CAT Percentile & Rank Predictor",
        "score_label": "Expected CAT Raw Score (out of 198)",
        "max_score": 198,
        "min_score": -50,
        "supports_difficulty": True,
        "placeholder": "e.g. 78",
        "note": "Estimates normalized CAT percentile and indicative rank (~3 Lakh candidates) for IIMs.",
    },
    {
        "id": "CUET-UG",
        "label": "CUET-UG Rank / Percentile Predictor",
        "score_label": "Expected CUET-UG Score (out of 800)",
        "max_score": 800,
        "min_score": -160,
        "supports_difficulty": True,
        "placeholder": "e.g. 690",
        "note": "Indicative percentile band for Central Universities (DU, BHU, JNU) across 4-subject combinations.",
    },
    {
        "id": "IISER IAT",
        "label": "IISER IAT Rank Predictor",
        "score_label": "Expected IAT Score (out of 240)",
        "max_score": 240,
        "min_score": -60,
        "supports_difficulty": True,
        "placeholder": "e.g. 142",
        "note": "Based on 60-MCQ (+4 / -1) pattern for 7 IISERs, IISc Bengaluru, and IIT Madras BS programs.",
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

    # Additional Major Indian Entrance Exam Rank Predictors (indicative trend models)
    exam_low = exam_clean.lower()

    def _generic_table_predict(
        canonical_name: str,
        min_s: float,
        max_s: float,
        rank_table: List[Tuple[float, float]],
        diff_scale: float,
        pct_total: Optional[int],
        outlook_fn,
        college_pred_exam: Optional[str] = None,
        spread_pct: float = 0.16,
        min_spread: int = 20,
        extra_note: str = "",
    ) -> Dict[str, Any]:
        if score < min_s or score > max_s:
            raise ValueError(f"{canonical_name} score must be between {min_s:g} and {max_s:g}.")
        adj_score = max(min_s, min(max_s, score + (DIFFICULTY_OFFSETS[diff_clean] * diff_scale)))
        mid_rank = max(1, int(round(_interpolate_table(adj_score, rank_table))))
        low, high = _make_rank_band(mid_rank, spread_pct=spread_pct, min_spread=min_spread)
        est_pct = round(max(0.1, min(99.99, (1.0 - (mid_rank / float(pct_total))) * 100.0)), 2) if pct_total else None
        insights = []
        if est_pct is not None:
            insights.append(f"Estimated Percentile: **~{est_pct:.2f}%ile** (adjusted for *{diff_clean}* paper difficulty).")
        insights.append(outlook_fn(score, mid_rank, est_pct))
        if extra_note:
            insights.append(extra_note)
        return {
            "exam": canonical_name,
            "input_score": score,
            "difficulty": diff_clean,
            "category": cat_clean,
            "estimated_rank_mid": mid_rank,
            "estimated_rank_low": low,
            "estimated_rank_high": high,
            "estimated_percentile": est_pct,
            "estimated_gate_score": None,
            "insights": insights,
            "college_predictor_exam": college_pred_exam,
            "allotment_backed": False,
            "disclaimer": DISCLAIMER,
        }

    if exam_low == "jee advanced":
        return _generic_table_predict(
            "JEE Advanced", -50, 360,
            [(340, 5), (300, 120), (260, 650), (220, 1850), (185, 4200), (155, 7800), (125, 13800), (95, 22500), (65, 34000), (0, 65000)],
            diff_scale=0.9, pct_total=None,
            outlook_fn=lambda s, r, _: (
                "Strong position for **Top 7 IITs** (Bombay, Delhi, Madras, Kanpur, Kharagpur, Roorkee, Guwahati) core branches." if r <= 2500 else
                "Good chances across **Top/2nd-gen IITs** in core & interdisciplinary branches." if r <= 9000 else
                "Explore **newer IITs, B.Sc/Dual Degree, IISERs, or top NITs** via JEE Main."
            ),
            extra_note="Seat allocation is finalized via JoSAA counselling (Category ranks differ significantly from CRL).",
        )

    if exam_low == "bitsat":
        return _generic_table_predict(
            "BITSAT", 0, 390,
            [(370, 20), (340, 280), (315, 950), (290, 2200), (265, 4500), (240, 8200), (210, 14500), (175, 23000), (120, 38000), (0, 60000)],
            diff_scale=0.6, pct_total=None,
            outlook_fn=lambda s, r, _: (
                "Competitive for **BITS Pilani CSE** and premier branches across all three campuses." if s >= 325 else
                "Strong match for **ECE/EEE/CSE at Goa & Hyderabad** and core branches at Pilani." if s >= 275 else
                "Look at **Dual Degree (M.Sc + B.E.)** programs at Goa/Hyderabad or **B.Pharm**." if s >= 220 else
                "Consider Session 2 attempt or strong NIT / State / Private engineering alternatives."
            ),
            extra_note="BITS Pilani has **no reservation policy** — admissions are purely merit-based.",
        )

    if exam_low == "mht cet":
        return _generic_table_predict(
            "MHT CET", 0, 200,
            [(190, 25), (175, 320), (160, 1200), (145, 3500), (130, 8200), (115, 16500), (100, 29000), (85, 47000), (70, 72000), (50, 125000), (0, 290000)],
            diff_scale=0.6, pct_total=350000,
            outlook_fn=lambda s, r, _: (
                "Strong chances for **COEP Pune, VJTI Mumbai, SPIT, or PICT** top branches." if r <= 3500 else
                "Good chances for **top Pune/Mumbai autonomous colleges** (WCE, VIT Pune, DJ Sanghvi)." if r <= 18000 else
                "Explore **CAP Rounds 1–3** across Maharashtra Govt & private engineering colleges."
            ),
            college_pred_exam="MHT CET",
            extra_note="Click **Use This Rank in College Predictor** to view matching MHT CET colleges.",
        )

    if exam_low == "kcet":
        if score < 0 or score > 180:
            raise ValueError("KCET PCM score must be between 0 and 180.")
        pcm_pct = float(board_pcm_pct) if board_pcm_pct is not None else 85.0
        if pcm_pct < 0 or pcm_pct > 100:
            raise ValueError("Class 12 PCM percentage must be between 0 and 100.")
        kcet_pct = (score / 180.0) * 100.0
        aggregate_pct = round(0.5 * kcet_pct + 0.5 * pcm_pct, 2)
        rank_table = [(96, 30), (92, 320), (87, 1400), (82, 3800), (76, 8800), (70, 17500), (64, 31000), (56, 56000), (45, 98000), (0, 175000)]
        mid_rank = max(1, int(round(_interpolate_table(aggregate_pct, rank_table))))
        low, high = _make_rank_band(mid_rank, spread_pct=0.15, min_spread=25)
        insights = [
            f"50:50 Aggregate: **{aggregate_pct:.2f}%** ({kcet_pct:.1f}% KCET PCM + {pcm_pct:.1f}% Class 12 PCM).",
            "Competitive for **RVCE, BMSCE, MSRIT, UVCE** top branches." if mid_rank <= 5000 else "Explore KEA option entry across Bengaluru & regional Karnataka engineering colleges.",
            "KEA applies statistical normalization across PU, CBSE, and ICSE board scores.",
        ]
        return {
            "exam": "KCET",
            "input_score": score,
            "board_pcm_pct": pcm_pct,
            "composite_score": aggregate_pct,
            "difficulty": diff_clean,
            "category": cat_clean,
            "estimated_rank_mid": mid_rank,
            "estimated_rank_low": low,
            "estimated_rank_high": high,
            "estimated_percentile": None,
            "estimated_gate_score": None,
            "insights": insights,
            "college_predictor_exam": None,
            "allotment_backed": False,
            "disclaimer": DISCLAIMER,
        }

    if exam_low == "comedk uget":
        return _generic_table_predict(
            "COMEDK UGET", 0, 180,
            [(165, 25), (150, 260), (135, 1100), (120, 3200), (105, 7800), (90, 16000), (75, 29000), (60, 48000), (45, 72000), (0, 110000)],
            diff_scale=0.5, pct_total=115000,
            outlook_fn=lambda s, r, _: (
                "Strong chances for **RVCE, BMSCE, or MSRIT** Computer Science / ECE." if r <= 3000 else
                "Good options in **DSCE, BIT Bengaluru, SJCE, NIE Mysuru** and allied branches." if r <= 18000 else
                "Check later counselling rounds across 150+ Karnataka private engineering colleges."
            ),
            extra_note="Open to candidates from all Indian states (no Karnataka domicile needed).",
        )

    if exam_low == "ts eamcet":
        return _generic_table_predict(
            "TS EAMCET", 0, 160,
            [(145, 20), (130, 280), (115, 1200), (100, 3600), (85, 8500), (70, 18500), (55, 38000), (45, 65000), (0, 180000)],
            diff_scale=0.45, pct_total=240000,
            outlook_fn=lambda s, r, _: (
                "Competitive for **JNTUH, OUCE, CBIT, and VNR VJIET** top branches." if r <= 4000 else
                "Good options in **Vasavi, GRRR, CVR, and KMIT** across CS/IT/ECE." if r <= 20000 else
                "Use TG EAPCET web options carefully across Phases 1–3."
            ),
            college_pred_exam="TS EAMCET",
            extra_note="Click **Use This Rank in College Predictor** to view matching TS EAMCET colleges.",
        )

    if exam_low == "ap eamcet":
        return _generic_table_predict(
            "AP EAMCET", 0, 160,
            [(145, 20), (130, 260), (115, 1100), (100, 3400), (85, 8200), (70, 18000), (55, 36000), (45, 62000), (0, 195000)],
            diff_scale=0.45, pct_total=260000,
            outlook_fn=lambda s, r, _: (
                "Competitive for **AUCE Visakhapatnam, JNTUK, SVU, and GVP** top branches." if r <= 4000 else
                "Good chances in **VRSEC, SRKR, RVR&JC, and VIT-AP** counselling seats." if r <= 20000 else
                "Check AP EAPCET web counselling phases for best branch-location balance."
            ),
            college_pred_exam="AP EAMCET",
            extra_note="Click **Use This Rank in College Predictor** to view matching AP EAMCET colleges.",
        )

    if exam_low == "wbjee":
        return _generic_table_predict(
            "WBJEE", 0, 200,
            [(175, 15), (150, 140), (130, 480), (110, 1300), (95, 2800), (80, 5600), (65, 11000), (50, 21000), (35, 38000), (0, 95000)],
            diff_scale=0.5, pct_total=120000,
            outlook_fn=lambda s, r, _: (
                "Strong chances for **Jadavpur University** core & circuital branches." if r <= 1200 else
                "Good options at **CU, KGEC, JGEC, and Heritage/IEM Kolkata**." if r <= 9000 else
                "Explore WBJEEB decentralized & mop-up rounds for state/private seats."
            ),
        )

    if exam_low == "cusat cat":
        return _generic_table_predict(
            "CUSAT CAT", -225, 675,
            [(560, 10), (490, 90), (430, 280), (370, 720), (310, 1650), (250, 3400), (190, 6200), (130, 10500), (70, 16500), (0, 24000)],
            diff_scale=1.5, pct_total=None,
            outlook_fn=lambda s, r, _: (
                "Strong chance for **SOE Thrikkakara CSE / IT / Safety & Fire / Marine**." if r <= 1200 else
                "Good chance for **SOE core branches & CUCEK** across real-time/spot allotments." if r <= 4800 else
                "Keep watching **CUSAT spot admissions**, where ranks often extend substantially."
            ),
        )

    if exam_low == "clat":
        return _generic_table_predict(
            "CLAT", -30, 120,
            [(108, 10), (100, 110), (94, 380), (88, 950), (82, 1850), (76, 3300), (70, 5600), (62, 10500), (52, 18500), (0, 55000)],
            diff_scale=0.35, pct_total=65000,
            outlook_fn=lambda s, r, _: (
                "Competitive for **Tier-1 NLUs** (NLSIU Bengaluru, NALSAR, WBNUJS, NLU Jodhpur)." if r <= 450 else
                "Good chances across **Tier-2 NLUs** (GNLU, MNLU, NUALS Kochi, RMLNLU)." if r <= 1800 else
                "Explore **Tier-3 NLUs, domicile quotas**, and top private law universities."
            ),
            college_pred_exam="CLAT",
            extra_note="Click **Use This Rank in College Predictor** to explore NLU options.",
        )

    if exam_low == "cat":
        return _generic_table_predict(
            "CAT", -50, 198,
            [(135, 30), (112, 350), (98, 1100), (84, 3100), (72, 6800), (60, 14500), (48, 28000), (36, 54000), (24, 96000), (0, 220000)],
            diff_scale=0.5, pct_total=300000,
            outlook_fn=lambda s, r, p: (
                "Strong profile range for **IIM A/B/C/L/K/I, FMS Delhi** (99+ percentile zone)." if (p or 0) >= 98.5 else
                "Good shot at **New/Baby IIMs, MDI, IIT DoMS, IMT, XIMB** (90–98 %ile zone)." if (p or 0) >= 90 else
                "Target **tier-2 PGDM / State MBA** colleges or focus on improving mock accuracy."
            ),
            extra_note="IIM calls weigh academics, work experience, and diversity alongside CAT percentile.",
        )

    if exam_low == "cuet-ug":
        return _generic_table_predict(
            "CUET-UG", -160, 800,
            [(785, 150), (760, 1800), (725, 8500), (685, 22000), (640, 48000), (580, 95000), (500, 185000), (400, 340000), (0, 850000)],
            diff_scale=1.6, pct_total=1200000,
            outlook_fn=lambda s, r, p: (
                "Strong competitiveness for **DU North Campus** (SRCC, Hindu, Stephen's, Miranda, Hansraj) & top BHU/JNU seats." if (p or 0) >= 98 else
                "Good chances for **DU South/Off-Campus, BHU, Jamia, Central Universities**." if (p or 0) >= 90 else
                "Explore **state & participating private universities** accepting CUET-UG scores."
            ),
            extra_note="Actual university cutoffs depend on specific domain-subject combinations.",
        )

    if exam_low == "iiser iat":
        return _generic_table_predict(
            "IISER IAT", -60, 240,
            [(210, 20), (185, 150), (165, 520), (145, 1300), (125, 2800), (105, 5500), (85, 10500), (65, 19000), (0, 45000)],
            diff_scale=0.6, pct_total=95000,
            outlook_fn=lambda s, r, _: (
                "Strong chance for **IISc Bengaluru / IISER Pune / IISER Kolkata**." if r <= 650 else
                "Good chance for **IISER Mohali, Bhopal, Thiruvananthapuram, Tirupati, Berhampur**." if r <= 3500 else
                "Keep checking later IISER allotment rounds; category ranks vary noticeably."
            ),
        )

    raise ValueError(f"Unsupported exam '{exam_clean}' for rank prediction.")
