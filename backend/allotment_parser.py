"""
CEE Kerala / KEAM Official Allotment PDF Parser.

Extracts real closing ranks, opening ranks, allotted counts, and rank
distribution statistics from uploaded KEAM allotment list PDFs in
`data/documents/` and saves structured JSON outputs:

- `data/keam_allotment_cutoffs.json` -> consumed by `college_predictor.py`
- `data/keam_rank_stats.json`        -> consumed by `rank_predictor.py`

Can be executed directly:
    python backend/allotment_parser.py
or triggered from the Admin API (`POST /api/predictors/sync-allotment-pdfs`).
"""

import json
import os
import re
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

try:
    from pypdf import PdfReader
    HAS_PYPDF = True
except ImportError:
    HAS_PYPDF = False

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(os.path.dirname(BASE_DIR), "data")
DOCS_DIR = os.path.join(DATA_DIR, "documents")
OUTPUT_CUTOFFS_FILE = os.path.join(DATA_DIR, "keam_allotment_cutoffs.json")
OUTPUT_STATS_FILE = os.path.join(DATA_DIR, "keam_rank_stats.json")

# Official CEE Kerala Seat / Allotted Category Code -> App Standard Category
SEAT_TO_APP_CATEGORY = {
    "SM": "General",
    "GN": "General",
    "General": "General",
    "EW": "EWS",
    "EZ": "OBC",
    "MU": "OBC",
    "BH": "OBC",
    "LA": "OBC",
    "DV": "OBC",
    "VK": "OBC",
    "KN": "OBC",
    "BX": "OBC",
    "KU": "OBC",
    "OB": "OBC",
    "SC": "SC",
    "ST": "ST",
}

ALL_KNOWN_SEAT_CODES = {
    "SM", "EW", "EZ", "MU", "BH", "LA", "DV", "VK", "KN", "BX", "KU", "OB",
    "SC", "ST", "FW", "MG", "XS", "XD", "XR", "PD", "DA", "SP", "CC", "SG",
    "NQ", "NR", "LQ", "OE", "TF", "SD", "AI", "PI", "JK", "MM", "RC", "LC",
    "OC", "ES", "DK", "MK", "SK", "General",
}

# Candidate category codes used in Engineering / Architecture headers
CAND_CAT_CODES = {
    "GN", "EW", "EZ", "MU", "BH", "LA", "DV", "VK", "KN", "BX", "KU", "OB",
    "SC", "ST", "General",
}

# Stream priority rules: pick the most comprehensive latest phase per stream
ROW_START_RE = re.compile(r"^(\d{1,6})\s+(\d{7})\s+(\d{1,6})\s+(.*)$")
COLLEGE_CODE_RE = re.compile(r"\b([A-Z]{2,4})\s*-\s*")


def _clean_spaces(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "")).strip().strip(".,")


def _extract_location_from_college(college_name: str) -> str:
    """Best-effort Kerala district/city extraction from CEE college name."""
    known_places = [
        "Thiruvananthapuram", "Trivandrum", "Kollam", "Pathanamthitta", "Alappuzha",
        "Kottayam", "Idukki", "Ernakulam", "Kochi", "Thrissur", "Palakkad",
        "Malappuram", "Kozhikkode", "Kozhikode", "Wayanad", "Kannur", "Kasaragod",
        "Thrikkakara", "Chengannur", "Punnapra", "Karunagappally", "Thalassery",
        "Muvattupuzha", "Kothamangalam", "Perumbavoor", "Angamaly", "Pala",
        "Changanassery", "Kottakkal", "Mannuthy", "Vellayani", "Vellanikkara",
        "Pariyaram", "Aluva", "Ottappalam", "Pattambi", "Nilambur", "Payyannur",
    ]
    low = college_name.lower()
    for place in known_places:
        if place.lower() in low:
            return f"{place.replace('Kozhikkode', 'Kozhikode')}, Kerala"
    if "," in college_name:
        tail = college_name.split(",")[-1].strip(" .")
        if 2 < len(tail) < 28:
            return f"{tail}, Kerala"
    return "Kerala"


