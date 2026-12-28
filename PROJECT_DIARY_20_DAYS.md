# Entrance Sahaayi — 20-Day Project Diary

---

## Day 1

**Problem Identification & Requirement Analysis**

Date : 

The initial stage of the Entrance Sahaayi project was dedicated to identifying the difficulties faced by Class 12 students and parents when choosing entrance exams and career paths. We analyzed the scattered nature of official exam brochures, eligibility rules, cutoffs, and admission deadlines. Based on these findings, we finalized the core objectives of the system, including an AI career assistant named Sree, dual guidance pathways, predictor tools, and multilingual support.

---

## Day 2

**System Architecture & Technology Planning**

Date : 

We designed the overall system architecture and selected the technology stack required for reliable performance. The backend was planned using Python with FastAPI to expose clean REST endpoints, while SQLite was chosen for lightweight user and conversation persistence. For document-based question answering, we planned a TF-IDF Retrieval-Augmented Generation engine. The frontend was structured using HTML, CSS, and JavaScript to keep the interface responsive and accessible across devices.

---

## Day 3

**Knowledge Base & Data Structure Preparation**

Date : 

Work began on preparing the foundational knowledge base that powers Sree AI. We organized initial official guidance material covering JEE Main, NEET-UG, CUET-UG, and KEAM into structured text guides inside the data directory. Along with the documents, we created JSON files for frequently asked questions and explainer video metadata. We also designed the directory layout so that new brochures and notices can be added without modifying application code.

---

## Day 4

**Backend Server & Document Parsing Setup**

Date : 

We set up the FastAPI backend server and built the document parsing module to handle uploaded PDF, text, and image files. The parser extracts readable text, splits lengthy brochures into overlapping chunks for accurate retrieval, and supports optical character recognition for marksheet images. We also configured CORS middleware and static file serving so the frontend communicates smoothly with the API and loads images, styles, and scripts cleanly.

---

## Day 5

**RAG Engine & Strict Grounding Implementation**

Date : 

We implemented the Retrieval-Augmented Generation engine to deliver accurate, brochure-grounded responses. The system builds TF-IDF vectors over all indexed document chunks and matches user queries using cosine similarity alongside an instant FAQ short-circuit cache. To reduce misinformation, we added strict grounding guardrails that attach source citations and confidence indicators to answers. We also ensured the assistant responds politely to greetings and keeps follow-up context within the active exam topic.

---

## Day 6

**Multilingual Support & Speech Output Integration**

Date : 

To make career guidance approachable for students and parents across India, we implemented multilingual support for English, Hindi, Malayalam, Tamil, and Telugu. We added script and phonetic keyword detection along with query expansion so regional language questions retrieve relevant English brochure passages accurately. We also integrated a backend text-to-speech endpoint with local audio caching so Sree can read responses aloud clearly in the user’s selected language.

---

## Day 7

**Database Schema & User Authentication**

Date : 

We created the SQLite database manager with tables for users, chat sessions, and chat messages using foreign key constraints. Salted PBKDF2 password hashing and token-based authentication were implemented for account registration, login, and session validation. We also added a guest mode so visitors can explore the platform without signing up. For privacy on shared computers, login credential fields were configured to clear cleanly after sign-out and exit actions.

---

## Day 8

**Conversation History & Topic Management**

Date : 

We built a persistent chat history system modeled around saved topics so logged-in students and parents can revisit earlier discussions easily. A collapsible sidebar drawer was designed to display past topics with auto-generated titles, timestamps, and options to create, rename, or delete conversations. We also ensured that starting a new query from the Welcome page begins a fresh session so earlier topics do not interfere with new answers.

---

## Day 9

**Marksheet Analyzer & Privacy Controls**

Date : 

We developed the profile and marksheet analyzer supporting both manual mark entry and file uploads in PDF, text, and image formats. The module detects the academic stream, extracts subject scores and overall percentage, and recommends suitable entrance examinations. To protect student privacy, we ensured that raw uploaded marksheet files are deleted immediately after processing and only extracted marks and text are stored for logged-in profiles, while guest uploads are never saved.

---

## Day 10

**Forgot Password & Email Recovery System**

Date : 

We implemented a secure password recovery workflow so users who forget their credentials can regain access through their connected email address. A dedicated password reset tokens table stores hashed six-digit verification codes with expiry limits, single-use validation, and attempt lockouts. We built an SMTP email service configured through environment variables to deliver confirmation codes safely. Upon successful verification, the user’s password is updated and old session tokens are revoked.

---

## Day 11

