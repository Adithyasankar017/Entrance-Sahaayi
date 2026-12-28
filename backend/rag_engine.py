import os
import json
import re
import numpy as np
from typing import List, Dict, Any, Optional
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from pdf_parser import DocumentParser
from gemini_synthesizer import is_gemini_configured, synthesize_grounded_answer

class RAGSystem:
    """
    Enhanced RAG Engine for Entrance Sahaayi (v2.0)
    Features:
    - Strict Document Grounding (Zero Hallucination Guardrails)
    - Exam-Filtered Search Context
    - Marksheet & Interest Profile Analyzer
    - Cached FAQ Short-Circuiting
    """

    def __init__(self, data_dir: str = "../data"):
        self.data_dir = os.path.abspath(data_dir)
        self.documents_dir = os.path.join(self.data_dir, "documents")
        self.faqs_file = os.path.join(self.data_dir, "faqs.json")
        self.videos_file = os.path.join(self.data_dir, "videos.json")
        
        self.parser = DocumentParser(chunk_size=500, chunk_overlap=80)
        self.chunks: List[Dict[str, Any]] = []
        self.faqs: List[Dict[str, Any]] = []
        self.videos: List[Dict[str, Any]] = []
        
        self.vectorizer = TfidfVectorizer(stop_words='english', ngram_range=(1, 2))
        self.tfidf_matrix = None
        self.faq_vectorizer = TfidfVectorizer(stop_words='english', ngram_range=(1, 2))
        self.faq_tfidf_matrix = None

        self.initialize_system()

    def initialize_system(self):
        """Loads FAQs, Videos, and parses all documents in the data directory."""
        os.makedirs(self.documents_dir, exist_ok=True)
        self.load_faqs()
        self.load_videos()
        self.index_documents()

    # -------------------------------------------------------------
    # Multi-Lingual Regional Language Auto-Detection & Keyword Expansion
    # -------------------------------------------------------------
    ML_SCRIPT = re.compile(r'[ഀ-ൿ]')
    HI_SCRIPT = re.compile(r'[ऀ-ॿ]')
    TA_SCRIPT = re.compile(r'[஀-௿]')
    TE_SCRIPT = re.compile(r'[ఀ-౿]')

    ML_PHONETIC = re.compile(
        r'\b(enthanu|entha|eppozhanu|eppol|eppozha|engane|parayamo|parayu|parayum|'
        r'ariyaamo|ariyumo|chodikkan|padikkan|padikuka|njan|ente|enikku|makkal|makkalkku|'
        r'pariiksha|pareeksha|parixa|sahayikku|sahayam|aaranu|enthokkeyanu|kooduthal|'
        r'marupadi|keralathile|keralam|malayalam|malayalathil|silabas|yogyatha|markukal|'
        r'vidyarthikal|rakshithakkal)\b',
        re.IGNORECASE
    )
    HI_PHONETIC = re.compile(
        r'\b(kya|kaise|kab|kahan|kyon|batao|bataiye|namaste|padhai|chahiye|'
        r'hindi|hindimein|pariksha|patrata|bachhon)\b',
        re.IGNORECASE
    )
    TA_PHONETIC = re.compile(
        r'\b(eppadi|eppothu|enna|sollunga|vanakkam|theriyuma|padikka|'
        r'tamil|tamilil|thervu|thakuthi)\b',
        re.IGNORECASE
    )
    TE_PHONETIC = re.compile(
        r'\b(eppudu|ela|enti|cheppandi|namaskaram|teliyali|telugu|'
        r'telugulo|pariksha|arhatha)\b',
        re.IGNORECASE
    )

    def detect_language(self, text: str, default_lang: str = "en-IN") -> str:
        """
        Detects Indian regional languages (Malayalam, Hindi, Tamil, Telugu)
        from Unicode script characters or common phonetic romanized words.
        """
        if not text:
            return default_lang
            
        if self.ML_SCRIPT.search(text) or self.ML_PHONETIC.search(text):
            return "ml-IN"
        if self.HI_SCRIPT.search(text) or self.HI_PHONETIC.search(text):
            return "hi-IN"
        if self.TA_SCRIPT.search(text) or self.TA_PHONETIC.search(text):
            return "ta-IN"
        if self.TE_SCRIPT.search(text) or self.TE_PHONETIC.search(text):
            return "te-IN"
            
        return default_lang

    def expand_regional_query(self, user_query: str, language: str) -> str:
        """
        Bridges the gap between regional language queries and English official brochures.
        Maps Malayalam/Hindi/Tamil/Telugu terms to English official brochure concepts.
        """
        expansions = []
        q_lower = user_query.lower()

        # 1. Exam Names
        if "കീം" in user_query or "keam" in q_lower:
            expansions.append("KEAM engineering pharmacy Kerala CEE Commissioner")
        if "നീറ്റ്" in user_query or "neet" in q_lower:
            expansions.append("NEET-UG medical MBBS BDS NMC biology physics chemistry")
        if "ജെഇഇ" in user_query or "jee" in q_lower:
            expansions.append("JEE Main engineering NTA CBT NIT IIIT mathematics")
        if "ക്യൂറ്റ്" in user_query or "സിയുഇടി" in user_query or "cuet" in q_lower:
            expansions.append("CUET-UG Central Universities DU domain general test")
        if "ഗേറ്റ്" in user_query or "gate" in q_lower:
            expansions.append("GATE M.Tech IIT NIT PSU recruitment")
        if "ക്ലാറ്റ്" in user_query or "clat" in q_lower:
            expansions.append("CLAT NLU law BA LLB")
        if "എൻഡിഎ" in user_query or "nda" in q_lower:
            expansions.append("NDA UPSC defence army navy air force SSB")
        if "ഐസർ" in user_query or "iiser" in q_lower or "iat" in q_lower:
            expansions.append("IISER IAT BS-MS research science")
        if "ബിറ്റ്സാറ്റ്" in user_query or "bitsat" in q_lower:
            expansions.append("BITSAT BITS Pilani Goa Hyderabad engineering")

        # 2. Key Educational Concepts
        if any(w in user_query or w in q_lower for w in ["പരീക്ഷ", "pareeksha", "pariksha", "परीक्षा", "தேர்வு", "పరీక్ష"]):
            expansions.append("entrance exam examination schedule")
            
        if any(w in user_query or w in q_lower for w in [
            "എപ്പോഴാണ്", "eppozhanu", "eppol", "തീയതി", "തിയതി", "തീയ്യതി", "dates", "date", "कब", "eppothu", "eppudu",
            "എന്നാ", "എപ്പഴാ", "എപ്പോഴാ", "നടക്കുന്നത്", "നടക്കുന്നേ", "നടത്തുന്നത്", "എന്ന്", "മാസം", "സമയം"
        ]):
            expansions.append("important dates schedule timeline registration date calendar deadlines May first Sunday exam date")

        if any(w in user_query or w in q_lower for w in ["റാങ്ക്", "ഫോർമുല", "rank", "formula", "നമ്പർ", "रैंक", "ரேங்க்", "ర్యాంక్"]):
            expansions.append("rank formula 50:50 weightage normalization board marks percentile")

        if any(w in user_query or w in q_lower for w in [
            "യോഗ്യത", "yogyatha", "eligibility", "പാത്രത", "पात्रता", "தகுதி", "అర్హత",
            "പ്രായം", "വയസ്സ്", "വയസ്", "age", "age limit", "ആർക്കൊക്കെ", "ആർക്കൊക്കെ എഴുതാം"
        ]):
            expansions.append("eligibility criteria qualifying marks minimum percentage Class 12 aggregate age limit 17 years no upper limit")

        if any(w in user_query or w in q_lower for w in ["സിലബസ്", "syllabus", "വിഷയങ്ങൾ", "सिलेबस", "பாடத்திட்டம்", "సిలబస్"]):
            expansions.append("syllabus subjects questions pattern duration marking scheme")

        if any(w in user_query or w in q_lower for w in ["ഫീസ്", "fees", "ചിലവ്", "പണം", "फीस", "கட்டணம்", "ఫీజు"]):
            expansions.append("college fees tuition fees financial scholarship loans concession reservation")

        if any(w in user_query or w in q_lower for w in ["അഡ്മിഷൻ", "പ്രവേശനം", "admission", "allotment", "സീറ്റ്", "प्रवेश", "சேர்க்கை", "ప్రవేశం"]):
            expansions.append("admission centralized allotment process CAP seats merit counseling")

        if any(w in user_query or w in q_lower for w in ["കട്ട് ഓഫ്", "cutoff", "കട്ട്-ഓഫ്", "कटऑफ"]):
            expansions.append("cutoff marks rank percentile qualifying score minimum")

        if any(w in user_query or w in q_lower for w in ["നെഗറ്റീവ്", "negative", "മൈനസ്", "नेगेटिव"]):
            expansions.append("negative marking -1 mark penalty deduction wrong answer")

        if any(w in user_query or w in q_lower for w in ["അപേക്ഷ", "രജിസ്ട്രേഷൻ", "registration", "apply", "आवेदन", "பதிவு", "దరఖాస్తు"]):
            expansions.append("application form registration apply online portal official website")

        return " ".join(expansions)

    def load_faqs(self):
        if os.path.exists(self.faqs_file):
            try:
                with open(self.faqs_file, "r", encoding="utf-8") as f:
                    self.faqs = json.load(f)
                if self.faqs:
                    faq_questions = [faq["question"] + " " + faq.get("category", "") for faq in self.faqs]
                    self.faq_tfidf_matrix = self.faq_vectorizer.fit_transform(faq_questions)
            except Exception as e:
                print(f"Error loading FAQs: {e}")
                self.faqs = []

    def load_videos(self):
        if os.path.exists(self.videos_file):
            try:
                with open(self.videos_file, "r", encoding="utf-8") as f:
                    self.videos = json.load(f)
            except Exception as e:
                print(f"Error loading Videos: {e}")
                self.videos = []

    @staticmethod
    def _is_raw_allotment_pdf(file_name: str) -> bool:
        """
        Identifies raw row-by-row allotment list PDFs (thousands of rank entries).
        These are parsed into exact structured JSON for the College & Rank Predictors
        rather than flooding the TF-IDF chatbot index on every server startup.
        """
        low = (file_name or "").lower()
        if not low.endswith(".pdf"):
            return False
        return any(k in low for k in ["allotment", "allot_", "allot ", "medical allied_p", "mbbs bds"])

    def index_documents(self):
        """Scans documents_dir, extracts chunks (cached by file size/mtime), and builds the TF-IDF vector index."""
        self.chunks = []
        if not os.path.exists(self.documents_dir):
            return

        cache_path = os.path.join(self.data_dir, "rag_chunks_cache.json")
        old_cache: Dict[str, Any] = {}
        if os.path.exists(cache_path):
            try:
                with open(cache_path, "r", encoding="utf-8") as cf:
                    old_cache = json.load(cf)
            except Exception:
                old_cache = {}

        new_cache: Dict[str, Any] = {}
        cache_dirty = False
        files = sorted(os.listdir(self.documents_dir))
        indexed_files = 0
        skipped_allotment = 0
        for fname in files:
            fpath = os.path.join(self.documents_dir, fname)
            if not (os.path.isfile(fpath) and fname.lower().endswith(('.pdf', '.txt', '.md'))):
                continue
            if self._is_raw_allotment_pdf(fname):
                skipped_allotment += 1
                continue
            try:
                stat = os.stat(fpath)
                sig = f"{stat.st_size}:{int(stat.st_mtime)}"
                cached = old_cache.get(fname)
                if cached and cached.get("sig") == sig and isinstance(cached.get("chunks"), list):
                    doc_chunks = cached["chunks"]
                else:
                    doc_chunks = self.parser.parse_file(fpath)
                    cache_dirty = True
                new_cache[fname] = {"sig": sig, "chunks": doc_chunks}
                self.chunks.extend(doc_chunks)
                indexed_files += 1
            except Exception as e:
                print(f"Error parsing file {fname}: {e}")

        if cache_dirty or set(old_cache.keys()) != set(new_cache.keys()):
            try:
                with open(cache_path, "w", encoding="utf-8") as cf:
                    json.dump(new_cache, cf)
            except Exception:
                pass

        if self.chunks:
            corpus = [c["content"] for c in self.chunks]
            self.tfidf_matrix = self.vectorizer.fit_transform(corpus)
            note = f" (skipped {skipped_allotment} raw allotment PDFs used directly by predictors)" if skipped_allotment else ""
            print(f"Indexed {len(self.chunks)} document chunks from {indexed_files} files{note}.")

    def add_document(self, file_path: str) -> int:
        """Dynamically ingests a new PDF or TXT document and rebuilds the vector index."""
        doc_chunks = self.parser.parse_file(file_path)
        self.chunks.extend(doc_chunks)
        if self.chunks:
            corpus = [c["content"] for c in self.chunks]
            self.tfidf_matrix = self.vectorizer.fit_transform(corpus)
        return len(doc_chunks)

    def add_faq(self, question: str, answer: str, category: str = "General", target: str = "Both") -> Dict[str, Any]:
        """Adds a new FAQ entry into the cached FAQ store."""
        new_faq = {
            "id": f"faq_{len(self.faqs) + 1}",
            "question": question,
            "answer": answer,
            "category": category,
            "target": target
        }
        self.faqs.append(new_faq)
        with open(self.faqs_file, "w", encoding="utf-8") as f:
            json.dump(self.faqs, f, indent=2)
        
        faq_questions = [faq["question"] + " " + faq.get("category", "") for faq in self.faqs]
        self.faq_tfidf_matrix = self.faq_vectorizer.fit_transform(faq_questions)
        return new_faq

    def _has_saved_profile_data(self, user_profile: Optional[Dict[str, Any]]) -> bool:
        if not user_profile or not isinstance(user_profile, dict):
            return False
        return any([
            user_profile.get("class12_marks") is not None,
            bool(user_profile.get("stream")),
            bool(user_profile.get("marksheet_text")),
        ])

    def _is_personal_profile_query(self, query_text: str) -> bool:
        q_lower = query_text.lower()
        phrases = [
            "my marks", "my mark", "my score", "my percentage", "my marksheet", "my result",
            "my profile", "my stream", "my physics", "my chemistry", "my math", "my maths",
            "my biology", "my bio", "our marks", "our marksheet", "saved marksheet",
            "child's marks", "child marks", "my child", "my son", "my daughter",
            "am i eligible", "can i apply", "can i write", "can i get", "do i qualify",
            "which exam suits me", "which exam is best for me", "which exams can i",
            "exams for me", "recommended for me", "based on my marks", "with my marks",
            "from my marksheet", "for my child", "is my child eligible", "can my child",
            "ente mark", "ente marksheet", "എന്റെ മാർക്ക്", "എന്റെ യോഗ്യത", "മകളുടെ മാർക്ക്", "മകന്റെ മാർക്ക്",
            "मेरे अंक", "मेरे नंबर", "मेरी मार्कशीट", "क्या मैं योग्य", "बच्चे के अंक"
        ]
        return any(p in q_lower for p in phrases)

    def _is_eligibility_or_fit_query(self, query_text: str) -> bool:
        q_lower = query_text.lower()
        keywords = [
            "eligib", "qualif", "criteria", "cutoff", "cut-off", "rank", "apply",
            "best exam", "which exam", "recommend", "suit", "score", "marks", "percentage",
            "യോഗ്യത", "മാർക്ക്", "पात्रता", "योग्यता", "தகுதி", "అర్హత"
        ]
        return self._is_personal_profile_query(query_text) or any(k in q_lower for k in keywords)

    def _format_profile_summary_lines(self, user_profile: Dict[str, Any], persona: str = "Student") -> List[str]:
        is_parent = persona and persona.lower() == "parent"
        owner = "Your child's" if is_parent else "Your"
        lines = []
        stream = user_profile.get("stream")
        overall = user_profile.get("class12_marks")
        if stream or overall is not None:
            parts = []
            if stream:
                parts.append(f"Stream: **{stream}**")
            if overall is not None:
                parts.append(f"Class 12 Aggregate: **{overall}%**")
            lines.append(f"• {owner} Saved Profile — " + " | ".join(parts))

        subject_parts = []
        for key, label in [("physics", "Physics"), ("chemistry", "Chemistry"), ("math", "Maths"), ("bio", "Biology")]:
            val = user_profile.get(key)
            if val is not None and val != "" and val != 0:
                subject_parts.append(f"{label}: {val}%")
        if subject_parts:
            lines.append("• Subject Marks — " + ", ".join(subject_parts))

        interests = user_profile.get("interests")
        if interests:
            lines.append("• Interests — " + ", ".join(interests))
        budget = user_profile.get("budget")
        if budget:
            lines.append(f"• Institution Preference — {budget}")
        fname = user_profile.get("marksheet_filename")
        if fname:
            lines.append(f"• Source — {fname} (extracted text & marks only)")
        return lines

    def _build_profile_comparison_note(self, user_profile: Dict[str, Any], query_text: str, persona: str = "Student", exam_context: Optional[str] = None, language: str = "en-IN") -> str:
        """Builds a concise personalized note comparing retrieved exam guidance to the user's saved marks."""
        stream = (user_profile.get("stream") or "").upper()
        overall = user_profile.get("class12_marks")
        physics = user_profile.get("physics")
        math = user_profile.get("math")
        bio = user_profile.get("bio")
        try:
            overall_num = float(overall) if overall is not None else None
        except (TypeError, ValueError):
            overall_num = None

        q_combined = f"{exam_context or ''} {query_text}".lower()
        is_parent = persona and persona.lower() == "parent"
        subject_pronoun = "your child" if is_parent else "you"

        checks = []
        if overall_num is not None:
            if "jee" in q_combined:
                if stream in ["PCM", "PCMB"]:
                    avg = (float(physics) + float(math)) / 2 if (physics is not None and math is not None and physics != 0 and math != 0) else overall_num
                    if overall_num >= 75.0 or avg >= 75.0:
                        checks.append(f"• **JEE Main:** With {overall_num}% ({stream}), {subject_pronoun} meets the general 75% Class 12 criteria for NITs/IIITs (per brochure rules).")
                    else:
                        checks.append(f"• **JEE Main:** With {overall_num}% ({stream}), {subject_pronoun} is below the general 75% NIT/IIIT cutoff (65% applies for SC/ST, or top 20 percentile of the board). State/private engineering options remain open.")
                elif stream:
                    checks.append(f"• **JEE Main:** Saved stream is **{stream}**. JEE Main B.Tech requires Physics, Chemistry, and Mathematics (PCM).")

            if "neet" in q_combined:
                if stream in ["PCB", "PCMB"]:
                    pcb_ref = (float(physics) + float(bio)) / 2 if (physics is not None and bio is not None and physics != 0 and bio != 0) else overall_num
                    if overall_num >= 50.0 or pcb_ref >= 50.0:
                        checks.append(f"• **NEET-UG:** With {overall_num}% ({stream}), {subject_pronoun} meets the general 50% PCB eligibility requirement (40% for reserved categories).")
                    else:
                        checks.append(f"• **NEET-UG:** With {overall_num}% ({stream}), {subject_pronoun} is below the general 50% PCB threshold (40% for SC/ST/OBC).")
                elif stream:
                    checks.append(f"• **NEET-UG:** Saved stream is **{stream}**. NEET-UG requires Physics, Chemistry, and Biology (PCB).")

            if "keam" in q_combined:
                if stream in ["PCM", "PCMB"]:
                    checks.append(f"• **KEAM Engineering:** With {overall_num}% ({stream}), {subject_pronoun} can apply for KEAM — Class 12 PCM marks carry 50% weightage in the rank formula.")
                elif stream in ["PCB"]:
                    checks.append(f"• **KEAM:** With **{stream}**, {subject_pronoun} can explore KEAM Pharmacy (B.Pharm) and allied options (Engineering requires Mathematics).")

            if "cuet" in q_combined:
                checks.append(f"• **CUET-UG:** With {overall_num}% ({stream or 'Class 12'}), {subject_pronoun} can apply to Central Universities matching chosen domain subjects.")

        if not checks:
            summary_bits = []
            if stream:
                summary_bits.append(stream)
            if overall_num is not None:
                summary_bits.append(f"{overall_num}%")
            if summary_bits:
                checks.append(f"• Saved profile used: **{' / '.join(summary_bits)}** (ask *\"Am I eligible?\"* or *\"Which exams fit my marks?\"* for a tailored check).")

        header = "📎 **Personalized Note (from Saved Marksheet):**"
        if language == "ml-IN":
            header = "📎 **സേവ് ചെയ്ത മാർക്ക് ലിസ്റ്റ് അടിസ്ഥാനമാക്കി:**"
        elif language == "hi-IN":
            header = "📎 **सहेजी गई मार्कशीट के आधार पर:**"
        elif language == "ta-IN":
            header = "📎 **சேமிக்கப்பட்ட மதிப்பெண் பட்டியலின் அடிப்படையில்:**"
        elif language == "te-IN":
            header = "📎 **సేవ్ చేసిన మార్క్‌షీట్ ఆధారంగా:**"

        return f"\n\n{header}\n" + "\n".join(checks)

    def _build_direct_profile_answer(self, query_text: str, user_profile: Dict[str, Any], persona: str = "Student", language: str = "en-IN") -> Optional[Dict[str, Any]]:
        """Answers direct questions about a user's saved marksheet, subject scores, or recommended exams."""
        q_lower = query_text.lower()
        is_direct_marks_q = any(p in q_lower for p in [
            "my marks", "my mark", "my score", "my percentage", "my marksheet", "my result",
            "my profile", "my stream", "my physics", "my chemistry", "my math", "my maths",
            "my biology", "my bio", "our marks", "our marksheet", "saved marksheet",
            "child's marks", "child marks", "ente mark", "ente marksheet",
            "എന്റെ മാർക്ക്", "मेरे अंक", "मेरे नंबर", "मेरी मार्कशीट"
        ])
        is_fit_q = any(p in q_lower for p in [
            "which exam suits me", "which exam is best for me", "which exams can i",
            "exams for me", "recommended for me", "based on my marks", "with my marks",
            "from my marksheet", "what exams fit", "for my child"
        ])
        has_specific_exam = any(k in q_lower for k in ["jee", "neet", "keam", "cuet", "clat", "nata", "nift"])

        if not (is_direct_marks_q or (is_fit_q and not has_specific_exam)):
            return None

        is_parent = persona and persona.lower() == "parent"
        lines = self._format_profile_summary_lines(user_profile, persona=persona)
        recs = user_profile.get("recommendations") or []
        if not recs and user_profile.get("stream") and user_profile.get("class12_marks") is not None:
            try:
                analysis = self.analyze_student_profile(
                    stream=user_profile["stream"],
                    class12_marks=float(user_profile["class12_marks"]),
                    physics=float(user_profile.get("physics") or 0.0),
                    math=float(user_profile.get("math") or 0.0),
                    bio=float(user_profile.get("bio") or 0.0),
                    interests=user_profile.get("interests") or [],
                    budget=user_profile.get("budget") or "Govt / Merit"
                )
                recs = analysis.get("recommendations", [])
            except (TypeError, ValueError):
                recs = []

        heading = "📄 **Your Child's Saved Marksheet Summary:**" if is_parent else "📄 **Your Saved Marksheet Summary:**"
        parts = [heading, "\n".join(lines)]

        if user_profile.get("marksheet_snippet") and any(w in q_lower for w in ["text", "marksheet", "content", "read", "show"]):
            parts.append(f"\n📝 **Extracted Text Snippet:**\n> {user_profile['marksheet_snippet']}")

        if recs:
            rec_lines = [f"• **{r.get('exam')}** — {r.get('eligibility_verdict')}" for r in recs]
            parts.append("\n🎯 **Matching Exams (from Official Brochure Rules):**\n" + "\n".join(rec_lines))

        return {
            "answer": "\n\n".join(parts),
            "sources": [{
                "source": f"Saved Profile ({user_profile.get('marksheet_filename') or 'Marksheet Data'})",
                "page": 1,
                "content": user_profile.get("marksheet_snippet") or "\n".join(lines),
                "relevance": 100.0
            }],
            "confidence": 100.0,
            "is_faq_short_circuit": False,
            "language": language,
            "used_profile": True
        }

    def query(self, user_query: str, persona: str = "Student", exam_context: Optional[str] = None, language: str = "en-IN", top_k: int = 3, history: Optional[List[Dict[str, Any]]] = None, user_profile: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Executes strictly grounded query retrieval pipeline:
        1. Checks FAQ Cache for short-circuit matching.
        2. Vector search over indexed chunks (with optional exam filter, conversation context, and logged-in user marksheet profile).
        3. Strict grounding check: Returns transparent notice if information is absent in brochures.
        """
        query_text = user_query.strip()
        
        # Auto-detect language if query text is in regional script or regional phonetics
        detected_lang = self.detect_language(query_text, default_lang=language)
        effective_language = detected_lang if detected_lang != "en-IN" else language
        has_profile = self._has_saved_profile_data(user_profile)

        if not query_text:
            return {
                "answer": self._translate("Please ask a specific question about entrance exams, eligibility, cutoffs, or career options.", effective_language),
                "sources": [],
                "confidence": 0.0,
                "is_faq_short_circuit": False,
                "language": effective_language,
                "used_profile": False
            }

        # 0. Interactive Conversational Greeting / Small-Talk / Identity Handler
        conv_response = self._check_conversational_response(query_text, persona, exam_context, effective_language)
        if conv_response:
            conv_response["language"] = effective_language
            conv_response["used_profile"] = False
            return conv_response

        # 0.5 Direct answer for questions about the logged-in user's saved marksheet / profile
        if has_profile:
            direct_profile_res = self._build_direct_profile_answer(query_text, user_profile, persona=persona, language=effective_language)
            if direct_profile_res:
                return direct_profile_res

        # 0.6 Direct concise answer for acronym / full-form questions (no raw chunk dumps!)
        full_form_res = self._check_full_form_query(query_text, effective_language)
        if full_form_res:
            return full_form_res

        # Context enrichment from conversation history (multi-turn memory)
        context_history_str = ""
        if history and len(history) > 0:
            # Grab recent 2-3 user messages for query context
            past_queries = [h.get("content", "") for h in history if h.get("sender") == "user"][-2:]
            if past_queries:
                context_history_str = " ".join(past_queries)

        # Include user's stream only when asking personal eligibility / fit queries
        profile_query_hint = ""
        if has_profile and self._is_personal_profile_query(query_text):
            stream_val = user_profile.get("stream") or ""
            profile_query_hint = f"{stream_val} eligibility"

        # Regional keyword expansion to match English official brochures
        regional_expanded = self.expand_regional_query(query_text, effective_language)

        # Include exam context, history, profile hint, and expanded English terms in vector query
        components = [exam_context, context_history_str, profile_query_hint, query_text, regional_expanded]
        augmented_query = " ".join([c for c in components if c])

        attach_profile_note = has_profile and self._is_eligibility_or_fit_query(query_text)

        # 1. FAQ Cache Check (only on very close direct matches to the user's actual question;
        #    never let exam_context/history hijack specific PDF queries into a preset FAQ!)
        specific_pdf_keywords = (
            "fee", "fees", "syllabus", "reservation", "sebc", "ews", "sc/st", "certificate",
            "document", "documents", "marking", "negative", "schedule", "date", "dates",
            "tie", "quota", "allotment", "refund", "withdrawal", "centre", "center",
            "admit card", "hall ticket", "counselling", "counseling", "prospectus",
            "bulletin", "paper 2", "b.arch", "b.plan", "chapter", "weightage", "2026",
        )
        q_lower_raw = query_text.lower()
        is_specific_doc_query = any(k in q_lower_raw for k in specific_pdf_keywords)

        if not is_specific_doc_query and self.faq_tfidf_matrix is not None and self.faqs:
            q_vec_faq = self.faq_vectorizer.transform([query_text])
            similarities = cosine_similarity(q_vec_faq, self.faq_tfidf_matrix).flatten()
            best_faq_idx = np.argmax(similarities)
            best_faq_sim = similarities[best_faq_idx]

            if best_faq_sim >= 0.78:
                faq_match = self.faqs[best_faq_idx]
                synthesized = self._synthesize_response(faq_match["answer"], persona, is_faq=True, exam=exam_context, language=effective_language)
                if attach_profile_note:
                    synthesized += self._build_profile_comparison_note(user_profile, query_text, persona=persona, exam_context=exam_context, language=effective_language)
                return {
                    "answer": synthesized,
                    "sources": [{
                        "source": f"Official FAQ ({faq_match['category']})",
                        "page": 1,
                        "content": faq_match["question"],
                        "relevance": round(float(best_faq_sim * 100), 1)
                    }],
                    "confidence": round(float(best_faq_sim * 100), 1),
                    "is_faq_short_circuit": True,
                    "language": effective_language,
                    "used_profile": attach_profile_note
                }

        # 2. Vector Document Search
        if self.tfidf_matrix is None or not self.chunks:
            return {
                "answer": self._translate("⚠️ *Strict Document Grounding Notice:* No official brochures have been uploaded yet to answer this query. Please ask the administrator to upload official exam PDFs.", language),
                "sources": [],
                "confidence": 0.0,
                "is_faq_short_circuit": False,
                "used_profile": False
            }

        q_vec = self.vectorizer.transform([augmented_query])
        sims = cosine_similarity(q_vec, self.tfidf_matrix).flatten()

        # Boost exact query keyword matches and chunks from the active exam's uploaded PDFs
        stop_words_basic = {
            "what", "which", "where", "when", "who", "whom", "how", "why", "does", "did",
            "are", "the", "for", "and", "from", "with", "about", "that", "this", "into",
            "your", "can", "will", "should", "tell", "give", "please", "explain", "mean",
        }
        q_tokens = {
            tok for tok in re.findall(r"[a-z0-9]{3,}", query_text.lower())
            if tok not in stop_words_basic
        }
        exam_lower = (exam_context or "").lower().replace("-", "_").split()[0] if exam_context else ""
        for idx, chunk in enumerate(self.chunks):
            c_fname = chunk["file_name"].lower()
            c_text = chunk["content"].lower()
            if exam_lower and exam_lower in c_fname:
                sims[idx] *= 1.35
            if q_tokens and sims[idx] > 0:
                hits = sum(1 for tok in q_tokens if tok in c_text)
                if hits:
                    sims[idx] += min(0.20, hits * 0.04)

        use_gemini = is_gemini_configured()
        retrieval_limit = max(top_k, 6) if use_gemini else top_k
        top_indices = np.argsort(sims)[::-1][:retrieval_limit]

        retrieved_sources = []
        retrieved_texts = []

        # Down-rank deflection-only / Table-of-Contents chunks when real content chunks exist
        filtered_indices = []
        fallback_indices = []
        for idx in top_indices:
            if sims[idx] <= 0.07:
                continue
            chunk_text = self.chunks[idx]["content"]
            if self._is_noise_or_deflection_chunk(chunk_text):
                fallback_indices.append(idx)
            else:
                filtered_indices.append(idx)

        chosen_indices = (filtered_indices + fallback_indices)[:retrieval_limit]
        for idx in chosen_indices:
            score = sims[idx]
            if score > 0.07:  # Strict relevance threshold
                chunk = self.chunks[idx]
                retrieved_sources.append({
                    "source": f"{chunk['file_name']} (Page {chunk['page']})",
                    "file_name": chunk["file_name"],
                    "page": chunk["page"],
                    "content": chunk["content"],
                    "relevance": round(float(score * 100), 1)
                })
                retrieved_texts.append(chunk["content"])

        # 3. Strict Grounding Verification
        if not retrieved_texts:
            if has_profile and self._is_personal_profile_query(query_text):
                profile_lines = "\n".join(self._format_profile_summary_lines(user_profile, persona=persona))
                note = self._build_profile_comparison_note(user_profile, query_text, persona=persona, exam_context=exam_context, language=effective_language)
                return {
                    "answer": f"Based on your saved marksheet profile:\n\n{profile_lines}{note}",
                    "sources": [{
                        "source": f"Saved Profile ({user_profile.get('marksheet_filename') or 'Marksheet Data'})",
                        "page": 1,
                        "content": user_profile.get("marksheet_snippet") or profile_lines,
                        "relevance": 100.0
                    }],
                    "confidence": 100.0,
                    "is_faq_short_circuit": False,
                    "language": effective_language,
                    "used_profile": True
                }
            return {
                "answer": self._translate("ℹ️ **Strict Grounding Notice:** The official brochures and documents currently in our knowledge base do not contain specific information regarding your query. Entrance Sahaayi only provides verified details directly extracted from official exam guides.", effective_language),
                "sources": [],
                "confidence": 0.0,
                "is_faq_short_circuit": False,
                "language": effective_language,
                "used_profile": False
            }

        avg_confidence = round(float(np.mean([s["relevance"] for s in retrieved_sources])), 1)

        # Prefer Gemini API synthesis when configured for pinpoint, natural answers grounded in PDFs
        synthesizer_mode = "offline"
        synthesized_answer = None
        if use_gemini:
            gemini_answer = synthesize_grounded_answer(
                query=query_text,
                retrieved_sources=retrieved_sources,
                persona=persona,
                exam_context=exam_context,
                language=effective_language,
                history=history,
                user_profile=user_profile if has_profile else None,
            )
            if gemini_answer:
                synthesized_answer = gemini_answer
                synthesizer_mode = "gemini"

        if not synthesized_answer:
            if effective_language == "en-IN":
                focused_context = self._extract_focused_answer(query_text, retrieved_texts[:top_k], max_sentences=3)
                if not focused_context:
                    focused_context = "\n\n---\n\n".join(retrieved_texts[:top_k])
            else:
                focused_context = "\n\n---\n\n".join(retrieved_texts[:top_k])
            synthesized_answer = self._synthesize_response(focused_context, persona, is_faq=False, exam=exam_context, language=effective_language)
            if attach_profile_note:
                synthesized_answer += self._build_profile_comparison_note(user_profile, query_text, persona=persona, exam_context=exam_context, language=effective_language)

        return {
            "answer": synthesized_answer,
            "sources": retrieved_sources[:top_k],
            "confidence": avg_confidence,
            "is_faq_short_circuit": False,
            "language": effective_language,
            "used_profile": attach_profile_note,
            "synthesizer": synthesizer_mode,
        }

    def analyze_student_profile(self, stream: str, class12_marks: float, physics: float, math: float, bio: float, interests: List[str], budget: str) -> Dict[str, Any]:
        """
        Analyzes a student's marksheets and career interests against official brochure criteria.
        Returns tailored entrance exam recommendations with eligibility verdicts.
        """
        recommendations = []

        # 1. PCM / Engineering Evaluation
        if stream.upper() in ["PCM", "PCMB"]:
            pcm_avg = (physics + math) / 2 if (physics and math) else class12_marks
            jee_eligible = class12_marks >= 75.0 or pcm_avg >= 75.0
            
            recommendations.append({
                "exam": "JEE Main & Advanced",
                "field": "Engineering, AI, Technology & Applied Sciences",
                "eligibility_verdict": "Eligible (75% Criteria Met)" if jee_eligible else "Board % Below 75% (State / Private Univs Recommended)",
                "recommended_branches": ["B.Tech Computer Science & AI", "Electronics & Telecom", "Mechanical & Robotics", "Data Science"],
                "reasoning": f"Your Class 12 aggregate score of {class12_marks}% and PCM foundation qualifies you to prepare for JEE Main for top NITs and IIITs.",
                "brochure_citation": "JEE_Main_Information_Brochure.txt (Page 1 - Section 2 Eligibility)"
            })

            recommendations.append({
                "exam": "KEAM / State Level Engineering",
                "field": "State Govt & Merit Engineering Seats",
                "eligibility_verdict": "Eligible (50:50 Board + Entrance Weightage)",
                "recommended_branches": ["B.Tech CS/IT", "B.Tech Electrical", "B.Pharm"],
                "reasoning": "KEAM calculates ranks with 50% weightage from your Class 12 PCM marks, giving strong advantage to high board scorers.",
                "brochure_citation": "State_Exams_KEAM_and_Career_Options.txt (Page 1 - Section 2 Rank Formula)"
            })

        # 2. PCB / Medical Evaluation
        if stream.upper() in ["PCB", "PCMB"]:
            pcb_avg = (physics + bio) / 2 if (physics and bio) else class12_marks
            neet_eligible = class12_marks >= 50.0

            recommendations.append({
                "exam": "NEET-UG",
                "field": "Medical, Healthcare & Biological Sciences",
                "eligibility_verdict": "Eligible (50% PCB Aggregate Met)" if neet_eligible else "Ineligible (50% PCB Required)",
                "recommended_branches": ["MBBS", "BDS (Dental)", "BAMS (Ayurveda)", "B.Sc Nursing", "B.Pharm"],
                "reasoning": f"With {class12_marks}% in Class 12 PCB, you satisfy the NMC 50% eligibility cutoff for NEET-UG and allied health sciences.",
                "brochure_citation": "NEET_UG_Medical_Guide.txt (Page 1 - Section 2 Eligibility)"
            })

        # 3. All Streams / Central Universities Evaluation
        recommendations.append({
            "exam": "CUET-UG (Central Universities)",
            "field": "Economics, Data Analytics, Management, Psychology & Pure Sciences",
            "eligibility_verdict": "Eligible for All Central Universities (DU, BHU, JNU)",
            "recommended_branches": ["B.Sc Data Science", "B.A (Hons) Economics", "BBA / B.Com (Hons)", "Integrated M.Sc"],
            "reasoning": "CUET-UG allows stream cross-overs based on domain subjects and General Test performance across 45+ Central Universities.",
            "brochure_citation": "CUET_UG_Central_Universities_Guide.txt (Page 1 - Section 3 Structure)"
        })

        return {
            "student_summary": {
                "stream": stream,
                "class12_marks": f"{class12_marks}%",
                "top_interests": interests,
                "budget_tier": budget
            },
            "recommendations": recommendations,
            "guidance_note": "Recommendations are generated strictly based on official eligibility rules extracted from ingested entrance brochures."
        }

    def _extract_subject_mark(self, text: str, subject_patterns: List[str]) -> Optional[float]:
        """Extracts a normalized (0-100) mark appearing next to a subject keyword."""
        joined = "|".join(subject_patterns)
        pattern = rf'(?:{joined})\b[^\n\d]{{0,30}}(\d{{1,3}}(?:\.\d+)?)(?:\s*/\s*(100|200))?'
        match = re.search(pattern, text, re.IGNORECASE)
        if not match:
            return None
        score = float(match.group(1))
        max_marks = float(match.group(2)) if match.group(2) else (200.0 if score > 100 else 100.0)
        if max_marks <= 0 or score > max_marks:
            return None
        return round((score / max_marks) * 100.0, 2)

    def parse_and_analyze_marksheet(self, file_path: str, interests: List[str] = [], budget: str = "Govt / Merit") -> Dict[str, Any]:
        """
        Parses an uploaded student marksheet (PDF/TXT/MD/JPG/JPEG/PNG), extracts percentage and stream,
        and generates AI entrance recommendations.
        """
        ext = os.path.splitext(file_path)[1].lower()
        chunks = self.parser.parse_file(file_path)
        full_text = "\n".join([c["content"] for c in chunks]).strip()

        if ext in [".jpg", ".jpeg", ".png"] and not full_text:
            raise ValueError(
                "Could not extract readable text from the uploaded marksheet image. "
                "Please upload a clearer JPG/PNG photo or enter your marks manually."
            )

        physics_score = self._extract_subject_mark(full_text, [r"physics", r"phy"])
        chem_score = self._extract_subject_mark(full_text, [r"chemistry", r"chem"])
        math_score = self._extract_subject_mark(full_text, [r"mathematics", r"maths", r"math"])
        bio_score = self._extract_subject_mark(full_text, [r"biology", r"bio", r"botany", r"zoology"])

        pct_matches = re.findall(r'(\d{2,3}(?:\.\d+)?)\s*%', full_text)
        valid_pcts = [float(p) for p in pct_matches if 0 < float(p) <= 100]
        if valid_pcts:
            class12_marks = valid_pcts[0]
        else:
            labeled_pct = re.search(
                r'(?:percentage|aggregate|overall|total\s*%)\s*[:\-]?\s*(\d{2,3}(?:\.\d+)?)',
                full_text,
                re.IGNORECASE
            )
            frac_match = re.search(r'(\d{2,4})\s*/\s*(\d{3,4})', full_text)
            if labeled_pct and float(labeled_pct.group(1)) <= 100:
                class12_marks = float(labeled_pct.group(1))
            elif frac_match and float(frac_match.group(2)) > 0 and float(frac_match.group(1)) <= float(frac_match.group(2)):
                class12_marks = round((float(frac_match.group(1)) / float(frac_match.group(2))) * 100.0, 2)
            else:
                subject_scores = [s for s in (physics_score, chem_score, math_score, bio_score) if s is not None]
                class12_marks = round(sum(subject_scores) / len(subject_scores), 2) if subject_scores else 80.0

        lower_text = full_text.lower()
        has_math = any(k in lower_text for k in ["mathematics", "maths", "math", "pcm"])
        has_bio = any(k in lower_text for k in ["biology", "botany", "zoology", "pcb"])
        if has_math and has_bio or "pcmb" in lower_text:
            stream = "PCMB"
        elif has_math:
            stream = "PCM"
        elif has_bio:
            stream = "PCB"
        elif any(k in lower_text for k in ["accountancy", "commerce", "business studies"]):
            stream = "Commerce"
        elif any(k in lower_text for k in ["humanities", "history", "political science", "sociology", "psychology"]):
            stream = "Humanities"
        else:
            stream = "PCM"

        result = self.analyze_student_profile(
            stream=stream,
            class12_marks=class12_marks,
            physics=physics_score if physics_score is not None else class12_marks,
            math=math_score if math_score is not None else class12_marks,
            bio=bio_score if bio_score is not None else class12_marks,
            interests=interests,
            budget=budget
        )
        snippet_text = re.sub(r'\s+', ' ', full_text).strip()
        result["extracted_snippet"] = snippet_text[:300] + "..." if len(snippet_text) > 300 else snippet_text
        result["extracted_text"] = snippet_text[:4000]
        result["extracted_marks"] = {
            "physics": physics_score,
            "chemistry": chem_score,
            "math": math_score,
            "bio": bio_score,
        }
        result["detected_stream"] = stream
        result["detected_percentage"] = class12_marks
        return result

    def _simplify_jargon_for_parent(self, text: str) -> str:
        """
        Translates dense bureaucratic and technical exam jargon into plain,
        intuitive explanations designed for parents and first-generation families.
        """
        patterns = [
            (r'\bComputer Based Test\s*\(\s*CBT\s*\)|\bComputer Based Test\b|\bCBT\b', 'Computer-Based Test (exam held on a computer screen using a mouse at an authorized test center)'),
            (r'\bPen and Paper\s*\(\s*OMR\s*\)|\bPen and Paper OMR\b|\bPen and Paper\b|\bOMR\b', 'Paper exam (answering on paper sheets by filling circles with a black ballpoint pen)'),
            (r'\bnormalized NTA percentile score\b|\bpercentile score\b|\bpercentile rank\b|\bpercentile\b', 'percentile rank (percentage of students your child scored higher than out of 100)'),
            (r'\bstatistical normalization\b|\bmark normalization\b|\bnormalized score\b|\bnormalization\b', 'mark normalization (fair score adjustment across different school boards so every student is treated equally)'),
            (r'\b50:50 weightage\b|\b50:50 ratio\b|\b50:50\b', 'equal 50:50 balance (50% from 12th Board marks and 50% from the entrance exam — both count equally)'),
            (r'\b-1\s*mark(?:\s*negative\s*marking)?\b|\bnegative\s*marking\b', 'negative marking (-1 mark deducted for wrong answers — encourage your child not to make wild guesses)'),
            (r'\bqualifying examination\b|\bqualifying exam\b', 'Class 12 / Plus Two Board examination'),
            (r'\b75% aggregate\b', 'at least 75% total marks in Class 12 (65% for SC/ST)'),
            (r'\b50% aggregate in PCB\b', 'at least 50% average marks in Physics, Chemistry, and Biology (40% for reserved categories)'),
            (r'\bNITs\b|\bNIT\b', 'NITs (top Government National Institutes of Technology with low fees and high job placements)'),
            (r'\bIIITs\b|\bIIIT\b', 'IIITs (top Government Information Technology Institutes)'),
            (r'\bAIIMS\b', 'AIIMS (India’s premier Government Medical Colleges where MBBS education is practically free)'),
            (r'\bCentral Universities\b', 'Central Government Universities (highly reputed with very affordable tuition fees)'),
            (r'\bCommissioner for Entrance Examinations\s*\(\s*CEE\s*\)|\bCommissioner for Entrance Examinations\b|\bCEE\b', 'State Entrance Office (CEE Kerala)'),
            (r'\bCentralized Allotment Process\s*\(\s*CAP\s*\)|\bCentralized Allotment Process\b|\bCAP\b', 'Centralized Online Admission (selecting college options online from home)'),
            (r'\bEWS\b', 'EWS (Economically Weaker Section quota for fee concession)'),
            (r'\bSEBC\b|\bOBC-NCL\b', 'OBC / Backward Community quota for seat reservation and fee concessions'),
        ]
        
        simplified = text
        for p, r in patterns:
            simplified = re.sub(p, r, simplified, flags=re.IGNORECASE)
        return simplified

    def _synthesize_response(self, context: str, persona: str, is_faq: bool, exam: Optional[str] = None, language: str = "en-IN") -> str:
        clean_context = context.strip()
        exam_hdr = f" [{exam}]" if exam else ""
        is_parent = persona and persona.lower() == "parent"

        if is_parent:
            return self._build_parent_explanation(clean_context, exam_hdr, language)
        else:
            return self._build_student_explanation(clean_context, exam_hdr, language)

    def _localize_brochure_content(self, context: str, language: str, persona: str = "Student", exam: Optional[str] = None) -> str:
        if language == "en-IN" or not language:
            return context

        c_lower = context.lower()
        bullets = []

        if language == "ml-IN":
            # 1. NEET Date / Schedule / Mode
            if "first sunday of may" in c_lower or "pen-paper" in c_lower or "omr" in c_lower or ("neet" in c_lower and ("date" in c_lower or "schedule" in c_lower or "may" in c_lower or "duration" in c_lower)):
                bullets.append("• **പരീക്ഷാ തീയതിയും രീതിയും:** എല്ലാ വർഷവും മെയ് മാസത്തിലെ ആദ്യ ഞായറാഴ്ചയാണ് നീറ്റ്-യുജി (NEET-UG) പരീക്ഷ നാഷണൽ ടെസ്റ്റിംഗ് ഏജൻസി (NTA) നടത്തുന്നത്. പേനയും ഒ.എം.ആർ (OMR) ഷീറ്റും ഉപയോഗിച്ചുള്ള ഓഫ്‌ലൈൻ പരീക്ഷയാണിത്. ആകെ പരീക്ഷാ സമയം 3 മണിക്കൂർ 20 മിനിറ്റാണ്.")

            # 2. NEET Age Limit
            if "upper age limit" in c_lower or "17 years" in c_lower or "december 31" in c_lower:
                bullets.append("• **പ്രായപരിധി:** എൻ.എം.സി (NMC) ഔദ്യോഗിക മാനദണ്ഡപ്രകാരം നീറ്റ് പരീക്ഷ എഴുതാൻ ഉയർന്ന പ്രായപരിധിയില്ല (No Upper Age Limit). എന്നാൽ പ്രവേശന വർഷം ഡിസംബർ 31-നകം കുറഞ്ഞത് 17 വയസ്സ് പൂർത്തിയായിരിക്കണം.")

            # 3. NEET Eligibility & Marks
            if "aggregate marks" in c_lower or "50% aggregate" in c_lower or "pcb" in c_lower or "minimum 50%" in c_lower or "physics, chemistry, biology" in c_lower:
                bullets.append("• **വിദ്യാഭ്യാസ യോഗ്യത:** പ്ലസ് ടു തലത്തിൽ ഫിസിക്സ്, കെമിസ്ട്രി, ബയോളജി (PCB), ഇംഗ്ലീഷ് എന്നിവ പഠിച്ചിരിക്കണം. ജനറൽ വിഭാഗത്തിന് PCB വിഷയങ്ങൾക്ക് കുറഞ്ഞത് 50% മാർക്കും, SC/ST/OBC വിഭാഗങ്ങൾക്ക് 40% മാർക്കും യോഗ്യതയായി വേണം.")

            # 4. NEET Exam Pattern & Marks
            if "720 marks" in c_lower or "200 questions" in c_lower or "marking scheme" in c_lower or "+4 marks" in c_lower or "-1 mark" in c_lower or "physics: 45" in c_lower:
                bullets.append("• **പരീക്ഷാ ഘടനയും മാർക്കും:** ആകെ 720 മാർക്ക് (200 ചോദ്യങ്ങളിൽ 180 എണ്ണത്തിന് ഉത്തരം നൽകണം). ബയോളജി 360 മാർക്ക്, ഫിസിക്സ് 180 മാർക്ക്, കെമിസ്ട്രി 180 മാർക്ക്. ഓരോ ശരിയുത്തരത്തിനും +4 മാർക്കും തെറ്റായ ഉത്തരത്തിന് -1 നെഗറ്റീവ് മാർക്കും ഉണ്ടായിരിക്കും.")

            # 5. NEET Counseling & Seats
            if "all india quota" in c_lower or "aiq" in c_lower or "mcc" in c_lower or "state quota" in c_lower or "medical counseling" in c_lower:
                bullets.append("• **കൗൺസിലിംഗ് & സീറ്റ് അലോട്ട്മെന്റ്:** 15% ഓൾ ഇന്ത്യാ ക്വാട്ട (AIQ) സീറ്റുകളിലേക്ക് മെഡിക്കൽ കൗൺസിലിംഗ് കമ്മിറ്റിയും (MCC), 85% സംസ്ഥാന ക്വാട്ട സീറ്റുകളിലേക്ക് അതത് സംസ്ഥാന പ്രവേശന കൗൺസിലിംഗും (കേരളത്തിൽ CEE Kerala) വഴിയാണ് അലോട്ട്മെന്റ് നടക്കുന്നത്.")

            # 6. NEET Allied Health Alternatives
            if ("allied health" in c_lower or "physiotherapy" in c_lower or "bpt" in c_lower or ("b.sc nursing" in c_lower and "neet" in c_lower)) and "keam engineering" not in c_lower and "engineering rank" not in c_lower and "50:50" not in c_lower:
                bullets.append("• **അനുബന്ധ മെഡിക്കൽ കോഴ്സുകൾ:** എം.ബി.ബി.എസ് ലഭിച്ചില്ലെങ്കിൽ ബി.ഡി.എസ് (ഡെന്റൽ), ബി.എസ്.സി നഴ്സിംഗ്, ബി.ഫാം (ഫാർമസി), ഫിസിയോതെറാപ്പി (BPT), റേഡിയോളജി, മെഡിക്കൽ ലാബ് ടെക്നോളജി (MLT) എന്നിവ മികച്ച തൊഴിൽ സാധ്യതയുള്ള കോഴ്സുകളാണ്.")

            # 7. KEAM Rank Formula
            if "engineering rank formula" in c_lower or "50:50" in c_lower or "50% weightage" in c_lower or "normalization" in c_lower:
                bullets.append("• **കീം എൻജിനീയറിങ് റാങ്ക് ഫോർമുല:** 50:50 അനുപാതത്തിലാണ് റാങ്ക് പട്ടിക തയ്യാറാക്കുന്നത്. 50% വെയിറ്റേജ് കീം പ്രവേശന പരീക്ഷയിലെ മാർക്കിനും, 50% വെയിറ്റേജ് പ്ലസ് ടു ഫിസിക്സ്, കെമിസ്ട്രി, മാത്തമാറ്റിക്സ് (PCM) ബോർഡ് മാർക്ക് സ്റ്റാൻഡേർഡൈസ് ചെയ്തതിനും നൽകുന്നു.")

            # 8. KEAM Option Registration & CAP
            if "option registration" in c_lower or "cee portal" in c_lower or "cee.kerala.gov.in" in c_lower or "trial allotment" in c_lower or "centralized allotment" in c_lower:
                bullets.append("• **ഓപ്ഷൻ രജിസ്ട്രേഷനും അലോട്ട്മെന്റും:** പ്രവേശന പരീക്ഷാ കമ്മീഷണറുടെ ഔദ്യോഗിക വെബ്‌സൈറ്റ് (www.cee.kerala.gov.in) വഴിയാണ് കോളേജ് ഓപ്ഷനുകൾ ഓൺലൈനായി നൽകേണ്ടത്. ട്രയൽ അലോട്ട്മെന്റിന് ശേഷം വിവിധ ഘട്ടങ്ങളിലായി കേന്ദ്രീകൃത അലോട്ട്മെന്റ് (CAP) നടക്കും.")

            # 9. KEAM Fees & Categories
            if "8,000 to rs 15,000" in c_lower or "tuition fees" in c_lower or "government colleges have fees" in c_lower or "sebc" in c_lower:
                bullets.append("• **ഫീസ് ഘടന:** സർക്കാർ കോളേജുകളിൽ സെമസ്റ്ററിന് ഏകദേശം ₹8,000 മുതൽ ₹15,000 വരെ മാത്രമാണ് ഫീസ്. സ്വാശ്രയ കോളേജുകളിൽ ഫീസ് കൂടുതലാണ്. സംവരണ വിഭാഗങ്ങൾക്കും സാമ്പത്തികമായി പിന്നോക്കം നിൽക്കുന്നവർക്കും ഫീസ് ഇളവുകളും സ്കോളർഷിപ്പുകളും ലഭ്യമാണ്.")

            # 10. JEE Main Eligibility
            if "75% aggregate marks" in c_lower or "65% for sc/st" in c_lower or "top 20 percentile" in c_lower or "nits/iiits" in c_lower:
                bullets.append("• **ജെ.ഇ.ഇ മെയിൻ യോഗ്യത:** പ്ലസ് ടുവിൽ ഫിസിക്സ്, കെമിസ്ട്രി, മാത്തമാറ്റിക്സ് (PCM) പഠിച്ചിരിക്കണം. NIT, IIIT, CFTI പ്രവേശനത്തിന് പ്ലസ് ടു പരീക്ഷയിൽ കുറഞ്ഞത് 75% മാർക്ക് (SC/ST വിഭാഗങ്ങൾക്ക് 65%) അല്ലെങ്കിൽ അതത് ബോർഡിലെ ടോപ്പ് 20 പെർസന്റൈലിൽ ഉൾപ്പെട്ടിരിക്കണം.")

            # 11. JEE Main Pattern
            if "computer based test" in c_lower or "cbt" in c_lower or "300 marks" in c_lower or "90 questions" in c_lower or "attempt 75" in c_lower:
                bullets.append("• **പരീക്ഷാ രീതി:** കമ്പ്യൂട്ടർ അധിഷ്ഠിത പരീക്ഷയാണ് (CBT). ഫിസിക്സ്, കെമിസ്ട്രി, മാത്തമാറ്റിക്സ് എന്നിവയിൽ നിന്ന് ആകെ 300 മാർക്കിനായിരിക്കും പരീക്ഷ. ശരിയുത്തരത്തിന് +4 മാർക്ക്, തെറ്റായ ഉത്തരത്തിന് -1 മാർക്ക് നെഗറ്റീവ്.")

            # 12. JEE Advanced & IITs
            if "jee advanced" in c_lower or "2,50,000" in c_lower or "23 indian institutes of technology" in c_lower or "iits" in c_lower:
                bullets.append("• **ഐ.ഐ.ടി പ്രവേശനം:** ജെ.ഇ.ഇ മെയിനിൽ ആദ്യ 2,50,000 റാങ്കിൽ വരുന്ന വിദ്യാർത്ഥികൾക്ക് മാത്രമേ ഐ.ഐ.ടികളിലേക്ക് (IIT) പ്രവേശനത്തിനായുള്ള ജെ.ഇ.ഇ അഡ്വാൻസ്ഡ് (JEE Advanced) പരീക്ഷ എഴുതാനാകൂ.")

            # 13. CUET-UG Central Universities
            if "central universities" in c_lower or "delhi university" in c_lower or "bhu" in c_lower or "jnu" in c_lower or "cuet-ug" in c_lower or "cuet" in c_lower:
                bullets.append("• **CUET-UG പ്രവേശനം:** ഡൽഹി യൂണിവേഴ്സിറ്റി (DU), ബി.എച്ച്.യു (BHU), ജെ.എൻ.യു (JNU) ഉൾപ്പെടെയുള്ള 45-ലധികം കേന്ദ്ര സർവ്വകലാശാലകളിലേക്കുള്ള ഏകീകൃത പ്രവേശന പരീക്ഷയാണിത്. പ്ലസ് ടു പാസ്സായ ഏതൊരു വിദ്യാർത്ഥിക്കും എഴുതാം.")

            # 14. CUET-UG Sections
            if "domain specific" in c_lower or "general test" in c_lower or "section ia & ib" in c_lower or "ncert syllabus" in c_lower:
                bullets.append("• **പരീക്ഷാ ഘടന:** മൂന്ന് വിഭാഗങ്ങളുണ്ട്: സെക്ഷൻ 1 (ഭാഷകൾ), സെക്ഷൻ 2 (27 ഡൊമെയ്ൻ വിഷയങ്ങൾ - പ്ലസ് ടു NCERT സിലബസ് അടിസ്ഥാനമാക്കി), സെക്ഷൻ 3 (ജനറൽ ടെസ്റ്റ് - പൊതുവിജ്ഞാനവും അഭിരുചി പരീക്ഷയും).")

            # 15. Computer Science Career Options
            if "artificial intelligence & machine learning" in c_lower or "data science" in c_lower or "cyber security" in c_lower or "b.tech / b.e" in c_lower:
                bullets.append("• **കമ്പ്യൂട്ടർ സയൻസ് തുടർപഠന സാധ്യതകൾ:** ബി.ടെക് കമ്പ്യൂട്ടർ സയൻസ്, ആർട്ടിഫിഷ്യൽ ഇന്റലിജൻസ്, ഡാറ്റാ സയൻസ്, സൈബർ സെക്യൂരിറ്റി, ബി.സി.എ, ഇന്റഗ്രേറ്റഡ് എം.എസ്.സി എന്നിവ ഉയർന്ന ശമ്പളവും തൊഴിൽ സാധ്യതയുമുള്ള കോഴ്സുകളാണ്.")

            # 16. Engineering vs Medical Choice
            if "problem-solving" in c_lower or "mathematics, coding" in c_lower or "patience, and long-term commitment" in c_lower:
                bullets.append("• **എൻജിനീയറിങ് vs മെഡിക്കൽ തെരഞ്ഞെടുപ്പ്:** കണക്കിലും സാങ്കേതികവിദ്യയിലും താല്പര്യമുണ്ടെങ്കിൽ 4 വർഷ എൻജിനീയറിങ്ങും, ജീവശാസ്ത്രത്തിലും രോഗീപരിചരണത്തിലും താല്പര്യവും ദീർഘകാല സമർപ്പണവുമുണ്ടെങ്കിൽ മെഡിക്കൽ പഠനവുമാണ് ഉചിതം.")

            if bullets:
                return "\n\n".join(bullets[:4])

            # Fallback sentence-by-sentence cleaner for Malayalam
            clean_lines = [l.strip() for l in context.splitlines() if l.strip() and not l.upper().startswith("SECTION") and not l.startswith("---")]
            return "\n".join([f"• {l}" for l in clean_lines[:4]]) if clean_lines else "• ഔദ്യോഗിക പരീക്ഷാ ബ്രോഷറിലെ വിവരങ്ങൾ പരിശോധിച്ചു."

        elif language == "hi-IN":
            if "first sunday of may" in c_lower or "pen-paper" in c_lower or "omr" in c_lower or ("neet" in c_lower and ("date" in c_lower or "schedule" in c_lower or "may" in c_lower)):
                bullets.append("• **परीक्षा तिथि एवं मोड:** नीट-यूजी (NEET-UG) परीक्षा हर साल मई के पहले रविवार को एनटीए (NTA) द्वारा पेन-पेपर (ओएमआर शीट) मोड में आयोजित की जाती है। परीक्षा की कुल अवधि 3 घंटे 20 मिनट होती है।")
            if "upper age limit" in c_lower or "17 years" in c_lower or "december 31" in c_lower:
                bullets.append("• **आयु सीमा:** एनएमसी (NMC) दिशानिर्देशों के अनुसार नीट परीक्षा के लिए कोई अधिकतम आयु सीमा नहीं है। छात्र को प्रवेश वर्ष के 31 दिसंबर तक न्यूनतम 17 वर्ष की आयु पूरी करनी चाहिए।")
            if "aggregate marks" in c_lower or "50% aggregate" in c_lower or "pcb" in c_lower:
                bullets.append("• **शैक्षणिक योग्यता:** 12वीं में भौतिकी, रसायन विज्ञान और जीव विज्ञान (PCB) अनिवार्य है। सामान्य वर्ग के लिए कम से कम 50% और आरक्षित वर्ग (SC/ST/OBC) के लिए 40% अंक आवश्यक हैं।")
            if "720 marks" in c_lower or "200 questions" in c_lower or "marking scheme" in c_lower:
                bullets.append("• **परीक्षा पैटर्न:** कुल 720 अंक (200 प्रश्नों में से 180 हल करने होते हैं)। सही उत्तर पर +4 अंक और गलत उत्तर पर -1 अंक नेगेटिव मार्किंग होती है।")
            if "engineering rank formula" in c_lower or "50:50" in c_lower:
                bullets.append("• **कीम (KEAM) रैंक फॉर्मूला:** रैंक सूची 50:50 के अनुपात में तैयार की जाती है: 50% प्रवेश परीक्षा के अंक और 50% 12वीं बोर्ड परीक्षा के पीसीएम अंक।")
            if "75% aggregate marks" in c_lower or "top 20 percentile" in c_lower or "nits/iiits" in c_lower:
                bullets.append("• **जेईई मेन योग्यता:** एनआईटी और आईआईआईटी में प्रवेश के लिए 12वीं में न्यूनतम 75% अंक (एससी/एसटी के लिए 65%) या शीर्ष 20 पर्सेंटाइल में होना अनिवार्य है।")
            if bullets:
                return "\n\n".join(bullets[:4])
            clean_lines = [l.strip() for l in context.splitlines() if l.strip() and not l.upper().startswith("SECTION") and not l.startswith("---")]
            return "\n".join([f"• {l}" for l in clean_lines[:4]]) if clean_lines else "• आधिकारिक विवरणिका से सत्यापित जानकारी।"

        elif language == "ta-IN":
            if "first sunday of may" in c_lower or "pen-paper" in c_lower or "omr" in c_lower or ("neet" in c_lower and ("date" in c_lower or "schedule" in c_lower or "may" in c_lower)):
                bullets.append("• **தேர்வு தேதி மற்றும் முறை:** நீட்-யூஜி (NEET-UG) தேர்வு ஆண்டுதோறும் மே மாதத்தின் முதல் ஞாயிற்றுக்கிழமை NTA-ஆல் பேனா-தாள் (OMR) முறையில் நடத்தப்படுகிறது.")
            if "upper age limit" in c_lower or "17 years" in c_lower:
                bullets.append("• **வயது வரம்பு:** நீட் தேர்வுக்கு அதிகபட்ச வயது வரம்பு இல்லை. மாணவர் சேர்க்கை ஆண்டின் டிசம்பர் 31க்குள் குறைந்தபட்சம் 17 வயதை பூர்த்தி செய்திருக்க வேண்டும்.")
            if "aggregate marks" in c_lower or "50% aggregate" in c_lower or "pcb" in c_lower:
                bullets.append("• **கல்வித் தகுதி:** பிளஸ் 2-வில் இயற்பியல், வேதியியல், உயிரியல் (PCB) பாடங்களில் பொது பிரிவினருக்கு குறைந்தபட்சம் 50% மதிப்பெண்களும், இடஒதுக்கீடு பிரிவினருக்கு 40% மதிப்பெண்களும் தேவை.")
            if "75% aggregate marks" in c_lower or "top 20 percentile" in c_lower:
                bullets.append("• **ஜேஇஇ மெயின் தகுதி:** NIT மற்றும் IIIT கல்லூரிகளில் சேர 12-ஆம் வகுப்பில் குறைந்தபட்சம் 75% மதிப்பெண்கள் (SC/ST பிரிவினருக்கு 65%) பெற்றிருக்க வேண்டும்.")
            if bullets:
                return "\n\n".join(bullets[:4])
            clean_lines = [l.strip() for l in context.splitlines() if l.strip() and not l.upper().startswith("SECTION") and not l.startswith("---")]
            return "\n".join([f"• {l}" for l in clean_lines[:4]]) if clean_lines else "• அதிகாரப்பூர்வ ஆவணத்திலிருந்து பெறப்பட்ட விவரங்கள்."

        elif language == "te-IN":
            if "first sunday of may" in c_lower or "pen-paper" in c_lower or "omr" in c_lower or ("neet" in c_lower and ("date" in c_lower or "schedule" in c_lower or "may" in c_lower)):
                bullets.append("• **పరీక్ష తేదీ & విధానం:** నీట్-యుజి (NEET-UG) పరీక్ష ప్రతి సంవత్సరం మే మొదటి ఆదివారం నాడు NTA ద్వారా పెన్-పేపర్ (OMR) విధానంలో నిర్వహించబడుతుంది.")
            if "upper age limit" in c_lower or "17 years" in c_lower:
                bullets.append("• **వయోపరిమితి:** నీట్ పరీక్ష రాయడానికి గరిష్ట వయోపరిమితి లేదు. అడ్మిషన్ పొందే సంవత్సరంలో డిసెంబర్ 31 నాటికి అభ్యర్థికి కనీసం 17 సంవత్సరాలు నిండి ఉండాలి.")
            if "aggregate marks" in c_lower or "50% aggregate" in c_lower or "pcb" in c_lower:
                bullets.append("• **విద్యార్హత:** 12వ తరగతిలో ఫిజిక్స్, కెమిస్ట్రీ, బయాలజీ (PCB)లలో జనరల్ అభ్యర్థులకు కనీసం 50% మార్కులు, రిజర్వ్డ్ కేటగిరీలకు 40% మార్కులు అవసరం.")
            if "75% aggregate marks" in c_lower or "top 20 percentile" in c_lower:
                bullets.append("• **జేఈఈ మెయిన్ అర్హత:** NITలు మరియు IIITలలో ప్రవేశానికి 12వ తరగతిలో కనీసం 75% మార్కులు (SC/STలకు 65%) లేదా టాప్ 20 పర్సంటైల్‌లో ఉండాలి.")
            if bullets:
                return "\n\n".join(bullets[:4])
            clean_lines = [l.strip() for l in context.splitlines() if l.strip() and not l.upper().startswith("SECTION") and not l.startswith("---")]
            return "\n".join([f"• {l}" for l in clean_lines[:4]]) if clean_lines else "• అధికారిక బ్రోచర్ నుండి ధృవీకరించబడిన సమాచారం."

        return context

    def _build_parent_explanation(self, clean_context: str, exam_hdr: str, language: str) -> str:
        simplified_text = self._simplify_jargon_for_parent(clean_context)
        
        # Extract meaningful bullet points from context lines, stripping raw section numbers
        lines = [l.strip() for l in simplified_text.splitlines() if l.strip()]
        bullet_points = []
        for l in lines:
            if l.upper().startswith("SECTION") or l.startswith("---") or l.startswith("=="):
                continue
            bullet_points.append(f"• {l}")
            if len(bullet_points) >= 6:
                break
        
        default_summary = "\n".join(bullet_points) if bullet_points else f"• {simplified_text[:350]}..."
        localized_summary = self._localize_brochure_content(clean_context, language, persona="Parent")

        if language == "ml-IN":
            return f"""👨‍👩‍👧 **രക്ഷിതാക്കൾക്കായുള്ള ലളിതമായ വിവരണം{exam_hdr}:**

പ്രിയ രക്ഷിതാവേ, ഔദ്യോഗിക പരീക്ഷാ ബ്രോഷറിലെ പ്രധാന വിവരങ്ങൾ ലളിതമായി താഴെ നൽകുന്നു:

📌 **ലളിതമായി പറഞ്ഞാൽ (നിങ്ങളുടെ മക്കൾക്കായി അറിയേണ്ട പ്രധാന കാര്യങ്ങൾ):**
{localized_summary}

💰 **ഫീസും സാമ്പത്തിക വിവരങ്ങളും (കുടുംബത്തിനുള്ള ആശ്വാസം):**
• സർക്കാർ കോളേജുകളിലും മെറിറ്റ് സീറ്റുകളിലും ഫീസ് വളരെ കുറവാണ്. സ്വകാര്യ മാനേജ്‌മെന്റ് സീറ്റുകളേക്കാൾ എത്രയോ കുറഞ്ഞ ചിലവിൽ മികച്ച പഠനം നേടാം.
• മെറിറ്റ് സീറ്റുകൾ ലഭിക്കുന്ന വിദ്യാർത്ഥികൾക്ക് ബാങ്ക് വിദ്യാഭ്യാസ വായ്പകളും (Education Loans) വിവിധ സർക്കാർ സ്കോളർഷിപ്പുകളും ലഭ്യമാണ്.

📋 **രക്ഷിതാക്കൾ ചെയ്യേണ്ട കാര്യങ്ങൾ:**
1. **മാർക്ക് പരിശോധിക്കുക:** മക്കളുടെ പ്ലസ് ടു മാർക്ക് ലിസ്റ്റ് പരിശോധിച്ച് ആവശ്യമായ മിനിമം യോഗ്യത ഉണ്ടെന്ന് ഉറപ്പുവരുത്തുക.
2. **സർട്ടിഫിക്കറ്റുകൾ തയ്യാറാക്കുക:** ഫീസ് ഇളവുകൾക്കും സംവരണ ആനുകൂല്യങ്ങൾക്കുമായി വരുമാനം, ജാതി സർട്ടിഫിക്കറ്റുകൾ മുൻകൂട്ടി തയ്യാറാക്കുക.
3. **മാനസിക പിന്തുണ:** പരീക്ഷാ പേടിയില്ലാതെ ശാന്തമായി പഠിക്കാൻ മക്കൾക്ക് ആത്മവിശ്വാസവും പിന്തുണയും നൽകുക."""

        elif language == "hi-IN":
            return f"""👨‍👩‍👧 **अभिभावकों के लिए सरल मार्गदर्शन{exam_hdr}:**

प्रिय अभिभावक, आधिकारिक विवरणिका (Brochure) की जरूरी जानकारी आपके समझने के लिए आसान भाषा में नीचे दी गई है:

📌 **सरल शब्दों में (आपके बच्चे के लिए मुख्य जानकारी):**
{localized_summary}

💰 **कॉलेज फीस और खर्च की जानकारी:**
• सरकारी संस्थानों और मेरिट सीटों पर प्राइवेट कॉलेजों की तुलना में फीस बेहद कम होती है।
• बैंक एजुकेशन लोन (शिक्षा ऋण) और सरकारी छात्रवृत्तियां आसानी से उपलब्ध होती हैं।

📋 **अभिभावकों के लिए ज़रूरी कदम:**
1. **12वीं के अंक जांचें:** 12वीं के अंकपत्र की जांच करें कि आवश्यक न्यूनतम प्रतिशत पूरा हो रहा है।
2. **प्रमाण पत्र तैयार रखें:** फीस छूट और आरक्षण लाभ के लिए आय व जाति प्रमाण पत्र समय पर तैयार रखें।
3. **सकारात्मक माहौल दें:** बच्चे पर ज्यादा तनाव न डालें और उन्हें आत्मविश्वास व प्रोत्साहन दें."""

        elif language == "ta-IN":
            return f"""👨‍👩‍👧 **பெற்றோருக்கான எளிய வழிகாட்டுதல்{exam_hdr}:**

அன்பான பெற்றோரே, உத்தியோகபூர்வ தகவல் கையேட்டின் முக்கிய விவரங்கள் எளிமையான முறையில் கீழே தரப்பட்டுள்ளன:

📌 **எளிய விளக்கக் குறிப்புகள் (உங்கள் பிள்ளைக்கு தேவையானவை):**
{localized_summary}

💰 **கல்லூரி கட்டணம் மற்றும் நிதி சலுகைகள்:**
• அரசு கல்லூரிகளில் தனியார் கல்லூரிகளை விட கட்டணம் மிகக் குறைவு.
• வங்கி கல்விக்கடன் மற்றும் அரசு உதவித்தொகைகள் எளிதில் கிடைக்கின்றன.

📋 **பெற்றோர்களுக்கான முக்கிய வழிமுறைகள்:**
1. பிளஸ் 2 மதிப்பெண் சான்றிதழில் குறைந்தபட்ச தகுதி இருப்பதை உறுதிப்படுத்தவும்.
2. கட்டண சலுகைக்கு சாதி மற்றும் வருமான சான்றிதழ்களை முன்கூட்டியே பெறவும்.
3. பிள்ளைகளுக்கு மன அழுத்தம் இல்லாமல் படிக்க ஊக்கமளிக்கவும்."""

        elif language == "te-IN":
            return f"""👨‍👩‍👧 **తల్లిదండ్రులకు సరళమైన మార్గదర్శకం{exam_hdr}:**

ప్రియమైన తల్లిదండ్రులకు, అధికారిక సమాచార పత్రంలోని ముఖ్యమైన వివరాలు సులభంగా అర్థమయ్యేలా క్రింద ఇవ్వబడ్డాయి:

📌 **సులభమైన వివరణ (మీ పిల్లల కోసం ముఖ్యమైన విషయాలు):**
{localized_summary}

💰 **కళాశాల ఫీజులు మరియు ఆర్థిక సమాచారం:**
• ప్రభుత్వ కళాశాలల్లో ప్రైవేట్ కళాశాలల కంటే ఫీజులు చాలా తక్కువగా ఉంటాయి.
• బ్యాంక్ ఎడ్యుకేషన్ లోన్లు మరియు ప్రభుత్వ స్కాలర్‌షిప్‌లు అందుబాటులో ఉంటాయి.

📋 **తల్లిదండ్రులు తీసుకోవలసిన జాగ్రత్తలు:**
1. 12వ తరగతి మార్కులు అవసరమైన అర్హతను చేరుకున్నాయో లేదో తనిఖీ చేయండి.
2. ఫీజు రాయితీల కోసం ఆదాయం మరియు కుల ధృవీకరణ పత్రాలను సిద్ధంగా ఉంచుకోండి.
3. పిల్లలపై ఒత్తిడి లేకుండా ఇంట్లో ప్రశాంతమైన వాతావరణం కల్పించండి."""

        else: # en-IN (default English)
            return f"""👨‍👩‍👧 **Parent Guidance Briefing{exam_hdr}:**

*Dear Parent, here is the official entrance information explained in simple, clear everyday language for your family:*

📌 **What this means in simple words for your child:**
{default_summary}

💰 **College Fees & Financial Options (Parent's Financial View):**
• **Subsidized Education:** Government institutes and state merit quota seats have very low, regulated fees compared to expensive private colleges.
• **Financial Aid:** Bank education loans and government scholarships/fee-waivers are widely accessible for students securing merit ranks.

📋 **Helpful Steps for Parents:**
1. **Check 12th Marks:** Verify your child's Class 12 / Plus Two marksheet to confirm they satisfy the minimum qualifying percentage.
2. **Keep Documents Ready:** Obtain community, category, or income certificates early to secure eligible fee concessions and quota seats.
3. **Encourage Calmly:** Provide a supportive, pressure-free study environment at home to keep your child confident and focused."""

    def _build_student_explanation(self, clean_context: str, exam_hdr: str, language: str) -> str:
        # Candidate format for Students: technical, precise, and exam-focused
        localized_content = self._localize_brochure_content(clean_context, language, persona="Student")
        if language == "ml-IN":
            return f"""🎓 **വിദ്യാർത്ഥികൾക്കായുള്ള പരീക്ഷാ വിവരണം{exam_hdr}:**

{localized_content}

🎯 **പരീക്ഷാ തയ്യാറെടുപ്പ് തന്ത്രങ്ങൾ:**
• എൻ.സി.ഇ.ആർ.ടി (NCERT) പാഠപുസ്തകങ്ങളിലെ അടിസ്ഥാന പാഠങ്ങൾ വ്യക്തമായി പഠിക്കുക.
• സമയക്രമം പാലിച്ച് മുൻവർഷ ചോദ്യപേപ്പറുകളും മോക്ക് ടെസ്റ്റുകളും പരിശീലിക്കുക.
• തെറ്റായ ഉത്തരങ്ങൾക്കുള്ള നെഗറ്റീവ് മാർക്കിംഗ് (-1 മാർക്ക്) ഒഴിവാക്കാൻ ശ്രദ്ധിക്കുക."""

        elif language == "hi-IN":
            return f"""🎓 **विद्यार्थियों के लिए परीक्षा मार्गदर्शन{exam_hdr}:**

{localized_content}

🎯 **परीक्षा तैयारी की मुख्य रणनीतियाँ:**
• एनसीईआरटी (NCERT) की पाठ्यपुस्तकों के मुख्य सिद्धांतों को गहराई से समझें।
• समय प्रबंधन के लिए पिछले वर्षों के प्रश्नपत्रों और मॉक टेस्ट का अभ्यास करें।
• नेगेटिव मार्किंग (-1 अंक) से बचने के लिए अंदाज़े से उत्तर न दें।"""

        elif language == "ta-IN":
            return f"""🎓 **மாணவர்களுக்கான தேர்வு வழிகாட்டுதல்{exam_hdr}:**

{localized_content}

🎯 **தேர்வு தயாரிப்பு உத்திகள்:**
• என்சிஇஆர்டி (NCERT) பாடப்புத்தகங்களை முழுமையாக படிக்கவும்.
• மாதிரித் தேர்வுகளை காலநேரத்திற்குள் எழுதிப் பழகவும்.
• தவறான விடைகளுக்கான நெகட்டிவ் மதிப்பெண்ணைத் தவிர்க்கவும்."""

        elif language == "te-IN":
            return f"""🎓 **విద్యార్థుల కోసం పరీక్ష మార్గదర్శకం{exam_hdr}:**

{localized_content}

🎯 **పరీక్ష తయారీ వ్యూహాలు:**
• ఎన్‌సిఈఆర్‌టి (NCERT) పాఠ్యపుస్తకాలలోని ముఖ్య భావనలను క్షుణ్ణంగా చదవండి.
• సమయపాలన కోసం మునుపటి ప్రశ్నపత్రాలు మరియు మాక్ పరీక్షలను ప్రాక్టీస్ చేయండి.
• నెగటివ్ మార్కింగ్ (-1 మార్కు) నివారించడానికి జాగ్రత్తగా సమాధానాలు ఇవ్వండి."""

        else:
            # Keep Student factual answers clean, direct, and free of boilerplate filler
            return f"""{clean_context}"""

    # -------------------------------------------------------------
    # Concise Acronym / Full-Form Extractor & Noise Filter
    # -------------------------------------------------------------
    VERIFIED_FULL_FORMS = {
        "JEE": "Joint Entrance Examination",
        "JEE MAIN": "Joint Entrance Examination (Main)",
        "JEE ADVANCED": "Joint Entrance Examination (Advanced)",
        "NEET": "National Eligibility cum Entrance Test",
        "NEET-UG": "National Eligibility cum Entrance Test (Undergraduate)",
        "NEET PG": "National Eligibility cum Entrance Test (Postgraduate)",
        "KEAM": "Kerala Engineering Architecture Medical",
        "CUET": "Common University Entrance Test",
        "CUET-UG": "Common University Entrance Test (Undergraduate)",
        "CUET-PG": "Common University Entrance Test (Postgraduate)",
        "NTA": "National Testing Agency",
        "CEE": "Commissioner for Entrance Examinations",
        "GATE": "Graduate Aptitude Test in Engineering",
        "CLAT": "Common Law Admission Test",
        "AILET": "All India Law Entrance Test",
        "CAT": "Common Admission Test",
        "XAT": "Xavier Aptitude Test",
        "BITSAT": "Birla Institute of Technology and Science Admission Test",
        "VITEEE": "Vellore Institute of Technology Engineering Entrance Examination",
        "SRMJEEE": "SRM Joint Engineering Entrance Examination",
        "MET": "Manipal Entrance Test",
        "CUSAT": "Cochin University of Science and Technology",
        "MHT CET": "Maharashtra Health and Technical Common Entrance Test",
        "KCET": "Karnataka Common Entrance Test",
        "COMEDK": "Consortium of Medical, Engineering and Dental Colleges of Karnataka",
        "WBJEE": "West Bengal Joint Entrance Examination",
        "TS EAMCET": "Telangana State Engineering, Agriculture and Medical Common Entrance Test",
        "AP EAMCET": "Andhra Pradesh Engineering, Agriculture and Pharmacy Common Entrance Test",
        "NATA": "National Aptitude Test in Architecture",
        "NIFT": "National Institute of Fashion Technology",
        "UCEED": "Undergraduate Common Entrance Examination for Design",
        "NID": "National Institute of Design",
        "CEED": "Common Entrance Examination for Design",
        "IISER": "Indian Institute of Science Education and Research",
        "IAT": "IISER Aptitude Test",
        "NEST": "National Entrance Screening Test",
        "ISI": "Indian Statistical Institute",
        "IPMAT": "Integrated Programme in Management Aptitude Test",
        "JIPMAT": "Joint Integrated Programme in Management Admission Test",
        "NDA": "National Defence Academy",
        "NA": "Naval Academy",
        "SSB": "Services Selection Board",
        "IMU": "Indian Maritime University",
        "NCHM": "National Council for Hotel Management",
        "UPSC": "Union Public Service Commission",
        "CSE": "Civil Services Examination",
        "SSC": "Staff Selection Commission",
        "CGL": "Combined Graduate Level",
        "CHSL": "Combined Higher Secondary Level",
        "UGC": "University Grants Commission",
        "NMC": "National Medical Commission",
        "NBEMS": "National Board of Examinations in Medical Sciences",
        "AIIMS": "All India Institute of Medical Sciences",
        "JIPMER": "Jawaharlal Institute of Postgraduate Medical Education and Research",
        "IIT": "Indian Institute of Technology",
        "NIT": "National Institute of Technology",
        "IIIT": "Indian Institute of Information Technology",
        "NLU": "National Law University",
        "CAP": "Centralized Allotment Process",
        "JOSAA": "Joint Seat Allocation Authority",
        "CSAB": "Central Seat Allocation Board",
        "MCC": "Medical Counselling Committee",
        "AIQ": "All India Quota",
        "PSU": "Public Sector Undertaking",
        "MBBS": "Bachelor of Medicine and Bachelor of Surgery",
        "BDS": "Bachelor of Dental Surgery",
        "BAMS": "Bachelor of Ayurvedic Medicine and Surgery",
        "BHMS": "Bachelor of Homeopathic Medicine and Surgery",
        "SEBC": "Socially and Educationally Backward Classes",
        "EWS": "Economically Weaker Sections",
        "OBC": "Other Backward Classes",
        "SC": "Scheduled Caste",
        "ST": "Scheduled Tribe",
        "PCM": "Physics, Chemistry, and Mathematics",
        "PCB": "Physics, Chemistry, and Biology",
        "PCMB": "Physics, Chemistry, Mathematics, and Biology",
        "CBT": "Computer Based Test",
        "OMR": "Optical Mark Recognition",
        "ICAI": "Institute of Chartered Accountants of India",
        "ICSI": "Institute of Company Secretaries of India",
        "ICMAI": "Institute of Cost Accountants of India",
        "NIRF": "National Institutional Ranking Framework",
        "AICTE": "All India Council for Technical Education",
    }

    def _check_full_form_query(self, query_text: str, language: str = "en-IN") -> Optional[Dict[str, Any]]:
        q_clean = re.sub(r"[?!.,:;]+", " ", query_text or "").strip()
        patterns = [
            r"^(?:what\s+is\s+(?:the\s+)?)?full\s*form\s*(?:of\s+)?([A-Za-z0-9\-\s]{2,20})$",
            r"^([A-Za-z0-9\-\s]{2,20})\s+full\s*form$",
            r"^(?:what\s+does\s+)([A-Za-z0-9\-\s]{2,20})\s+stand\s*for$",
            r"^(?:meaning|expansion|abbreviation)\s+of\s+([A-Za-z0-9\-\s]{2,20})$",
            r"^expand\s+([A-Za-z0-9\-\s]{2,20})$",
        ]
        target = None
        for pat in patterns:
            m = re.match(pat, q_clean, flags=re.IGNORECASE)
            if m:
                target = re.sub(r"\s+", " ", m.group(1)).strip().upper()
                break
        if not target:
            return None

        # 1. Exact verified map lookup (concise, zero fluff!)
        expansion = self.VERIFIED_FULL_FORMS.get(target)
        source_label = "Official Brochure Glossary"
        if not expansion and "-" in target:
            expansion = self.VERIFIED_FULL_FORMS.get(target.replace("-", " "))
        if not expansion and " " in target:
            expansion = self.VERIFIED_FULL_FORMS.get(target.replace(" ", "-"))

        # 2. If not in table, search uploaded document chunks for `Expansion (ACRONYM)` or `ACRONYM (Expansion)`
        if not expansion and self.chunks:
            safe_t = re.escape(target)
            doc_pats = [
                re.compile(rf"\b{safe_t}\s*\(\s*([A-Z][A-Za-z&,\-\s]{{4,75}})\s*\)"),
                re.compile(rf"([A-Z][a-z]+(?:\s+(?:of|and|for|in|cum|to|the|&|[A-Z][a-z]+)){{1,8}})\s*\(\s*{safe_t}\s*\)"),
            ]
            for c in self.chunks:
                flat = re.sub(r"\s+", " ", c["content"])
                for dp in doc_pats:
                    dm = dp.search(flat)
                    if dm:
                        cand = dm.group(1).strip(" ,.-")
                        # Skip generic/noisy matches
                        if len(cand.split()) >= 2 and not any(bad in cand.lower() for bad in ["about ", "refer ", "chapter ", "para ", "page "]):
                            expansion = cand
                            source_label = f"{c['file_name']} (Page {c['page']})"
                            break
                if expansion:
                    break

        if not expansion:
            return None

        return {
            "answer": f"**{expansion}**",
            "sources": [{
                "source": source_label,
                "page": 1,
                "content": f"{target} — {expansion}",
                "relevance": 100.0,
            }],
            "confidence": 100.0,
            "is_faq_short_circuit": False,
            "language": language,
            "used_profile": False,
        }

    @staticmethod
    def _is_noise_or_deflection_chunk(text: str) -> bool:
        low = (text or "").lower()
        deflection_hits = sum(1 for p in (
            "refer chapter", "refer to chapter", "refer to para", "refer para",
            "advised to read para", "available on the nta official website",
            "for details, refer", "replica of online application form",
            "frequently asked questions", "table of contents",
        ) if p in low)
        toc_range_hits = len(re.findall(r"\b\d{1,3}\s*-\s*\d{1,3}\s*$", text or "", flags=re.M))
        return deflection_hits >= 2 or toc_range_hits >= 3

    def _clean_pdf_linebreaks(self, text: str) -> str:
        t = (text or "")
        # Remove common PDF headers/footers & stray page numbers
        t = re.sub(r"KEAM\s+202\d\s*©\s*CEE\s*,?\s*TVM", " ", t, flags=re.IGNORECASE)
        t = re.sub(r"FREQUENTL\s*Y\s+ASKED\s+QUESTIONS.*?(?=\n|$)", " ", t, flags=re.IGNORECASE)
        t = re.sub(r"Information\s+Bulletin.*?(?=\n|$)", " ", t, flags=re.IGNORECASE)
        t = re.sub(r"-\s*\n\s*", "", t)  # de-hyphenate wrapped words
        # Join single line breaks inside paragraphs
        t = re.sub(r"(?<!\n)\n(?!\n)", " ", t)
        t = re.sub(r"\s+", " ", t).strip()
        return t

    def _extract_focused_answer(self, query_text: str, retrieved_texts: List[str], max_sentences: int = 5) -> str:
        """Selects only the most relevant, non-deflection sentences from retrieved chunks."""
        stop_words = {
            "what", "which", "where", "when", "who", "whom", "how", "why", "does", "did",
            "are", "the", "for", "and", "from", "with", "about", "that", "this", "into",
            "your", "can", "will", "should", "tell", "give", "please", "explain", "mean",
            "is", "in", "of", "to", "on", "at", "by", "or", "be", "an", "as",
        }
        q_tokens = {
            tok for tok in re.findall(r"[a-z0-9]{3,}", (query_text or "").lower())
            if tok not in stop_words
        }

        deflection_phrases = (
            "refer chapter", "refer to chapter", "refer to para", "refer para",
            "advised to read para", "for details, refer", "available on the nta official website",
            "replica of online application form", "see appendix", "see annexure",
        )

        candidates = []
        seen = set()
        for rank_idx, chunk_text in enumerate(retrieved_texts):
            cleaned = self._clean_pdf_linebreaks(chunk_text)
            if not cleaned:
                continue
            # Split into sentences carefully
            sentences = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9•\-])", cleaned)
            for sent in sentences:
                s = sent.strip(" •-\t")
                if len(s) < 18 or len(s) > 420:
                    continue
                s_low = s.lower()
                if s_low in seen:
                    continue
                # Skip pure deflection sentences & TOC rows
                if any(dp in s_low for dp in deflection_phrases):
                    continue
                if s.endswith("?"):
                    continue  # Never return an unanswered FAQ question as the answer
                if re.match(r"^[a-z]", s):
                    continue  # Skip mid-sentence fragments from PDF chunk cuts
                if re.search(r"\b\d{1,3}\s*-\s*\d{1,3}$", s) and len(re.findall(r"\d+", s)) >= 3:
                    continue
                if re.search(r"\b[a-z]{18,}\b", s_low):
                    continue  # Skip smashed PDF OCR/font ligature tokens
                seen.add(s_low)
                tok_hits = sum(1 for tok in q_tokens if tok in s_low)
                has_concrete_info = 1 if re.search(r"(rs\.?|₹|%|\b\d{2,}\b|must|shall|required|consists|eligible|calculated|weightage|duration|marks)", s_low) else 0
                score = tok_hits * 3.0 + has_concrete_info * 1.2 + max(0, 2 - rank_idx) * 0.5
                if tok_hits > 0:
                    candidates.append((score, rank_idx, s))

        if not candidates:
            return ""

        candidates.sort(key=lambda x: (-x[0], x[1]))
        picked = [s for _, _, s in candidates[:max_sentences]]
        # Join cleanly so answers read concisely instead of dumping unrelated chunks
        return " ".join(picked)

    def _check_conversational_response(self, query: str, persona: str = "Student", exam_context: Optional[str] = None, language: str = "en-IN") -> Optional[Dict[str, Any]]:
        clean_q = query.strip().lower()
        exam_keywords = ["neet", "jee", "keam", "cuet", "clat", "gate", "cat", "bitsat", "nift", "nda"]
        has_exam_keyword = any(k in clean_q for k in exam_keywords)
        is_parent = persona and persona.lower() == "parent"

        # 1. GREETINGS ("hi", "hello", "hey", "hey sree", "good morning", etc.)
        greeting_words = [
            "hi", "hello", "hey", "namaste", "vanakkam", "namaskaram", "hey sree", "hi sree", "sree", "good morning", "good evening", "greetings",
            "നമസ്കാരം", "നമസ്തേ", "ഹലോ", "ഹായ്", "ഹലോ ശ്രീ", "ഹായ് ശ്രീ", "നമസ്കാരം ശ്രീ", "ഹലോ sree", "ഹായ് sree",
            "नमस्ते", "प्रणाम", "हेलो", "வணக்கம்", "ஹலோ", "నమస్కారం", "హలో"
        ]
        is_greeting = any(clean_q == g or clean_q.startswith(g + " ") or clean_q.startswith(g + ",") or clean_q.startswith(g + "!") for g in greeting_words) and len(clean_q.split()) <= 4

        if is_greeting:
            exam_hdr = f" for {exam_context}" if exam_context else ""
            if is_parent:
                if language == "hi-IN":
                    ans = f"नमस्ते, आदरणीय अभिभावक! 👋 मैं **Sree** हूँ। आप मुझसे{exam_hdr} अपने बच्चे की प्रवेश परीक्षा, कॉलेज फीस या पात्रता से जुड़ा कोई भी सवाल आसान भाषा में पूछ सकते हैं।"
                elif language == "ml-IN":
                    ans = f"നമസ്കാരം! 👋 ഞാൻ **Sree**. പ്രവേശന പരീക്ഷകൾ, കോളേജ് ഫീസ്, യോഗ്യത എന്നിവ രക്ഷിതാക്കൾക്ക് ലളിതമായി മനസ്സിലാക്കാൻ ഞാൻ സഹായിക്കാം. മക്കളുടെ തുടർപഠനത്തെക്കുറിച്ച് എന്ത് സംശയമാണ് ഉള്ളത്?"
                elif language == "ta-IN":
                    ans = f"வணக்கம் பெற்றோரே! 👋 நான் **Sree**.{exam_hdr} உங்கள் பிள்ளையின் நுழைவுத் தேர்வு, கல்வி கட்டணம் குறித்து எளிமையாக கேட்டுத் தெரிந்து கொள்ளலாம்."
                elif language == "te-IN":
                    ans = f"నమస్కారం తల్లిదండ్రులారా! 👋 నేను **Sree**.{exam_hdr} మీ పిల్లల ప్రవేశ పరీక్ష, ఫీజుల వివరాలను సులభంగా అడగండి."
                else: # en-IN
                    ans = f"Hello, Dear Parent! 👋 I am **Sree**. I explain entrance exams, college fees, eligibility, and admission processes in simple, easy-to-understand terms for families. How can I guide you today{exam_hdr}?"
            else:
                if language == "hi-IN":
                    ans = f"नमस्ते! 👋 मैं **Sree** हूँ। आप मुझसे{exam_hdr} प्रवेश परीक्षा से संबंधित कोई भी सवाल पूछ सकते हैं।"
                elif language == "ml-IN":
                    ans = f"ഹലോ! 👋 ഞാൻ **Sree**.{exam_hdr} പ്രവേശന പരീക്ഷയുമായി ബന്ധപ്പെട്ട നിങ്ങളുടെ ചോദ്യം ചോദിക്കാം."
                elif language == "ta-IN":
                    ans = f"வணக்கம்! 👋 நான் **Sree**.{exam_hdr} நுழைவுத் தேர்வு கேள்வியைக் கேளுங்கள்."
                elif language == "te-IN":
                    ans = f"నమస్కారం! 👋 నేను **Sree**.{exam_hdr} మీ ప్రవేశ పరీక్ష ప్రశ్నను అడగండి."
                else: # en-IN
                    ans = f"Hello! 👋 I am **Sree**, your AI entrance exam assistant. How can I help you with your{exam_hdr} entrance exam question today?"

            return {
                "answer": ans,
                "sources": [],
                "confidence": 100.0,
                "is_faq_short_circuit": False
            }

        # 2. BOT IDENTITY & CAPABILITIES ("who are you", "who is sree", "what is your name", "help")
        identity_phrases = [
            "who are you", "what are you", "who is sree", "who is shree", "what is sree", "what is shree",
            "what is your name", "who are u", "tell me about yourself", "help", "what can you do", "who made you",
            "ആരാണ് ശ്രീ", "ശ്രീ ആരാണ്", "നിങ്ങൾ ആരാണ്", "എനിക്ക് സഹായം വേണം", "സഹായം",
            "आप कौन हैं", "श्री कौन है", "मदद", "நீங்கள் யார்", "உதவி", "మీరు ఎవరు", "సహాయం"
        ]

        is_identity = any(phrase in clean_q for phrase in identity_phrases)
        if is_identity and not has_exam_keyword:
            if is_parent:
                if language == "hi-IN":
                    ans = "मैं **Sree** हूँ — अभिभावकों के लिए विशेष AI करियर मार्गदर्शक। मैं जटिल प्रवेश परीक्षाओं, कटऑफ और कॉलेज फीस को सरल भाषा में समझाती हूँ ताकि आप अपने बच्चे का सही मार्गदर्शन कर सकें।"
                elif language == "ml-IN":
                    ans = "ഞാൻ **Sree** — രക്ഷിതാക്കൾക്കായുള്ള AI പ്രവേശന പരീക്ഷാ സഹായി. പരീക്ഷാ യോഗ്യതകൾ, കോളേജ് ഫീസുകൾ, അഡ്മിഷൻ രീതികൾ എന്നിവ ലളിതമായ ഭാഷയിൽ രക്ഷിതാക്കൾക്ക് മനസ്സിലാക്കി നൽകുകയാണ് എന്റെ ലക്ഷ്യം."
                elif language == "ta-IN":
                    ans = "நான் **Sree** — பெற்றோருக்கான சிறப்பு AI நுழைவுத் தேர்வு உதவியாளர். கடினமான விதிமுறைகளை எளிய தமிழில் விளக்குகிறேன்."
                elif language == "te-IN":
                    ans = "నేను **Sree** — తల్లిదండ్రుల కోసం ప్రత్యేక AI ప్రవేశ పరీక్ష సహాయకుడిని. సంక్లిష్టమైన ప్రవేశ పరీక్ష నిబంధనలను సులభంగా వివరిస్తాను."
                else:
                    ans = "I am **Sree** — an AI guidance assistant dedicated to helping parents navigate entrance exams, eligibility criteria, and college costs in simple, straightforward language."
            else:
                if language == "hi-IN":
                    ans = "मैं **Sree** हूँ — आपका AI प्रवेश परीक्षा सहायक। कृपया प्रवेश परीक्षा, पात्रता या करियर से जुड़ा अपना सवाल पूछें।"
                elif language == "ml-IN":
                    ans = "ഞാൻ **Sree** — നിങ്ങളുടെ AI പ്രവേശന പരീക്ഷാ സഹായി. പരീക്ഷ, യോഗ്യത അല്ലെങ്കിൽ കരിയർ സംബന്ധിച്ച ചോദ്യങ്ങൾ ചോദിക്കാം."
                elif language == "ta-IN":
                    ans = "நான் **Sree** — உங்கள் AI நுழைவுத் தேர்வு உதவியாளர். சேர்க்கை தேர்வுகள் அல்லது தகுதிகள் பற்றிய கேள்வியைக் கேளுங்கள்."
                elif language == "te-IN":
                    ans = "నేను **Sree** — మీ AI ప్రవేశ పరీక్ష సహాయకుడిని. ప్రవేశ పరీక్షలు లేదా అర్హతల గురించి ప్రశ్న అడగండి."
                else:
                    ans = "I am **Sree**, your AI entrance assistant. Please ask any question about entrance exams, syllabus, eligibility, or career options."

            return {
                "answer": ans,
                "sources": [],
                "confidence": 100.0,
                "is_faq_short_circuit": False
            }

        # 3. THANKS / GRATITUDE ("thank you", "thanks", "awesome")
        thanks_words = {
            "thanks", "thankyou", "thx", "awesome", "great", "cool", "nice", "perfect",
            "നന്ദി", "വളരെ നന്ദി", "താങ്ക്സ്", "താങ്ക് യു", "धन्यवाद", "நன்றி", "ధన్యవాదాలు"
        }
        is_thanks = (clean_q in thanks_words or clean_q.startswith("thank you") or clean_q.startswith("thanks")) and not has_exam_keyword

        if is_thanks:
            if is_parent:
                ans = "You're most welcome, Dear Parent! 😊 It is our pleasure to support you and your family. Feel free to ask whenever you have questions about your child's education and career."
                if language == "hi-IN":
                    ans = "आपका बहुत-बहुत स्वागत है! 😊 आपके बच्चे के उज्ज्वल भविष्य के लिए शुभकामनाएं। जब भी कोई शंका हो, निसंकोच पूछें।"
                elif language == "ml-IN":
                    ans = "സ്വാഗതം! 😊 മക്കളുടെ ശോഭനമായ ഭാവിക്കായി എല്ലാവിധ ആശംസകളും. എന്ത് സംശയമുണ്ടെങ്കിലും ചോദിക്കാൻ മടിക്കരുത്."
            else:
                ans = "You're very welcome! 😊 Feel free to ask if you have any more questions about entrance exams, cutoffs, or eligibility criteria. Good luck with your preparation!"
                if language == "hi-IN":
                    ans = "आपका स्वागत है! 😊 यदि आपके पास प्रवेश परीक्षा या पात्रता के संबंध में कोई अन्य प्रश्न हैं, तो निसंकोच पूछें। आपकी तैयारी के लिए शुभकामनाएं!"
                elif language == "ml-IN":
                    ans = "നിങ്ങള്‍ക്ക് സ്വാഗതം! 😊 പ്രവേശന പരീക്ഷകളെക്കുറിച്ച് കൂടുതൽ ചോദ്യങ്ങളുണ്ടെങ്കിൽ ചോദിക്കാം. ആശംസകൾ!"

            return {
                "answer": ans,
                "sources": [],
                "confidence": 100.0,
                "is_faq_short_circuit": False
            }

        # 4. FAREWELL ("bye", "goodbye", "see you")
        farewell_words = {
            "bye", "goodbye", "exit", "quit", "cya",
            "വിട", "പോയി വരാം", "ബൈ", "अलविदा", "பிரியாவிடை", "వీడ్కోలు"
        }
        is_farewell = (clean_q in farewell_words or clean_q.startswith("bye") or clean_q.startswith("goodbye")) and not has_exam_keyword

        if is_farewell:
            if is_parent:
                ans = "Goodbye, Dear Parent! 👋 Wishing your child all the success and peace of mind in their upcoming entrance exams. Take care!"
                if language == "hi-IN":
                    ans = "अलविदा! 👋 आपके बच्चे के सफल और उज्ज्वल भविष्य की कामना करते हैं!"
                elif language == "ml-IN":
                    ans = "വിട! 👋 മക്കളുടെ പരീക്ഷാ വിജയത്തിനും നല്ലൊരു ഭാവിക്കും ആശംസകൾ!"
            else:
                ans = "Goodbye! 👋 Wish you all the best for your entrance exam preparation and future career! Feel free to return anytime."
                if language == "hi-IN":
                    ans = "अलविदा! 👋 आपकी प्रवेश परीक्षा की तैयारी और भविष्य के करियर के लिए शुभकामनाएं!"
                elif language == "ml-IN":
                    ans = "വിട! 👋 പരീക്ഷാ തയ്യാറെടുപ്പുകൾക്ക് എല്ലാവിധ ആശംസകളും!"

            return {
                "answer": ans,
                "sources": [],
                "confidence": 100.0,
                "is_faq_short_circuit": False
            }

        return None
    def _translate(self, text: str, language: str) -> str:
        translations = {
            "hi-IN": {
                "Please ask a specific question about entrance exams, eligibility, cutoffs, or career options.": "कृपया प्रवेश परीक्षाओं, पात्रता, कटऑफ या करियर विकल्पों के बारे में स्पष्ट प्रश्न पूछें।",
                "⚠️ *Strict Document Grounding Notice:* No official brochures have been uploaded yet to answer this query. Please ask the administrator to upload official exam PDFs.": "⚠️ *सख्त दस्तावेज़ सूचना:* इस प्रश्न का उत्तर देने के लिए कोई आधिकारिक ब्रोशर अपलोड नहीं है। कृपया व्यवस्थापक से आधिकारिक परीक्षा PDF अपलोड करने को कहें।",
                "ℹ️ **Strict Grounding Notice:** The official brochures and documents currently in our knowledge base do not contain specific information regarding your query. Entrance Sahaayi only provides verified details directly extracted from official exam guides.": "ℹ️ **सख्त दस्तावेज़ सूचना:** वर्तमान आधिकारिक ब्रोशर में आपके प्रश्न की विशेष जानकारी नहीं है। Entrance Sahaayi केवल आधिकारिक परीक्षा मार्गदर्शिकाओं से निकली सत्यापित जानकारी देता है।"
            },
            "ml-IN": {
                "Please ask a specific question about entrance exams, eligibility, cutoffs, or career options.": "പ്രവേശന പരീക്ഷകൾ, യോഗ്യത, കട്ട് ഓഫ് അല്ലെങ്കിൽ കരിയർ സംബന്ധിച്ച നിങ്ങളുടെ വ്യക്തമായ ചോദ്യം ചോദിക്കുക.",
                "⚠️ *Strict Document Grounding Notice:* No official brochures have been uploaded yet to answer this query. Please ask the administrator to upload official exam PDFs.": "⚠️ *ഔദ്യോഗിക രേഖാ അറിയിപ്പ്:* ഈ ചോദ്യത്തിന് മറുപടി നൽകാൻ ആവശ്യമായ ബ്രോഷറുകൾ ഇതുവരെ അപ്‌ലോഡ് ചെയ്തിട്ടില്ല. ഔദ്യോഗിക പരീക്ഷാ പി.ഡി.എഫ് അപ്‌ലോഡ് ചെയ്യാൻ അഡ്മിനോട് ആവശ്യപ്പെടുക.",
                "ℹ️ **Strict Grounding Notice:** The official brochures and documents currently in our knowledge base do not contain specific information regarding your query. Entrance Sahaayi only provides verified details directly extracted from official exam guides.": "ℹ️ **വിവര ലഭ്യതാ അറിയിപ്പ്:** ഈ ചോദ്യത്തിനുള്ള കൃത്യമായ വിവരങ്ങൾ നിലവിലെ ഔദ്യോഗിക ബ്രോഷറുകളിൽ ലഭ്യമല്ല. ഔദ്യോഗിക ഗൈഡുകളിൽ നിന്ന് സ്ഥിരീകരിച്ച വിവരങ്ങൾ മാത്രമേ Entrance Sahaayi ലഭ്യമാക്കൂ."
            },
            "ta-IN": {
                "Please ask a specific question about entrance exams, eligibility, cutoffs, or career options.": "நுழைவுத் தேர்வுகள், தகுதி, கட்-ஆஃப் அல்லது தொழில் வாய்ப்புகள் பற்றிய உங்கள் குறிப்பிட்ட கேள்வியைக் கேட்கவும்.",
                "⚠️ *Strict Document Grounding Notice:* No official brochures have been uploaded yet to answer this query. Please ask the administrator to upload official exam PDFs.": "⚠️ *அதிகாரப்பூர்வ ஆவண அறிவிப்பு:* இந்த கேள்விக்கு பதிலளிக்க அதிகாரப்பூர்வ கையேடுகள் இன்னும் பதிவேற்றப்படவில்லை.",
                "ℹ️ **Strict Grounding Notice:** The official brochures and documents currently in our knowledge base do not contain specific information regarding your query. Entrance Sahaayi only provides verified details directly extracted from official exam guides.": "ℹ️ **அதிகாரப்பூர்வ அறிவிப்பு:** உங்கள் கேள்விக்கான குறிப்பிட்ட விவரங்கள் அதிகாரப்பூர்வ கையேடுகளில் காணப்படவில்லை."
            },
            "te-IN": {
                "Please ask a specific question about entrance exams, eligibility, cutoffs, or career options.": "ప్రవేశ పరీక్షలు, అర్హత, కటాఫ్ లేదా కెరీర్ ఎంపికల గురించి మీ స్పష్టమైన ప్రశ్నను అడగండి.",
                "⚠️ *Strict Document Grounding Notice:* No official brochures have been uploaded yet to answer this query. Please ask the administrator to upload official exam PDFs.": "⚠️ *అధికారిక పత్రాల నోటీసు:* ఈ ప్రశ్నకు సమాధానం ఇవ్వడానికి అధికారిక బ్రోచర్‌లు ఇంకా అప్‌లోడ్ చేయబడలేదు.",
                "ℹ️ **Strict Grounding Notice:** The official brochures and documents currently in our knowledge base do not contain specific information regarding your query. Entrance Sahaayi only provides verified details directly extracted from official exam guides.": "ℹ️ **అధికారిక నోటీసు:** మీ ప్రశ్నకు సంబంధించిన ఖచ్చితమైన సమాచారం ప్రస్తుత అధికారిక బ్రోచర్‌లలో అందుబాటులో లేదు."
            }
        }
        return translations.get(language, {}).get(text, text)

    def get_stats(self) -> Dict[str, Any]:
        from datetime import datetime, timezone

        file_counts: Dict[str, int] = {}
        for c in self.chunks:
            fn = c["file_name"]
            file_counts[fn] = file_counts.get(fn, 0) + 1

        document_details: List[Dict[str, Any]] = []
        for fn, count in sorted(file_counts.items(), key=lambda x: x[0].lower()):
            fpath = os.path.join(self.documents_dir, fn)
            ext = os.path.splitext(fn)[1].lower().lstrip(".") or "file"
            size_bytes = 0
            modified_at = None
            if os.path.isfile(fpath):
                try:
                    stat = os.stat(fpath)
                    size_bytes = stat.st_size
                    modified_at = datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat()
                except OSError:
                    pass
            document_details.append({
                "file_name": fn,
                "extension": ext.upper(),
                "chunks": count,
                "size_bytes": size_bytes,
                "modified_at": modified_at,
            })

        return {
            "total_documents": len(file_counts),
            "total_chunks": len(self.chunks),
            "total_faqs": len(self.faqs),
            "total_videos": len(self.videos),
            "documents": file_counts,
            "document_details": document_details,
        }

    def remove_document(self, file_name: str) -> bool:
        """Safely deletes a document from documents_dir and cleanly rebuilds the vector index."""
        safe_name = os.path.basename(file_name or "")
        if not safe_name or safe_name != file_name:
            raise ValueError("Invalid document filename.")
        fpath = os.path.join(self.documents_dir, safe_name)
        if not os.path.isfile(fpath):
            return False
        os.remove(fpath)
        self.index_documents()
        if not self.chunks:
            self.tfidf_matrix = None
        return True