def _infer_college_type(college_name: str, course_name: str = "") -> str:
    low = college_name.lower()
    if any(k in low for k in [
        "government ", "govt.", "govt ", "college of engineering, thiruvananthapuram",
        "college of engineering, thrissur", "barton hill", "university college",
        "college of agriculture", "college of vet.", "college of veterinary",
        "college of forestry", "college of fisheries", "ayurveda college,thiruvananthapuram",
        "ayurveda college, thiruvananthapuram", "ayurveda college,tripunithura",
        "ayurveda college,kannur", "homoeo", "homeo", "college of pharmaceutical sciences",
        "school of medical education", "government medical", "govt. medical",
        "govt. dental", "government dental", "co-operative medical",
    ]):
        return "Government"
    if any(k in low for k in ["tkm", "mar athanasius", "nss college", "bishops", "st. joseph"]):
        if "tkm" in low or "mar athanasius" in low or "nss college of engineering" in low:
            return "Govt-Aided"
    if any(k in low for k in ["cape", "ihrd", "lbs ", "sct ", "model engineering", "ce,", "college of engineering,"]):
        return "Govt-Controlled"
    return "Private / Self-Financing"


def _detect_stream_and_phase(file_name: str, first_page_text: str) -> Tuple[Optional[str], str, int]:
    """
    Classifies an uploaded PDF as a KEAM allotment list.
    Returns (stream_key, phase_label, phase_priority) or (None, "", 0).
    """
    low_fn = file_name.lower()
    low_txt = (first_page_text or "").lower()

    if "allotment" not in low_fn and "allotment list" not in low_txt:
        return None, "", 0

    # Priority: higher = later/more final phase
    phase_label = "Allotment"
    priority = 1
    if "trail" in low_fn or "trial" in low_fn or "trial allotment" in low_txt:
        phase_label = "Trial Allotment"
        priority = 1
    elif "first phase" in low_txt or re.search(r'\bp1\b|_p1|p1_', low_fn):
        phase_label = "Phase 1"
        priority = 2
    elif "second phase" in low_txt or re.search(r'\bp2\b|_p2|p2_', low_fn):
        phase_label = "Phase 2"
        priority = 3
    elif "third phase" in low_txt or re.search(r'\bp3\b|_p3|p3_', low_fn):
        phase_label = "Phase 3"
        priority = 4
    elif "stray vacancy" in low_txt or "vacancy filling" in low_txt:
        m = re.search(r"round\s*(\d+)", low_txt)
        rnum = int(m.group(1)) if m else 1
        phase_label = f"Stray Vacancy R{rnum}"
        priority = 5 + rnum
    elif "sixth round" in low_txt or "_p6" in low_fn or "p6_" in low_fn:
        phase_label = "Phase 6 (BDS)"
        priority = 7
    elif "p4" in low_fn:
        phase_label = "Phase 4"
        priority = 5
    elif "p5" in low_fn:
        phase_label = "Phase 5"
        priority = 6
    elif "p14" in low_fn:
        phase_label = "Phase 2"
        priority = 3
    elif "p20" in low_fn:
        phase_label = "Stray Vacancy R2"
        priority = 7
    elif "p21" in low_fn:
        phase_label = "Stray Vacancy R3"
        priority = 8

    # Stream classification
    if "engineering" in low_fn or "allotment to engineering" in low_txt:
        return "engineering", phase_label, priority
    if "architecture" in low_fn or "allotment to architecture" in low_txt:
        return "architecture", phase_label, priority
    if "bpharm" in low_fn or "allotment to bpharm" in low_txt:
        return "bpharm", phase_label, priority
    if "mbbs" in low_fn or "bds" in low_fn or "allotment to mbbs" in low_txt:
        return "mbbs_bds", phase_label, priority
    if "ayush" in low_txt or "allied" in low_fn or "allied" in low_txt:
        return "ayush_allied", phase_label, priority

    return None, "", 0