**Portal Interface & Welcome Page Design**

Date : 

We designed and assembled the main frontend screens, including the animated welcome splash screen, login portal, and post-login home page. The interface was arranged around two clear guidance paths alongside a dedicated instant query panel, exam selector, and quick-navigation controls below the welcome greeting. We also created a focused chat-only view for direct queries from the home page while reserving explainer videos and brochure summaries for exam selections.

---

## Day 12

**Voice Assistant & Audio Interruption Fix**

Date : 

We integrated the hands-free “Hey Sree” voice assistant with an interactive orb overlay supporting both spoken and typed queries. During testing, we identified that the assistant could interrupt users or record its own spoken output when tapped mid-sentence. We resolved this by tracking active audio elements, aborting pending chat requests immediately on click, canceling speech synthesis cleanly, and adding a brief cooldown before reopening the microphone for the next question.

---

## Day 13

**Live Exam News & Calendar Module**

Date : 

We built the live exam news and calendar service to keep students and parents updated on important notifications and deadlines. The backend supports background feed syncing, category detection, urgency tagging, parent advisory tips, and dynamic regional localization. On the frontend, we added a compact news feed and chronological calendar view with exam filters and manual refresh controls so users can track registrations, admit cards, exams, and counseling dates effortlessly.

---

## Day 14

**Score-to-Rank Predictor Development**

Date : 

We developed the Rank Predictor module to help students estimate their indicative rank, percentile, or normalized score from expected exam marks. Support was added for JEE Main, GATE, NEET-UG, NEET PG, and KEAM, including difficulty-level adjustments and the official 50:50 weightage formula for KEAM. We designed a clean dedicated Rank Predictor page with clear disclaimers and a direct handoff button that transfers the predicted rank into the College Predictor.

---

## Day 15

**College Predictor & Preference Planner**

Date : 

We implemented the rank-based College Predictor backed by an indicative cutoff dataset across nine major entrance exams, including KEAM, JEE Main, GATE, NEET-UG, NEET PG, MHT CET, TS EAMCET, AP EAMCET, and CLAT. Users can filter matching institutions by category, branch, college type, domicile, and gender pool. Predictions are categorized into Safe, Target, and Reach tiers, and logged-in students can build, reorder, and save their personal counselling preference lists.

---

## Day 16

**Rankings, Courses, Compare & Reviews Pages**

Date : 

To help students evaluate colleges and degrees beyond cutoffs, we added dedicated pages for NIRF 2025 College Rankings, List of Courses in India, College Compare, and College Reviews. The courses directory supports filtering by education interest, search, and sorting. The comparison page lets students evaluate two or three institutions side by side for fees, ranks, and highlights, while the reviews page links directly to external student reviews, placement reports, and forums.

---

## Day 17

**Team Role-Based Access & Admin Portal**

Date : 

We implemented role-based access control to allow project team collaboration without risking backend changes. Individual Owner and Editor accounts were supported with a one-time Owner setup flow and team management controls. Both roles can upload brochures, explainer videos, FAQs, and live announcements through dedicated broadcaster and vector database pages, while only the Owner can manage team members. Search, filtering, re-indexing, and deletion tools were added for database maintenance.

---

## Day 18

**Profile Management & Password Visibility**

Date : 

We built a dedicated My Profile and Uploaded Documents page accessible from the top navigation bar beside the Sign Out button. Users can view their account details, edit their full name, username, email, and academic stream, change their password, review saved marksheet extracts, or permanently delete their profile with password confirmation. We also added show and hide eye-toggle buttons to every password field across the project and fixed personalized welcome greetings for new and returning users.

---

## Day 19

**UI Redesign, Dark Mode & Exam Expansion**

Date : 

We redesigned the visual theme with a calm warm off-white background, deep navy primary color, teal and amber accents, and sparing green and red status indicators. Heavy gradients and distracting gray surfaces were removed inside reading zones, and a persistent Dark Mode toggle was added for night study alongside a deep navy Namaste splash graphic. We also expanded the knowledge base to ten official guides covering 38 entrance exams, 18 FAQs, and 120 unique colleges.

---

## Day 20

**Testing, Debugging & Final Documentation**

Date : 

The final day focused on thorough verification, bug fixing, and preparing documentation for submission. We executed the automated test suite of 48 unit tests covering authentication, chat history, marksheet privacy, password reset, team permissions, live news, rank and college predictors, profile management, and RAG accuracy, and all tests passed successfully. We also generated a structured reference list of all exams and colleges in the project and verified frontend scripts and HTML structure for smooth deployment.