def _split_row_blocks(page_text: str) -> List[Tuple[int, str]]:
    """Groups wrapped PDF lines into logical allotment row strings starting at SlNo ApplNo Rank."""
    rows: List[Tuple[int, str]] = []
    cur_rank: Optional[int] = None
    cur_parts: List[str] = []

    skip_prefixes = (
        "Office of the Commissioner",
        "Phone :",
        "KEAM 202",
        "First Phase", "Second Phase", "Third Phase", "Trial Allotment",
        "Stray Vacancy", "Sixth Round", "Page ", "Sl.No", "SlNo",
        "Candidate", "Category", "College", "Seat", "Remarks", "Allotted", "Alloted",
        "Option No", "Course", "Type",
    )

    for raw_line in (page_text or "").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        m = ROW_START_RE.match(line)
        if m:
            if cur_rank is not None and cur_parts:
                rows.append((cur_rank, " ".join(cur_parts)))
            cur_rank = int(m.group(3))
            cur_parts = [m.group(4).strip()]
        else:
            if cur_rank is None:
                continue
            if any(line.startswith(p) for p in skip_prefixes):
                continue
            cur_parts.append(line)

    if cur_rank is not None and cur_parts:
        rows.append((cur_rank, " ".join(cur_parts)))
    return rows


def _parse_engineering_row(rest: str) -> Optional[Tuple[str, str, str, str]]:
    """
    Engineering row: `<CandCat> <COL>- <College Name> <BR>- <Branch Name> <SeatType> <Remarks>`
    Returns (college_name, branch_name, seat_type, cand_cat).
    """
    # Strip known remarks tail
    rest = re.sub(
        r"\s+(Change of Allotment or Fresh Allotment|No change of Allotment|Fresh Allotment|"
        r"Admitted seat retained|Change of Allotment|Retained).*$",
        "",
        rest,
        flags=re.IGNORECASE,
    ).strip()

    tokens = rest.split()
    if len(tokens) < 4:
        return None
    cand_cat = tokens[0]
    body = " ".join(tokens[1:])

    # Last token is seat type
    seat_m = re.search(r"\s+([A-Z]{2}|General)\s*$", body)
    if not seat_m:
        return None
    seat_type = seat_m.group(1)
    body = body[:seat_m.start()].strip()

    # Split College and Course via `XX- ` or `XXX- ` markers
    markers = list(re.finditer(r"(?:^|\s)([A-Z]{2,4})\s*-\s*", body))
    if len(markers) >= 2:
        col_start = markers[0].start()
        course_start = markers[-1].start()
        college = _clean_spaces(body[col_start:course_start])
        branch = _clean_spaces(body[course_start:])
        if len(college) >= 6 and len(branch) >= 3:
            return college, branch, seat_type, cand_cat
    return None


def _parse_architecture_row(rest: str) -> Optional[Tuple[str, str, str, str]]:
    """
    Architecture row: `<CandCat> <COL>- <College Name> Architecture <SeatType>`
    """
    tokens = rest.split()
    if len(tokens) < 3:
        return None
    cand_cat = tokens[0]
    body = " ".join(tokens[1:])
    seat_m = re.search(r"\s+([A-Z]{2}|General)\s*$", body)
    if not seat_m:
        return None
    seat_type = seat_m.group(1)
    body = body[:seat_m.start()].strip()

    arch_m = re.search(r"\s+(AR\s*-\s*Architecture|Architecture|B\.Arch)\s*$", body, flags=re.IGNORECASE)
    if arch_m:
        college = _clean_spaces(body[:arch_m.start()])
        branch = "Architecture (B.Arch)"
    else:
        college = _clean_spaces(body)
        branch = "Architecture (B.Arch)"
    if len(college) >= 5:
        return college, branch, seat_type, cand_cat
    return None


def _parse_bpharm_row(rest: str) -> Optional[Tuple[str, str, str, str]]:
    """
    Two formats exist across phases:
    - P2/P3: `<COL> - <College> B.Pharm <AllottedCat> <CandCat> <OptNo> <Remarks>`
    - P4/P5: `<COL>- <College> BP- B.Pharm <CandCat> <AllottedCat>`
    """
    rest = re.sub(
        r"\s+(Change of Allotment.*|No change of Allotment|Fresh Allotment|"
        r"Admitted seat retained|Retained.*).*$",
        "",
        rest,
        flags=re.IGNORECASE,
    ).strip()

    # Check if ends with option number (P2/P3 format)
    m_p3 = re.search(r"^(.*?)\s+(?:BP\s*-\s*)?(B\.?Pharm)\s+([A-Z]{2}|General)\s+([A-Z]{2}|General)\s+\d+\s*$", rest, flags=re.IGNORECASE)
    if m_p3:
        college = _clean_spaces(m_p3.group(1))
        seat_type = m_p3.group(3)
        cand_cat = m_p3.group(4)
        return college, "B.Pharm", seat_type, cand_cat

    # P4/P5 format (no option no)
    m_p4 = re.search(r"^(.*?)\s+(?:BP\s*-\s*)?(B\.?Pharm)\s+([A-Z]{2}|General)\s+([A-Z]{2}|General)\s*$", rest, flags=re.IGNORECASE)
    if m_p4:
        college = _clean_spaces(m_p4.group(1))
        cand_cat = m_p4.group(3)
        seat_type = m_p4.group(4)
        return college, "B.Pharm", seat_type, cand_cat
    return None


def _parse_mbbs_or_allied_row(rest: str, stream: str) -> Optional[Tuple[str, str, str, str]]:
    """
    MBBS/BDS & AYUSH/Allied format:
    `<COL>- <College Name> <Course Code/Name> <CandCat> <AllottedCat> [<OptionNo>]`
    """
    rest = re.sub(r"\s+\d{1,3}\s*$", "", rest).strip()  # strip trailing Option No
    m_tail = re.search(r"\s+([A-Z]{2}|General)\s+([A-Z]{2}|General)\s*$", rest)
    if not m_tail:
        return None
    cand_cat = m_tail.group(1)
    seat_type = m_tail.group(2)
    body = rest[:m_tail.start()].strip()

    if stream == "mbbs_bds":
        cm = re.search(r"\s+(MBBS|BDS)\s*$", body, flags=re.IGNORECASE)
        if not cm:
            return None
        college = _clean_spaces(body[:cm.start()])
        branch = cm.group(1).upper()
        if len(college) >= 5:
            return college, branch, seat_type, cand_cat

    # AYUSH / Allied: course usually starts with `XX- `
    markers = list(re.finditer(r"(?:^|\s)([A-Z]{2,3})\s*-\s*", body))
    if len(markers) >= 2:
        college = _clean_spaces(body[markers[0].start():markers[-1].start()])
        branch = _clean_spaces(body[markers[-1].start():])
        if len(college) >= 5 and len(branch) >= 3:
            return college, branch, seat_type, cand_cat
    return None


def _compute_percentiles(sorted_ranks: List[int]) -> Dict[str, int]:
    if not sorted_ranks:
        return {}
    n = len(sorted_ranks)
    out = {}
    for pct in (1, 5, 10, 25, 50, 75, 90, 95, 99):
        idx = min(n - 1, max(0, int(round((pct / 100.0) * (n - 1)))))
        out[f"p{pct}"] = sorted_ranks[idx]
    return out


def parse_allotment_pdfs(docs_dir: str = DOCS_DIR, verbose: bool = True) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Scans `docs_dir` for CEE Kerala KEAM allotment PDFs and builds JSON datasets."""
    if not HAS_PYPDF:
        raise RuntimeError("pypdf is required to parse allotment PDFs.")
    if not os.path.isdir(docs_dir):
        raise FileNotFoundError(f"Documents directory not found: {docs_dir}")

    # Group PDFs by stream
    stream_files: Dict[str, List[Tuple[int, str, str, str]]] = defaultdict(list)
    for fn in sorted(os.listdir(docs_dir)):
        if not fn.lower().endswith(".pdf"):
            continue
        path = os.path.join(docs_dir, fn)
        try:
            reader = PdfReader(path)
            if not reader.pages:
                continue
            first_txt = reader.pages[0].extract_text() or ""
            stream, phase, prio = _detect_stream_and_phase(fn, first_txt)
            if stream:
                stream_files[stream].append((prio, fn, phase, path))
        except Exception as e:
            if verbose:
                print(f"[AllotmentParser] Skipping '{fn}': {e}")

    # For Engineering: use only the single latest full phase (e.g. Phase 3) for speed & accuracy.
    # For B.Pharm, MBBS/BDS, AYUSH/Allied: merge the latest main phase + later vacancy/round PDFs.
    stream_to_exam = {
        "engineering": "KEAM",
        "architecture": "KEAM Architecture",
        "bpharm": "KEAM B.Pharm",
        "mbbs_bds": "KEAM MBBS/BDS",
        "ayush_allied": "KEAM AYUSH/Allied",
    }

    # (exam, college, branch) -> aggregated stats
    aggregated: Dict[Tuple[str, str, str], Dict[str, Any]] = {}
    stream_ranks: Dict[str, List[int]] = defaultdict(list)
    stream_sources: Dict[str, List[str]] = defaultdict(list)
    stream_phases: Dict[str, str] = {}

    for stream, entries in stream_files.items():
        entries.sort(key=lambda x: (x[0], x[1]))
        if stream == "engineering":
            # Use highest-priority full allotment (typically Phase 3)
            selected = [entries[-1]]
        else:
            # Merge the best main phase (priority <= 4) plus any later vacancy/stray rounds
            main_phases = [e for e in entries if e[0] <= 4]
            later_rounds = [e for e in entries if e[0] > 4]
            selected = ([main_phases[-1]] if main_phases else []) + later_rounds

        exam_name = stream_to_exam[stream]
        stream_phases[stream] = selected[-1][2] if selected else "Allotment"

        for prio, fn, phase, path in selected:
            stream_sources[stream].append(fn)
            if verbose:
                print(f"[AllotmentParser] Parsing {exam_name} <- {fn} ({phase}) ...")
            reader = PdfReader(path)
            parsed_count = 0
            for page in reader.pages:
                txt = page.extract_text() or ""
                for rank, rest in _split_row_blocks(txt):
                    if rank <= 0 or rank > 300000:
                        continue
                    parsed = None
                    if stream == "engineering":
                        parsed = _parse_engineering_row(rest)
                    elif stream == "architecture":
                        parsed = _parse_architecture_row(rest)
                    elif stream == "bpharm":
                        parsed = _parse_bpharm_row(rest)
                    else:
                        parsed = _parse_mbbs_or_allied_row(rest, stream)

                    if not parsed:
                        continue
                    college, branch, seat_type, cand_cat = parsed
                    parsed_count += 1
                    stream_ranks[stream].append(rank)

                    app_cat = SEAT_TO_APP_CATEGORY.get(seat_type)
                    if not app_cat:
                        app_cat = SEAT_TO_APP_CATEGORY.get(cand_cat)
                    if not app_cat:
                        continue

                    # Keep clean normalized college/branch key
                    norm_col = re.sub(r"\s+", " ", college).strip(" ,.")
                    norm_br = re.sub(r"\s+", " ", branch).strip(" ,.")
                    key = (exam_name, norm_col, norm_br)
                    rec = aggregated.get(key)
                    if rec is None:
                        rec = {
                            "exam": exam_name,
                            "stream": stream,
                            "college": norm_col,
                            "location": _extract_location_from_college(norm_col),
                            "type": _infer_college_type(norm_col, norm_br),
                            "branch": norm_br,
                            "quota": "Kerala State Merit / CEE CAP",
                            "fee_estimate": (
                                "Govt: ~₹8k–₹15k/yr | Self-Fin: ~₹50k–₹1.2L/yr"
                                if stream in ("engineering", "architecture", "bpharm")
                                else "Govt: ~₹25k–₹50k/yr | Self-Fin: Check CEE portal"
                            ),
                            "opening_rank": rank,
                            "closing_rank_overall": rank,
                            "closing_ranks": {},
                            "allotted_count": 0,
                            "source_file": fn,
                            "phase": phase,
                            "from_uploaded_pdf": True,
                        }
                        aggregated[key] = rec

                    rec["allotted_count"] += 1
                    if rank < rec["opening_rank"]:
                        rec["opening_rank"] = rank
                    if rank > rec["closing_rank_overall"]:
                        rec["closing_rank_overall"] = rank

                    # Only update standard closing rank for clean seat types (skip special quotas inflating General)
                    if seat_type in SEAT_TO_APP_CATEGORY:
                        prev = rec["closing_ranks"].get(app_cat)
                        if prev is None or rank > prev:
                            rec["closing_ranks"][app_cat] = rank
                        # Also allow General seat cutoff fallback if SM absent only later
                    rec["source_file"] = fn
                    rec["phase"] = phase

            if verbose:
                print(f"  -> extracted {parsed_count:,} allotment rows from {fn}")

    # Build clean college cutoff rows
    colleges_out: List[Dict[str, Any]] = []
    for idx, rec in enumerate(sorted(aggregated.values(), key=lambda r: (r["exam"], r["closing_rank_overall"], r["college"])), 1):
        # Ensure General key is always present if any allotment exists
        if "General" not in rec["closing_ranks"]:
            rec["closing_ranks"]["General"] = rec["closing_rank_overall"]
        # Create deterministic slug id
        slug = re.sub(r"[^a-z0-9]+", "_", f"{rec['exam']}_{rec['college']}_{rec['branch']}".lower()).strip("_")[:64]
        rec["id"] = f"pdf_{idx}_{slug}"
        colleges_out.append(rec)

    # Build real rank distribution stats per stream
    streams_stats: Dict[str, Any] = {}
    for stream, ranks in stream_ranks.items():
        if not ranks:
            continue
        sr = sorted(ranks)
        exam_name = stream_to_exam[stream]
        unique_colleges = {r["college"] for r in colleges_out if r["stream"] == stream}
        unique_branches = {r["branch"] for r in colleges_out if r["stream"] == stream}
        streams_stats[stream] = {
            "exam": exam_name,
            "phase": stream_phases.get(stream, ""),
            "source_files": stream_sources.get(stream, []),
            "total_allotted_rows": len(sr),
            "unique_colleges": len(unique_colleges),
            "unique_branches": len(unique_branches),
            "min_rank": sr[0],
            "max_rank": sr[-1],
            "median_rank": sr[len(sr) // 2],
            "percentiles": _compute_percentiles(sr),
            "sample_allotted_ranks": sr[:: max(1, len(sr) // 400)],  # compact curve for instant rank lookups
        }

    now_iso = datetime.now(timezone.utc).isoformat()
    cutoffs_payload = {
        "metadata": {
            "source": "Official CEE Kerala KEAM 2026 Allotment PDFs (uploaded in data/documents/)",
            "generated_at": now_iso,
            "total_entries": len(colleges_out),
            "streams": sorted(stream_sources.keys()),
            "source_files": sorted({fn for fns in stream_sources.values() for fn in fns}),
            "disclaimer": (
                "Closing ranks are extracted directly from the uploaded CEE Kerala KEAM 2026 allotment PDFs. "
                "Actual next-cycle cutoffs may shift based on seat matrix, normalization, and candidate preferences."
            ),
        },
        "colleges": colleges_out,
    }
    stats_payload = {
        "generated_at": now_iso,
        "source": "Official CEE Kerala KEAM 2026 Allotment PDFs",
        "streams": streams_stats,
    }
    return cutoffs_payload, stats_payload


def rebuild_allotment_data(
    docs_dir: str = DOCS_DIR,
    cutoffs_path: str = OUTPUT_CUTOFFS_FILE,
    stats_path: str = OUTPUT_STATS_FILE,
    verbose: bool = True,
) -> Dict[str, Any]:
    cutoffs_payload, stats_payload = parse_allotment_pdfs(docs_dir=docs_dir, verbose=verbose)
    os.makedirs(os.path.dirname(cutoffs_path), exist_ok=True)
    with open(cutoffs_path, "w", encoding="utf-8") as f:
        json.dump(cutoffs_payload, f, indent=2)
    with open(stats_path, "w", encoding="utf-8") as f:
        json.dump(stats_payload, f, indent=2)

    return {
        "total_college_branch_entries": len(cutoffs_payload["colleges"]),
        "source_files": cutoffs_payload["metadata"]["source_files"],
        "streams": {
            k: {
                "exam": v["exam"],
                "phase": v["phase"],
                "rows": v["total_allotted_rows"],
                "colleges": v["unique_colleges"],
                "branches": v["unique_branches"],
                "min_rank": v["min_rank"],
                "max_rank": v["max_rank"],
            }
            for k, v in stats_payload["streams"].items()
        },
        "generated_at": cutoffs_payload["metadata"]["generated_at"],
    }


if __name__ == "__main__":
    summary = rebuild_allotment_data(verbose=True)
    print("\n=== EXTRACTION SUMMARY ===")
    print(json.dumps(summary, indent=2))
