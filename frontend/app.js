// Entrance Sahaayi Application Client Script (v2.0)

document.addEventListener("DOMContentLoaded", () => {
    // State
    let currentUserRole = null; // 'Student', 'Parent', 'Admin'
    let currentUser = null; // Logged-in user object { id, email, full_name, role, profile, token }
    let isNewProfileSession = false; // true right after registration, false for returning logins
    let authToken = localStorage.getItem("entrance_sahaayi_token") || null;
    let currentSessionId = null; // Active ChatGPT/Gemini style topic session ID
    let userSessions = []; // Saved chat sessions list for logged-in user
    let currentExamContext = null;
    let currentLanguage = "en-IN";
    let uploadedVideos = [];
    let activeSpeech = null;
    let adminPasscode = "";
    let isRecording = false;
    let recognition = null;
    let isWakeWordMode = false;
    let isSreeListeningForQuery = false;

    const UI_TRANSLATIONS = {
        "en-IN": {
            portalSubtitle: "AI-Based Career Guidance & Entrance Exam Assistant after Class 12",
            studentLogin: "Student Login", parentLogin: "Parent Login", adminLogin: "Admin / Programmer",
            studentDescription: "Explore entrance exams, watch explainer video briefings, and chat with AI for career paths.",
            parentDescription: "Review eligibility criteria, college cost summaries, and guidance for your child.",
            adminDescription: "Upload official entrance PDFs, brochures, and manage vector knowledge base.",
            continueStudent: "Continue as Student", continueParent: "Continue as Parent", adminPortal: "Admin Portal",
            appSubtitle: "AI Career Guidance Assistant — Powered by Sree",
            welcome: role => `Welcome, ${role}!`,
            welcomeBack: name => `Welcome back, ${name}!`,
            welcomeIntro: "Navigating entrance exams and career choices after Class 12 made easy. Choose how you would like to proceed today:",
            path1: "Path 1: Finalized Entrance Selection", path2: "Path 2: Undecided / Career Guidance",
            examPrompt: "I Know Which Entrance Exam I Want to Pursue",
            examDescription: "If you have already decided on an entrance exam, select it from the dropdown list below to view the explainer video briefing and ask any queries to the AI assistant.",
            selectTargetExamLabel: "Select Target Entrance Exam:",
            selectExamPlaceholder: "-- Select an Entrance Exam --",
            proceedToVideoBtn: "Proceed to Video Briefing",
            guidancePrompt: "Help Me Choose the Right Entrance Exam & Career Path",
            guidanceDescription: "Not sure which entrance exam suits your academic background and interests? Upload your marksheet (PDF, TXT, or Image: JPG/JPEG/PNG) or fill in your subject marks below so our AI Assistant can analyze your profile and recommend suitable entrance exams.",
            uploadProfile: "1. Upload Marksheet or Enter Profile", recommendations: "2. AI Entrance Recommendations",
            assistant: "Sree", askAbout: "Ask Queries About", send: "Send", listen: "Listen", you: "You",
            askSreeNav: "Ask Sree AI (Type / Voice)",
            landingAskTitle: "Ask Sree AI Any Entrance Exam Question",
            landingAskSubtitle: "Type your query directly below (no microphone needed!) or click the microphone to speak. Sree searches official brochures for JEE, NEET, KEAM, CUET, and career roadmaps.",
            typePlaceholder: "Type your query here (e.g. eligibility criteria, cutoffs, syllabus, rank formula)...",
            askSreeBtn: "Ask Sree",
            noMicRequired: "Microphone NOT required",
            typing: exam => `Searching ingested brochures for ${exam || "exam"}...`,
            greeting: exam => `Have further questions after reviewing the video briefing for ${exam}? Ask Sree anything about eligibility criteria, subject weightage, seat allocation, or rank calculation!`,
            languageName: "English",
            liveNewsHeading: "Live Exam News",
            liveNewsSubheading: "Upcoming 2027 entrance circulars & deadlines.",
            liveWireBadge: "LIVE WIRE",
            tabFeed: "Feed",
            tabCalendar: "Calendar",
            tabSync: "Sync",
            chipAll: "All",
            urgentDeadlinesActive: count => `<strong>${count}</strong> Urgent Deadlines Active`,
            allUpdatesVerified: "All Official Updates Verified",
            liveWireActiveCount: total => `Live Wire Active (${total} Updates)`,
            officialPortal: "Official Portal",
            forParents: "For Parents:",
            parentAdvisoryAction: "Parent Advisory Action:",
            daysLeft: days => `${days} Days Left`,
            deadlineLabel: "Deadline: ",
            closesToday: "Closes Today!",
            concluded: "Concluded",
            urgentFlag: "URGENT",
            liveWireTag: "Live Wire",
            officialBroadcastTag: "Official Broadcast",
            noNewsFound: filter => `No announcements currently found for ${filter}.`,
            noCalendarFound: "No upcoming scheduled exam dates in knowledge base.",
            daysRemaining: days => `${days} days remaining`,
            dueToday: "Due Today!",
            portalShort: "Portal",
            cat_Registration: "Registration",
            cat_ExamDate: "Exam Date",
            cat_AdmitCard: "Admit Card",
            cat_Results: "Results",
            cat_Counseling: "Counseling",
            cat_General: "General"
        },
        "hi-IN": {
            portalSubtitle: "कक्षा 12 के बाद AI करियर मार्गदर्शन और प्रवेश परीक्षा सहायक",
            studentLogin: "विद्यार्थी लॉगिन", parentLogin: "अभिभावक लॉगिन", adminLogin: "व्यवस्थापक / प्रोग्रामर",
            studentDescription: "प्रवेश परीक्षाएं देखें, वीडियो जानकारी प्राप्त करें और करियर के लिए AI से बात करें।",
            parentDescription: "पात्रता, कॉलेज शुल्क और अपने बच्चे के लिए मार्गदर्शन देखें।",
            adminDescription: "आधिकारिक प्रवेश PDF और ब्रोशर अपलोड करें तथा ज्ञान आधार प्रबंधित करें।",
            continueStudent: "विद्यार्थी के रूप में जारी रखें", continueParent: "अभिभावक के रूप में जारी रखें", adminPortal: "व्यवस्थापक पोर्टल",
            appSubtitle: "AI करियर मार्गदर्शन सहायक — Sree",
            welcome: role => `स्वागत है, ${role}!`,
            welcomeBack: name => `वापस स्वागत है, ${name}!`,
            welcomeIntro: "कक्षा 12 के बाद प्रवेश परीक्षाओं और करियर विकल्पों को आसान बनाएं। आज आगे बढ़ने का तरीका चुनें:",
            path1: "मार्ग 1: प्रवेश परीक्षा तय है", path2: "मार्ग 2: करियर मार्गदर्शन",
            examPrompt: "मुझे पता है कि मुझे कौन सी प्रवेश परीक्षा देनी है",
            examDescription: "अपनी परीक्षा चुनें और वीडियो जानकारी देखें तथा AI सहायक से प्रश्न पूछें।",
            selectTargetExamLabel: "लक्षित प्रवेश परीक्षा चुनें:",
            selectExamPlaceholder: "-- प्रवेश परीक्षा चुनें --",
            proceedToVideoBtn: "वीडियो जानकारी देखें",
            guidancePrompt: "सही प्रवेश परीक्षा और करियर चुनने में मदद करें",
            guidanceDescription: "अपनी अंकतालिका अपलोड करें या अंक भरें ताकि AI सहायक आपके लिए उपयुक्त परीक्षाओं की सिफारिश कर सके।",
            uploadProfile: "1. अंकतालिका अपलोड करें या प्रोफ़ाइल भरें", recommendations: "2. AI प्रवेश परीक्षा सिफारिशें",
            assistant: "Sree", askAbout: "इसके बारे में प्रश्न पूछें", send: "भेजें", listen: "सुनें", you: "आप",
            askSreeNav: "Sree AI से पूछें (टाइप / आवाज़)",
            landingAskTitle: "Sree AI से प्रवेश परीक्षा से जुड़ा कोई भी प्रश्न पूछें",
            landingAskSubtitle: "नीचे सीधे अपना प्रश्न टाइप करें (माइक की आवश्यकता नहीं!) या बोलने के लिए माइक पर क्लिक करें।",
            typePlaceholder: "अपना प्रश्न यहाँ टाइप करें (उदा. पात्रता, कटऑफ, पाठ्यक्रम, रैंक फॉर्मूला)...",
            askSreeBtn: "Sree से पूछें",
            noMicRequired: "माइक की आवश्यकता नहीं है",
            typing: exam => `${exam || "परीक्षा"} के आधिकारिक ब्रोशर खोजे जा रहे हैं...`,
            greeting: exam => `${exam} के बारे में और प्रश्न हैं? Sree से पात्रता, विषय भार, सीट आवंटन या रैंक गणना के बारे में पूछें!`,
            languageName: "हिंदी",
            liveNewsHeading: "लाइव परीक्षा समाचार",
            liveNewsSubheading: "आगामी 2027 प्रवेश अधिसूचनाएं और अंतिम तिथियां।",
            liveWireBadge: "लाइव वायर",
            tabFeed: "समाचार",
            tabCalendar: "कैलेंडर",
            tabSync: "रिफ्रेश",
            chipAll: "सभी",
            urgentDeadlinesActive: count => `<strong>${count}</strong> महत्वपूर्ण समय-सीमाएं सक्रिय`,
            allUpdatesVerified: "सभी आधिकारिक अपडेट सत्यापित",
            liveWireActiveCount: total => `लाइव वायर सक्रिय (${total} अपडेट)`,
            officialPortal: "आधिकारिक पोर्टल",
            forParents: "अभिभावकों के लिए:",
            parentAdvisoryAction: "अभिभावक परामर्श कार्रवाई:",
            daysLeft: days => `${days} दिन शेष`,
            deadlineLabel: "अंतिम तिथि: ",
            closesToday: "आज समाप्त हो रहा है!",
            concluded: "समाप्त",
            urgentFlag: "अति आवश्यक",
            liveWireTag: "लाइव वायर",
            officialBroadcastTag: "आधिकारिक प्रसारण",
            noNewsFound: filter => `${filter} के लिए वर्तमान में कोई अधिसूचना नहीं मिली।`,
            noCalendarFound: "ज्ञानकोश में कोई आगामी निर्धारित परीक्षा तिथि नहीं है।",
            daysRemaining: days => `${days} दिन शेष`,
            dueToday: "आज ही समाप्त!",
            portalShort: "पोर्टल",
            cat_Registration: "पंजीकरण",
            cat_ExamDate: "परीक्षा तिथि",
            cat_AdmitCard: "प्रवेश पत्र",
            cat_Results: "परिणाम",
            cat_Counseling: "काउंसलिंग",
            cat_General: "सामान्य"
        },
        "ml-IN": {
            portalSubtitle: "പ്ലസ് ടുവിന് ശേഷമുള്ള AI കരിയര്‍ മാര്‍ഗ്ഗനിര്‍ദ്ദേശവും പ്രവേശന പരീക്ഷാ സഹായിയും",
            studentLogin: "വിദ്യാര്‍ത്ഥി ലോഗിന്‍", parentLogin: "രക്ഷിതാക്കളുടെ ലോഗിന്‍", adminLogin: "അഡ്മിന്‍ / പ്രോഗ്രാമര്‍",
            studentDescription: "പ്രവേശന പരീക്ഷകള്‍ കണ്ടെത്തുകയും AI-യുമായി കരിയര്‍ ചര്‍ച്ച ചെയ്യുകയും ചെയ്യുക.",
            parentDescription: "യോഗ്യതയും കോളേജ് ഫീസ് വിവരങ്ങളും പരിശോധിക്കുക.",
            adminDescription: "ഔദ്യോഗിക പ്രവേശന PDF-കളും ബ്രോഷറുകളും അപ്‌ലോഡ് ചെയ്യുക.",
            continueStudent: "വിദ്യാര്‍ത്ഥിയായി തുടരുക", continueParent: "രക്ഷിതാവായി തുടരുക", adminPortal: "അഡ്മിന്‍ പോര്‍ട്ടല്‍",
            appSubtitle: "AI കരിയര്‍ മാര്‍ഗ്ഗനിര്‍ദ്ദേശ സഹായി — Sree",
            welcome: role => `സ്വാഗതം, ${role}!`,
            welcomeBack: name => `വീണ്ടും സ്വാഗതം, ${name}!`,
            welcomeIntro: "പ്രവേശന പരീക്ഷകളും കരിയര്‍ തിരഞ്ഞെടുപ്പുകളും എളുപ്പമാക്കാം.",
            path1: "വഴി 1: പ്രവേശന പരീക്ഷ തിരഞ്ഞെടുത്തു", path2: "വഴി 2: കരിയര്‍ മാര്‍ഗ്ഗനിര്‍ദ്ദേശം",
            examPrompt: "എനിക്ക് തിരഞ്ഞെടുക്കേണ്ട പ്രവേശന പരീക്ഷ അറിയാം",
            examDescription: "ഒരു പരീക്ഷ തിരഞ്ഞെടുത്ത് വീഡിയോ വിവരങ്ങളും AI സഹായവും നേടുക.",
            selectTargetExamLabel: "ലക്ഷ്യമിടുന്ന പ്രവേശന പരീക്ഷ തിരഞ്ഞെടുക്കുക:",
            selectExamPlaceholder: "-- പ്രവേശന പരീക്ഷ തിരഞ്ഞെടുക്കുക --",
            proceedToVideoBtn: "വീഡിയോ വിവരങ്ങളിലേക്ക് പോകുക",
            guidancePrompt: "ശരിയായ പ്രവേശന പരീക്ഷയും കരിയറും തിരഞ്ഞെടുക്കാന്‍ സഹായിക്കുക",
            guidanceDescription: "നിങ്ങളുടെ മാര്‍ക്ക് ലിസ്റ്റ് അപ്‌ലോഡ് ചെയ്യുകയോ മാര്‍ക്കുകള്‍ നല്‍കുകയോ ചെയ്യുക.",
            uploadProfile: "1. മാര്‍ക്ക് ലിസ്റ്റ് അപ്‌ലോഡ് ചെയ്യുക അല്ലെങ്കില്‍ പ്രൊഫൈല്‍ നല്‍കുക", recommendations: "2. AI പ്രവേശന ശുപാര്‍ശകള്‍",
            assistant: "Sree", askAbout: "ഇതിനെക്കുറിച്ച് ചോദിക്കുക", send: "അയയ്ക്കുക", listen: "കേള്‍ക്കുക", you: "നിങ്ങള്‍",
            askSreeNav: "Sree AI-യോട് ചോദിക്കുക (ടൈപ്പ് / വോയ്‌സ്)",
            landingAskTitle: "പ്രവേശന പരീക്ഷകളെക്കുറിച്ച് Sree AI-യോട് ചോദിക്കുക",
            landingAskSubtitle: "മൈക്രോഫോൺ ആവശ്യമില്ലാതെ താഴെ ചോദ്യം നേരിട്ട് ടൈപ്പ് ചെയ്യുക, അല്ലെങ്കിൽ സംസാരിക്കാൻ മൈക്കിൽ ക്ലിക്ക് ചെയ്യുക.",
            typePlaceholder: "ചോദ്യം ഇവിടെ ടൈപ്പ് ചെയ്യുക (ഉദാ: യോഗ്യത, റാങ്ക് ഫോർമുല, കട്ട് ഓഫ്)...",
            askSreeBtn: "ചോദിക്കുക",
            noMicRequired: "മൈക്രോഫോൺ ആവശ്യമില്ല",
            typing: exam => `${exam || "പരീക്ഷ"}യുടെ ഔദ്യോഗിക ബ്രോഷറുകള്‍ തിരയുന്നു...`,
            greeting: exam => `${exam}യെക്കുറിച്ച് കൂടുതല്‍ ചോദ്യങ്ങളുണ്ടോ? യോഗ്യത, സീറ്റ് അലോട്ട്മെന്റ്, റാങ്ക് കണക്കാക്കല്‍ എന്നിവ Sree-യോട് ചോദിക്കാം!`,
            languageName: "മലയാളം",
            liveNewsHeading: "ലൈവ് പരീക്ഷാ വാർത്തകൾ",
            liveNewsSubheading: "വരാനിരിക്കുന്ന 2027 പ്രവേശന വിജ്ഞാപനങ്ങളും അവസാന തീയതികളും.",
            liveWireBadge: "തത്സമയം",
            tabFeed: "വാർത്തകൾ",
            tabCalendar: "കലണ്ടർ",
            tabSync: "പുതുക്കുക",
            chipAll: "എല്ലാം",
            urgentDeadlinesActive: count => `<strong>${count}</strong> അടിയന്തര തീയതികൾ സജീവം`,
            allUpdatesVerified: "എല്ലാ ഔദ്യോഗിക വിവരങ്ങളും സ്ഥിരീകരിച്ചു",
            liveWireActiveCount: total => `ലൈവ് വയർ സജീവം (${total} അപ്‌ഡേറ്റുകൾ)`,
            officialPortal: "ഔദ്യോഗിക പോർട്ടൽ",
            forParents: "മാതാപിതാക്കൾക്കായി:",
            parentAdvisoryAction: "മാതാപിതാക്കൾ ശ്രദ്ധിക്കേണ്ട നടപടി:",
            daysLeft: days => `${days} ദിവസം ബാക്കി`,
            deadlineLabel: "അവസാന തീയതി: ",
            closesToday: "ഇന്ന് അവസാനിക്കുന്നു!",
            concluded: "പൂർത്തിയായി",
            urgentFlag: "അടിയന്തരം",
            liveWireTag: "തത്സമയം",
            officialBroadcastTag: "ഔദ്യോഗിക അറിയിപ്പ്",
            noNewsFound: filter => `${filter} പരീക്ഷയെക്കുറിച്ചുള്ള അറിയിപ്പുകൾ നിലവിൽ ലഭ്യമല്ല.`,
            noCalendarFound: "ഷെഡ്യൂൾ ചെയ്ത പരീക്ഷാ തീയതികൾ നിലവിൽ ലഭ്യമല്ല.",
            daysRemaining: days => `${days} ദിവസം ബാക്കി`,
            dueToday: "ഇന്ന് അവസാനിക്കുന്നു!",
            portalShort: "പോർട്ടൽ",
            cat_Registration: "രജിസ്ട്രേഷൻ",
            cat_ExamDate: "പരീക്ഷാ തീയതി",
            cat_AdmitCard: "അഡ്മിറ്റ് കാർഡ്",
            cat_Results: "ഫലം",
            cat_Counseling: "കൗൺസിലിംഗ്",
            cat_General: "പൊതുവിവരം"
        },
        "ta-IN": {
            portalSubtitle: "12ஆம் வகுப்புக்குப் பிறகு AI தொழில் வழிகாட்டி மற்றும் நுழைவுத் தேர்வு உதவி",
            studentLogin: "மாணவர் உள்நுழைவு", parentLogin: "பெற்றோர் உள்நுழைவு", adminLogin: "நிர்வாகி / நிரலாளர்",
            studentDescription: "நுழைவுத் தேர்வுகளை ஆராய்ந்து AI-யிடம் தொழில் வழிகாட்டுதலைப் பெறுங்கள்.",
            parentDescription: "தகுதி மற்றும் கல்லூரி கட்டணத் தகவல்களைப் பாருங்கள்.",
            adminDescription: "அதிகாரப்பூர்வ நுழைவுத் தேர்வு PDF-களைப் பதிவேற்றுங்கள்.",
            continueStudent: "மாணவராகத் தொடர்க", continueParent: "பெற்றோராகத் தொடர்க", adminPortal: "நிர்வாகி போர்டல்",
            appSubtitle: "AI தொழில் வழிகாட்டி — Sree",
            welcome: role => `வரவேற்கிறோம், ${role}!`,
            welcomeBack: name => `மீண்டும் வரவேற்கிறோம், ${name}!`,
            welcomeIntro: "நுழைவுத் தேர்வுகளையும் தொழில் தேர்வுகளையும் எளிதாக்குங்கள்.",
            path1: "வழி 1: நுழைவுத் தேர்வு முடிவு செய்யப்பட்டது", path2: "வழி 2: தொழில் வழிகாட்டுதல்",
            examPrompt: "எந்த நுழைவுத் தேர்வை எழுத வேண்டும் என்று எனக்குத் தெரியும்",
            examDescription: "தேர்வைத் தேர்ந்தெடுத்து வீடியோ விளக்கத்தையும் AI உதவியையும் பெறுங்கள்.",
            selectTargetExamLabel: "இலக்கு நுழைவுத் தேர்வைத் தேர்ந்தெடுக்கவும்:",
            selectExamPlaceholder: "-- நுழைவுத் தேர்வைத் தேர்ந்தெடுக்கவும் --",
            proceedToVideoBtn: "வீடியோ விளக்கத்திற்குச் செல்லவும்",
            guidancePrompt: "சரியான நுழைவுத் தேர்வு மற்றும் தொழிலைத் தேர்ந்தெடுக்க உதவுங்கள்",
            guidanceDescription: "மதிப்பெண் பட்டியலைப் பதிவேற்றுங்கள் அல்லது மதிப்பெண்களை உள்ளிடுங்கள்.",
            uploadProfile: "1. மதிப்பெண் பட்டியலைப் பதிவேற்றவும் அல்லது சுயவிவரம் உள்ளிடவும்", recommendations: "2. AI நுழைவுத் தேர்வு பரிந்துரைகள்",
            assistant: "Sree", askAbout: "இதுபற்றி கேளுங்கள்", send: "அனுப்பு", listen: "கேளுங்கள்", you: "நீங்கள்",
            askSreeNav: "Sree AI-யிடம் கேளுங்கள் (டைப் / வாய்ஸ்)",
            landingAskTitle: "நுழைவுத் தேர்வுகள் பற்றி Sree AI-யிடம் கேளுங்கள்",
            landingAskSubtitle: "மைக்ரோஃபோன் தேவையில்லாமல் கீழே உங்கள் கேள்வியை நேரடியாக தட்டச்சு செய்யுங்கள் அல்லது பேச மைக்கை கிளிக் செய்யுங்கள்.",
            typePlaceholder: "உங்கள் கேள்வியை இங்கே தட்டச்சு செய்யவும்...",
            askSreeBtn: "கேளுங்கள்",
            noMicRequired: "மைக்ரோஃபோன் தேவையில்லை",
            typing: exam => `${exam || "தேர்வு"} அதிகாரப்பூர்வ விளக்கங்கள் தேடப்படுகின்றன...`,
            greeting: exam => `${exam} பற்றி மேலும் கேள்விகள் உள்ளதா? Sree-யிடம் தகுதி, இட ஒதுக்கீடு அல்லது தரவரிசை பற்றி கேளுங்கள்!`,
            languageName: "தமிழ்",
            liveNewsHeading: "நேரடி தேர்வு செய்திகள்",
            liveNewsSubheading: "வரவிருக்கும் 2027 நுழைவுத் தேர்வு சுற்றறிக்கைகள் & காலக்கெடு.",
            liveWireBadge: "நேரலை",
            tabFeed: "செய்திகள்",
            tabCalendar: "நாட்காட்டி",
            tabSync: "புதுப்பி",
            chipAll: "அனைத்தும்",
            urgentDeadlinesActive: count => `<strong>${count}</strong> அவசர காலக்கெடு செயல்பாட்டில்`,
            allUpdatesVerified: "அனைத்து அதிகாரப்பூர்வ புதுப்பிப்புகளும் சரிபார்க்கப்பட்டன",
            liveWireActiveCount: total => `நேரலை செயல்பாட்டில் (${total} புதுப்பிப்புகள்)`,
            officialPortal: "அதிகாரப்பூர்வ தளம்",
            forParents: "பெற்றோருக்கு:",
            parentAdvisoryAction: "பெற்றோர் கவனத்திற்குரிய செயல்பாடு:",
            daysLeft: days => `${days} நாட்கள் மீதமுள்ளன`,
            deadlineLabel: "காலக்கெடு: ",
            closesToday: "இன்று முடிவடைகிறது!",
            concluded: "முடிந்தது",
            urgentFlag: "அவசரம்",
            liveWireTag: "நேரலை",
            officialBroadcastTag: "அதிகாரப்பூர்வ அறிவிப்பு",
            noNewsFound: filter => `${filter} குறித்த அறிவிப்புகள் எதுவும் தற்போது இல்லை.`,
            noCalendarFound: "வரவிருக்கும் திட்டமிடப்பட்ட தேர்வு தேதிகள் இல்லை.",
            daysRemaining: days => `${days} நாட்கள் மீதம்`,
            dueToday: "இன்றே கடைசி!",
            portalShort: "தளம்",
            cat_Registration: "பதிவு",
            cat_ExamDate: "தேர்வு தேதி",
            cat_AdmitCard: "நுழைவுச் சீட்டு",
            cat_Results: "முடிவுகள்",
            cat_Counseling: "கலந்தாய்வு",
            cat_General: "பொதுவானவை"
        },
        "te-IN": {
            portalSubtitle: "12వ తరగతి తర్వాత AI కెరీర్ మార్గదర్శకం మరియు ప్రవేశ పరీక్ష సహాయకుడు",
            studentLogin: "విద్యార్థి లాగిన్", parentLogin: "తల్లిదండ్రుల లాగిన్", adminLogin: "అడ్మిన్ / ప్రోగ్రామర్",
            studentDescription: "ప్రవేశ పరీక్షలను అన్వేషించి AIతో కెరీర్ మార్గదర్శకం పొందండి.",
            parentDescription: "అర్హత మరియు కళాశాల ఫీజు వివరాలను చూడండి.",
            adminDescription: "అధికారిక ప్రవేశ పరీక్ష PDFలను అప్‌లోడ్ చేయండి.",
            continueStudent: "విద్యార్థిగా కొనసాగండి", continueParent: "తల్లిదండ్రిగా కొనసాగండి", adminPortal: "అడ్మిన్ పోర్టల్",
            appSubtitle: "AI కెరీర్ మార్గదర్శక సహాయకుడు — Sree",
            welcome: role => `స్వాగతం, ${role}!`,
            welcomeBack: name => `తిరిగి స్వాగతం, ${name}!`,
            welcomeIntro: "ప్రవేశ పరీక్షలు మరియు కెరీర్ ఎంపికలను సులభం చేసుకోండి.",
            path1: "మార్గం 1: ప్రవేశ పరీక్ష నిర్ణయించబడింది", path2: "మార్గం 2: కెరీర్ మార్గదర్శకం",
            examPrompt: "ఏ ప్రవేశ పరీక్ష రాయాలో నాకు తెలుసు",
            examDescription: "పరీక్షను ఎంచుకుని వీడియో వివరణ మరియు AI సహాయం పొందండి.",
            selectTargetExamLabel: "లక్ష్య ప్రవేశ పరీక్షను ఎంచుకోండి:",
            selectExamPlaceholder: "-- ప్రవేశ పరీక్షను ఎంచుకోండి --",
            proceedToVideoBtn: "వీడియో వివరణకు వెళ్లండి",
            guidancePrompt: "సరైన ప్రవేశ పరీక్ష మరియు కెరీర్‌ను ఎంచుకోవడానికి సహాయం చేయండి",
            guidanceDescription: "మీ మార్కుల పట్టికను అప్‌లోడ్ చేయండి లేదా మార్కులను నమోదు చేయండి.",
            uploadProfile: "1. మార్కుల పట్టికను అప్‌లోడ్ చేయండి లేదా ప్రొఫైల్ నమోదు చేయండి", recommendations: "2. AI ప్రవేశ పరీక్ష సిఫార్సులు",
            assistant: "Sree", askAbout: "దీని గురించి ప్రశ్నలు అడగండి", send: "పంపండి", listen: "వినండి", you: "మీరు",
            askSreeNav: "Sree AIని అడగండి (టైప్ / వాయిస్)",
            landingAskTitle: "ప్రవేశ పరీక్షల గురించి Sree AIని అడగండి",
            landingAskSubtitle: "మైక్రోఫోన్ అవసరం లేకుండా నేరుగా కింద మీ ప్రశ్నను టైప్ చేయండి లేదా మాట్లాడటానికి మైక్ క్లిక్ చేయండి.",
            typePlaceholder: "మీ ప్రశ్నను ఇక్కడ టైప్ చేయండి...",
            askSreeBtn: "అడగండి",
            noMicRequired: "మైక్రోఫోన్ అవసరం లేదు",
            typing: exam => `${exam || "పరీక్ష"} అధికారిక బ్రోచర్లను వెతుకుతున్నాము...`,
            greeting: exam => `${exam} గురించి మరిన్ని ప్రశ్నలు ఉన్నాయా? Sreeని అర్హత, సీట్ల కేటాయింపు లేదా ర్యాంక్ గురించి అడగండి!`,
            languageName: "తెలుగు",
            liveNewsHeading: "లైవ్ పరీక్ష వార్తలు",
            liveNewsSubheading: "రాబోయే 2027 ప్రవేశ పరీక్షల సర్క్యులర్లు మరియు గడువులు.",
            liveWireBadge: "లైవ్ అప్‌డేట్",
            tabFeed: "వార్తలు",
            tabCalendar: "క్యాలెండర్",
            tabSync: "రిఫ్రెష్",
            chipAll: "అన్నీ",
            urgentDeadlinesActive: count => `<strong>${count}</strong> అత్యవసర గడువులు చురుకుగా ఉన్నాయి`,
            allUpdatesVerified: "అన్ని అధికారిక నవీకరణలు ధృవీకరించబడ్డాయి",
            liveWireActiveCount: total => `లైవ్ వైర్ యాక్టివ్ (${total} అప్‌డేట్లు)`,
            officialPortal: "అధికారిక పోర్టల్",
            forParents: "తల్లిదండ్రులకు:",
            parentAdvisoryAction: "తల్లిదండ్రుల మార్గదర్శక చర్య:",
            daysLeft: days => `${days} రోజులు మిగిలి ఉన్నాయి`,
            deadlineLabel: "గడువు: ",
            closesToday: "ఈరోజే ముగుస్తుంది!",
            concluded: "పూర్తయింది",
            urgentFlag: "అత్యవసరం",
            liveWireTag: "లైవ్ వైర్",
            officialBroadcastTag: "అధికారిక ప్రకటన",
            noNewsFound: filter => `${filter} కోసం ప్రస్తుతం ఎటువంటి ప్రకటనలు లేవు.`,
            noCalendarFound: "షెడ్యూల్ చేయబడిన రాబోయే పరీక్ష తేదీలు లేవు.",
            daysRemaining: days => `${days} రోజులు మిగిలి ఉన్నాయి`,
            dueToday: "ఈరోజే గడువు!",
            portalShort: "పోర్టల్",
            cat_Registration: "రిజిస్ట్రేషన్",
            cat_ExamDate: "పరీక్ష తేదీ",
            cat_AdmitCard: "హాల్ టికెట్",
            cat_Results: "ఫలితాలు",
            cat_Counseling: "కౌన్సెలింగ్",
            cat_General: "సాధారణ"
        }
    };

    function t(key, ...args) {
        const value = (UI_TRANSLATIONS[currentLanguage] || UI_TRANSLATIONS["en-IN"])[key];
        return typeof value === "function" ? value(...args) : (value || key);
    }

    function applyLanguage() {
        updateLanguageTypography(currentLanguage);
        const selectors = {
            ".portal-subtitle": "portalSubtitle", ".app-subtitle": "appSubtitle", ".hero-welcome p": "welcomeIntro",
            "#loginScreen .role-card:nth-child(1) h3": "studentLogin", "#loginScreen .role-card:nth-child(2) h3": "parentLogin", "#loginScreen .role-card:nth-child(3) h3": "adminLogin",
            "#loginScreen .role-card:nth-child(1) p": "studentDescription", "#loginScreen .role-card:nth-child(2) p": "parentDescription", "#loginScreen .role-card:nth-child(3) p": "adminDescription",
            "#loginScreen .role-card:nth-child(1) button": "continueStudent", "#loginScreen .role-card:nth-child(2) button": "continueParent", "#loginScreen .role-card:nth-child(3) button": "adminPortal",
            ".landing-main-col .card-gradient-primary .section-badge": "path1",
            ".landing-main-col .card-gradient-secondary .section-badge": "path2",
            ".landing-main-col .card-gradient-primary h3": "examPrompt",
            ".landing-main-col .card-gradient-primary .section-header-box p": "examDescription",
            ".landing-main-col .card-gradient-secondary h3": "guidancePrompt",
            ".landing-main-col .card-gradient-secondary .section-header-box p": "guidanceDescription",
            "#goToExamBtn span": "proceedToVideoBtn",
            ".input-card h4": "uploadProfile",
            ".output-card h4": "recommendations",
            ".send-btn span": "send",
            "#navAskSreeLabel": "askSreeNav",
            "#landingAskSreeTitle": "landingAskTitle",
            "#landingAskSreeSubtitle": "landingAskSubtitle",
            "#landingSendBtn span": "askSreeBtn",
            "#captionNoMicLabel": "noMicRequired"
        };
        Object.entries(selectors).forEach(([selector, key]) => {
            const element = document.querySelector(selector);
            if (element) element.textContent = t(key);
        });
        const landingInput = document.getElementById("landingQueryInput");
        if (landingInput) landingInput.placeholder = t("typePlaceholder");
        const examDropdownLabel = document.querySelector('.dropdown-selection-box label[for="examDropdown"]');
        if (examDropdownLabel) {
            examDropdownLabel.innerHTML = `<i class="fa-solid fa-list-check"></i> ${escapeHtmlText(t("selectTargetExamLabel"))}`;
        }
        const examDefaultOpt = document.querySelector('#examDropdown option[value=""]');
        if (examDefaultOpt) examDefaultOpt.textContent = t("selectExamPlaceholder");
        const sreeInput = document.getElementById("sreeTypedInput");
        if (sreeInput) sreeInput.placeholder = t("typePlaceholder");
        updateWelcomeHeading();
        if (currentLangLabel) currentLangLabel.textContent = t("languageName");
        document.documentElement.lang = currentLanguage;

        // Localize Live Exam News & Calendar Header and Controls
        const newsHeading = document.getElementById("newsMainHeadingText");
        if (newsHeading) newsHeading.textContent = t("liveNewsHeading");
        const newsSubheading = document.getElementById("newsMainSubheadingText");
        if (newsSubheading) newsSubheading.textContent = t("liveNewsSubheading");
        const liveStatusPill = document.getElementById("liveStatusPillText");
        if (liveStatusPill) liveStatusPill.textContent = t("liveWireBadge");
        const tabNewsFeedSpan = document.getElementById("tabNewsFeedText");
        if (tabNewsFeedSpan) tabNewsFeedSpan.textContent = t("tabFeed");
        const tabExamCalendarSpan = document.getElementById("tabExamCalendarText");
        if (tabExamCalendarSpan) tabExamCalendarSpan.textContent = t("tabCalendar");
        const tabSyncSpan = document.getElementById("tabSyncText");
        if (tabSyncSpan) tabSyncSpan.textContent = t("tabSync");
        const chipAllSpan = document.getElementById("chipAllText");
        if (chipAllSpan) chipAllSpan.textContent = t("chipAll");

        applyProfileLanguage();
        applySreeOverlayLanguage();
    }

    const SREE_UI_TRANSLATIONS = {
        "en-IN": {
            modalTitle: "Sree AI Career Assistant",
            modalSubtitle: "Official Entrance & Career Guidance Assistant",
            tabType: "Type Query (No Mic Needed)",
            tabVoice: 'Voice Assistant ("Hey Sree")',
            typeBanner: "Type any question below. No microphone or audio permissions required.",
            micNotWorking: "Microphone not working?",
            switchToType: "Switch to Type Query Mode",
            placeholderHint: 'Ask Sree anything about entrance exams (JEE, KEAM, NEET, CUET), eligibility, seat allocation, or rank formulas. Say <strong>"Hey Sree"</strong> or type below:',
            sendQuery: "Send Query",
            muteMic: "Mute Mic",
            unmuteMic: "Unmute Mic",
            clearChat: "Clear Chat",
            listeningHeySree: 'Listening for <strong>"Hey Sree"</strong>... 🎙️',
            listeningNewQuestion: "Listening for your new question... Speak now! 🎙️",
            readyStatus: 'Sree AI Ready. Say <strong>"Hey Sree"</strong> or type below! 💬',
            mutedStatus: "Microphone muted. You can still type queries below! 💬",
            widgetTitle: "Ask Sree AI"
        },
        "hi-IN": {
            modalTitle: "Sree AI करियर सहायक",
            modalSubtitle: "आधिकारिक प्रवेश और करियर मार्गदर्शन सहायक",
            tabType: "प्रश्न टाइप करें (माइक की आवश्यकता नहीं)",
            tabVoice: 'वॉयस सहायक ("Hey Sree")',
            typeBanner: "नीचे कोई भी प्रश्न टाइप करें। माइक्रोफ़ोन या ऑडियो अनुमति आवश्यक नहीं है।",
            micNotWorking: "माइक्रोफ़ोन काम नहीं कर रहा?",
            switchToType: "टाइप मोड पर जाएँ",
            placeholderHint: 'Sree से प्रवेश परीक्षाओं (JEE, KEAM, NEET, CUET), पात्रता, सीट आवंटन या रैंक फॉर्मूले के बारे में कुछ भी पूछें। <strong>"Hey Sree"</strong> बोलें या नीचे टाइप करें:',
            sendQuery: "प्रश्न भेजें",
            muteMic: "माइक बंद करें",
            unmuteMic: "माइक चालू करें",
            clearChat: "चैट साफ़ करें",
            listeningHeySree: '<strong>"Hey Sree"</strong> सुन रहा है... 🎙️',
            listeningNewQuestion: "आपके नए प्रश्न को सुन रहा है... अब बोलें! 🎙️",
            readyStatus: 'Sree AI तैयार है। <strong>"Hey Sree"</strong> बोलें या नीचे टाइप करें! 💬',
            mutedStatus: "माइक बंद है। आप नीचे अपना प्रश्न टाइप कर सकते हैं! 💬",
            widgetTitle: "Sree AI से पूछें"
        },
        "ml-IN": {
            modalTitle: "Sree AI കരിയർ സഹായി",
            modalSubtitle: "ഔദ്യോഗിക പ്രവേശന-കരിയർ മാർഗ്ഗനിർദ്ദേശ സഹായി",
            tabType: "ചോദ്യം ടൈപ്പ് ചെയ്യുക (മൈക്ക് വേണ്ട)",
            tabVoice: 'വോയ്‌സ് സഹായി ("Hey Sree")',
            typeBanner: "താഴെ ഏത് ചോദ്യവും ടൈപ്പ് ചെയ്യാം. മൈക്രോഫോൺ അനുമതി ആവശ്യമില്ല.",
            micNotWorking: "മൈക്രോഫോൺ പ്രവർത്തിക്കുന്നില്ലേ?",
            switchToType: "ടൈപ്പ് മോഡിലേക്ക് മാറുക",
            placeholderHint: 'പ്രവേശന പരീക്ഷകൾ (JEE, KEAM, NEET, CUET), യോഗ്യത, സീറ്റ് അലോട്ട്മെന്റ്, റാങ്ക് ഫോർമുലകൾ എന്നിവയെക്കുറിച്ച് Sree-യോട് ചോദിക്കാം. <strong>"Hey Sree"</strong> എന്ന് പറയുക അല്ലെങ്കിൽ താഴെ ടൈപ്പ് ചെയ്യുക:',
            sendQuery: "ചോദ്യം അയയ്ക്കുക",
            muteMic: "മൈക്ക് നിർത്തുക",
            unmuteMic: "മൈക്ക് ഓണാക്കുക",
            clearChat: "ചാറ്റ് മായ്ക്കുക",
            listeningHeySree: '<strong>"Hey Sree"</strong> കേൾക്കുന്നു... 🎙️',
            listeningNewQuestion: "നിങ്ങളുടെ പുതിയ ചോദ്യം കേൾക്കുന്നു... ഇപ്പോൾ സംസാരിക്കാം! 🎙️",
            readyStatus: 'Sree AI തയ്യാർ. <strong>"Hey Sree"</strong> പറയുക അല്ലെങ്കിൽ താഴെ ടൈപ്പ് ചെയ്യുക! 💬',
            mutedStatus: "മൈക്ക് മ്യൂട്ട് ചെയ്തിരിക്കുന്നു. നിങ്ങൾക്ക് താഴെ ടൈപ്പ് ചെയ്യാം! 💬",
            widgetTitle: "Sree AI-യോട് ചോദിക്കുക"
        },
        "ta-IN": {
            modalTitle: "Sree AI தொழில் வழிகாட்டி",
            modalSubtitle: "அதிகாரப்பூர்வ நுழைவு மற்றும் தொழில் வழிகாட்டுதல் உதவியாளர்",
            tabType: "கேள்வியைத் தட்டச்சு செய்க (மைக் தேவையில்லை)",
            tabVoice: 'குரல் உதவியாளர் ("Hey Sree")',
            typeBanner: "கீழே எந்தக் கேள்வியையும் தட்டச்சு செய்யலாம். மைக்ரோஃபோன் அனுமதி தேவையில்லை.",
            micNotWorking: "மைக்ரோஃபோன் வேலை செய்யவில்லையா?",
            switchToType: "தட்டச்சு முறைக்கு மாறு",
            placeholderHint: 'நுழைவுத் தேர்வுகள் (JEE, KEAM, NEET, CUET), தகுதி, இட ஒதுக்கீடு அல்லது தரவரிசை சூத்திரங்கள் பற்றி Sree-யிடம் கேளுங்கள். <strong>"Hey Sree"</strong> என்று சொல்லவும் அல்லது கீழே தட்டச்சு செய்யவும்:',
            sendQuery: "கேள்வி அனுப்பு",
            muteMic: "மைக்கை நிறுத்து",
            unmuteMic: "மைக்கை இயக்கு",
            clearChat: "அரட்டையை அழி",
            listeningHeySree: '<strong>"Hey Sree"</strong>-ஐக் கேட்கிறது... 🎙️',
            listeningNewQuestion: "உங்கள் புதிய கேள்வியைக் கேட்கிறது... இப்போது பேசுங்கள்! 🎙️",
            readyStatus: 'Sree AI தயார். <strong>"Hey Sree"</strong> சொல்லவும் அல்லது கீழே தட்டச்சு செய்யவும்! 💬',
            mutedStatus: "மைக்ரோஃபோன் நிறுத்தப்பட்டுள்ளது. கீழே தட்டச்சு செய்யலாம்! 💬",
            widgetTitle: "Sree AI-யிடம் கேளுங்கள்"
        },
        "te-IN": {
            modalTitle: "Sree AI కెరీర్ సహాయకుడు",
            modalSubtitle: "అధికారిక ప్రవేశ మరియు కెరీర్ మార్గదర్శక సహాయకుడు",
            tabType: "ప్రశ్న టైప్ చేయండి (మైక్ అవసరం లేదు)",
            tabVoice: 'వాయిస్ సహాయకుడు ("Hey Sree")',
            typeBanner: "కింద ఏ ప్రశ్నైనా టైప్ చేయండి. మైక్రోఫోన్ అనుమతి అవసరం లేదు.",
            micNotWorking: "మైక్రోఫోన్ పనిచేయడం లేదా?",
            switchToType: "టైప్ మోడ్‌కు మారండి",
            placeholderHint: 'ప్రవేశ పరీక్షలు (JEE, KEAM, NEET, CUET), అర్హత, సీట్ల కేటాయింపు లేదా ర్యాంక్ ఫార్ములాల గురించి Sreeని అడగండి. <strong>"Hey Sree"</strong> అని చెప్పండి లేదా కింద టైప్ చేయండి:',
            sendQuery: "ప్రశ్న పంపండి",
            muteMic: "మైక్ మ్యూట్ చేయండి",
            unmuteMic: "మైక్ ఆన్ చేయండి",
            clearChat: "చాట్ క్లియర్ చేయండి",
            listeningHeySree: '<strong>"Hey Sree"</strong> కోసం వింటోంది... 🎙️',
            listeningNewQuestion: "మీ కొత్త ప్రశ్న కోసం వింటోంది... ఇప్పుడు మాట్లాడండి! 🎙️",
            readyStatus: 'Sree AI సిద్ధంగా ఉంది. <strong>"Hey Sree"</strong> చెప్పండి లేదా కింద టైప్ చేయండి! 💬',
            mutedStatus: "మైక్రోఫోన్ మ్యూట్ చేయబడింది. మీరు కింద టైప్ చేయవచ్చు! 💬",
            widgetTitle: "Sree AIని అడగండి"
        }
    };

    function getSreeT() {
        return SREE_UI_TRANSLATIONS[currentLanguage] || SREE_UI_TRANSLATIONS["en-IN"];
    }

    function applySreeOverlayLanguage() {
        const st = getSreeT();
        const titleEl = document.querySelector(".sree-modal-title");
        if (titleEl) titleEl.textContent = st.modalTitle;
        const subEl = document.querySelector(".sree-modal-subtitle");
        if (subEl) subEl.textContent = st.modalSubtitle;
        const tabTypeSpan = document.querySelector("#tabSreeType span");
        if (tabTypeSpan) tabTypeSpan.textContent = st.tabType;
        const tabVoiceSpan = document.querySelector("#tabSreeVoice span");
        if (tabVoiceSpan) tabVoiceSpan.textContent = st.tabVoice;
        const typeBannerSpan = document.querySelector("#sreeTypeModeBanner span");
        if (typeBannerSpan) typeBannerSpan.textContent = st.typeBanner;
        const hintLabel = document.querySelector(".voice-hint-row span");
        if (hintLabel) hintLabel.textContent = st.micNotWorking;
        const switchBtn = document.getElementById("sreeSwitchToTypeBtn");
        if (switchBtn) switchBtn.innerHTML = `<i class="fa-solid fa-keyboard"></i> ${escapeHtmlText(st.switchToType)}`;
        const sendSpan = document.querySelector("#sreeTypedSendBtn span");
        if (sendSpan) sendSpan.textContent = st.sendQuery;
        const clearBtn = document.getElementById("sreeClearChatBtn");
        if (clearBtn) clearBtn.innerHTML = `<i class="fa-solid fa-rotate-left"></i> ${escapeHtmlText(st.clearChat)}`;
        const widgetTitle = document.querySelector(".sree-widget-title");
        if (widgetTitle) widgetTitle.textContent = st.widgetTitle;

        const muteLabel = document.getElementById("sreeMuteBtnLabel");
        if (muteLabel) {
            muteLabel.textContent = (typeof isWakeWordMode !== "undefined" && isWakeWordMode) ? st.muteMic : st.unmuteMic;
        }
        const placeholderP = document.querySelector("#sreeOverlayTranscript .sree-placeholder-hint p");
        if (placeholderP) {
            placeholderP.innerHTML = `<i class="fa-solid fa-circle-info"></i> ${st.placeholderHint}`;
        }
        const overlayStatus = document.getElementById("sreeOverlayStatus");
        if (overlayStatus) {
            if (typeof isSreeListeningForQuery !== "undefined" && isSreeListeningForQuery) {
                overlayStatus.innerHTML = st.listeningNewQuestion;
            } else if (typeof isWakeWordMode !== "undefined" && isWakeWordMode) {
                overlayStatus.innerHTML = st.listeningHeySree;
            } else {
                overlayStatus.innerHTML = st.readyStatus;
            }
        }
    }

    const PROFILE_TRANSLATIONS = {
        "en-IN": {
            back: "Back",
            pageTitle: "My Profile & Uploaded Documents",
            pageSubtitle: "View your account details, update credentials, review uploaded marksheets, or delete your profile.",
            guestTitle: "You are browsing in Guest Mode",
            guestDesc: "Guest sessions do not save profile details, passwords, or uploaded marksheets. Create a free Student or Parent account (or log in) to manage your profile and keep your uploaded document records.",
            guestLoginBtn: "Log In / Create Profile",
            detailsTitle: "Profile Details",
            detailsDesc: "Update your full name, username, connected email ID, or academic stream.",
            fullName: "Full Name",
            username: "Username",
            usernameHint: "3–30 chars (letters, numbers, . _ -)",
            email: "Email ID",
            stream: "Academic Stream",
            saveBtn: "Save Profile Changes",
            pwdTitle: "Change Password",
            pwdDesc: "Verify your current password to set a new password (minimum 6 characters).",
            curPwd: "Current Password",
            newPwd: "New Password",
            confirmPwd: "Confirm New Password",
            updatePwdBtn: "Update Password",
            docsTitle: "My Uploaded Documents",
            docsDesc: "Marksheets and academic entries linked to your profile so Sree AI remembers your marks.",
            privacyLabel: "Privacy Guarantee:",
            privacyText: "Only extracted marks & text are stored in your profile. Raw uploaded marksheet files are deleted immediately after processing.",
            kbTitle: "Knowledge Base Brochures",
            kbDesc: "Official entrance brochures currently indexed for Sree AI.",
            kbManage: "Manage Index",
            delTitle: "Delete Profile Permanently",
            delDesc: "This action cannot be undone. Your account, login credentials, saved chat topics, conversation history, preferences, and extracted marksheet records will be permanently erased.",
            delPwdLabel: "Confirm Current Password",
            delConfirm: "I understand that deleting my profile is permanent and all my saved data will be lost.",
            delBtn: "Delete Profile Permanently",
            emptyDocsTitle: "No marksheets or academic documents uploaded yet.",
            emptyDocsDesc: "Upload a marksheet in Path 2 on the Welcome page and its extracted marks & text will appear here automatically."
        },
        "hi-IN": {
            back: "वापस",
            pageTitle: "मेरी प्रोफ़ाइल और अपलोड किए गए दस्तावेज़",
            pageSubtitle: "अपने खाते का विवरण देखें, जानकारी बदलें, अपलोड की गई अंकतालिकाएँ देखें या प्रोफ़ाइल हटाएँ।",
            guestTitle: "आप अतिथि (Guest) मोड में हैं",
            guestDesc: "अतिथि मोड में प्रोफ़ाइल विवरण, पासवर्ड या अंकतालिकाएँ सहेजी नहीं जातीं। अपनी प्रोफ़ाइल प्रबंधित करने के लिए लॉग इन करें या नया खाता बनाएँ।",
            guestLoginBtn: "लॉग इन / प्रोफ़ाइल बनाएँ",
            detailsTitle: "प्रोफ़ाइल विवरण",
            detailsDesc: "अपना पूरा नाम, यूज़रनेम, ईमेल आईडी या शैक्षणिक स्ट्रीम अपडेट करें।",
            fullName: "पूरा नाम",
            username: "यूज़रनेम",
            usernameHint: "3–30 अक्षर (अक्षर, संख्या, . _ -)",
            email: "ईमेल आईडी",
            stream: "शैक्षणिक स्ट्रीम",
            saveBtn: "प्रोफ़ाइल बदलाव सहेजें",
            pwdTitle: "पासवर्ड बदलें",
            pwdDesc: "नया पासवर्ड (न्यूनतम 6 अक्षर) सेट करने के लिए वर्तमान पासवर्ड की पुष्टि करें।",
            curPwd: "वर्तमान पासवर्ड",
            newPwd: "नया पासवर्ड",
            confirmPwd: "नए पासवर्ड की पुष्टि करें",
            updatePwdBtn: "पासवर्ड अपडेट करें",
            docsTitle: "मेरे अपलोड किए गए दस्तावेज़",
            docsDesc: "आपकी प्रोफ़ाइल से जुड़ी अंकतालिकाएँ और शैक्षणिक विवरण ताकि Sree AI आपके अंक याद रखे।",
            privacyLabel: "गोपनीयता गारंटी:",
            privacyText: "आपकी प्रोफ़ाइल में केवल निकाले गए अंक और टेक्स्ट सहेजे जाते हैं। मूल अंकतालिका फ़ाइल तुरंत हटा दी जाती है।",
            kbTitle: "नॉलेज बेस ब्रोशर",
            kbDesc: "Sree AI के लिए अनुक्रमित आधिकारिक प्रवेश ब्रोशर।",
            kbManage: "इंडेक्स प्रबंधित करें",
            delTitle: "प्रोफ़ाइल स्थायी रूप से हटाएँ",
            delDesc: "यह कार्य पूर्ववत नहीं किया जा सकता। आपका खाता, लॉग इन जानकारी, चैट इतिहास और सहेजे गए अंकतालिका रिकॉर्ड स्थायी रूप से हट जाएँगे।",
            delPwdLabel: "वर्तमान पासवर्ड की पुष्टि करें",
            delConfirm: "मैं समझता/समझती हूँ कि मेरी प्रोफ़ाइल स्थायी रूप से हटा दी जाएगी और सारा डेटा खो जाएगा।",
            delBtn: "प्रोफ़ाइल स्थायी रूप से हटाएँ",
            emptyDocsTitle: "अभी तक कोई अंकतालिका या दस्तावेज़ अपलोड नहीं किया गया है।",
            emptyDocsDesc: "होम पेज के मार्ग 2 में अंकतालिका अपलोड करें और उसके निकाले गए अंक यहाँ दिखेंगे।"
        },
        "ml-IN": {
            back: "തിരികെ",
            pageTitle: "എന്റെ പ്രൊഫൈലും അപ്‌ലോഡ് ചെയ്ത രേഖകളും",
            pageSubtitle: "നിങ്ങളുടെ അക്കൗണ്ട് വിവരങ്ങൾ കാണാനും മാറ്റാനും അപ്‌ലോഡ് ചെയ്ത മാർക്ക് ലിസ്റ്റുകൾ പരിശോധിക്കാനും പ്രൊഫൈൽ നീക്കം ചെയ്യാനും ഇവിടെ സാധിക്കും.",
            guestTitle: "നിങ്ങൾ ഗസ്റ്റ് (Guest) മോഡിലാണ്",
            guestDesc: "ഗസ്റ്റ് മോഡിൽ പ്രൊഫൈൽ വിവരങ്ങളോ പാസ്‌വേഡുകളോ മാർക്ക് ലിസ്റ്റുകളോ സേവ് ചെയ്യപ്പെടില്ല. നിങ്ങളുടെ രേഖകൾ സൂക്ഷിക്കാൻ ലോഗിൻ ചെയ്യുകയോ പുതിയ അക്കൗണ്ട് നിർമ്മിക്കുകയോ ചെയ്യുക.",
            guestLoginBtn: "ലോഗിൻ / പ്രൊഫൈൽ ഉണ്ടാക്കുക",
            detailsTitle: "പ്രൊഫൈൽ വിവരങ്ങൾ",
            detailsDesc: "നിങ്ങളുടെ പേര്, യൂസർനെയിം, ഇമെയിൽ ഐഡി, അക്കാദമിക് സ്ട്രീം എന്നിവ ഇവിടെ മാറ്റാം.",
            fullName: "പൂർണ്ണ നാമം",
            username: "യൂസർനെയിം",
            usernameHint: "3–30 അക്ഷരങ്ങൾ (അക്ഷരങ്ങൾ, അക്കങ്ങൾ, . _ -)",
            email: "ഇമെയിൽ ഐഡി",
            stream: "അക്കാദമിക് സ്ട്രീം",
            saveBtn: "മാറ്റങ്ങൾ സേവ് ചെയ്യുക",
            pwdTitle: "പാസ്‌വേഡ് മാറ്റുക",
            pwdDesc: "പുതിയ പാസ്‌വേഡ് (കുറഞ്ഞത് 6 അക്ഷരം) നൽകാൻ നിലവിലെ പാസ്‌വേഡ് സ്ഥിരീകരിക്കുക.",
            curPwd: "നിലവിലെ പാസ്‌വേഡ്",
            newPwd: "പുതിയ പാസ്‌വേഡ്",
            confirmPwd: "പുതിയ പാസ്‌വേഡ് സ്ഥിരീകരിക്കുക",
            updatePwdBtn: "പാസ്‌വേഡ് മാറ്റുക",
            docsTitle: "അപ്‌ലോഡ് ചെയ്ത രേഖകൾ",
            docsDesc: "Sree AI-യ്ക്ക് നിങ്ങളുടെ മാർക്കുകൾ ഓർമ്മിക്കാൻ പ്രൊഫൈലിൽ സൂക്ഷിച്ചിരിക്കുന്ന മാർക്ക് ലിസ്റ്റ് വിവരങ്ങൾ.",
            privacyLabel: "സ്വകാര്യതാ ഉറപ്പ്:",
            privacyText: "വേർതിരിച്ചെടുത്ത മാർക്കുകളും വിവരങ്ങളും മാത്രമേ സേവ് ചെയ്യൂ. യഥാർത്ഥ ഫയൽ ഉടൻ തന്നെ നീക്കം ചെയ്യപ്പെടും.",
            kbTitle: "നോളജ് ബേസ് ബ്രോഷറുകൾ",
            kbDesc: "Sree AI-യ്ക്കായി ചേർത്തിരിക്കുന്ന ഔദ്യോഗിക പ്രവേശന ബ്രോഷറുകൾ.",
            kbManage: "ഇൻഡക്സ് നിയന്ത്രിക്കുക",
            delTitle: "പ്രൊഫൈൽ സ്ഥിരമായി നീക്കം ചെയ്യുക",
            delDesc: "ഇത് തിരിച്ചെടുക്കാനാവില്ല. നിങ്ങളുടെ അക്കൗണ്ടും ചാറ്റ് ചരിത്രവും സേവ് ചെയ്ത മാർക്ക് ലിസ്റ്റ് വിവരങ്ങളും പൂർണ്ണമായി നീക്കം ചെയ്യപ്പെടും.",
            delPwdLabel: "നിലവിലെ പാസ്‌വേഡ് സ്ഥിരീകരിക്കുക",
            delConfirm: "പ്രൊഫൈൽ സ്ഥിരമായി നീക്കം ചെയ്യപ്പെടും എന്ന് ഞാൻ മനസ്സിലാക്കുന്നു.",
            delBtn: "പ്രൊഫൈൽ സ്ഥിരമായി നീക്കം ചെയ്യുക",
            emptyDocsTitle: "ഇതുവരെ മാർക്ക് ലിസ്റ്റുകളൊന്നും അപ്‌ലോഡ് ചെയ്തിട്ടില്ല.",
            emptyDocsDesc: "ഹോം പേജിലെ വഴി 2-ൽ മാർക്ക് ലിസ്റ്റ് അപ്‌ലോഡ് ചെയ്താൽ അതിലെ വിവരങ്ങൾ ഇവിടെ കാണാം."
        },
        "ta-IN": {
            back: "பின்னால்",
            pageTitle: "என் சுயவிவரம் மற்றும் பதிவேற்றிய ஆவணங்கள்",
            pageSubtitle: "உங்கள் கணக்கு விவரங்களைப் பார்க்கவும், புதுப்பிக்கவும், மதிப்பெண் பட்டியல்களைப் பார்க்கவும் அல்லது சுயவிவரத்தை நீக்கவும்.",
            guestTitle: "நீங்கள் விருந்தினர் (Guest) பயன்முறையில் உள்ளீர்கள்",
            guestDesc: "விருந்தினர் பயன்முறையில் சுயவிவர விவரங்கள், கடவுச்சொல் அல்லது மதிப்பெண் பட்டியல்கள் சேமிக்கப்படாது. உள்நுழையவும் அல்லது புதிய கணக்கை உருவாக்கவும்.",
            guestLoginBtn: "உள்நுழை / கணக்கு உருவாக்கு",
            detailsTitle: "சுயவிவர விவரங்கள்",
            detailsDesc: "உங்கள் முழு பெயர், பயனர்பெயர், மின்னஞ்சல் அல்லது கல்விப் பிரிவைப் புதுப்பிக்கவும்.",
            fullName: "முழு பெயர்",
            username: "பயனர்பெயர்",
            usernameHint: "3–30 எழுத்துகள் (எழுத்துகள், எண்கள், . _ -)",
            email: "மின்னஞ்சல் முகவரி",
            stream: "கல்விப் பிரிவு",
            saveBtn: "மாற்றங்களைச் சேமி",
            pwdTitle: "கடவுச்சொல்லை மாற்று",
            pwdDesc: "புதிய கடவுச்சொல் (குறைந்தது 6 எழுத்துகள்) அமைக்க தற்போதைய கடவுச்சொல்லை உறுதிப்படுத்தவும்.",
            curPwd: "தற்போதைய கடவுச்சொல்",
            newPwd: "புதிய கடவுச்சொல்",
            confirmPwd: "புதிய கடவுச்சொல்லை உறுதிப்படுத்து",
            updatePwdBtn: "கடவுச்சொல்லைப் புதுப்பி",
            docsTitle: "பதிவேற்றிய ஆவணங்கள்",
            docsDesc: "Sree AI உங்கள் மதிப்பெண்களை நினைவில் வைத்திருக்க இணைக்கப்பட்ட ஆவணங்கள்.",
            privacyLabel: "தனியுரிமை உத்தரவாதம்:",
            privacyText: "எடுக்கப்பட்ட மதிப்பெண்கள் மற்றும் உரை மட்டுமே சேமிக்கப்படும். மூல ஆவணக் கோப்பு உடனடியாக நீக்கப்படும்.",
            kbTitle: "அறிவுத் தளக் குறிப்பேடுகள்",
            kbDesc: "Sree AI-க்காக இணைக்கப்பட்ட அதிகாரப்பூர்வ நுழைவுக் குறிப்பேடுகள்.",
            kbManage: "இன்டெக்ஸ் நிர்வாகம்",
            delTitle: "சுயவிவரத்தை நிரந்தரமாக நீக்கு",
            delDesc: "இதை மீட்டெடுக்க முடியாது. உங்கள் கணக்கு, அரட்டை வரலாறு மற்றும் சேமித்த ஆவணங்கள் அனைத்தும் நிரந்தரமாக நீக்கப்படும்.",
            delPwdLabel: "தற்போதைய கடவுச்சொல்லை உறுதிப்படுத்து",
            delConfirm: "சுயவிவரத்தை நீக்குவது நிரந்தரமானது என்பதை நான் புரிந்துகொள்கிறேன்.",
            delBtn: "சுயவிவரத்தை நிரந்தரமாக நீக்கு",
            emptyDocsTitle: "இதுவரை மதிப்பெண் பட்டியல்கள் எதுவும் பதிவேற்றப்படவில்லை.",
            emptyDocsDesc: "முகப்புப் பக்கத்தின் வழி 2-இல் மதிப்பெண் பட்டியலைப் பதிவேற்றினால் அது இங்கே தோன்றும்."
        },
        "te-IN": {
            back: "వెనుకకు",
            pageTitle: "నా ప్రొఫైల్ & అప్‌లోడ్ చేసిన పత్రాలు",
            pageSubtitle: "మీ ఖాతా వివరాలను చూడండి, మార్చండి, అప్‌లోడ్ చేసిన మార్కుల పట్టికలను పరిశీలించండి లేదా ప్రొఫైల్‌ను తొలగించండి.",
            guestTitle: "మీరు అతిథి (Guest) మోడ్‌లో ఉన్నారు",
            guestDesc: "అతిథి మోడ్‌లో ప్రొఫైల్ వివరాలు, పాస్‌వర్డ్ లేదా మార్కుల పట్టికలు సేవ్ చేయబడవు. దయచేసి లాగిన్ చేయండి లేదా కొత్త ఖాతాను సృష్టించండి.",
            guestLoginBtn: "లాగిన్ / ప్రొఫైల్ సృష్టించు",
            detailsTitle: "ప్రొఫైల్ వివరాలు",
            detailsDesc: "మీ పూర్తి పేరు, యూజర్‌నేమ్, ఇమెయిల్ లేదా విద్యా స్ట్రీమ్‌ను అప్‌డేట్ చేయండి.",
            fullName: "పూర్తి పేరు",
            username: "యూజర్‌నేమ్",
            usernameHint: "3–30 అక్షరాలు (అక్షరాలు, సంఖ్యలు, . _ -)",
            email: "ఇమెయిల్ ఐడి",
            stream: "విద్యా స్ట్రీమ్",
            saveBtn: "మార్పులను సేవ్ చేయండి",
            pwdTitle: "పాస్‌వర్డ్ మార్చండి",
            pwdDesc: "కొత్త పాస్‌వర్డ్ (కనీసం 6 అక్షరాలు) సెట్ చేయడానికి ప్రస్తుత పాస్‌వర్డ్‌ను నిర్ధారించండి.",
            curPwd: "ప్రస్తుత పాస్‌వర్డ్",
            newPwd: "కొత్త పాస్‌వర్డ్",
            confirmPwd: "కొత్త పాస్‌వర్డ్‌ను నిర్ధారించండి",
            updatePwdBtn: "పాస్‌వర్డ్ అప్‌డేట్ చేయండి",
            docsTitle: "నా అప్‌లోడ్ చేసిన పత్రాలు",
            docsDesc: "Sree AI మీ మార్కులను గుర్తుంచుకోవడానికి ప్రొఫైల్‌కు లింక్ చేసిన పత్రాలు.",
            privacyLabel: "గోప్యతా హామీ:",
            privacyText: "సేకరించిన మార్కులు మరియు టెక్స్ట్ మాత్రమే సేవ్ చేయబడతాయి. అసలు ఫైల్ వెంటనే తొలగించబడుతుంది.",
            kbTitle: "నాలెడ్జ్ బేస్ బ్రోచర్లు",
            kbDesc: "Sree AI కోసం ఇండెక్స్ చేసిన అధికారిక ప్రవేశ బ్రోచర్లు.",
            kbManage: "ఇండెక్స్ నిర్వహించండి",
            delTitle: "ప్రొఫైల్‌ను శాశ్వతంగా తొలగించండి",
            delDesc: "దీనిని రద్దు చేయలేము. మీ ఖాతా, చాట్ చరిత్ర మరియు సేవ్ చేసిన మార్కుల రికార్డులు శాశ్వతంగా తొలగించబడతాయి.",
            delPwdLabel: "ప్రస్తుత పాస్‌వర్డ్‌ను నిర్ధారించండి",
            delConfirm: "నా ప్రొఫైల్ శాశ్వతంగా తొలగించబడుతుందని నేను అర్థం చేసుకున్నాను.",
            delBtn: "ప్రొఫైల్‌ను శాశ్వతంగా తొలగించండి",
            emptyDocsTitle: "ఇంకా మార్కుల పట్టికలు అప్‌లోడ్ చేయబడలేదు.",
            emptyDocsDesc: "హోమ్ పేజీలోని మార్గం 2లో మార్కుల పట్టికను అప్‌లోడ్ చేస్తే దాని వివరాలు ఇక్కడ కనిపిస్తాయి."
        }
    };

    function applyProfileLanguage() {
        const pt = PROFILE_TRANSLATIONS[currentLanguage] || PROFILE_TRANSLATIONS["en-IN"];
        const setWithIcon = (sel, iconClass, text) => {
            const el = document.querySelector(sel);
            if (el) el.innerHTML = `<i class="${iconClass}"></i> ${escapeHtmlText(text)}`;
        };
        const setText = (sel, text) => {
            const el = document.querySelector(sel);
            if (el) el.textContent = text;
        };

        setWithIcon("#backFromProfileBtn", "fa-solid fa-arrow-left", pt.back);
        setText("#profileScreen .courses-hero-title-wrap h2", pt.pageTitle);
        setText("#profileScreen .courses-hero-title-wrap p", pt.pageSubtitle);

        setText("#profileGuestNotice h3", pt.guestTitle);
        setText("#profileGuestNotice p", pt.guestDesc);
        setWithIcon("#profileGoToLoginBtn", "fa-solid fa-right-to-bracket", pt.guestLoginBtn);

        const cards = document.querySelectorAll("#profileAuthedContent .profile-col-stack:first-child .profile-section-card");
        if (cards[0]) {
            setWithIcon("#profileAuthedContent .profile-col-stack:first-child .profile-section-card:first-child .profile-card-head h3", "fa-solid fa-id-card", pt.detailsTitle);
            setText("#profileAuthedContent .profile-col-stack:first-child .profile-section-card:first-child .profile-card-head p", pt.detailsDesc);
        }
        if (cards[1]) {
            setWithIcon("#profileAuthedContent .profile-col-stack:first-child .profile-section-card:nth-child(2) .profile-card-head h3", "fa-solid fa-key", pt.pwdTitle);
            setText("#profileAuthedContent .profile-col-stack:first-child .profile-section-card:nth-child(2) .profile-card-head p", pt.pwdDesc);
        }

        setWithIcon('label[for="profileEditFullName"]', "fa-solid fa-user", pt.fullName);
        setWithIcon('label[for="profileEditUsername"]', "fa-solid fa-at", pt.username);
        setText(".profile-field-hint", pt.usernameHint);
        setWithIcon('label[for="profileEditEmail"]', "fa-solid fa-envelope", pt.email);
        setWithIcon('label[for="profileEditStream"]', "fa-solid fa-graduation-cap", pt.stream);
        setWithIcon("#saveProfileAccountBtn", "fa-solid fa-floppy-disk", pt.saveBtn);

        setWithIcon('label[for="profileCurrentPassword"]', "fa-solid fa-lock", pt.curPwd);
        setWithIcon('label[for="profileNewPassword"]', "fa-solid fa-shield-halved", pt.newPwd);
        setWithIcon('label[for="profileConfirmPassword"]', "fa-solid fa-check-double", pt.confirmPwd);
        setWithIcon("#saveProfilePasswordBtn", "fa-solid fa-rotate", pt.updatePwdBtn);

        setWithIcon("#profileAuthedContent .profile-col-stack:nth-child(2) .profile-section-card:first-child .profile-card-head h3", "fa-solid fa-folder-open", pt.docsTitle);
        setText("#profileAuthedContent .profile-col-stack:nth-child(2) .profile-section-card:first-child .profile-card-head p", pt.docsDesc);
        const privSpan = document.querySelector(".profile-privacy-note span");
        if (privSpan) privSpan.innerHTML = `<strong>${escapeHtmlText(pt.privacyLabel)}</strong> ${escapeHtmlText(pt.privacyText)}`;

        setWithIcon("#profileTeamKbSection .profile-card-head h3", "fa-solid fa-database", pt.kbTitle);
        setText("#profileTeamKbSection .profile-card-head p", pt.kbDesc);
        const kbBtn = document.getElementById("profileOpenVectorDbBtn");
        if (kbBtn) kbBtn.innerHTML = `${escapeHtmlText(pt.kbManage)} <i class="fa-solid fa-arrow-right"></i>`;

        setWithIcon(".profile-danger-card .profile-card-head h3", "fa-solid fa-triangle-exclamation", pt.delTitle);
        setText(".profile-danger-card .profile-card-head p", pt.delDesc);
        setWithIcon('label[for="deleteAccountPassword"]', "fa-solid fa-lock", pt.delPwdLabel);
        setText(".profile-danger-check span", pt.delConfirm);
        setWithIcon("#deleteAccountSubmitBtn", "fa-solid fa-trash-can", pt.delBtn);

        // Also translate empty documents box if currently visible
        const emptyDocsP = document.querySelector("#profileDocumentsList .profile-empty-docs p");
        const emptyDocsSmall = document.querySelector("#profileDocumentsList .profile-empty-docs small");
        if (emptyDocsP) emptyDocsP.textContent = pt.emptyDocsTitle;
        if (emptyDocsSmall) emptyDocsSmall.textContent = pt.emptyDocsDesc;
    }

    // Exam Summaries Catalog for Briefings
    const EXAM_SUMMARIES = {
        "JEE Main": {
            stream: "Engineering (PCM)",
            title: "JEE Main / Advanced Entrance Roadmap",
            videoUrl: "/static/videos/jee_main_briefing.mp4",
            summaryHtml: `
                <p><strong>Conducting Body:</strong> National Testing Agency (NTA)</p>
                <p><strong>Eligibility:</strong> Pass Class 12 with Physics, Chemistry, and Mathematics (PCM). 75% aggregate marks required for NITs/IIITs (65% for SC/ST).</p>
                <p><strong>Exam Pattern:</strong> Computer Based Test (CBT) covering Physics, Chemistry, Math. 300 total marks.</p>
                <p><strong>Top Career Streams:</strong> Computer Science & AI, Data Science, ECE, Electrical, Mechanical Engineering.</p>
            `
        },
        "NEET-UG": {
            stream: "Medical (PCB)",
            title: "NEET-UG Medical Admissions Guide",
            videoUrl: "/static/videos/neet_ug_briefing.mp4",
            summaryHtml: `
                <p><strong>Conducting Body:</strong> National Testing Agency (NTA) for NMC</p>
                <p><strong>Eligibility:</strong> Minimum 50% aggregate in Physics, Chemistry, Biology (PCB) in Class 12. Must be 17 years old by Dec 31st. No upper age limit.</p>
                <p><strong>Exam Pattern:</strong> 720 Marks (Pen & Paper OMR). Biology (360 Marks), Physics (180 Marks), Chemistry (180 Marks).</p>
                <p><strong>Top Courses:</strong> MBBS, BDS, BAMS, BHMS, B.Sc Nursing, B.Pharm, Physiotherapy (BPT).</p>
            `
        },
        "CUET-UG": {
            stream: "Central Universities (All Streams)",
            title: "CUET-UG Central Universities Masterclass",
            videoUrl: "/static/videos/cuet_ug_briefing.mp4",
            summaryHtml: `
                <p><strong>Conducting Body:</strong> National Testing Agency (NTA)</p>
                <p><strong>Eligibility:</strong> Class 12 passed in any stream (Science, Commerce, Arts).</p>
                <p><strong>Sections:</strong> Section I (Languages), Section II (Domain Subjects), Section III (General Test).</p>
                <p><strong>Target Colleges:</strong> Delhi University (DU), BHU, JNU, Jamia Millia, Central Universities.</p>
            `
        },
        "KEAM": {
            stream: "State Engineering & Pharmacy",
            title: "KEAM Kerala State Engineering Guidance",
            videoUrl: "/static/videos/keam_briefing.mp4",
            summaryHtml: `
                <p><strong>Conducting Body:</strong> Commissioner for Entrance Examinations (CEE Kerala)</p>
                <p><strong>Rank Formula:</strong> 50:50 equal weightage between KEAM Entrance score and Class 12 PCM Board marks.</p>
                <p><strong>Process:</strong> Centralized Allotment Process (CAP) option registration for Govt & Self-financing colleges across Kerala.</p>
            `
        },
        "CLAT": {
            stream: "Integrated Law (BA LLB / BBA LLB)",
            title: "CLAT National Law Universities Roadmap",
            videoUrl: "/static/videos/clat_briefing.mp4",
            summaryHtml: `
                <p><strong>Conducting Body:</strong> Consortium of National Law Universities (NLUs)</p>
                <p><strong>Eligibility:</strong> Class 12 passed with min 45% aggregate in any stream.</p>
                <p><strong>Exam Pattern:</strong> Reading Comprehension, Legal Reasoning, Logical Reasoning, GK & Quantitative Techniques.</p>
            `
        },
        "NATA / NIFT": {
            stream: "Architecture & Design",
            title: "NATA Architecture & NIFT Design Entrance Guide",
            videoUrl: "/static/videos/nata_nift_briefing.mp4",
            summaryHtml: `
                <p><strong>NATA:</strong> National Aptitude Test in Architecture (Council of Architecture) for B.Arch admissions.</p>
                <p><strong>NIFT:</strong> National Institute of Fashion Technology Entrance for B.Des & B.FTech.</p>
                <p><strong>Eligibility:</strong> Class 12 PCM / Mathematics required for Architecture; Any stream for B.Des.</p>
            `
        },
        "JEE Advanced": {
            stream: "Engineering (IITs)",
            title: "JEE Advanced IIT Admissions Roadmap",
            videoUrl: "/static/videos/jee_advanced_briefing.mp4",
            summaryHtml: `
                <p><strong>Conducting Body:</strong> Rotational IITs (under JAB)</p>
                <p><strong>Eligibility:</strong> Rank among top 2,50,000 qualifiers in JEE Main Paper 1. Max 2 attempts in 2 consecutive years.</p>
                <p><strong>Exam Pattern:</strong> Two compulsory 3-hour CBT papers (PCM) for admission to all 23 IITs.</p>
                <p><strong>Counselling:</strong> JoSAA (Joint Seat Allocation Authority).</p>
            `
        },
        "BITSAT": {
            stream: "Engineering & Pharmacy (BITS)",
            title: "BITSAT Entrance & Merit Admissions Guide",
            videoUrl: "/static/videos/bitsat_briefing.mp4",
            summaryHtml: `
                <p><strong>Conducting Body:</strong> BITS Pilani (Pilani, Goa & Hyderabad campuses)</p>
                <p><strong>Eligibility:</strong> Min 75% aggregate in Class 12 PCM/PCB (at least 60% in each subject). Pure merit (no reservation).</p>
                <p><strong>Exam Pattern:</strong> 130 online MCQs (Physics, Chemistry, Maths/Bio, English & Logical Reasoning) + 12 bonus questions.</p>
            `
        },
        "VITEEE": {
            stream: "Private Engineering (VIT)",
            title: "VITEEE Entrance Briefing",
            videoUrl: "/static/videos/jee_main_briefing.mp4",
            summaryHtml: `
                <p><strong>Conducting Body:</strong> Vellore Institute of Technology (Vellore, Chennai, AP, Bhopal)</p>
                <p><strong>Exam Pattern:</strong> 125 MCQs (2.5 hours) covering Maths/Bio, Physics, Chemistry, Aptitude & English. No negative marking.</p>
                <p><strong>Admissions:</strong> Rank-based fee slabs (Categories 1 to 5).</p>
            `
        },
        "SRMJEEE": {
            stream: "Private Engineering (SRM)",
            title: "SRMJEEE Entrance Briefing",
            videoUrl: "/static/videos/jee_main_briefing.mp4",
            summaryHtml: `
                <p><strong>Conducting Body:</strong> SRM Institute of Science & Technology</p>
                <p><strong>Exam Pattern:</strong> Multi-phase online exam (125–130 MCQs). No negative marking.</p>
                <p><strong>Campuses:</strong> Kattankulathur, Ramapuram, NCR, Amaravati & more.</p>
            `
        },
        "MET": {
            stream: "Private Engineering (Manipal)",
            title: "MET Manipal Entrance Test Guide",
            videoUrl: "/static/videos/jee_main_briefing.mp4",
            summaryHtml: `
                <p><strong>Conducting Body:</strong> Manipal Academy of Higher Education (MAHE)</p>
                <p><strong>Exam Pattern:</strong> Online CBT (Physics, Chemistry, Maths, English); final rank blends MET score & Class 12 board marks.</p>
            `
        },
        "CUSAT CAT": {
            stream: "State University Engineering (Kerala)",
            title: "CUSAT CAT Admissions Guide",
            videoUrl: "/static/videos/keam_briefing.mp4",
            summaryHtml: `
                <p><strong>Conducting Body:</strong> Cochin University of Science & Technology (Kochi)</p>
                <p><strong>Programs:</strong> B.Tech (SOE & CUCEK), Integrated M.Sc, Marine Engineering.</p>
                <p><strong>Exam Pattern:</strong> 225 MCQs (+3 / -1 marking). Open to All India & Kerala candidates.</p>
            `
        },
        "MHT CET": {
            stream: "State Engineering & Pharmacy (Maharashtra)",
            title: "MHT CET Maharashtra Entrance Guide",
            videoUrl: "/static/videos/mht_cet_briefing.mp4",
            summaryHtml: `
                <p><strong>Conducting Body:</strong> State CET Cell, Maharashtra</p>
                <p><strong>Top Colleges:</strong> COEP Pune, VJTI Mumbai, SPIT, PICT, ICT Mumbai.</p>
                <p><strong>Exam Pattern:</strong> 200-mark PCM CBT (Maths 100, Physics 50, Chemistry 50). No negative marking.</p>
            `
        },
        "KCET": {
            stream: "State Engineering & Allied (Karnataka)",
            title: "KCET Karnataka Common Entrance Guide",
            videoUrl: "/static/videos/keam_briefing.mp4",
            summaryHtml: `
                <p><strong>Conducting Body:</strong> Karnataka Examinations Authority (KEA)</p>
                <p><strong>Rank Formula:</strong> 50:50 weightage between KCET score and Class 12 board marks for Engineering.</p>
                <p><strong>Courses:</strong> B.Tech, B.Pharm, B.Sc Agriculture, Veterinary.</p>
            `
        },
        "COMEDK UGET": {
            stream: "Private Engineering (Karnataka — All India)",
            title: "COMEDK UGET Entrance Guide",
            videoUrl: "/static/videos/jee_main_briefing.mp4",
            summaryHtml: `
                <p><strong>Scope:</strong> Open nationwide for 150+ private Karnataka colleges (RVCE, BMSCE, MSRIT, PESIT).</p>
                <p><strong>Exam Pattern:</strong> 180 MCQs in 180 minutes. No negative marking.</p>
            `
        },
        "TS EAMCET": {
            stream: "State Engineering & Pharmacy (Telangana)",
            title: "TS EAMCET / TG EAPCET Guide",
            videoUrl: "/static/videos/keam_briefing.mp4",
            summaryHtml: `
                <p><strong>Conducting Body:</strong> JNTUH on behalf of TGCHE</p>
                <p><strong>Exam Pattern:</strong> 160 MCQs (Maths 80, Physics 40, Chemistry 40). No negative marking.</p>
            `
        },
        "AP EAMCET": {
            stream: "State Engineering & Pharmacy (Andhra Pradesh)",
            title: "AP EAMCET / AP EAPCET Guide",
            videoUrl: "/static/videos/keam_briefing.mp4",
            summaryHtml: `
                <p><strong>Conducting Body:</strong> JNTUK / JNTUA for APSCHE</p>
                <p><strong>Exam Pattern:</strong> 160 MCQs covering Engineering, Agriculture & Pharmacy streams. No negative marking.</p>
            `
        },
        "WBJEE": {
            stream: "State Engineering (West Bengal)",
            title: "WBJEE Entrance Guide",
            videoUrl: "/static/videos/keam_briefing.mp4",
            summaryHtml: `
                <p><strong>Conducting Body:</strong> WBJEEB (West Bengal Joint Entrance Examinations Board)</p>
                <p><strong>Top Colleges:</strong> Jadavpur University, Calcutta University & state engineering colleges.</p>
                <p><strong>Exam Pattern:</strong> Paper 1 (Maths, 100 marks) + Paper 2 (Physics & Chemistry, 100 marks).</p>
            `
        },
        "AIIMS B.Sc Nursing": {
            stream: "Nursing & Paramedical (Medical)",
            title: "AIIMS B.Sc Nursing & Paramedical Guide",
            videoUrl: "/static/videos/neet_ug_briefing.mp4",
            summaryHtml: `
                <p><strong>Conducting Body:</strong> AIIMS New Delhi (separate from NEET-UG)</p>
                <p><strong>Eligibility:</strong> Class 12 PCB (female candidates for B.Sc Hons Nursing; all eligible for Paramedical).</p>
            `
        },
        "NEET PG": {
            stream: "Postgraduate Medical (MD / MS / DNB)",
            title: "NEET PG & INI-CET Postgraduate Guide",
            videoUrl: "/static/videos/neet_ug_briefing.mp4",
            summaryHtml: `
                <p><strong>Conducting Body:</strong> NBEMS (NEET PG) & AIIMS New Delhi (INI-CET for AIIMS/JIPMER/PGIMER)</p>
                <p><strong>Counselling:</strong> 50% AIQ via MCC + 50% State PG Quota + DNB seats.</p>
            `
        },
        "IISER IAT": {
            stream: "Pure Sciences & Research (BS-MS)",
            title: "IISER Aptitude Test (IAT) Research Guide",
            videoUrl: "/static/videos/iiser_iat_briefing.mp4",
            summaryHtml: `
                <p><strong>Institutes:</strong> 7 IISERs, IISc Bengaluru (BS) & IIT Madras (BS programs).</p>
                <p><strong>Exam Pattern:</strong> 60 MCQs (15 each: Physics, Chemistry, Maths, Biology). 240 marks (+4 / -1).</p>
            `
        },
        "NEST": {
            stream: "Pure Sciences & Research (Integrated M.Sc)",
            title: "NEST (NISER & CEBS) Entrance Guide",
            videoUrl: "/static/videos/iiser_iat_briefing.mp4",
            summaryHtml: `
                <p><strong>Institutes:</strong> NISER Bhubaneswar & UM-DAE CEBS Mumbai (5-year Integrated M.Sc).</p>
                <p><strong>Benefit:</strong> DISHA scholarship & research fellowships for selected scholars.</p>
            `
        },
        "ISI Admission Test": {
            stream: "Mathematics, Statistics & Data Science",
            title: "ISI Admission Test (B.Stat / B.Math) Guide",
            videoUrl: "/static/videos/iiser_iat_briefing.mp4",
            summaryHtml: `
                <p><strong>Conducting Body:</strong> Indian Statistical Institute (Kolkata, Bengaluru, Delhi)</p>
                <p><strong>Exam Pattern:</strong> Objective MCQ paper + subjective proof-based Mathematics paper. Zero tuition fee + stipend.</p>
            `
        },
        "AILET": {
            stream: "Integrated Law (NLU Delhi)",
            title: "AILET NLU Delhi Entrance Guide",
            videoUrl: "/static/videos/clat_briefing.mp4",
            summaryHtml: `
                <p><strong>Conducting Body:</strong> National Law University (NLU) Delhi (does NOT accept CLAT)</p>
                <p><strong>Programs:</strong> 5-year BA LLB (Hons) & LLM. Tests English, Current Affairs & Logical Reasoning.</p>
            `
        },
        "MH CET Law / SLAT": {
            stream: "State & Private Law (5-Yr / 3-Yr LLB)",
            title: "MH CET Law & SLAT Entrance Guide",
            videoUrl: "/static/videos/clat_briefing.mp4",
            summaryHtml: `
                <p><strong>MH CET Law:</strong> GLC Mumbai, ILS Pune & Maharashtra law colleges (no negative marking).</p>
                <p><strong>SLAT:</strong> Symbiosis Law Schools (Pune, Noida, Hyderabad, Nagpur) with written test + interview.</p>
            `
        },
        "UCEED": {
            stream: "Design (IIT B.Des)",
            title: "UCEED IIT Design Entrance Guide",
            videoUrl: "/static/videos/uceed_briefing.mp4",
            summaryHtml: `
                <p><strong>Conducting Body:</strong> IIT Bombay</p>
                <p><strong>Institutes:</strong> IIT Bombay, Delhi, Guwahati, Hyderabad, Indore, Roorkee & IIITDM Jabalpur.</p>
                <p><strong>Exam Pattern:</strong> Part A (spatial/visual/analytical aptitude) + Part B (sketching).</p>
            `
        },
        "NID DAT": {
            stream: "Design (B.Des / M.Des)",
            title: "NID DAT Design Aptitude Guide",
            videoUrl: "/static/videos/uceed_briefing.mp4",
            summaryHtml: `
                <p><strong>Conducting Body:</strong> National Institute of Design (Ahmedabad & regional campuses)</p>
                <p><strong>Stages:</strong> DAT Prelims (written/sketching) followed by DAT Mains (Studio Test).</p>
            `
        },
        "IPMAT / JIPMAT": {
            stream: "Management (5-Year Integrated MBA)",
            title: "IPMAT & JIPMAT Integrated IIM Roadmap",
            videoUrl: "/static/videos/ipmat_briefing.mp4",
            summaryHtml: `
                <p><strong>Institutes:</strong> IIM Indore, IIM Rohtak, IIM Ranchi, IIM Bodh Gaya, IIM Jammu & IIFT Kakinada.</p>
                <p><strong>Eligibility:</strong> Class 12 passed in any stream. Sections: Quantitative Ability, Verbal Ability & Logical Reasoning.</p>
            `
        },
        "CAT": {
            stream: "Postgraduate Management (MBA / PGDM)",
            title: "CAT & XAT B-School Admissions Guide",
            videoUrl: "/static/videos/ipmat_briefing.mp4",
            summaryHtml: `
                <p><strong>Institutes:</strong> 21 IIMs, FMS Delhi, MDI, SPJIMR, IIT DoMS (CAT) and XLRI Jamshedpur (XAT).</p>
                <p><strong>Exam Pattern:</strong> 2-hour CBT covering VARC, DILR & Quantitative Ability.</p>
            `
        },
        "CA / CS / CMA Foundation": {
            stream: "Commerce & Professional Accounting",
            title: "CA, CS & CMA Foundation Guide",
            videoUrl: "/static/videos/cuet_ug_briefing.mp4",
            summaryHtml: `
                <p><strong>Bodies:</strong> ICAI (Chartered Accountant), ICSI (Company Secretary), ICMAI (Cost & Management Accountant).</p>
                <p><strong>Eligibility:</strong> Any stream after Class 12; commonly pursued alongside a B.Com degree.</p>
            `
        },
        "NCHM JEE": {
            stream: "Hospitality & Hotel Management",
            title: "NCHM JEE Hotel Management Guide",
            videoUrl: "/static/videos/cuet_ug_briefing.mp4",
            summaryHtml: `
                <p><strong>Conducting Body:</strong> NTA for 70+ Institutes of Hotel Management (IHM Pusa, Mumbai, Bengaluru, Kovalam).</p>
                <p><strong>Exam Pattern:</strong> Numerical Ability, Reasoning, GK, English & Service Sector Aptitude.</p>
            `
        },
        "NDA & NA": {
            stream: "Defence (Army, Navy & Air Force)",
            title: "NDA & NA Officer Entry Roadmap",
            videoUrl: "/static/videos/nda_briefing.mp4",
            summaryHtml: `
                <p><strong>Conducting Body:</strong> UPSC (twice a year)</p>
                <p><strong>Eligibility:</strong> Unmarried male & female candidates (approx. 16.5–19.5 yrs). Army: any stream; Navy/Air Force: PCM.</p>
                <p><strong>Stages:</strong> Written (900 marks: Maths + GAT) + 5-day SSB Interview (900 marks) + Medicals.</p>
            `
        },
        "IMU CET": {
            stream: "Maritime & Merchant Navy",
            title: "IMU CET Marine Engineering & Nautical Guide",
            videoUrl: "/static/videos/nda_briefing.mp4",
            summaryHtml: `
                <p><strong>Conducting Body:</strong> Indian Maritime University (IMU)</p>
                <p><strong>Programs:</strong> B.Tech Marine Engineering, B.Sc Nautical Science & BBA Logistics.</p>
            `
        },
        "GATE": {
            stream: "Postgraduate Engineering & PSUs",
            title: "GATE M.Tech & PSU Recruitment Guide",
            videoUrl: "/static/videos/gate_briefing.mp4",
            summaryHtml: `
                <p><strong>Conducting Body:</strong> IISc Bengaluru & 7 IITs (30 subject papers; valid for 3 years).</p>
                <p><strong>Opportunities:</strong> M.Tech/MS/PhD at IITs/NITs (CCMT/COAP) + PSU hiring (ONGC, IOCL, NTPC, POWERGRID, BHEL).</p>
            `
        },
        "IIT JAM": {
            stream: "Postgraduate Science (M.Sc)",
            title: "IIT JAM Master's Admissions Guide",
            videoUrl: "/static/videos/iiser_iat_briefing.mp4",
            summaryHtml: `
                <p><strong>Institutes:</strong> IITs, IISc & NITs (via CCMN) for M.Sc and Joint M.Sc-PhD programs.</p>
                <p><strong>Subjects:</strong> Physics, Chemistry, Mathematics, Statistics, Biotechnology, Economics & Geology.</p>
            `
        },
        "CUET-PG": {
            stream: "Postgraduate Central Universities",
            title: "CUET-PG Master's Admissions Guide",
            videoUrl: "/static/videos/cuet_ug_briefing.mp4",
            summaryHtml: `
                <p><strong>Conducting Body:</strong> NTA</p>
                <p><strong>Programs:</strong> MA, M.Sc, M.Com, MBA, MCA & 3-year LLB at DU, JNU, BHU, CUK & Central Universities.</p>
            `
        },
        "UPSC CSE": {
            stream: "Civil Services (IAS / IPS / IFS)",
            title: "UPSC Civil Services Roadmap",
            videoUrl: "/static/videos/cuet_ug_briefing.mp4",
            summaryHtml: `
                <p><strong>Eligibility:</strong> Bachelor's degree in any discipline (min age 21).</p>
                <p><strong>Stages:</strong> Prelims (GS + CSAT), Mains (9 descriptive papers) & Personality Test (Interview).</p>
            `
        },
        "SSC CHSL / CGL": {
            stream: "Central Government Jobs",
            title: "SSC CHSL (12th) & CGL (Graduate) Guide",
            videoUrl: "/static/videos/cuet_ug_briefing.mp4",
            summaryHtml: `
                <p><strong>SSC CHSL:</strong> Central Govt posts open right after Class 12.</p>
                <p><strong>SSC CGL:</strong> Group B & C central ministry posts after graduation.</p>
            `
        }
    };

    const SUMMARY_LABEL_TRANSLATIONS = {
        "hi-IN": {
            "Conducting Body": "आयोजक संस्था", "Eligibility": "पात्रता", "Exam Pattern": "परीक्षा पैटर्न",
            "Top Career Streams": "प्रमुख करियर क्षेत्र", "Top Courses": "प्रमुख पाठ्यक्रम", "Sections": "खंड",
            "Target Colleges": "लक्षित कॉलेज", "Rank Formula": "रैंक फॉर्मूला", "Process": "प्रक्रिया",
            "NATA": "NATA", "NIFT": "NIFT"
        },
        "ml-IN": {
            "Conducting Body": "നടത്തുന്ന സ്ഥാപനം", "Eligibility": "യോഗ്യത", "Exam Pattern": "പരീക്ഷാ രീതി",
            "Top Career Streams": "പ്രധാന കരിയർ മേഖലകൾ", "Top Courses": "പ്രധാന കോഴ്സുകൾ", "Sections": "വിഭാഗങ്ങൾ",
            "Target Colleges": "ലക്ഷ്യ കോളേജുകൾ", "Rank Formula": "റാങ്ക് ഫോർമുല", "Process": "പ്രക്രിയ",
            "NATA": "NATA", "NIFT": "NIFT"
        },
        "ta-IN": {
            "Conducting Body": "நடத்தும் நிறுவனம்", "Eligibility": "தகுதி", "Exam Pattern": "தேர்வு முறை",
            "Top Career Streams": "முக்கிய துறைகள்", "Top Courses": "முக்கிய படிப்புகள்", "Sections": "பிரிவுகள்",
            "Target Colleges": "இலக்கு கல்லூரிகள்", "Rank Formula": "தரவரிசை முறை", "Process": "செயல்முறை",
            "NATA": "NATA", "NIFT": "NIFT"
        },
        "te-IN": {
            "Conducting Body": "నిర్వహణ సంస్థ", "Eligibility": "అర్హత", "Exam Pattern": "పరీక్షా విధానం",
            "Top Career Streams": "ప్రధాన కెరీర్ రంగాలు", "Top Courses": "ప్రధాన కోర్సులు", "Sections": "విభాగాలు",
            "Target Colleges": "లక్ష్య కళాశాలలు", "Rank Formula": "ర్యాంక్ ఫార్ములా", "Process": "ప్రక్రియ",
            "NATA": "NATA", "NIFT": "NIFT"
        }
    };

    function getExamSummary(examName) {
        const info = EXAM_SUMMARIES[examName];
        if (!info) return `<p>Official information extracted from ingested brochures.</p>`;

        let summaryHtml = info.summaryHtml;
        const translations = SUMMARY_LABEL_TRANSLATIONS[currentLanguage];
        if (translations) {
            Object.entries(translations).forEach(([englishLabel, translatedLabel]) => {
                summaryHtml = summaryHtml.replaceAll(`<strong>${englishLabel}:</strong>`, `<strong>${translatedLabel}:</strong>`);
            });
        }
        return summaryHtml;
    }

    // DOM Screen Elements
    const loginScreen = document.getElementById("loginScreen");
    const landingScreen = document.getElementById("landingScreen");
    const examDetailScreen = document.getElementById("examDetailScreen");
    const adminScreen = document.getElementById("adminScreen");
    const adminBroadcastScreen = document.getElementById("adminBroadcastScreen");
    const vectorDbScreen = document.getElementById("vectorDbScreen");
    const profileScreen = document.getElementById("profileScreen");
    const openProfileBtn = document.getElementById("openProfileBtn");
    const backFromProfileBtn = document.getElementById("backFromProfileBtn");
    const profileHeaderRoleBadge = document.getElementById("profileHeaderRoleBadge");
    const profileGuestNotice = document.getElementById("profileGuestNotice");
    const profileGoToLoginBtn = document.getElementById("profileGoToLoginBtn");
    const profileAuthedContent = document.getElementById("profileAuthedContent");
    const profileAvatarLg = document.getElementById("profileAvatarLg");
    const profileHeroName = document.getElementById("profileHeroName");
    const profileHeroRole = document.getElementById("profileHeroRole");
    const profileHeroUsername = document.getElementById("profileHeroUsername");
    const profileHeroEmail = document.getElementById("profileHeroEmail");
    const profileHeroStream = document.getElementById("profileHeroStream");
    const profileHeroJoined = document.getElementById("profileHeroJoined");
    const profileAccountForm = document.getElementById("profileAccountForm");
    const profileEditFullName = document.getElementById("profileEditFullName");
    const profileEditUsername = document.getElementById("profileEditUsername");
    const profileEditEmail = document.getElementById("profileEditEmail");
    const profileEditStream = document.getElementById("profileEditStream");
    const profileAccountStatus = document.getElementById("profileAccountStatus");
    const saveProfileAccountBtn = document.getElementById("saveProfileAccountBtn");
    const profilePasswordForm = document.getElementById("profilePasswordForm");
    const profileCurrentPassword = document.getElementById("profileCurrentPassword");
    const profileNewPassword = document.getElementById("profileNewPassword");
    const profileConfirmPassword = document.getElementById("profileConfirmPassword");
    const profilePasswordStatus = document.getElementById("profilePasswordStatus");
    const saveProfilePasswordBtn = document.getElementById("saveProfilePasswordBtn");
    const profileDocsCountBadge = document.getElementById("profileDocsCountBadge");
    const profileDocsStatus = document.getElementById("profileDocsStatus");
    const profileDocumentsList = document.getElementById("profileDocumentsList");
    const profileTeamKbSection = document.getElementById("profileTeamKbSection");
    const profileKbDocsList = document.getElementById("profileKbDocsList");
    const profileOpenVectorDbBtn = document.getElementById("profileOpenVectorDbBtn");
    const profileDeleteForm = document.getElementById("profileDeleteForm");
    const deleteAccountPassword = document.getElementById("deleteAccountPassword");
    const deleteAccountConfirmCheck = document.getElementById("deleteAccountConfirmCheck");
    const deleteAccountStatus = document.getElementById("deleteAccountStatus");
    const deleteAccountSubmitBtn = document.getElementById("deleteAccountSubmitBtn");
    let profileReturnScreen = null;
    const btnOpenVectorDb = document.getElementById("btnOpenVectorDb");
    const backToAdminFromVectorDb = document.getElementById("backToAdminFromVectorDb");
    const reindexDocsBtn = document.getElementById("reindexDocsBtn");
    const vdbSearchInput = document.getElementById("vdbSearchInput");
    const vdbTypeFilters = document.getElementById("vdbTypeFilters");
    const vdbSortSelect = document.getElementById("vdbSortSelect");
    const vdbTableBody = document.getElementById("vdbTableBody");
    const vdbActionStatus = document.getElementById("vdbActionStatus");
    const vdbFooterCount = document.getElementById("vdbFooterCount");
    let cachedDocDetails = [];
    let activeVdbExt = "ALL";
    const btnOpenAdminBroadcast = document.getElementById("btnOpenAdminBroadcast");
    const backToAdminFromBroadcast = document.getElementById("backToAdminFromBroadcast");
    const rankPredictorScreen = document.getElementById("rankPredictorScreen");
    const collegePredictorScreen = document.getElementById("collegePredictorScreen");
    const rankingsScreen = document.getElementById("rankingsScreen");
    const coursesScreen = document.getElementById("coursesScreen");
    const collegeCompareScreen = document.getElementById("collegeCompareScreen");
    const collegeReviewsScreen = document.getElementById("collegeReviewsScreen");
    const adminPasscodeModal = document.getElementById("adminPasscodeModal");
    const tabTeamSignIn = document.getElementById("tabTeamSignIn");
    const tabOwnerSetup = document.getElementById("tabOwnerSetup");
    const teamLoginForm = document.getElementById("teamLoginForm");
    const teamLoginIdentifier = document.getElementById("teamLoginIdentifier");
    const teamLoginPassword = document.getElementById("teamLoginPassword");
    const teamLoginStatus = document.getElementById("teamLoginStatus");
    const teamForgotPasswordBtn = document.getElementById("teamForgotPasswordBtn");
    const ownerSetupForm = document.getElementById("ownerSetupForm");
    const ownerSetupStatus = document.getElementById("ownerSetupStatus");
    const cancelOwnerSetup = document.getElementById("cancelOwnerSetup");
    const adminRolePill = document.getElementById("adminRolePill");
    const editorAccessNotice = document.getElementById("editorAccessNotice");
    const teamManagementCard = document.getElementById("teamManagementCard");
    const teamCountBadge = document.getElementById("teamCountBadge");
    const createTeamMemberForm = document.getElementById("createTeamMemberForm");
    const teamMgmtStatus = document.getElementById("teamMgmtStatus");
    const teamMembersList = document.getElementById("teamMembersList");

    function getAdminAuthHeaders(includeJson = false) {
        const headers = {};
        if (includeJson) headers["Content-Type"] = "application/json";
        if (authToken) headers["X-User-Token"] = authToken;
        if (adminPasscode) headers["x-admin-key"] = adminPasscode;
        return headers;
    }

    // Header & Role Elements
    const activeRoleBadge = document.getElementById("activeRoleBadge");
    const welcomeHeading = document.getElementById("welcomeHeading");
    const speechLanguageSelect = document.getElementById("speechLanguage");
    const loginLanguageSelect = document.getElementById("loginLanguageSelect");
    const logoutBtn = document.getElementById("logoutBtn");
    const adminPanelBtn = document.getElementById("adminPanelBtn");

    // Pathway 1 Elements (Entrance Finalized)
    const examDropdown = document.getElementById("examDropdown");
    const goToExamBtn = document.getElementById("goToExamBtn");

    // Pathway 2 Elements (Undecided Marksheet Analyzer)
    const savedMarksheetBanner = document.getElementById("savedMarksheetBanner");
    const guestMarksheetNotice = document.getElementById("guestMarksheetNotice");
    const marksheetDropZone = document.getElementById("marksheetDropZone");
    const marksheetFileInput = document.getElementById("marksheetFileInput");
    const marksheetImagePreview = document.getElementById("marksheetImagePreview");
    const marksheetUploadStatus = document.getElementById("marksheetUploadStatus");
    const landingAnalyzerForm = document.getElementById("landingAnalyzerForm");
    const landingAnalyzerOutput = document.getElementById("landingAnalyzerOutput");

    // Exam Detail Elements
    const detailExamTitle = document.getElementById("detailExamTitle");
    const detailExamStream = document.getElementById("detailExamStream");
    const videoExamNameLabel = document.getElementById("videoExamNameLabel");
    const videoPlaceholder = document.getElementById("videoPlaceholder");
    const videoPlaceholderTitle = document.getElementById("videoPlaceholderTitle");
    const videoPlaceholderSub = document.getElementById("videoPlaceholderSub");
    const videoPlaceholderBadge = document.getElementById("videoPlaceholderBadge");
    const videoNote = document.getElementById("videoNote");
    const examVideoPlayer = document.getElementById("examVideoPlayer");
    const videoLanguageSelect = document.getElementById("videoLanguage");
    const adminUploadedVideosList = document.getElementById("adminUploadedVideosList");
    const examSummaryBody = document.getElementById("examSummaryBody");
    const chatExamContextName = document.getElementById("chatExamContextName");
    const chatExamWelcomeName = document.getElementById("chatExamWelcomeName");
    const examChatHistory = document.getElementById("examChatHistory");
    const examChatForm = document.getElementById("examChatForm");
    const userInput = document.getElementById("userInput");
    const micBtn = document.getElementById("micBtn");
    const voiceBanner = document.getElementById("voiceBanner");
    const currentLangLabel = document.getElementById("currentLangLabel");
    const cancelVoiceBtn = document.getElementById("cancelVoiceBtn");
    const videoUploadForm = document.getElementById("videoUploadForm");
    const videoUploadStatus = document.getElementById("videoUploadStatus");
    const backToLandingFromExam = document.getElementById("backToLandingFromExam");
    const backToLandingFromAdmin = document.getElementById("backToLandingFromAdmin");

    applyLanguage();
    loadUploadedVideos();
    loadLiveNews();

    // Admin Elements
    const dropZone = document.getElementById("dropZone");
    const pdfFileInput = document.getElementById("pdfFileInput");
    const uploadStatus = document.getElementById("uploadStatus");
    const faqForm = document.getElementById("faqForm");

    // Speech Recognition
    initSpeechRecognition();

    // -------------------------------------------------------------
    // 0. GRAPHICAL WELCOME OPENING / SPLASH SCREEN CONTROLLER
    // -------------------------------------------------------------
    const appSplashScreen = document.getElementById("appSplashScreen");
    const splashEnterBtn = document.getElementById("splashEnterBtn");
    let splashDismissed = false;

    function dismissSplashScreen() {
        if (splashDismissed || !appSplashScreen) return;
        splashDismissed = true;
        appSplashScreen.classList.add("splash-fade-out");
        setTimeout(() => {
            if (appSplashScreen) {
                appSplashScreen.style.display = "none";
            }
        }, 820);
    }

    if (appSplashScreen) {
        // Automatically dismiss after introductory display (2.4s)
        const splashTimer = setTimeout(() => {
            dismissSplashScreen();
        }, 2400);

        // Instant dismissal on Enter button click
        if (splashEnterBtn) {
            splashEnterBtn.addEventListener("click", (e) => {
                e.stopPropagation();
                clearTimeout(splashTimer);
                dismissSplashScreen();
            });
        }

        // Allow clicking anywhere on the splash backdrop to enter immediately
        appSplashScreen.addEventListener("click", () => {
            clearTimeout(splashTimer);
            dismissSplashScreen();
        });

        // Allow pressing Enter, Space, or Escape to skip
        const onSplashKey = (e) => {
            if (!splashDismissed && (e.key === "Enter" || e.key === " " || e.key === "Escape")) {
                clearTimeout(splashTimer);
                dismissSplashScreen();
                window.removeEventListener("keydown", onSplashKey);
            }
        };
        window.addEventListener("keydown", onSplashKey);
    }

    // -------------------------------------------------------------
    // 1. AUTHENTICATION & CHAT HISTORY SIDEBAR LOGIC
    // -------------------------------------------------------------
    // Auth Tabs Switching
    const tabAuthLogin = document.getElementById("tabAuthLogin");
    const tabAuthRegister = document.getElementById("tabAuthRegister");
    const tabAuthGuest = document.getElementById("tabAuthGuest");
    const authLoginForm = document.getElementById("authLoginForm");
    const authRegisterForm = document.getElementById("authRegisterForm");
    const authGuestForm = document.getElementById("authGuestForm");

    const loginUserForm = document.getElementById("loginUserForm");
    const registerUserForm = document.getElementById("registerUserForm");
    const loginStatusMessage = document.getElementById("loginStatusMessage");
    const registerStatusMessage = document.getElementById("registerStatusMessage");
    const authForgotForm = document.getElementById("authForgotForm");
    const forgotPasswordBtn = document.getElementById("forgotPasswordBtn");
    const backToLoginFromForgotBtn = document.getElementById("backToLoginFromForgotBtn");
    const forgotRequestForm = document.getElementById("forgotRequestForm");
    const forgotResetForm = document.getElementById("forgotResetForm");
    const forgotEmailInput = document.getElementById("forgotEmail");
    const resetCodeInput = document.getElementById("resetCodeInput");
    const resetNewPasswordInput = document.getElementById("resetNewPassword");
    const resetConfirmPasswordInput = document.getElementById("resetConfirmPassword");
    const resendResetCodeBtn = document.getElementById("resendResetCodeBtn");
    const forgotStatusMessage = document.getElementById("forgotStatusMessage");
    let pendingResetEmail = "";

    // History Sidebar Elements
    const chatHistorySidebar = document.getElementById("chatHistorySidebar");
    const sidebarOverlay = document.getElementById("sidebarOverlay");
    const toggleHistorySidebarBtn = document.getElementById("toggleHistorySidebarBtn");
    const closeSidebarBtn = document.getElementById("closeSidebarBtn");
    const newChatSessionBtn = document.getElementById("newChatSessionBtn");
    const historyTopicsList = document.getElementById("historyTopicsList");
    const sidebarUserName = document.getElementById("sidebarUserName");
    const sidebarUserRole = document.getElementById("sidebarUserRole");
    const sidebarAvatarCircle = document.getElementById("sidebarAvatarCircle");

    if (tabAuthLogin && tabAuthRegister && tabAuthGuest) {
        tabAuthLogin.addEventListener("click", () => switchAuthTab("login"));
        tabAuthRegister.addEventListener("click", () => switchAuthTab("register"));
        tabAuthGuest.addEventListener("click", () => switchAuthTab("guest"));
    }

    function switchAuthTab(tab) {
        [tabAuthLogin, tabAuthRegister, tabAuthGuest].forEach(t => t.classList.remove("active"));
        [authLoginForm, authRegisterForm, authGuestForm, authForgotForm].forEach(f => {
            if (f) f.classList.add("hidden");
        });

        if (tab === "login") {
            tabAuthLogin.classList.add("active");
            authLoginForm.classList.remove("hidden");
        } else if (tab === "register") {
            tabAuthRegister.classList.add("active");
            authRegisterForm.classList.remove("hidden");
        } else if (tab === "guest") {
            tabAuthGuest.classList.add("active");
            authGuestForm.classList.remove("hidden");
        } else if (tab === "forgot" && authForgotForm) {
            tabAuthLogin.classList.add("active");
            authForgotForm.classList.remove("hidden");
        }
    }

    // Register Form Handler
    if (registerUserForm) {
        registerUserForm.addEventListener("submit", async (e) => {
            e.preventDefault();
            const fullName = document.getElementById("regFullName").value.trim();
            const email = document.getElementById("regEmail").value.trim();
            const password = document.getElementById("regPassword").value;
            const role = document.getElementById("regRole").value;
            const stream = document.getElementById("regStream").value;

            showAuthStatus(registerStatusMessage, "Creating account and initializing profile...", "info");

            try {
                const res = await fetch("/api/auth/register", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({
                        email: email,
                        password: password,
                        full_name: fullName,
                        role: role,
                        profile: { stream: stream }
                    })
                });

                const data = await res.json();
                if (res.ok) {
                    showAuthStatus(registerStatusMessage, "Account created successfully! Logging you in...", "success");
                    onUserAuthenticated(data.user, true, true);
                } else {
                    showAuthStatus(registerStatusMessage, data.detail || "Registration failed.", "error");
                }
            } catch (err) {
                showAuthStatus(registerStatusMessage, "Server connection error. Please try again.", "error");
            }
        });
    }

    // Login Form Handler
    if (loginUserForm) {
        loginUserForm.addEventListener("submit", async (e) => {
            e.preventDefault();
            const email = document.getElementById("loginEmail").value.trim();
            const password = document.getElementById("loginPassword").value;

            showAuthStatus(loginStatusMessage, "Logging in to your profile...", "info");

            try {
                const res = await fetch("/api/auth/login", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ email: email, password: password })
                });

                const data = await res.json();
                if (res.ok) {
                    showAuthStatus(loginStatusMessage, "Login successful!", "success");
                    onUserAuthenticated(data.user, true, false);
                } else {
                    showAuthStatus(loginStatusMessage, data.detail || "Invalid email or password.", "error");
                }
            } catch (err) {
                showAuthStatus(loginStatusMessage, "Server connection error. Please try again.", "error");
            }
        });
    }

    // Forgot Password & Email Confirmation Handlers
    async function requestPasswordResetCode(email) {
        showAuthStatus(forgotStatusMessage, "Sending 6-digit verification code to your email...", "info");
        try {
            const res = await fetch("/api/auth/forgot-password", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ email: email })
            });
            const data = await res.json();
            if (res.ok) {
                pendingResetEmail = email;
                if (data.email_configured === false) {
                    showAuthStatus(forgotStatusMessage, data.message || "Email delivery is not configured on this server yet.", "error");
                    if (forgotResetForm) forgotResetForm.classList.add("hidden");
                } else {
                    showAuthStatus(forgotStatusMessage, data.message || "Verification code sent! Check your email inbox.", "success");
                    if (forgotResetForm) forgotResetForm.classList.remove("hidden");
                    if (resetCodeInput) resetCodeInput.focus();
                }
            } else {
                showAuthStatus(forgotStatusMessage, data.detail || "Unable to send verification code.", "error");
            }
        } catch (err) {
            showAuthStatus(forgotStatusMessage, "Server connection error. Please try again.", "error");
        }
    }

    if (forgotPasswordBtn) {
        forgotPasswordBtn.addEventListener("click", () => {
            const currentEmail = (document.getElementById("loginEmail")?.value || "").trim();
            if (forgotEmailInput) forgotEmailInput.value = currentEmail;
            if (resetCodeInput) resetCodeInput.value = "";
            if (resetNewPasswordInput) resetNewPasswordInput.value = "";
            if (resetConfirmPasswordInput) resetConfirmPasswordInput.value = "";
            if (forgotResetForm) forgotResetForm.classList.add("hidden");
            if (forgotStatusMessage) forgotStatusMessage.classList.add("hidden");
            switchAuthTab("forgot");
            if (forgotEmailInput) forgotEmailInput.focus();
        });
    }

    if (backToLoginFromForgotBtn) {
        backToLoginFromForgotBtn.addEventListener("click", () => {
            if (forgotStatusMessage) forgotStatusMessage.classList.add("hidden");
            switchAuthTab("login");
        });
    }

    if (forgotRequestForm) {
        forgotRequestForm.addEventListener("submit", async (e) => {
            e.preventDefault();
            const email = (forgotEmailInput?.value || "").trim();
            if (!email) {
                showAuthStatus(forgotStatusMessage, "Please enter your registered email address.", "error");
                return;
            }
            await requestPasswordResetCode(email);
        });
    }

    if (resendResetCodeBtn) {
        resendResetCodeBtn.addEventListener("click", async () => {
            const email = (forgotEmailInput?.value || pendingResetEmail || "").trim();
            if (!email) {
                showAuthStatus(forgotStatusMessage, "Please enter your registered email address first.", "error");
                return;
            }
            await requestPasswordResetCode(email);
        });
    }

    if (forgotResetForm) {
        forgotResetForm.addEventListener("submit", async (e) => {
            e.preventDefault();
            const email = (forgotEmailInput?.value || pendingResetEmail || "").trim();
            const code = (resetCodeInput?.value || "").trim();
            const newPassword = resetNewPasswordInput?.value || "";
            const confirmPassword = resetConfirmPasswordInput?.value || "";

            if (newPassword.length < 6) {
                showAuthStatus(forgotStatusMessage, "New password must be at least 6 characters long.", "error");
                return;
            }
            if (newPassword !== confirmPassword) {
                showAuthStatus(forgotStatusMessage, "Passwords do not match. Please re-enter them.", "error");
                return;
            }

            showAuthStatus(forgotStatusMessage, "Verifying code and updating password...", "info");
            try {
                const res = await fetch("/api/auth/reset-password", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({
                        email: email,
                        code: code,
                        new_password: newPassword
                    })
                });
                const data = await res.json();
                if (res.ok) {
                    const loginEmailEl = document.getElementById("loginEmail");
                    const loginPwdEl = document.getElementById("loginPassword");
                    if (loginEmailEl) loginEmailEl.value = email;
                    if (loginPwdEl) loginPwdEl.value = "";
                    switchAuthTab("login");
                    showAuthStatus(loginStatusMessage, data.message || "Password updated! You can now log in.", "success");
                } else {
                    showAuthStatus(forgotStatusMessage, data.detail || "Could not reset password.", "error");
                }
            } catch (err) {
                showAuthStatus(forgotStatusMessage, "Server connection error. Please try again.", "error");
            }
        });
    }

    function showAuthStatus(element, message, type) {
        if (!element) return;
        element.textContent = message;
        element.className = `auth-status-msg ${type}`;
        element.classList.remove("hidden");
    }

    // Auto Check Token on Load
    async function checkStoredAuth() {
        if (!authToken) return;
        try {
            const res = await fetch("/api/auth/me", {
                headers: { "X-User-Token": authToken }
            });
            if (res.ok) {
                const data = await res.json();
                if (data.user) {
                    onUserAuthenticated(data.user, false, false);
                }
            } else {
                // Token expired/invalid
                localStorage.removeItem("entrance_sahaayi_token");
                authToken = null;
            }
        } catch (e) {
            console.log("Offline or server initializing...");
        }
    }

    function onUserAuthenticated(user, autoNavigate = true, isNewUser = false) {
        currentUser = user;
        isNewProfileSession = Boolean(isNewUser);
        authToken = user.token;
        currentUserRole = user.role || "Student";
        localStorage.setItem("entrance_sahaayi_token", authToken);

        // Wipe login/registration form inputs immediately after authentication for safety
        clearAuthCredentialFields();

        // Update UI Badges & Navbar Profile Summary
        syncNavbarProfileChip(user);

        // Fetch User Saved Topics & History
        fetchUserSessions();

        // Restore saved marksheet extracted marks & recommendations for this profile
        renderSavedMarksheetState(user.profile || {});

        // Restore saved college predictor preference list
        restoreUserCollegePreferences(user.profile || {});

        const isTeamUser = user.role === "Owner" || user.role === "Editor";
        if (adminPanelBtn) {
            adminPanelBtn.classList.toggle("hidden", !isTeamUser);
        }
        updateAdminRoleUI(user.role);

        if (autoNavigate) {
            if (isTeamUser) {
                fetchDBStats();
                loadAdminAnalytics();
                if (user.role === "Owner") loadTeamMembers();
                switchScreen(adminScreen);
            } else {
                switchScreen(landingScreen);
            }
        }
        applyLanguage();
        renderLiveNews();
    }

    function updateAdminRoleUI(role) {
        const isOwner = role === "Owner";
        const isEditor = role === "Editor";
        if (adminRolePill) {
            if (isOwner) {
                adminRolePill.textContent = "Owner • Full Access";
                adminRolePill.className = "admin-role-pill owner";
                adminRolePill.classList.remove("hidden");
            } else if (isEditor) {
                adminRolePill.textContent = "Editor • Content Access";
                adminRolePill.className = "admin-role-pill editor";
                adminRolePill.classList.remove("hidden");
            } else {
                adminRolePill.classList.add("hidden");
            }
        }
        if (editorAccessNotice) {
            editorAccessNotice.classList.toggle("hidden", !isEditor);
        }
        if (teamManagementCard) {
            teamManagementCard.classList.toggle("hidden", !isOwner);
        }
    }

    function switchTeamModalTab(mode) {
        const isSetup = mode === "setup";
        if (tabTeamSignIn) tabTeamSignIn.classList.toggle("active", !isSetup);
        if (tabOwnerSetup) tabOwnerSetup.classList.toggle("active", isSetup);
        if (teamLoginForm) teamLoginForm.classList.toggle("hidden", isSetup);
        if (ownerSetupForm) ownerSetupForm.classList.toggle("hidden", !isSetup);
    }

    async function openTeamPortalModal() {
        if (!adminPasscodeModal) return;
        adminPasscodeModal.classList.remove("hidden");
        if (teamLoginStatus) teamLoginStatus.classList.add("hidden");
        if (ownerSetupStatus) ownerSetupStatus.classList.add("hidden");
        if (teamLoginIdentifier) teamLoginIdentifier.value = "";
        if (teamLoginPassword) teamLoginPassword.value = "";

        let hasOwner = true;
        try {
            const res = await fetch("/api/admin/setup-status");
            if (res.ok) {
                const data = await res.json();
                hasOwner = Boolean(data.has_owner);
            }
        } catch (err) {}

        if (tabOwnerSetup) {
            tabOwnerSetup.classList.toggle("hidden", hasOwner);
        }
        switchTeamModalTab(hasOwner ? "login" : "setup");
        if (hasOwner && teamLoginIdentifier) teamLoginIdentifier.focus();
    }

    // Role Cards for Guest Mode & Team Admin Portal
    document.querySelectorAll(".role-card").forEach(card => {
        card.addEventListener("click", () => {
            const role = card.dataset.role;
            if (role === "Admin") {
                openTeamPortalModal();
            } else {
                loginUserGuest(role);
            }
        });
    });

    if (tabTeamSignIn) tabTeamSignIn.addEventListener("click", () => switchTeamModalTab("login"));
    if (tabOwnerSetup) tabOwnerSetup.addEventListener("click", () => switchTeamModalTab("setup"));
    const cancelBtn = document.getElementById("cancelAdminPasscode");
    if (cancelBtn) cancelBtn.addEventListener("click", () => adminPasscodeModal.classList.add("hidden"));
    if (cancelOwnerSetup) cancelOwnerSetup.addEventListener("click", () => adminPasscodeModal.classList.add("hidden"));

    if (teamForgotPasswordBtn) {
        teamForgotPasswordBtn.addEventListener("click", () => {
            adminPasscodeModal.classList.add("hidden");
            const idVal = (teamLoginIdentifier?.value || "").trim();
            if (forgotEmailInput) forgotEmailInput.value = idVal;
            if (resetCodeInput) resetCodeInput.value = "";
            if (resetNewPasswordInput) resetNewPasswordInput.value = "";
            if (resetConfirmPasswordInput) resetConfirmPasswordInput.value = "";
            if (forgotResetForm) forgotResetForm.classList.add("hidden");
            if (forgotStatusMessage) forgotStatusMessage.classList.add("hidden");
            switchAuthTab("forgot");
            if (forgotEmailInput) forgotEmailInput.focus();
        });
    }

    if (teamLoginForm) {
        teamLoginForm.addEventListener("submit", async (e) => {
            e.preventDefault();
            const identifier = (teamLoginIdentifier?.value || "").trim();
            const password = teamLoginPassword?.value || "";
            showAuthStatus(teamLoginStatus, "Verifying team credentials...", "info");
            try {
                const res = await fetch("/api/auth/login", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ email: identifier, password: password })
                });
                const data = await res.json();
                if (!res.ok) {
                    showAuthStatus(teamLoginStatus, data.detail || "Invalid username/email or password.", "error");
                    return;
                }
                if (data.user.role !== "Owner" && data.user.role !== "Editor") {
                    showAuthStatus(teamLoginStatus, "This account is a Student/Parent profile, not a team Owner/Editor account.", "error");
                    return;
                }
                adminPasscode = "";
                adminPasscodeModal.classList.add("hidden");
                onUserAuthenticated(data.user, true, false);
            } catch (err) {
                showAuthStatus(teamLoginStatus, "Server connection error. Please try again.", "error");
            }
        });
    }

    if (ownerSetupForm) {
        ownerSetupForm.addEventListener("submit", async (e) => {
            e.preventDefault();
            const payload = {
                setup_key: document.getElementById("ownerSetupKey").value.trim(),
                full_name: document.getElementById("ownerFullName").value.trim(),
                username: document.getElementById("ownerUsername").value.trim(),
                email: document.getElementById("ownerEmail").value.trim(),
                password: document.getElementById("ownerPassword").value
            };
            showAuthStatus(ownerSetupStatus, "Creating Owner account...", "info");
            try {
                const res = await fetch("/api/admin/setup-owner", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify(payload)
                });
                const data = await res.json();
                if (!res.ok) {
                    showAuthStatus(ownerSetupStatus, data.detail || "Owner setup failed.", "error");
                    return;
                }
                adminPasscode = "";
                adminPasscodeModal.classList.add("hidden");
                ownerSetupForm.reset();
                onUserAuthenticated(data.user, true, true);
            } catch (err) {
                showAuthStatus(ownerSetupStatus, "Server connection error.", "error");
            }
        });
    }

    async function loadTeamMembers() {
        if (!teamMembersList || !currentUser || currentUser.role !== "Owner") return;
        try {
            const res = await fetch("/api/admin/team", {
                headers: getAdminAuthHeaders(false)
            });
            if (!res.ok) return;
            const data = await res.json();
            const members = data.members || [];
            if (teamCountBadge) teamCountBadge.textContent = `${members.length} Member${members.length === 1 ? "" : "s"}`;

            teamMembersList.innerHTML = members.map(m => {
                const isSelf = currentUser && m.id === currentUser.id;
                const statusBadge = m.is_active
                    ? `<span class="team-status-pill active">Active</span>`
                    : `<span class="team-status-pill inactive">Disabled</span>`;
                const roleBadge = m.role === "Owner"
                    ? `<span class="admin-role-pill owner sm">Owner</span>`
                    : `<span class="admin-role-pill editor sm">Editor</span>`;
                return `
                    <div class="team-member-row">
                        <div class="team-member-info">
                            <div class="team-member-title">
                                <strong>${escapeHtmlText(m.full_name)}</strong>
                                <span class="team-username-tag">@${escapeHtmlText(m.username || "user")}</span>
                                ${roleBadge}
                                ${statusBadge}
                            </div>
                            <div class="team-member-email"><i class="fa-solid fa-envelope"></i> ${escapeHtmlText(m.email)}</div>
                        </div>
                        <div class="team-member-actions">
                            ${!isSelf ? `
                                <button type="button" class="btn-pref-action" data-team-toggle="${m.id}" data-next-active="${m.is_active ? "false" : "true"}">
                                    ${m.is_active ? "Disable" : "Enable"}
                                </button>
                                <button type="button" class="btn-pref-action danger" data-team-delete="${m.id}" title="Remove team account">
                                    <i class="fa-solid fa-trash-can"></i>
                                </button>
                            ` : `<span style="font-size:0.74rem; color:#94a3b8;">You</span>`}
                        </div>
                    </div>
                `;
            }).join("");

            teamMembersList.querySelectorAll("[data-team-toggle]").forEach(btn => {
                btn.addEventListener("click", async () => {
                    const uid = btn.dataset.teamToggle;
                    const nextActive = btn.dataset.nextActive === "true";
                    const res = await fetch(`/api/admin/team/${uid}`, {
                        method: "PUT",
                        headers: getAdminAuthHeaders(true),
                        body: JSON.stringify({ is_active: nextActive })
                    });
                    const data = await res.json();
                    if (res.ok) {
                        if (teamMgmtStatus) teamMgmtStatus.innerHTML = `<span style="color:#10b981;">${escapeHtmlText(data.message)}</span>`;
                        loadTeamMembers();
                    } else if (teamMgmtStatus) {
                        teamMgmtStatus.innerHTML = `<span style="color:#ef4444;">${escapeHtmlText(data.detail || "Update failed.")}</span>`;
                    }
                });
            });

            teamMembersList.querySelectorAll("[data-team-delete]").forEach(btn => {
                btn.addEventListener("click", async () => {
                    if (!confirm("Remove this team member's account? They will immediately lose portal access.")) return;
                    const uid = btn.dataset.teamDelete;
                    const res = await fetch(`/api/admin/team/${uid}`, {
                        method: "DELETE",
                        headers: getAdminAuthHeaders(false)
                    });
                    const data = await res.json();
                    if (res.ok) {
                        if (teamMgmtStatus) teamMgmtStatus.innerHTML = `<span style="color:#10b981;">${escapeHtmlText(data.message)}</span>`;
                        loadTeamMembers();
                    } else if (teamMgmtStatus) {
                        teamMgmtStatus.innerHTML = `<span style="color:#ef4444;">${escapeHtmlText(data.detail || "Remove failed.")}</span>`;
                    }
                });
            });
        } catch (err) {}
    }

    if (createTeamMemberForm) {
        createTeamMemberForm.addEventListener("submit", async (e) => {
            e.preventDefault();
            const payload = {
                full_name: document.getElementById("teamFullName").value.trim(),
                username: document.getElementById("teamUsername").value.trim(),
                email: document.getElementById("teamEmail").value.trim(),
                password: document.getElementById("teamPassword").value,
                role: document.getElementById("teamRole").value
            };
            if (teamMgmtStatus) teamMgmtStatus.innerHTML = `<span style="color:var(--primary-text);">Creating team account...</span>`;
            try {
                const res = await fetch("/api/admin/team", {
                    method: "POST",
                    headers: getAdminAuthHeaders(true),
                    body: JSON.stringify(payload)
                });
                const data = await res.json();
                if (!res.ok) {
                    if (teamMgmtStatus) teamMgmtStatus.innerHTML = `<span style="color:#ef4444;">${escapeHtmlText(data.detail || "Failed to create team member.")}</span>`;
                    return;
                }
                if (teamMgmtStatus) teamMgmtStatus.innerHTML = `<span style="color:#10b981;"><i class="fa-solid fa-check-circle"></i> ${escapeHtmlText(data.message)}</span>`;
                createTeamMemberForm.reset();
                loadTeamMembers();
            } catch (err) {
                if (teamMgmtStatus) teamMgmtStatus.innerHTML = `<span style="color:#ef4444;">Server connection error.</span>`;
            }
        });
    }

    function loginUserGuest(role) {
        currentUserRole = role;
        currentUser = null;
        isNewProfileSession = false;
        activeRoleBadge.innerHTML = `<i class="fa-solid fa-user"></i> ${role} Guest`;
        welcomeHeading.textContent = `Welcome, ${role}! 👋`;
        if (sidebarUserName) sidebarUserName.textContent = "Guest User";
        if (sidebarUserRole) sidebarUserRole.textContent = `${role} Mode (Not saved)`;
        if (sidebarAvatarCircle) sidebarAvatarCircle.textContent = "G";

        renderSavedMarksheetState(null);
        resetCollegePredictorState();

        if (role === "Admin") {
            adminPanelBtn.classList.remove("hidden");
            fetchDBStats();
            loadAdminAnalytics();
            switchScreen(adminScreen);
        } else {
            adminPanelBtn.classList.add("hidden");
            switchScreen(landingScreen);
        }
        applyLanguage();
        renderLiveNews();
    }

    function clearAuthCredentialFields() {
        [
            loginUserForm,
            registerUserForm,
            teamLoginForm,
            forgotRequestForm,
            forgotResetForm,
            ownerSetupForm
        ].forEach(form => {
            if (form) {
                try { form.reset(); } catch (e) {}
            }
        });
        [
            "loginEmail", "loginPassword",
            "regFullName", "regEmail", "regPassword",
            "teamLoginIdentifier", "teamLoginPassword",
            "forgotEmail", "resetCodeInput", "resetNewPassword", "resetConfirmPassword",
            "ownerSetupKey", "ownerFullName", "ownerUsername", "ownerEmail", "ownerPassword"
        ].forEach(id => {
            const el = document.getElementById(id);
            if (el) el.value = "";
        });
        [loginStatusMessage, registerStatusMessage, forgotStatusMessage, teamLoginStatus, ownerSetupStatus].forEach(msg => {
            if (msg) {
                msg.textContent = "";
                msg.classList.add("hidden");
                msg.classList.remove("success", "error", "info");
            }
        });
        if (forgotResetForm) forgotResetForm.classList.add("hidden");
    }

    logoutBtn.addEventListener("click", () => {
        currentUser = null;
        currentUserRole = null;
        isNewProfileSession = false;
        authToken = null;
        currentSessionId = null;
        userSessions = [];
        localStorage.removeItem("entrance_sahaayi_token");
        document.body.classList.remove("admin-mode");
        if (historyTopicsList) historyTopicsList.innerHTML = `<div class="empty-history-text">Log in to save and resume your conversation topics across sessions.</div>`;
        renderSavedMarksheetState(null);
        resetCollegePredictorState();
        clearAuthCredentialFields();
        switchScreen(loginScreen);
    });

    adminPanelBtn.addEventListener("click", () => {
        fetchDBStats();
        loadAdminAnalytics();
        switchScreen(adminScreen);
    });

    function switchScreen(targetScreen) {
        if (targetScreen !== examDetailScreen && examVideoPlayer) {
            try {
                examVideoPlayer.pause();
            } catch (e) {}
        }
        [loginScreen, landingScreen, rankPredictorScreen, collegePredictorScreen, rankingsScreen, coursesScreen, collegeCompareScreen, collegeReviewsScreen, examDetailScreen, adminScreen, adminBroadcastScreen, vectorDbScreen, profileScreen].forEach(s => {
            if (s) {
                s.classList.add("hidden");
                s.classList.remove("active");
            }
        });
        if (targetScreen) {
            targetScreen.classList.remove("hidden");
            targetScreen.classList.add("active");
        }
        window.scrollTo(0, 0);

        // Automatically stop active conversation & readout when user returns to original landing page
        if (targetScreen === landingScreen || targetScreen === loginScreen) {
            stopActiveSreeConversation();
        }
    }

    function stopActiveSreeConversation() {
        stopAllSpeechAudio();
        isSreeListeningForQuery = false;
        if (typeof sreeQueryTimeout !== 'undefined' && sreeQueryTimeout) {
            clearTimeout(sreeQueryTimeout);
            sreeQueryTimeout = null;
        }
        if (typeof closeSreeOverlay === 'function') {
            closeSreeOverlay();
        }
        if (typeof updateSreeStatus === 'function') {
            updateSreeStatus(`Listening for <strong>"Hey Sree"</strong>...`);
        }
    }

    // -------------------------------------------------------------
    // CHAT HISTORY & TOPICS SIDEBAR FUNCTIONS (ChatGPT / Gemini style)
    // -------------------------------------------------------------
    if (toggleHistorySidebarBtn) {
        toggleHistorySidebarBtn.addEventListener("click", () => {
            chatHistorySidebar.classList.add("open");
            sidebarOverlay.classList.add("active");
            if (currentUser) fetchUserSessions();
        });
    }

    if (closeSidebarBtn) {
        closeSidebarBtn.addEventListener("click", closeSidebar);
    }

    if (sidebarOverlay) {
        sidebarOverlay.addEventListener("click", closeSidebar);
    }

    function closeSidebar() {
        if (chatHistorySidebar) chatHistorySidebar.classList.remove("open");
        if (sidebarOverlay) sidebarOverlay.classList.remove("active");
    }

    if (newChatSessionBtn) {
        newChatSessionBtn.addEventListener("click", () => {
            startNewChatTopic();
            closeSidebar();
        });
    }

    function startNewChatTopic() {
        currentSessionId = null;
        currentExamContext = null;
        examChatHistory.innerHTML = `
            <div class="message bot-message">
                <div class="avatar"><i class="fa-solid fa-robot"></i></div>
                <div class="message-content">
                    <div class="sender-name">Entrance Sahaayi ${t("assistant")} (${currentUserRole || 'Student'} Mode)</div>
                    <p>Started a new topic! Ask me anything about entrance exams, eligibility criteria, subject weightage, seat allocation, or career guidance.</p>
                </div>
            </div>
        `;
        renderHistorySessionsList();
    }

    async function fetchUserSessions() {
        if (!authToken) {
            if (historyTopicsList) {
                historyTopicsList.innerHTML = `<div class="empty-history-text"><i class="fa-solid fa-lock"></i><br>Log in to view your saved topics and chat history like ChatGPT & Gemini!</div>`;
            }
            return;
        }

        try {
            const res = await fetch("/api/chat/sessions", {
                headers: { "X-User-Token": authToken }
            });
            if (res.ok) {
                const data = await res.json();
                userSessions = data.sessions || [];
                renderHistorySessionsList();
            }
        } catch (e) {
            console.error("Error fetching sessions:", e);
        }
    }

    function renderHistorySessionsList() {
        if (!historyTopicsList) return;
        if (!authToken) {
            historyTopicsList.innerHTML = `<div class="empty-history-text"><i class="fa-solid fa-lock"></i><br>Log in to save and resume your conversation topics across sessions!</div>`;
            return;
        }
        if (userSessions.length === 0) {
            historyTopicsList.innerHTML = `<div class="empty-history-text"><i class="fa-solid fa-comments"></i><br>No saved chat topics yet.<br>Click "+ New Chat Topic" to start one!</div>`;
            return;
        }

        historyTopicsList.innerHTML = "";
        userSessions.forEach(sess => {
            const item = document.createElement("div");
            item.className = `topic-item ${sess.id === currentSessionId ? "active" : ""}`;
            
            const timeFormatted = new Date(sess.updated_at || sess.created_at).toLocaleDateString(undefined, { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' });

            item.innerHTML = `
                <div class="topic-main-info" onclick="selectChatSession('${sess.id}')">
                    <i class="fa-solid fa-message topic-icon"></i>
                    <div class="topic-text-group">
                        <span class="topic-title-text" title="${escapeQuotes(sess.title)}">${sess.title}</span>
                        <span class="topic-time-sub">${sess.exam_context ? sess.exam_context + ' • ' : ''}${timeFormatted}</span>
                    </div>
                </div>
                <div class="topic-actions">
                    <button class="btn-topic-action" onclick="event.stopPropagation(); renameTopicSession('${sess.id}', '${escapeQuotes(sess.title)}')" title="Rename Topic"><i class="fa-solid fa-pen"></i></button>
                    <button class="btn-topic-action delete" onclick="event.stopPropagation(); deleteTopicSession('${sess.id}')" title="Delete Topic"><i class="fa-solid fa-trash-can"></i></button>
                </div>
            `;
            historyTopicsList.appendChild(item);
        });
    }

    window.selectChatSession = async function(sessionId) {
        if (!authToken) return;
        try {
            const res = await fetch(`/api/chat/sessions/${sessionId}`, {
                headers: { "X-User-Token": authToken }
            });

            if (res.ok) {
                const data = await res.json();
                const session = data.session;
                currentSessionId = session.id;
                currentExamContext = session.exam_context;

                // Render session messages into chat screen
                examChatHistory.innerHTML = "";
                if (session.messages && session.messages.length > 0) {
                    session.messages.forEach(msg => {
                        appendMessage(msg.sender, msg.content, session.persona || currentUserRole, msg.sources, msg.confidence, msg.is_faq);
                    });
                } else {
                    appendMessage("bot", `Resuming topic: "${session.title}". Ask your follow-up questions!`, currentUserRole);
                }

                // If session is tied to specific exam, update UI header labels
                if (currentExamContext && EXAM_SUMMARIES[currentExamContext]) {
                    detailExamTitle.textContent = currentExamContext;
                    detailExamStream.textContent = EXAM_SUMMARIES[currentExamContext].stream;
                    chatExamContextName.textContent = currentExamContext;
                    examSummaryBody.innerHTML = getExamSummary(currentExamContext);
                } else {
                    detailExamTitle.textContent = session.title;
                    detailExamStream.textContent = "AI Guidance Topic";
                    chatExamContextName.textContent = session.title;
                }

                renderHistorySessionsList();
                closeSidebar();
                setExamDetailMediaVisibility(Boolean(currentExamContext));
                switchScreen(examDetailScreen);
            }
        } catch (e) {
            console.error("Error loading chat session:", e);
        }
    };

    window.renameTopicSession = async function(sessionId, oldTitle) {
        const newTitle = prompt("Enter new title for this topic:", oldTitle);
        if (!newTitle || !newTitle.trim()) return;

        try {
            const res = await fetch(`/api/chat/sessions/${sessionId}`, {
                method: "PUT",
                headers: { "Content-Type": "application/json", "X-User-Token": authToken },
                body: JSON.stringify({ title: newTitle.trim() })
            });

            if (res.ok) {
                fetchUserSessions();
            }
        } catch (e) {
            console.error("Failed to rename session:", e);
        }
    };

    window.deleteTopicSession = async function(sessionId) {
        if (!confirm("Are you sure you want to delete this conversation topic?")) return;

        try {
            const res = await fetch(`/api/chat/sessions/${sessionId}`, {
                method: "DELETE",
                headers: { "X-User-Token": authToken }
            });

            if (res.ok) {
                if (currentSessionId === sessionId) {
                    startNewChatTopic();
                }
                fetchUserSessions();
            }
        } catch (e) {
            console.error("Failed to delete session:", e);
        }
    };

    checkStoredAuth();


    // -------------------------------------------------------------
    // 2. PATHWAY 1: TARGET ENTRANCE SELECTION (DROPDOWN)
    // -------------------------------------------------------------
    examDropdown.addEventListener("change", () => {
        if (examDropdown.value) {
            goToExamBtn.disabled = false;
        }
    });

    goToExamBtn.addEventListener("click", () => {
        const selectedExam = examDropdown.value;
        if (selectedExam) {
            openExamDetail(selectedExam);
        }
    });

    function setExamDetailMediaVisibility(showMedia) {
        const mediaLayout = document.querySelector("#examDetailScreen .exam-content-layout");
        if (mediaLayout) {
            mediaLayout.classList.toggle("hidden", !showMedia);
        }
        if (examDetailScreen) {
            examDetailScreen.classList.toggle("chat-only-mode", !showMedia);
        }
        if (!showMedia && examVideoPlayer) {
            try {
                examVideoPlayer.pause();
                examVideoPlayer.removeAttribute("src");
                examVideoPlayer.load();
            } catch (e) {}
        }
    }

    const VIDEO_LANGUAGE_META = {
        "en-IN": {
            label: "English",
            title: "Explainer Video Not Available in English",
            sub: (exam) => `No English explainer video has been uploaded for <strong>${escapeHtmlText(exam)}</strong> yet.`,
            badge: "English Video Pending",
            note: (title) => `Showing <strong>English</strong> explainer video${title ? ` • ${escapeHtmlText(title)}` : ""}.`,
            defaultNote: "Explainer videos match your currently selected language."
        },
        "hi-IN": {
            label: "हिंदी (Hindi)",
            title: "हिंदी में एक्सप्लेनर वीडियो उपलब्ध नहीं है",
            sub: (exam) => `<strong>${escapeHtmlText(exam)}</strong> के लिए अभी तक हिंदी एक्सप्लेनर वीडियो अपलोड नहीं किया गया है।`,
            badge: "हिंदी वीडियो प्रतीक्षित",
            note: (title) => `<strong>हिंदी</strong> एक्सप्लेनर वीडियो दिखाया जा रहा है${title ? ` • ${escapeHtmlText(title)}` : ""}।`,
            defaultNote: "एक्सप्लेनर वीडियो आपकी चुनी गई भाषा के अनुसार दिखाई देते हैं।"
        },
        "ml-IN": {
            label: "മലയാളം (Malayalam)",
            title: "മലയാളത്തിൽ എക്സ്പ്ലെയ്നർ വീഡിയോ ലഭ്യമല്ല",
            sub: (exam) => `<strong>${escapeHtmlText(exam)}</strong> എന്നതിനായി മലയാളം എക്സ്പ്ലെയ്നർ വീഡിയോ ഇതുവരെ അപ്‌ലോഡ് ചെയ്തിട്ടില്ല.`,
            badge: "മലയാളം വീഡിയോ ഉടൻ വരും",
            note: (title) => `<strong>മലയാളം</strong> എക്സ്പ്ലെയ്നർ വീഡിയോ കാണിക്കുന്നു${title ? ` • ${escapeHtmlText(title)}` : ""}.`,
            defaultNote: "നിങ്ങൾ തിരഞ്ഞെടുത്ത ഭാഷയിലുള്ള എക്സ്പ്ലെയ്നർ വീഡിയോകൾ മാത്രമേ ഇവിടെ കാണിക്കുകയുള്ളൂ."
        },
        "ta-IN": {
            label: "தமிழ் (Tamil)",
            title: "தமிழில் விளக்க வீடியோ இல்லை",
            sub: (exam) => `<strong>${escapeHtmlText(exam)}</strong> தேர்வுக்கான தமிழ் விளக்க வீடியோ இன்னும் பதிவேற்றப்படவில்லை.`,
            badge: "தமிழ் வீடியோ நிலுவையில் உள்ளது",
            note: (title) => `<strong>தமிழ்</strong> விளக்க வீடியோ காண்பிக்கப்படுகிறது${title ? ` • ${escapeHtmlText(title)}` : ""}.`,
            defaultNote: "நீங்கள் தேர்ந்தெடுத்த மொழிக்கான விளக்க வீடியோக்கள் மட்டுமே காட்டப்படும்."
        },
        "te-IN": {
            label: "తెలుగు (Telugu)",
            title: "తెలుగులో వివరణాత్మక వీడియో అందుబాటులో లేదు",
            sub: (exam) => `<strong>${escapeHtmlText(exam)}</strong> కోసం తెలుగు వివరణాత్మక వీడియో ఇంకా అప్‌లోడ్ చేయబడలేదు.`,
            badge: "తెలుగు వీడియో పెండింగ్‌లో ఉంది",
            note: (title) => `<strong>తెలుగు</strong> వివరణాత్మక వీడియో చూపబడుతోంది${title ? ` • ${escapeHtmlText(title)}` : ""}.`,
            defaultNote: "మీరు ఎంచుకున్న భాషకు సంబంధించిన వివరణాత్మక వీడియోలు మాత్రమే ఇక్కడ కనిపిస్తాయి."
        }
    };

    function normalizeVideoLang(lang) {
        const raw = String(lang || "").trim().toLowerCase();
        if (raw === "ml" || raw === "ml-in" || raw === "malayalam") return "ml-IN";
        if (raw === "hi" || raw === "hi-in" || raw === "hindi") return "hi-IN";
        if (raw === "ta" || raw === "ta-in" || raw === "tamil") return "ta-IN";
        if (raw === "te" || raw === "te-in" || raw === "telugu") return "te-IN";
        return "en-IN";
    }

    function isPlayableVideo(video) {
        if (!video || !video.video_url) return false;
        const url = String(video.video_url).trim();
        if (!url || url.toLowerCase().includes("placeholder")) return false;
        if (video.file_exists === false) return false;
        if (String(video.duration || "").toLowerCase().includes("pending")) return false;
        return true;
    }

    function renderExamVideoForLanguage(examName) {
        if (!examVideoPlayer || !videoPlaceholder) return;
        const targetExam = String(examName || "").trim().toLowerCase();
        const targetLang = normalizeVideoLang(currentLanguage);
        const langMeta = VIDEO_LANGUAGE_META[targetLang] || VIDEO_LANGUAGE_META["en-IN"];

        const matchedVideo = uploadedVideos.slice().reverse().find(video =>
            isPlayableVideo(video) &&
            String(video.exam || "").trim().toLowerCase() === targetExam &&
            normalizeVideoLang(video.language) === targetLang
        );

        if (matchedVideo) {
            examVideoPlayer.src = matchedVideo.video_url;
            examVideoPlayer.classList.remove("hidden");
            videoPlaceholder.classList.add("hidden");
            if (videoNote) {
                videoNote.innerHTML = `<i class="fa-solid fa-language"></i> ${langMeta.note(matchedVideo.title)}`;
            }
        } else {
            try {
                examVideoPlayer.pause();
                examVideoPlayer.removeAttribute("src");
                examVideoPlayer.load();
            } catch (e) {}
            examVideoPlayer.classList.add("hidden");
            videoPlaceholder.classList.remove("hidden");
            if (videoPlaceholderTitle) {
                videoPlaceholderTitle.textContent = langMeta.title;
            }
            if (videoPlaceholderSub) {
                videoPlaceholderSub.innerHTML = langMeta.sub(examName);
            } else if (videoExamNameLabel) {
                videoExamNameLabel.textContent = examName;
            }
            if (videoPlaceholderBadge) {
                videoPlaceholderBadge.innerHTML = `<i class="fa-solid fa-clock"></i> ${escapeHtmlText(langMeta.badge)}`;
            }
            if (videoNote) {
                videoNote.innerHTML = `<i class="fa-solid fa-info-circle"></i> ${langMeta.defaultNote}`;
            }
        }
    }

    function renderAdminUploadedVideosList() {
        if (!adminUploadedVideosList) return;
        const realVideos = uploadedVideos.filter(isPlayableVideo).slice().reverse();
        if (realVideos.length === 0) {
            adminUploadedVideosList.innerHTML = `<p class="card-desc" style="font-size:0.82rem; margin:0;">No real explainer videos uploaded yet. Uploaded videos will be listed here with their assigned language.</p>`;
            return;
        }
        adminUploadedVideosList.innerHTML = `
            <div style="font-size:0.82rem; font-weight:700; color:var(--text-secondary); margin-bottom:6px;">
                <i class="fa-solid fa-film"></i> Uploaded Videos (${realVideos.length})
            </div>
            <div style="display:flex; flex-direction:column; gap:6px;">
                ${realVideos.map(v => {
                    const code = normalizeVideoLang(v.language);
                    const label = (VIDEO_LANGUAGE_META[code] && VIDEO_LANGUAGE_META[code].label) || v.language_label || code;
                    return `<div style="display:flex; align-items:center; justify-content:space-between; gap:8px; padding:8px 10px; border:1px solid var(--bg-card-border); border-radius:8px; background:var(--bg-subtle); font-size:0.82rem;">
                        <div style="min-width:0;">
                            <div style="font-weight:600; color:var(--text-primary); overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">${escapeHtmlText(v.title || v.exam)}</div>
                            <div style="color:var(--text-secondary); font-size:0.76rem;">${escapeHtmlText(v.exam)}${v.duration ? ` • ${escapeHtmlText(v.duration)}` : ""}</div>
                        </div>
                        <span style="flex-shrink:0; padding:3px 8px; border-radius:999px; font-size:0.74rem; font-weight:600; background:rgba(30,58,138,0.12); color:var(--primary-text, #1E3A8A); border:1px solid rgba(30,58,138,0.25);">${escapeHtmlText(label)}</span>
                    </div>`;
                }).join("")}
            </div>
        `;
    }

    function openExamDetail(examName, showMedia = true) {
        currentExamContext = examName;
        setExamDetailMediaVisibility(showMedia);
        const info = EXAM_SUMMARIES[examName] || {
            stream: "General Stream",
            title: `${examName} Overview`,
            videoUrl: "/static/videos/placeholder.mp4",
            summaryHtml: `<p>Official information extracted from ingested brochures.</p>`
        };

        detailExamTitle.textContent = examName;
        detailExamStream.textContent = info.stream;
        if (videoExamNameLabel) videoExamNameLabel.textContent = examName;
        examSummaryBody.innerHTML = getExamSummary(examName);
        chatExamContextName.textContent = examName;
        chatExamWelcomeName.textContent = examName;

        if (showMedia) {
            renderExamVideoForLanguage(examName);
        }

        // Reset Chat
        examChatHistory.innerHTML = `
            <div class="message bot-message">
                <div class="avatar"><i class="fa-solid fa-robot"></i></div>
                <div class="message-content">
                    <div class="sender-name">Entrance Sahaayi ${t("assistant")} (${currentUserRole} Mode)</div>
                    <p>${t("greeting", examName)}</p>
                </div>
            </div>
        `;

        switchScreen(examDetailScreen);
    }

    // Navigation: Back to Welcome / Landing Page from Exam Detail Screen
    if (backToLandingFromExam) {
        backToLandingFromExam.addEventListener("click", () => {
            if (examVideoPlayer) {
                try {
                    examVideoPlayer.pause();
                    examVideoPlayer.removeAttribute("src");
                    examVideoPlayer.load();
                } catch (e) {}
            }
            stopActiveSreeConversation();
            switchScreen(landingScreen);
        });
    }

    // Navigation: Exit Admin Mode back to Main Login / Authentication Portal
    if (backToLandingFromAdmin) {
        backToLandingFromAdmin.addEventListener("click", () => {
            adminPasscode = "";
            currentUserRole = null;
            currentUser = null;
            isNewProfileSession = false;
            authToken = null;
            currentSessionId = null;
            userSessions = [];
            localStorage.removeItem("entrance_sahaayi_token");
            document.body.classList.remove("admin-mode");
            if (adminPanelBtn) adminPanelBtn.classList.add("hidden");
            clearAuthCredentialFields();
            stopActiveSreeConversation();
            switchScreen(loginScreen);
        });
    }


    // -------------------------------------------------------------
    // 3. PATHWAY 2: MARKSHEET UPLOAD & CAREER GUIDANCE (BOTTOM OF LANDING)
    // -------------------------------------------------------------
    if (marksheetDropZone) {
        marksheetDropZone.addEventListener("click", () => marksheetFileInput.click());
        marksheetDropZone.addEventListener("dragover", (e) => {
            e.preventDefault();
            marksheetDropZone.classList.add("drag-over");
        });
        marksheetDropZone.addEventListener("dragleave", () => {
            marksheetDropZone.classList.remove("drag-over");
        });
        marksheetDropZone.addEventListener("drop", (e) => {
            e.preventDefault();
            marksheetDropZone.classList.remove("drag-over");
            if (e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files.length > 0) {
                uploadMarksheetFile(e.dataTransfer.files[0]);
            }
        });
    }

    if (marksheetFileInput) {
        marksheetFileInput.addEventListener("change", (e) => {
            if (e.target.files.length > 0) {
                uploadMarksheetFile(e.target.files[0]);
            }
        });
    }

    function escapeHtmlText(value) {
        return String(value ?? "")
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;")
            .replace(/'/g, "&#39;");
    }

    function resetAnalyzerOutputPlaceholder() {
        if (!landingAnalyzerOutput) return;
        landingAnalyzerOutput.innerHTML = `
            <div class="empty-state-box">
                <i class="fa-solid fa-graduation-cap empty-icon"></i>
                <p>Upload your marksheet or submit your marks on the left to receive AI-evaluated entrance recommendations grounded in official brochures.</p>
            </div>
        `;
    }

    function renderSavedMarksheetState(profile) {
        if (marksheetImagePreview) {
            marksheetImagePreview.classList.add("hidden");
            marksheetImagePreview.innerHTML = "";
        }
        if (marksheetUploadStatus) marksheetUploadStatus.innerHTML = "";

        if (!currentUser || !authToken) {
            if (savedMarksheetBanner) {
                savedMarksheetBanner.classList.add("hidden");
                savedMarksheetBanner.innerHTML = "";
            }
            if (guestMarksheetNotice) {
                guestMarksheetNotice.classList.remove("hidden");
            }
            resetAnalyzerOutputPlaceholder();
            return;
        }

        if (guestMarksheetNotice) {
            guestMarksheetNotice.classList.add("hidden");
        }

        const hasMarks = profile && (profile.marksheet_saved || profile.class12_marks !== undefined && profile.class12_marks !== null || profile.stream);
        if (!hasMarks) {
            if (savedMarksheetBanner) {
                savedMarksheetBanner.classList.add("hidden");
                savedMarksheetBanner.innerHTML = "";
            }
            resetAnalyzerOutputPlaceholder();
            return;
        }

        // Pre-fill manual form fields from saved profile for convenience
        const streamEl = document.getElementById("anStream");
        const marksEl = document.getElementById("anClass12");
        const phyMathEl = document.getElementById("anMathPhysics");
        const bioEl = document.getElementById("anBio");
        const interestsEl = document.getElementById("anInterests");
        const budgetEl = document.getElementById("anBudget");

        if (streamEl && profile.stream) streamEl.value = profile.stream;
        if (marksEl && profile.class12_marks !== undefined && profile.class12_marks !== null) marksEl.value = profile.class12_marks;
        if (phyMathEl && (profile.physics || profile.math)) phyMathEl.value = profile.physics || profile.math;
        if (bioEl && profile.bio) bioEl.value = profile.bio;
        if (interestsEl && Array.isArray(profile.interests)) interestsEl.value = profile.interests.join(", ");
        if (budgetEl && profile.budget) budgetEl.value = profile.budget;

        if (savedMarksheetBanner) {
            const subjectBits = [];
            if (profile.physics !== null && profile.physics !== undefined && profile.physics !== 0) subjectBits.push(`Phy: ${escapeHtmlText(profile.physics)}%`);
            if (profile.chemistry !== null && profile.chemistry !== undefined && profile.chemistry !== 0) subjectBits.push(`Chem: ${escapeHtmlText(profile.chemistry)}%`);
            if (profile.math !== null && profile.math !== undefined && profile.math !== 0) subjectBits.push(`Math: ${escapeHtmlText(profile.math)}%`);
            if (profile.bio !== null && profile.bio !== undefined && profile.bio !== 0) subjectBits.push(`Bio: ${escapeHtmlText(profile.bio)}%`);

            const sourceLabel = profile.marksheet_filename ? escapeHtmlText(profile.marksheet_filename) : "Saved Profile";
            const uploadedDate = profile.marksheet_uploaded_at ? new Date(profile.marksheet_uploaded_at).toLocaleDateString() : "";

            savedMarksheetBanner.innerHTML = `
                <div class="saved-marksheet-header">
                    <span><i class="fa-solid fa-bookmark"></i> Saved Marksheet in Profile</span>
                    <button type="button" id="clearSavedMarksheetBtn" class="btn-clear-marksheet"><i class="fa-solid fa-trash-can"></i> Clear</button>
                </div>
                <div class="saved-marksheet-meta">
                    <span><strong>Source:</strong> ${sourceLabel}</span>
                    ${profile.stream ? `<span><strong>Stream:</strong> ${escapeHtmlText(profile.stream)}</span>` : ""}
                    ${profile.class12_marks !== null && profile.class12_marks !== undefined ? `<span><strong>Overall:</strong> ${escapeHtmlText(profile.class12_marks)}%</span>` : ""}
                    ${subjectBits.length ? `<span><strong>Subjects:</strong> ${subjectBits.join(", ")}</span>` : ""}
                    ${uploadedDate ? `<span><strong>Updated:</strong> ${escapeHtmlText(uploadedDate)}</span>` : ""}
                </div>
                <div class="saved-marksheet-note"><i class="fa-solid fa-shield-halved"></i> Only extracted marks & text are saved (raw file is deleted immediately). Sree AI uses this in your follow-up chats.</div>
            `;
            savedMarksheetBanner.classList.remove("hidden");

            const clearBtn = document.getElementById("clearSavedMarksheetBtn");
            if (clearBtn) {
                clearBtn.addEventListener("click", clearSavedMarksheet);
            }
        }

        if (Array.isArray(profile.recommendations) && profile.recommendations.length > 0) {
            renderAnalyzerResults({
                student_summary: {
                    stream: profile.stream || "N/A",
                    class12_marks: profile.class12_marks !== null && profile.class12_marks !== undefined ? `${profile.class12_marks}%` : "N/A",
                    top_interests: profile.interests || [],
                    budget_tier: profile.budget || "Govt / Merit"
                },
                recommendations: profile.recommendations,
                extracted_snippet: profile.marksheet_snippet || "",
                guidance_note: "Restored from your saved profile. Sree AI can reference these extracted marks and text in your conversations."
            });
        }
    }

    async function clearSavedMarksheet() {
        if (!authToken) return;
        try {
            const res = await fetch("/api/profile/marksheet", {
                method: "DELETE",
                headers: { "X-User-Token": authToken }
            });
            if (res.ok) {
                const data = await res.json();
                if (currentUser) currentUser.profile = data.profile || {};
                renderSavedMarksheetState(data.profile || {});
                if (marksheetUploadStatus) {
                    marksheetUploadStatus.innerHTML = `<span style="color:var(--primary-text);"><i class="fa-solid fa-circle-info"></i> Saved marksheet data cleared from your profile.</span>`;
                }
            }
        } catch (err) {
            if (marksheetUploadStatus) {
                marksheetUploadStatus.innerHTML = `<span style="color:#ef4444;">Could not clear saved marksheet data.</span>`;
            }
        }
    }

    async function uploadMarksheetFile(file) {
        const lowerName = (file.name || "").toLowerCase();
        const isImage = /\.(jpg|jpeg|png)$/.test(lowerName);
        const isSupported = /\.(pdf|txt|md|jpg|jpeg|png)$/.test(lowerName);

        if (!isSupported) {
            marksheetUploadStatus.innerHTML = `<span style="color:#ef4444;">Unsupported file type. Please upload PDF, TXT, MD, JPG, JPEG, or PNG.</span>`;
            if (marksheetImagePreview) {
                marksheetImagePreview.classList.add("hidden");
                marksheetImagePreview.innerHTML = "";
            }
            return;
        }

        if (marksheetImagePreview) {
            if (isImage) {
                const reader = new FileReader();
                reader.onload = (ev) => {
                    marksheetImagePreview.innerHTML = `<img src="${ev.target.result}" alt="Marksheet Preview"><div><strong>${escapeHtmlText(file.name)}</strong><div style="opacity:0.75;">Image marksheet ready for OCR extraction</div></div>`;
                    marksheetImagePreview.classList.remove("hidden");
                };
                reader.readAsDataURL(file);
            } else {
                marksheetImagePreview.classList.add("hidden");
                marksheetImagePreview.innerHTML = "";
            }
        }

        const actionLabel = isImage ? `Reading marksheet image '${escapeHtmlText(file.name)}' via OCR...` : `Parsing '${escapeHtmlText(file.name)}'...`;
        marksheetUploadStatus.innerHTML = `<span style="color:var(--primary-text);"><i class="fa-solid fa-spinner fa-spin"></i> ${actionLabel}</span>`;
        landingAnalyzerOutput.innerHTML = `<div class="loading-box"><i class="fa-solid fa-spinner fa-spin"></i> Analyzing uploaded marksheet against official entrance brochures...</div>`;

        const formData = new FormData();
        formData.append("file", file);
        formData.append("interests", document.getElementById("anInterests").value || "");
        formData.append("budget", document.getElementById("anBudget").value || "Govt / Merit");

        const headers = {};
        if (authToken) headers["X-User-Token"] = authToken;

        try {
            const res = await fetch("/api/upload-marksheet", {
                method: "POST",
                headers: headers,
                body: formData
            });

            const data = await res.json();
            if (res.ok) {
                if (data.saved_to_profile && data.profile && currentUser) {
                    currentUser.profile = data.profile;
                    renderSavedMarksheetState(data.profile);
                    marksheetUploadStatus.innerHTML = `<span style="color:#00d26a;"><i class="fa-solid fa-check-circle"></i> Marksheet ${isImage ? 'Scanned & ' : ''}Saved to Profile (extracted marks & text only — raw file deleted).</span>`;
                } else {
                    marksheetUploadStatus.innerHTML = `<span style="color:#00d26a;"><i class="fa-solid fa-check-circle"></i> Marksheet ${isImage ? 'Scanned & ' : ''}Analyzed (Guest mode: not stored).</span>`;
                }
                renderAnalyzerResults(data);
            } else {
                marksheetUploadStatus.innerHTML = `<span style="color:#ef4444;">${escapeHtmlText(data.detail || 'Error uploading marksheet.')}</span>`;
                landingAnalyzerOutput.innerHTML = `<span style="color:#ef4444;">${escapeHtmlText(data.detail || 'Error processing marksheet.')}</span>`;
            }
        } catch (err) {
            marksheetUploadStatus.innerHTML = `<span style="color:#ef4444;">Upload network error.</span>`;
            landingAnalyzerOutput.innerHTML = `<span style="color:#ef4444;">Network error connecting to backend API.</span>`;
        }
    }

    landingAnalyzerForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const stream = document.getElementById("anStream").value;
        const marks = parseFloat(document.getElementById("anClass12").value);
        const mathPhysics = parseFloat(document.getElementById("anMathPhysics").value) || 0;
        const bio = parseFloat(document.getElementById("anBio").value) || 0;
        const interestsInput = document.getElementById("anInterests").value;
        const budget = document.getElementById("anBudget").value;

        const interestsList = interestsInput.split(",").map(i => i.trim()).filter(i => i.length > 0);

        landingAnalyzerOutput.innerHTML = `<div class="loading-box"><i class="fa-solid fa-spinner fa-spin"></i> Analyzing profile against official brochures...</div>`;

        const headers = { "Content-Type": "application/json" };
        if (authToken) headers["X-User-Token"] = authToken;

        try {
            const res = await fetch("/api/analyze-profile", {
                method: "POST",
                headers: headers,
                body: JSON.stringify({
                    stream: stream,
                    class12_marks: marks,
                    physics: mathPhysics,
                    math: mathPhysics,
                    bio: bio,
                    interests: interestsList,
                    budget: budget
                })
            });

            const data = await res.json();
            if (res.ok) {
                if (data.saved_to_profile && data.profile && currentUser) {
                    currentUser.profile = data.profile;
                    renderSavedMarksheetState(data.profile);
                }
                renderAnalyzerResults(data);
            } else {
                landingAnalyzerOutput.innerHTML = `<span style="color:#ef4444;">Error generating recommendation report.</span>`;
            }
        } catch (err) {
            landingAnalyzerOutput.innerHTML = `<span style="color:#ef4444;">Network error connecting to API.</span>`;
        }
    });

    function renderAnalyzerResults(data) {
        const recs = data.recommendations || [];
        let snippetHtml = data.extracted_snippet ? `
            <div class="snippet-banner">
                <i class="fa-solid fa-file-text"></i> <strong>Extracted Marksheet Text:</strong> "${escapeHtmlText(data.extracted_snippet)}"
            </div>
        ` : '';

        let cardsHtml = recs.map(r => `
            <div class="rec-card">
                <div class="rec-exam">${r.exam}</div>
                <div class="rec-verdict"><i class="fa-solid fa-circle-check"></i> ${r.eligibility_verdict}</div>
                <p class="rec-reasoning">${r.reasoning}</p>
                <div style="margin-bottom:8px; font-size:0.8rem; color:var(--text-secondary);"><strong>Target Branches:</strong> ${r.recommended_branches.join(", ")}</div>
                <span class="rec-citation"><i class="fa-solid fa-file-contract"></i> Citation: ${r.brochure_citation}</span>
            </div>
        `).join("");

        landingAnalyzerOutput.innerHTML = `
            ${snippetHtml}
            <div style="margin-bottom:16px;">
                <h4><i class="fa-solid fa-user-check"></i> Student Profile: ${data.student_summary.stream} (${data.student_summary.class12_marks})</h4>
                <p style="font-size:0.8rem; color:var(--text-muted);">${data.guidance_note}</p>
            </div>
            ${cardsHtml}
        `;
    }

    // -------------------------------------------------------------
    // 3A. SCORE-TO-RANK PREDICTORS (INTEGRATED WITH COLLEGE PREDICTOR)
    // -------------------------------------------------------------
    const navRankPredictorBtn = document.getElementById("navRankPredictorBtn");
    const rankPredictorSection = document.getElementById("rankPredictorSection");
    const rankPredictorPills = document.getElementById("rankPredictorPills");
    const rankPredictorForm = document.getElementById("rankPredictorForm");
    const rpScoreLabel = document.getElementById("rpScoreLabel");
    const rpScoreInput = document.getElementById("rpScore");
    const rpDifficultyGroup = document.getElementById("rpDifficultyGroup");
    const rpDifficultyEl = document.getElementById("rpDifficulty");
    const rpBoardPcmGroup = document.getElementById("rpBoardPcmGroup");
    const rpBoardPcmInput = document.getElementById("rpBoardPcm");
    const rpCategoryEl = document.getElementById("rpCategory");
    const rpExamNote = document.getElementById("rpExamNote");
    const rankPredictorOutput = document.getElementById("rankPredictorOutput");

    let rankPredictorConfigs = [];
    let activeRankExam = "JEE Main";

    function openToolScreen(screenEl) {
        if (!screenEl) return;
        switchScreen(screenEl);
        window.scrollTo({ top: 0, behavior: "smooth" });
    }

    const cardOpenRankPredictor = document.getElementById("cardOpenRankPredictor");
    const cardOpenCollegePredictor = document.getElementById("cardOpenCollegePredictor");
    const cardOpenRankings = document.getElementById("cardOpenRankings");
    const backToLandingFromRankPred = document.getElementById("backToLandingFromRankPred");
    const backToLandingFromCollegePred = document.getElementById("backToLandingFromCollegePred");
    const backToLandingFromRankings = document.getElementById("backToLandingFromRankings");

    if (navRankPredictorBtn && rankPredictorScreen) {
        navRankPredictorBtn.addEventListener("click", () => openToolScreen(rankPredictorScreen));
    }
    if (cardOpenRankPredictor && rankPredictorScreen) {
        cardOpenRankPredictor.addEventListener("click", () => openToolScreen(rankPredictorScreen));
    }
    if (backToLandingFromRankPred) {
        backToLandingFromRankPred.addEventListener("click", () => openToolScreen(landingScreen));
    }
    if (cardOpenCollegePredictor && collegePredictorScreen) {
        cardOpenCollegePredictor.addEventListener("click", () => openToolScreen(collegePredictorScreen));
    }
    if (backToLandingFromCollegePred) {
        backToLandingFromCollegePred.addEventListener("click", () => openToolScreen(landingScreen));
    }
    if (cardOpenRankings && rankingsScreen) {
        cardOpenRankings.addEventListener("click", () => openToolScreen(rankingsScreen));
    }
    if (backToLandingFromRankings) {
        backToLandingFromRankings.addEventListener("click", () => openToolScreen(landingScreen));
    }

    function bindRankPredictorPillHandlers() {
        if (!rankPredictorPills) return;
        rankPredictorPills.querySelectorAll(".rankpred-exam-pill").forEach(btn => {
            btn.addEventListener("click", () => {
                rankPredictorPills.querySelectorAll(".rankpred-exam-pill").forEach(b => b.classList.remove("active"));
                btn.classList.add("active");
                const examId = btn.dataset.exam || "JEE Main";
                applyRankExamConfig(examId);
                if (rankPredictorOutput) rankPredictorOutput.classList.add("hidden");
                if (rpScoreInput) {
                    rpScoreInput.value = "";
                    rpScoreInput.focus();
                }
            });
        });
    }

    async function loadRankPredictorMeta() {
        try {
            const res = await fetch("/api/rank-predictor/meta");
            if (!res.ok) return;
            const data = await res.json();
            rankPredictorConfigs = data.exams || [];
            if (rankPredictorPills && rankPredictorConfigs.length > 0) {
                rankPredictorPills.innerHTML = rankPredictorConfigs.map(cfg => {
                    const isActive = cfg.id === activeRankExam ? " active" : "";
                    return `<button type="button" class="rankpred-exam-pill${isActive}" data-exam="${escapeHtmlText(cfg.id)}">${escapeHtmlText(cfg.label || cfg.id)}</button>`;
                }).join("");
                bindRankPredictorPillHandlers();
            }
            applyRankExamConfig(activeRankExam);
        } catch (err) {
            console.log("Could not load rank predictor metadata.");
        }
    }

    function applyRankExamConfig(examId) {
        activeRankExam = examId;
        const cfg = rankPredictorConfigs.find(e => e.id === examId);
        if (!cfg) return;
        if (rpScoreLabel) {
            rpScoreLabel.innerHTML = `<i class="fa-solid fa-pen-to-square"></i> ${escapeHtmlText(cfg.score_label)}:`;
        }
        if (rpScoreInput) {
            rpScoreInput.min = String(cfg.min_score ?? 0);
            rpScoreInput.max = String(cfg.max_score ?? 300);
            rpScoreInput.placeholder = cfg.placeholder || "";
        }
        if (rpDifficultyGroup) {
            rpDifficultyGroup.classList.toggle("hidden", !cfg.supports_difficulty);
        }
        if (rpBoardPcmGroup) {
            rpBoardPcmGroup.classList.toggle("hidden", !cfg.supports_board_pct);
        }
        if (rpExamNote && cfg.note) {
            rpExamNote.innerHTML = `<i class="fa-solid fa-circle-info"></i> ${escapeHtmlText(cfg.note)}`;
        }
    }

    bindRankPredictorPillHandlers();

    if (rankPredictorForm) {
        rankPredictorForm.addEventListener("submit", async (e) => {
            e.preventDefault();
            const score = parseFloat(rpScoreInput ? rpScoreInput.value : "");
            if (Number.isNaN(score)) return;

            const payload = {
                exam: activeRankExam,
                score: score,
                difficulty: rpDifficultyEl ? rpDifficultyEl.value : "moderate",
                category: rpCategoryEl ? rpCategoryEl.value : "General",
                board_pcm_pct: activeRankExam === "KEAM" && rpBoardPcmInput ? parseFloat(rpBoardPcmInput.value || "85") : null
            };

            if (rankPredictorOutput) {
                rankPredictorOutput.classList.remove("hidden");
                rankPredictorOutput.innerHTML = `<div class="loading-box"><i class="fa-solid fa-spinner fa-spin"></i> Estimating rank band for ${escapeHtmlText(activeRankExam)}...</div>`;
            }

            try {
                const res = await fetch("/api/rank-predictor", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify(payload)
                });
                const data = await res.json();
                if (!res.ok) {
                    rankPredictorOutput.innerHTML = `<span style="color:#ef4444;">${escapeHtmlText(data.detail || "Could not predict rank.")}</span>`;
                    return;
                }

                const extraMetric = data.estimated_gate_score !== null && data.estimated_gate_score !== undefined
                    ? `<div class="rankpred-metric-card"><div class="rankpred-metric-label">Est. GATE Score</div><div class="rankpred-metric-value accent">~${Number(data.estimated_gate_score)} / 1000</div></div>`
                    : (data.estimated_percentile !== null && data.estimated_percentile !== undefined
                        ? `<div class="rankpred-metric-card"><div class="rankpred-metric-label">Est. Percentile</div><div class="rankpred-metric-value accent">~${Number(data.estimated_percentile).toFixed(2)}%ile</div></div>`
                        : (data.composite_score !== undefined
                            ? `<div class="rankpred-metric-card"><div class="rankpred-metric-label">50:50 Composite</div><div class="rankpred-metric-value accent">${Number(data.composite_score).toFixed(1)} / 600</div></div>`
                            : ""));

                const insightsHtml = (data.insights || [])
                    .map(line => `<li>${formatMarkdown(escapeHtmlText(line))}</li>`)
                    .join("");

                const allotBadgeHtml = data.allotment_backed
                    ? `<div style="margin-bottom:10px; display:inline-flex; align-items:center; gap:6px; padding:4px 10px; border-radius:999px; background:var(--status-success-soft); border:1px solid rgba(22,163,74,0.3); color:var(--status-success-text); font-size:0.76rem; font-weight:700;"><i class="fa-solid fa-file-circle-check"></i> Calibrated with uploaded KEAM 2026 allotment PDFs</div>`
                    : "";

                rankPredictorOutput.innerHTML = `
                    ${allotBadgeHtml}
                    <div class="rankpred-metrics-grid">
                        <div class="rankpred-metric-card">
                            <div class="rankpred-metric-label">Estimated Rank Range</div>
                            <div class="rankpred-metric-value">${Number(data.estimated_rank_low).toLocaleString()} – ${Number(data.estimated_rank_high).toLocaleString()}</div>
                        </div>
                        <div class="rankpred-metric-card">
                            <div class="rankpred-metric-label">Midpoint Rank</div>
                            <div class="rankpred-metric-value accent">#${Number(data.estimated_rank_mid).toLocaleString()}</div>
                        </div>
                        ${extraMetric}
                    </div>
                    <ul class="rankpred-insights-list">${insightsHtml}</ul>
                    <div class="rankpred-action-row">
                        <span style="font-size:0.74rem; color:var(--text-muted); max-width:560px;"><i class="fa-solid fa-triangle-exclamation"></i> ${escapeHtmlText(data.disclaimer || "")}</span>
                        ${data.college_predictor_exam ? `
                        <button type="button" id="usePredictedRankBtn" class="btn-use-rank">
                            <i class="fa-solid fa-arrow-down-right"></i> Use Rank #${Number(data.estimated_rank_mid).toLocaleString()} in College Predictor
                        </button>` : ""}
                    </div>
                    <div class="prediction-approx-disclaimer" role="note">
                        <i class="fa-solid fa-circle-exclamation" aria-hidden="true"></i>
                        <span><strong>Disclaimer:</strong> This is just an approximation of the rank that the user can get.</span>
                    </div>
                `;

                const useRankBtn = document.getElementById("usePredictedRankBtn");
                if (useRankBtn) {
                    useRankBtn.addEventListener("click", () => {
                        const targetExam = data.college_predictor_exam || activeRankExam;
                        if (predExamEl) predExamEl.value = targetExam;
                        if (typeof syncPredictorExamPills === "function") syncPredictorExamPills(targetExam);
                        if (typeof populatePredictorFilterOptions === "function") populatePredictorFilterOptions(targetExam);
                        if (predRankEl) predRankEl.value = String(data.estimated_rank_mid);
                        if (predCategoryEl && data.category) predCategoryEl.value = data.category;
                        if (collegePredictorScreen) {
                            openToolScreen(collegePredictorScreen);
                        }
                        if (collegePredictorForm) {
                            collegePredictorForm.dispatchEvent(new Event("submit", { cancelable: true, bubbles: true }));
                        }
                    });
                }
            } catch (err) {
                rankPredictorOutput.innerHTML = `<span style="color:#ef4444;">Network error connecting to Rank Predictor API.</span>`;
            }
        });
    }

    loadRankPredictorMeta();

    // -------------------------------------------------------------
    // 3B. RANK-BASED COLLEGE PREDICTOR & PREFERENCE LIST PLANNER
    // -------------------------------------------------------------
    const navPredictorBtn = document.getElementById("navPredictorBtn");
    const collegePredictorSection = document.getElementById("collegePredictorSection");
    const collegePredictorForm = document.getElementById("collegePredictorForm");
    const predictorExamPills = document.getElementById("predictorExamPills");
    const predExamEl = document.getElementById("predExam");
    const predRankEl = document.getElementById("predRank");
    const predCategoryEl = document.getElementById("predCategory");
    const predDomicileEl = document.getElementById("predDomicile");
    const predGenderEl = document.getElementById("predGender");
    const predBranchEl = document.getElementById("predBranch");
    const predCollegeTypeEl = document.getElementById("predCollegeType");
    const predictorTierFilters = document.getElementById("predictorTierFilters");
    const predictorTipBox = document.getElementById("predictorTipBox");
    const predictorResultsOutput = document.getElementById("predictorResultsOutput");
    const prefListCount = document.getElementById("prefListCount");
    const prefSaveNotice = document.getElementById("prefSaveNotice");
    const prefListContainer = document.getElementById("prefListContainer");
    const copyPrefListBtn = document.getElementById("copyPrefListBtn");
    const downloadPrefListBtn = document.getElementById("downloadPrefListBtn");
    const clearPrefListBtn = document.getElementById("clearPrefListBtn");

    let predictorMeta = null;
    let lastPredictionResults = [];
    let activePredictorTier = "all";
    let lastPredictorQuery = null;
    let collegePreferences = [];

    if (navPredictorBtn && collegePredictorScreen) {
        navPredictorBtn.addEventListener("click", () => openToolScreen(collegePredictorScreen));
    }

    async function loadCollegePredictorMeta() {
        try {
            const res = await fetch("/api/college-predictor/meta");
            if (!res.ok) return;
            predictorMeta = await res.json();
            populatePredictorFilterOptions(predExamEl ? predExamEl.value : "KEAM");
        } catch (err) {
            console.log("Could not load college predictor metadata.");
        }
    }

    function populatePredictorFilterOptions(exam) {
        if (!predictorMeta) return;
        const branches = (predictorMeta.branches_by_exam && predictorMeta.branches_by_exam[exam]) || [];
        const types = (predictorMeta.types_by_exam && predictorMeta.types_by_exam[exam]) || [];

        if (predBranchEl) {
            predBranchEl.innerHTML = `<option value="All">All Branches</option>` +
                branches.map(b => `<option value="${escapeHtmlText(b)}">${escapeHtmlText(b)}</option>`).join("");
        }
        if (predCollegeTypeEl) {
            predCollegeTypeEl.innerHTML = `<option value="All">All Types</option>` +
                types.map(t => `<option value="${escapeHtmlText(t)}">${escapeHtmlText(t)}</option>`).join("");
        }
    }

    function syncPredictorExamPills(exam) {
        if (!predictorExamPills) return;
        predictorExamPills.querySelectorAll(".predictor-exam-pill").forEach(btn => {
            btn.classList.toggle("active", btn.dataset.exam === exam);
        });
    }

    if (predictorExamPills) {
        predictorExamPills.querySelectorAll(".predictor-exam-pill").forEach(btn => {
            btn.addEventListener("click", () => {
                const selectedExam = btn.dataset.exam || "KEAM";
                if (predExamEl) predExamEl.value = selectedExam;
                syncPredictorExamPills(selectedExam);
                populatePredictorFilterOptions(selectedExam);
                if (predRankEl) predRankEl.focus();
            });
        });
    }

    if (predExamEl) {
        predExamEl.addEventListener("change", () => {
            syncPredictorExamPills(predExamEl.value);
            populatePredictorFilterOptions(predExamEl.value);
        });
    }

    function updatePrefSaveNotice() {
        if (!prefSaveNotice) return;
        if (currentUser && authToken) {
            prefSaveNotice.className = "pref-save-notice saved";
            prefSaveNotice.innerHTML = `<i class="fa-solid fa-circle-check"></i> Signed in: your preference order is automatically saved to your profile.`;
        } else {
            prefSaveNotice.className = "pref-save-notice";
            prefSaveNotice.innerHTML = `<i class="fa-solid fa-circle-info"></i> Guest mode: list is kept only until you refresh. Log in to save your preference order permanently.`;
        }
    }

    function restoreUserCollegePreferences(profile) {
        collegePreferences = Array.isArray(profile?.college_preferences) ? [...profile.college_preferences] : [];
        lastPredictorQuery = profile?.last_predictor_query || null;
        if (lastPredictorQuery) {
            if (predExamEl && lastPredictorQuery.exam) {
                predExamEl.value = lastPredictorQuery.exam;
                syncPredictorExamPills(lastPredictorQuery.exam);
                populatePredictorFilterOptions(lastPredictorQuery.exam);
            }
            if (predRankEl && lastPredictorQuery.rank) predRankEl.value = lastPredictorQuery.rank;
            if (predCategoryEl && lastPredictorQuery.category) predCategoryEl.value = lastPredictorQuery.category;
            if (predDomicileEl && lastPredictorQuery.domicile) predDomicileEl.value = lastPredictorQuery.domicile;
            if (predGenderEl && lastPredictorQuery.gender) predGenderEl.value = lastPredictorQuery.gender;
        }
        updatePrefSaveNotice();
        renderPreferenceList();
        renderPredictedColleges();
    }

    function resetCollegePredictorState() {
        collegePreferences = [];
        lastPredictionResults = [];
        lastPredictorQuery = null;
        activePredictorTier = "all";
        updatePrefSaveNotice();
        renderPreferenceList();
        if (predictorTierFilters) predictorTierFilters.classList.add("hidden");
        if (predictorTipBox) predictorTipBox.classList.add("hidden");
        if (predictorResultsOutput) {
            predictorResultsOutput.innerHTML = `
                <div class="empty-state-box">
                    <i class="fa-solid fa-chart-simple empty-icon"></i>
                    <p>Enter your exam rank above and click <strong>Predict Colleges</strong> to explore your admission chances and compare fees.</p>
                </div>
            `;
        }
    }

    async function persistCollegePreferences() {
        if (!currentUser || !authToken) return;
        try {
            const res = await fetch("/api/college-predictor/preferences", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "X-User-Token": authToken
                },
                body: JSON.stringify({
                    preferences: collegePreferences,
                    last_query: lastPredictorQuery
                })
            });
            if (res.ok) {
                const data = await res.json();
                if (data.profile && currentUser) {
                    currentUser.profile = data.profile;
                }
            }
        } catch (err) {
            console.log("Could not sync college preferences.");
        }
    }

    function renderPreferenceList() {
        if (prefListCount) prefListCount.textContent = String(collegePreferences.length);
        if (!prefListContainer) return;

        if (collegePreferences.length === 0) {
            prefListContainer.innerHTML = `
                <div class="empty-state-box compact">
                    <i class="fa-regular fa-rectangle-list empty-icon"></i>
                    <p>Click <strong>+ Add</strong> on predicted colleges to build and reorder your counselling option list.</p>
                </div>
            `;
            return;
        }

        prefListContainer.innerHTML = collegePreferences.map((item, idx) => `
            <div class="pref-item-row">
                <div class="pref-order-num">${idx + 1}</div>
                <div class="pref-item-info">
                    <div class="pref-item-college">${escapeHtmlText(item.college)}</div>
                    <div class="pref-item-sub">${escapeHtmlText(item.branch)} • ${escapeHtmlText(item.exam)} (${escapeHtmlText(item.category || "General")})</div>
                    <div class="pref-item-sub">${item.closing_rank ? `Ref Cutoff: ${Number(item.closing_rank).toLocaleString()} • ` : ""}${escapeHtmlText(item.fee_estimate || "")}</div>
                </div>
                <div class="pref-item-controls">
                    <button type="button" class="btn-pref-move" data-action="up" data-idx="${idx}" title="Move Up" ${idx === 0 ? "disabled" : ""}><i class="fa-solid fa-arrow-up"></i></button>
                    <button type="button" class="btn-pref-move" data-action="down" data-idx="${idx}" title="Move Down" ${idx === collegePreferences.length - 1 ? "disabled" : ""}><i class="fa-solid fa-arrow-down"></i></button>
                    <button type="button" class="btn-pref-move remove" data-action="remove" data-idx="${idx}" title="Remove"><i class="fa-solid fa-xmark"></i></button>
                </div>
            </div>
        `).join("");

        prefListContainer.querySelectorAll(".btn-pref-move").forEach(btn => {
            btn.addEventListener("click", () => {
                const idx = parseInt(btn.dataset.idx, 10);
                const action = btn.dataset.action;
                if (action === "up" && idx > 0) {
                    const tmp = collegePreferences[idx - 1];
                    collegePreferences[idx - 1] = collegePreferences[idx];
                    collegePreferences[idx] = tmp;
                } else if (action === "down" && idx < collegePreferences.length - 1) {
                    const tmp = collegePreferences[idx + 1];
                    collegePreferences[idx + 1] = collegePreferences[idx];
                    collegePreferences[idx] = tmp;
                } else if (action === "remove") {
                    collegePreferences.splice(idx, 1);
                }
                renderPreferenceList();
                renderPredictedColleges();
                persistCollegePreferences();
            });
        });
    }

    function renderPredictedColleges() {
        if (!predictorResultsOutput) return;
        if (lastPredictionResults.length === 0) return;

        const filtered = activePredictorTier === "all"
            ? lastPredictionResults
            : lastPredictionResults.filter(c => c.chance_tier === activePredictorTier);

        if (filtered.length === 0) {
            predictorResultsOutput.innerHTML = `<div class="empty-state-box compact"><p>No colleges in this chance category for the selected filters.</p></div>`;
            return;
        }

        const prefIds = new Set(collegePreferences.map(p => p.id));
        predictorResultsOutput.innerHTML = filtered.map(c => {
            const isAdded = prefIds.has(c.id);
            const gapText = c.rank_gap >= 0
                ? `${c.rank_gap.toLocaleString()} ranks safer than closing cutoff`
                : `${Math.abs(c.rank_gap).toLocaleString()} ranks past typical closing cutoff`;
            return `
                <div class="college-pred-card">
                    <div class="college-pred-top">
                        <div>
                            <div class="college-pred-name">${escapeHtmlText(c.college)}</div>
                            <div class="college-pred-branch">${escapeHtmlText(c.branch)}</div>
                        </div>
                        <span class="chance-badge ${escapeHtmlText(c.chance_tier)}">${escapeHtmlText(c.chance_label)}</span>
                    </div>
                    <div class="college-pred-meta">
                        <span><i class="fa-solid fa-location-dot"></i> ${escapeHtmlText(c.location)}</span>
                        <span><i class="fa-solid fa-building"></i> ${escapeHtmlText(c.type)}</span>
                        <span><i class="fa-solid fa-ticket"></i> ${escapeHtmlText(c.quota)}</span>
                        <span><i class="fa-solid fa-indian-rupee-sign"></i> ${escapeHtmlText(c.fee_estimate)}</span>
                        <span><i class="fa-solid fa-flag-checkered"></i> ${c.from_uploaded_pdf ? "Allotment" : "Ref"} Closing Rank (${escapeHtmlText(c.category)}): <strong>${Number(c.closing_rank).toLocaleString()}</strong></span>
                        ${c.from_uploaded_pdf && c.opening_rank ? `<span><i class="fa-solid fa-arrow-up-short-wide"></i> Opening: <strong>${Number(c.opening_rank).toLocaleString()}</strong></span>` : ""}
                        ${c.from_uploaded_pdf && c.allotted_count ? `<span><i class="fa-solid fa-users"></i> Allotted: <strong>${Number(c.allotted_count).toLocaleString()}</strong></span>` : ""}
                    </div>
                    ${c.from_uploaded_pdf ? `<div class="college-adj-note"><i class="fa-solid fa-file-circle-check"></i> Source: ${escapeHtmlText(c.source_file || "Uploaded allotment PDF")}${c.phase ? ` (${escapeHtmlText(c.phase)})` : ""}</div>` : ""}
                    ${c.adjustment_note ? `<div class="college-adj-note"><i class="fa-solid fa-sliders"></i> ${escapeHtmlText(c.adjustment_note)}</div>` : ""}
                    <div class="college-pred-footer">
                        <span class="college-rank-gap">${escapeHtmlText(gapText)}</span>
                        <button type="button" class="btn-add-pref ${isAdded ? "added" : ""}" data-college-id="${escapeHtmlText(c.id)}">
                            ${isAdded ? `<i class="fa-solid fa-check"></i> Added` : `<i class="fa-solid fa-plus"></i> Add to List`}
                        </button>
                    </div>
                </div>
            `;
        }).join("") + `
            <div class="prediction-approx-disclaimer" role="note">
                <i class="fa-solid fa-circle-exclamation" aria-hidden="true"></i>
                <span><strong>Disclaimer:</strong> This is just an approximation of the college that the user can get.</span>
            </div>
        `;

        predictorResultsOutput.querySelectorAll(".btn-add-pref").forEach(btn => {
            btn.addEventListener("click", () => {
                const cid = btn.dataset.collegeId;
                const existingIdx = collegePreferences.findIndex(p => p.id === cid);
                if (existingIdx >= 0) {
                    collegePreferences.splice(existingIdx, 1);
                } else {
                    const found = lastPredictionResults.find(item => item.id === cid);
                    if (found) collegePreferences.push(found);
                }
                renderPreferenceList();
                renderPredictedColleges();
                persistCollegePreferences();
            });
        });
    }

    if (predictorTierFilters) {
        predictorTierFilters.querySelectorAll(".tier-filter-btn").forEach(btn => {
            btn.addEventListener("click", () => {
                predictorTierFilters.querySelectorAll(".tier-filter-btn").forEach(b => b.classList.remove("active"));
                btn.classList.add("active");
                activePredictorTier = btn.dataset.tier || "all";
                renderPredictedColleges();
            });
        });
    }

    if (collegePredictorForm) {
        collegePredictorForm.addEventListener("submit", async (e) => {
            e.preventDefault();
            const exam = predExamEl ? predExamEl.value : "KEAM";
            const rank = parseInt(predRankEl ? predRankEl.value : "0", 10);
            const category = predCategoryEl ? predCategoryEl.value : "General";
            const domicile = predDomicileEl ? predDomicileEl.value : "All";
            const gender = predGenderEl ? predGenderEl.value : "Gender-Neutral";
            const branch = predBranchEl ? predBranchEl.value : "All";
            const collegeType = predCollegeTypeEl ? predCollegeTypeEl.value : "All";

            if (!rank || rank < 1) {
                predictorResultsOutput.innerHTML = `<span style="color:#ef4444;">Please enter a valid positive rank.</span>`;
                return;
            }

            predictorResultsOutput.innerHTML = `<div class="loading-box"><i class="fa-solid fa-spinner fa-spin"></i> Checking indicative closing ranks for ${escapeHtmlText(exam)} Rank ${rank.toLocaleString()}...</div>`;

            try {
                const res = await fetch("/api/college-predictor", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({
                        exam: exam,
                        rank: rank,
                        category: category,
                        domicile: domicile,
                        gender: gender,
                        branch: branch,
                        college_type: collegeType
                    })
                });
                const data = await res.json();
                if (!res.ok) {
                    predictorResultsOutput.innerHTML = `<span style="color:#ef4444;">${escapeHtmlText(data.detail || "Could not predict colleges.")}</span>`;
                    return;
                }

                lastPredictorQuery = data.query;
                lastPredictionResults = data.predictions || [];
                activePredictorTier = "all";

                if (predictorTierFilters) {
                    predictorTierFilters.querySelectorAll(".tier-filter-btn").forEach(b => {
                        b.classList.toggle("active", b.dataset.tier === "all");
                    });
                    const countAll = document.getElementById("countAllTier");
                    const countSafe = document.getElementById("countSafeTier");
                    const countTarget = document.getElementById("countTargetTier");
                    const countReach = document.getElementById("countReachTier");
                    if (countAll) countAll.textContent = String(data.summary.total);
                    if (countSafe) countSafe.textContent = String(data.summary.safe_count);
                    if (countTarget) countTarget.textContent = String(data.summary.target_count);
                    if (countReach) countReach.textContent = String(data.summary.reach_count);
                    predictorTierFilters.classList.remove("hidden");
                }

                if (predictorTipBox && data.counselling_tip) {
                    predictorTipBox.innerHTML = `<i class="fa-solid fa-lightbulb"></i> ${escapeHtmlText(data.counselling_tip)}`;
                    predictorTipBox.classList.remove("hidden");
                }

                if (lastPredictionResults.length === 0) {
                    predictorResultsOutput.innerHTML = `
                        <div class="empty-state-box compact">
                            <i class="fa-solid fa-circle-info empty-icon"></i>
                            <p>No colleges in our reference dataset matched <strong>${escapeHtmlText(exam)} Rank ${rank.toLocaleString()}</strong> (${escapeHtmlText(category)}) with the current branch/type filters. Try setting Branch/Type to <strong>All</strong> or explore alternative exams like CUET-UG or private merit pools.</p>
                        </div>
                    `;
                } else {
                    renderPredictedColleges();
                }

                persistCollegePreferences();
            } catch (err) {
                predictorResultsOutput.innerHTML = `<span style="color:#ef4444;">Network error connecting to College Predictor API.</span>`;
            }
        });
    }

    function buildPreferenceListText() {
        const lines = ["Entrance Sahaayi — College Preference List (Indicative)", "========================================================"];
        if (lastPredictorQuery) {
            lines.push(`Exam: ${lastPredictorQuery.exam} | Rank: ${lastPredictorQuery.rank} | Category: ${lastPredictorQuery.category}`);
            lines.push("");
        }
        collegePreferences.forEach((item, idx) => {
            lines.push(`${idx + 1}. ${item.college} — ${item.branch} [${item.exam} | ${item.type} | Ref Cutoff: ${item.closing_rank || "N/A"} | Fee: ${item.fee_estimate || "N/A"}]`);
        });
        lines.push("");
        lines.push("Note: Reference cutoffs are indicative only. Verify official counselling portals before locking options.");
        return lines.join("\n");
    }

    if (copyPrefListBtn) {
        copyPrefListBtn.addEventListener("click", async () => {
            if (collegePreferences.length === 0) return;
            try {
                await navigator.clipboard.writeText(buildPreferenceListText());
                const orig = copyPrefListBtn.innerHTML;
                copyPrefListBtn.innerHTML = `<i class="fa-solid fa-check"></i> Copied`;
                setTimeout(() => { copyPrefListBtn.innerHTML = orig; }, 1600);
            } catch (err) {
                alert("Could not copy automatically. Use Export to download your preference list.");
            }
        });
    }

    if (downloadPrefListBtn) {
        downloadPrefListBtn.addEventListener("click", () => {
            if (collegePreferences.length === 0) return;
            const blob = new Blob([buildPreferenceListText()], { type: "text/plain;charset=utf-8" });
            const url = URL.createObjectURL(blob);
            const a = document.createElement("a");
            a.href = url;
            a.download = "college_preference_list.txt";
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            URL.revokeObjectURL(url);
        });
    }

    if (clearPrefListBtn) {
        clearPrefListBtn.addEventListener("click", () => {
            if (collegePreferences.length === 0) return;
            collegePreferences = [];
            renderPreferenceList();
            renderPredictedColleges();
            persistCollegePreferences();
        });
    }

    loadCollegePredictorMeta();
    updatePrefSaveNotice();

    // -------------------------------------------------------------
    // 3C. TOP COLLEGE RANKINGS & INTERNET REVIEWS EXPLORER
    // -------------------------------------------------------------
    const navRankingsBtn = document.getElementById("navRankingsBtn");
    const collegeRankingsSection = document.getElementById("collegeRankingsSection");
    const rankingsCategoryPills = document.getElementById("rankingsCategoryPills");
    const rankingsActiveHeading = document.getElementById("rankingsActiveHeading");
    const rankingsExamBadge = document.getElementById("rankingsExamBadge");
    const rankingsSearchInput = document.getElementById("rankingsSearchInput");
    const rankingsListContainer = document.getElementById("rankingsListContainer");
    const rankingsSourceText = document.getElementById("rankingsSourceText");

    let activeRankingCategory = "engineering";
    let rankingsSearchTimer = null;

    if (navRankingsBtn && rankingsScreen) {
        navRankingsBtn.addEventListener("click", () => openToolScreen(rankingsScreen));
    }

    async function loadCollegeRankings(category = activeRankingCategory, searchQuery = "") {
        if (!rankingsListContainer) return;
        activeRankingCategory = category;
        rankingsListContainer.innerHTML = `<div class="loading-box"><i class="fa-solid fa-spinner fa-spin"></i> Loading official NIRF 2025 rankings...</div>`;

        try {
            const params = new URLSearchParams({ category: category });
            if (searchQuery && searchQuery.trim()) params.set("search", searchQuery.trim());
            const res = await fetch(`/api/college-rankings?${params.toString()}`);
            if (!res.ok) {
                rankingsListContainer.innerHTML = `<span style="color:#ef4444;">Unable to load college rankings right now.</span>`;
                return;
            }
            const data = await res.json();
            if (rankingsActiveHeading && data.active_category) {
                rankingsActiveHeading.textContent = data.active_category.label;
            }
            if (rankingsExamBadge && data.active_category) {
                rankingsExamBadge.textContent = data.active_category.primary_exam || "";
            }
            if (rankingsSourceText && data.metadata?.source_title) {
                rankingsSourceText.textContent = `Source: ${data.metadata.source_title}.`;
            }

            const colleges = data.colleges || [];
            if (colleges.length === 0) {
                rankingsListContainer.innerHTML = `<div class="empty-state-box compact"><p>No ranked colleges matched your search filter in this category.</p></div>`;
                return;
            }

            rankingsListContainer.innerHTML = colleges.map(col => {
                const rankClass = col.rank <= 3 ? `rank-${col.rank}` : "";
                const scoreHtml = col.nirf_score !== undefined && col.nirf_score !== null
                    ? `<span class="ranking-nirf-score"><i class="fa-solid fa-chart-line"></i> NIRF Score: ${Number(col.nirf_score).toFixed(2)}</span>`
                    : "";
                return `
                    <article class="ranking-college-card">
                        <div class="ranking-number-badge ${rankClass}">#${escapeHtmlText(col.rank)}</div>
                        <div class="ranking-college-body">
                            <div class="ranking-college-name">${escapeHtmlText(col.name)}</div>
                            <div class="ranking-college-meta">
                                <span><i class="fa-solid fa-location-dot"></i> ${escapeHtmlText(col.location)}</span>
                                <span><i class="fa-solid fa-building"></i> ${escapeHtmlText(col.type)}</span>
                                <span><i class="fa-solid fa-file-pen"></i> ${escapeHtmlText(col.exam)}</span>
                                ${scoreHtml}
                            </div>
                            <p class="ranking-college-highlights">${escapeHtmlText(col.highlights || "")}</p>
                            <div class="ranking-college-actions">
                                <a class="btn-web-reviews" href="${escapeHtmlText(col.review_search_url || '#')}" target="_blank" rel="noopener noreferrer">
                                    <i class="fa-solid fa-globe"></i> Read Web Reviews <i class="fa-solid fa-arrow-up-right-from-square" style="font-size:0.65rem;"></i>
                                </a>
                            </div>
                        </div>
                    </article>
                `;
            }).join("");
        } catch (err) {
            rankingsListContainer.innerHTML = `<span style="color:#ef4444;">Network error loading rankings.</span>`;
        }
    }

    if (rankingsCategoryPills) {
        rankingsCategoryPills.querySelectorAll(".ranking-cat-pill").forEach(btn => {
            btn.addEventListener("click", () => {
                rankingsCategoryPills.querySelectorAll(".ranking-cat-pill").forEach(b => b.classList.remove("active"));
                btn.classList.add("active");
                const cat = btn.dataset.category || "engineering";
                loadCollegeRankings(cat, rankingsSearchInput ? rankingsSearchInput.value : "");
            });
        });
    }

    if (rankingsSearchInput) {
        rankingsSearchInput.addEventListener("input", () => {
            clearTimeout(rankingsSearchTimer);
            rankingsSearchTimer = setTimeout(() => {
                loadCollegeRankings(activeRankingCategory, rankingsSearchInput.value);
            }, 220);
        });
    }

    loadCollegeRankings("engineering", "");

    // -------------------------------------------------------------
    // 3D. COLLEGE COMPARE & COLLEGE REVIEWS FEATURE CARD BUTTONS
    // -------------------------------------------------------------
    const btnOpenCollegeCompare = document.getElementById("btnOpenCollegeCompare");
    const btnOpenCollegeReviews = document.getElementById("btnOpenCollegeReviews");
    const backToLandingFromCompare = document.getElementById("backToLandingFromCompare");
    const backToLandingFromReviews = document.getElementById("backToLandingFromReviews");
    const compareCollege1 = document.getElementById("compareCollege1");
    const compareCollege2 = document.getElementById("compareCollege2");
    const compareCollege3 = document.getElementById("compareCollege3");
    const runCompareCollegesBtn = document.getElementById("runCompareCollegesBtn");
    const collegeCompareOutput = document.getElementById("collegeCompareOutput");
    const collegeReviewsSearchInput = document.getElementById("collegeReviewsSearchInput");
    const collegeReviewsExamFilter = document.getElementById("collegeReviewsExamFilter");
    const collegeReviewsOutput = document.getElementById("collegeReviewsOutput");

    let unifiedCollegeCatalog = [];
    let reviewsSearchTimer = null;

    if (btnOpenCollegeCompare && collegeCompareScreen) {
        btnOpenCollegeCompare.addEventListener("click", () => {
            switchScreen(collegeCompareScreen);
            window.scrollTo({ top: 0, behavior: "smooth" });
            ensureCollegeCatalogLoaded().then(() => {
                if (collegeCompareOutput && !collegeCompareOutput.innerHTML.trim()) {
                    executeCollegeComparison();
                }
            });
        });
    }
    if (btnOpenCollegeReviews && collegeReviewsScreen) {
        btnOpenCollegeReviews.addEventListener("click", () => {
            switchScreen(collegeReviewsScreen);
            window.scrollTo({ top: 0, behavior: "smooth" });
            loadCollegeReviewsList();
        });
    }
    if (backToLandingFromCompare) {
        backToLandingFromCompare.addEventListener("click", () => {
            switchScreen(landingScreen);
        });
    }
    if (backToLandingFromReviews) {
        backToLandingFromReviews.addEventListener("click", () => {
            switchScreen(landingScreen);
        });
    }

    async function ensureCollegeCatalogLoaded() {
        if (unifiedCollegeCatalog.length > 0) return unifiedCollegeCatalog;
        try {
            const res = await fetch("/api/colleges/catalog");
            if (!res.ok) return [];
            const data = await res.json();
            unifiedCollegeCatalog = data.colleges || [];
            populateCompareDropdowns();
            return unifiedCollegeCatalog;
        } catch (err) {
            console.log("Could not load college catalog.");
            return [];
        }
    }

    function populateCompareDropdowns() {
        if (unifiedCollegeCatalog.length === 0) return;
        const optionsHtml = unifiedCollegeCatalog.map(c =>
            `<option value="${escapeHtmlText(c.id)}">${escapeHtmlText(c.name)} (${escapeHtmlText((c.exams || []).slice(0, 2).join("/") || c.type)})</option>`
        ).join("");
        if (compareCollege1) {
            compareCollege1.innerHTML = optionsHtml;
            compareCollege1.selectedIndex = 0;
        }
        if (compareCollege2) {
            compareCollege2.innerHTML = optionsHtml;
            if (unifiedCollegeCatalog.length > 1) compareCollege2.selectedIndex = 1;
        }
        if (compareCollege3) {
            compareCollege3.innerHTML = `<option value="">-- None --</option>` + optionsHtml;
        }
    }

    async function executeCollegeComparison() {
        if (!collegeCompareOutput) return;
        const ids = [compareCollege1?.value, compareCollege2?.value, compareCollege3?.value].filter(Boolean);
        const uniqueIds = [...new Set(ids)];
        if (uniqueIds.length < 2) {
            collegeCompareOutput.innerHTML = `<span style="color:#fcd34d;">Please choose at least 2 different colleges to compare.</span>`;
            return;
        }
        collegeCompareOutput.innerHTML = `<div class="loading-box"><i class="fa-solid fa-spinner fa-spin"></i> Building side-by-side comparison...</div>`;
        try {
            const res = await fetch("/api/colleges/compare", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ college_ids: uniqueIds })
            });
            const data = await res.json();
            if (!res.ok) {
                collegeCompareOutput.innerHTML = `<span style="color:#ef4444;">${escapeHtmlText(data.detail || "Comparison failed.")}</span>`;
                return;
            }
            const cols = data.colleges || [];
            const headerCells = cols.map(c => `<th>${escapeHtmlText(c.name)}</th>`).join("");
            const makeRow = (label, fn) => `<tr><td class="compare-row-label">${escapeHtmlText(label)}</td>${cols.map(c => `<td>${fn(c)}</td>`).join("")}</tr>`;
            const cutoffText = (c) => {
                const cr = c.closing_ranks || {};
                const parts = Object.entries(cr).map(([k, v]) => `${escapeHtmlText(k)}: <strong>${Number(v).toLocaleString()}</strong>`);
                return parts.length ? parts.join(" • ") : "Refer to official portal";
            };
            collegeCompareOutput.innerHTML = `
                <table class="compare-table">
                    <thead>
                        <tr><th>Criteria</th>${headerCells}</tr>
                    </thead>
                    <tbody>
                        ${makeRow("Location", c => escapeHtmlText(c.location || "India"))}
                        ${makeRow("Institution Type", c => escapeHtmlText(c.type || "N/A"))}
                        ${makeRow("Entrance Exams", c => escapeHtmlText((c.exams || []).join(", ") || "N/A"))}
                        ${makeRow("NIRF 2025 Rank", c => c.nirf_rank ? `<strong>#${escapeHtmlText(c.nirf_rank)}</strong> (${escapeHtmlText(c.nirf_category || "Overall")})` : "Not in Top 10 list")}
                        ${makeRow("Estimated Fees", c => escapeHtmlText(c.fee_estimate || "Check official portal"))}
                        ${makeRow("Sample Branches", c => escapeHtmlText((c.branches || []).slice(0, 4).join(", ") || "Multiple"))}
                        ${makeRow("Ref Closing Ranks", c => cutoffText(c))}
                        ${makeRow("Highlights", c => escapeHtmlText(c.highlights || "See live student reviews below."))}
                        ${makeRow("Internet Reviews", c => `
                            <div class="review-hub-links">
                                <a class="btn-web-reviews" href="${escapeHtmlText(c.review_links?.web_reviews || "#")}" target="_blank" rel="noopener noreferrer"><i class="fa-solid fa-globe"></i> Reviews</a>
                                <a class="btn-web-reviews" href="${escapeHtmlText(c.review_links?.placements || "#")}" target="_blank" rel="noopener noreferrer"><i class="fa-solid fa-briefcase"></i> Placements</a>
                            </div>
                        `)}
                    </tbody>
                </table>
                <div style="margin-top:8px; font-size:0.74rem; color:#94a3b8;"><i class="fa-solid fa-circle-info"></i> ${escapeHtmlText(data.disclaimer || "")}</div>
            `;
        } catch (err) {
            collegeCompareOutput.innerHTML = `<span style="color:#ef4444;">Network error while comparing colleges.</span>`;
        }
    }

    if (runCompareCollegesBtn) {
        runCompareCollegesBtn.addEventListener("click", executeCollegeComparison);
    }

    async function loadCollegeReviewsList() {
        if (!collegeReviewsOutput) return;
        const search = (collegeReviewsSearchInput?.value || "").trim();
        const exam = collegeReviewsExamFilter?.value || "All";
        collegeReviewsOutput.innerHTML = `<div class="loading-box"><i class="fa-solid fa-spinner fa-spin"></i> Searching colleges...</div>`;
        try {
            const params = new URLSearchParams();
            if (search) params.set("search", search);
            if (exam && exam !== "All") params.set("exam", exam);
            const res = await fetch(`/api/colleges/catalog?${params.toString()}`);
            if (!res.ok) {
                collegeReviewsOutput.innerHTML = `<span style="color:#ef4444;">Could not load college reviews catalog.</span>`;
                return;
            }
            const data = await res.json();
            const list = data.colleges || [];
            if (list.length === 0) {
                collegeReviewsOutput.innerHTML = `<div class="empty-state-box compact"><p>No colleges matched that search. Try a shorter keyword or switch Exam to <strong>All Exams</strong>.</p></div>`;
                return;
            }
            collegeReviewsOutput.innerHTML = list.slice(0, 30).map(c => `
                <article class="review-hub-card">
                    <div class="review-hub-title">${escapeHtmlText(c.name)}</div>
                    <div class="review-hub-meta">
                        <span><i class="fa-solid fa-location-dot"></i> ${escapeHtmlText(c.location || "India")}</span>
                        ${c.nirf_rank ? `<span style="color:var(--accent-amber-text); font-weight:700;">NIRF #${escapeHtmlText(c.nirf_rank)}</span>` : ""}
                        <span><i class="fa-solid fa-file-pen"></i> ${escapeHtmlText((c.exams || []).slice(0, 2).join(", "))}</span>
                    </div>
                    <p class="review-hub-highlights">${escapeHtmlText(c.highlights || `${c.type || "College"} • ${c.fee_estimate || "Check official portal"}`)}</p>
                    <div class="review-hub-links">
                        <a class="btn-web-reviews" href="${escapeHtmlText(c.review_links?.web_reviews || "#")}" target="_blank" rel="noopener noreferrer"><i class="fa-solid fa-star"></i> Web Reviews</a>
                        <a class="btn-web-reviews" href="${escapeHtmlText(c.review_links?.placements || "#")}" target="_blank" rel="noopener noreferrer"><i class="fa-solid fa-briefcase"></i> Placements</a>
                        <a class="btn-web-reviews" href="${escapeHtmlText(c.review_links?.student_forum || "#")}" target="_blank" rel="noopener noreferrer"><i class="fa-solid fa-comments"></i> Student Forum</a>
                    </div>
                </article>
            `).join("");
        } catch (err) {
            collegeReviewsOutput.innerHTML = `<span style="color:#ef4444;">Network error loading colleges.</span>`;
        }
    }

    if (collegeReviewsSearchInput) {
        collegeReviewsSearchInput.addEventListener("input", () => {
            clearTimeout(reviewsSearchTimer);
            reviewsSearchTimer = setTimeout(loadCollegeReviewsList, 220);
        });
    }
    if (collegeReviewsExamFilter) {
        collegeReviewsExamFilter.addEventListener("change", loadCollegeReviewsList);
    }

    if (btnOpenAdminBroadcast && adminBroadcastScreen) {
        btnOpenAdminBroadcast.addEventListener("click", () => {
            switchScreen(adminBroadcastScreen);
            window.scrollTo({ top: 0, behavior: "smooth" });
        });
    }
    if (btnOpenVectorDb && vectorDbScreen) {
        btnOpenVectorDb.addEventListener("click", () => {
            if (vdbActionStatus) vdbActionStatus.textContent = "";
            switchScreen(vectorDbScreen);
            window.scrollTo({ top: 0, behavior: "smooth" });
            fetchDBStats();
        });
    }
    if (backToAdminFromVectorDb && adminScreen) {
        backToAdminFromVectorDb.addEventListener("click", () => {
            fetchDBStats();
            loadAdminAnalytics();
            switchScreen(adminScreen);
            window.scrollTo({ top: 0, behavior: "smooth" });
        });
    }
    if (vdbSearchInput) vdbSearchInput.addEventListener("input", renderVectorDbTable);
    if (vdbSortSelect) vdbSortSelect.addEventListener("change", renderVectorDbTable);
    if (vdbTypeFilters) {
        vdbTypeFilters.querySelectorAll(".tier-filter-btn").forEach(btn => {
            btn.addEventListener("click", () => {
                vdbTypeFilters.querySelectorAll(".tier-filter-btn").forEach(b => b.classList.remove("active"));
                btn.classList.add("active");
                activeVdbExt = btn.dataset.ext || "ALL";
                renderVectorDbTable();
            });
        });
    }
    if (reindexDocsBtn) {
        reindexDocsBtn.addEventListener("click", async () => {
            const origHtml = reindexDocsBtn.innerHTML;
            reindexDocsBtn.disabled = true;
            reindexDocsBtn.innerHTML = `<i class="fa-solid fa-spinner fa-spin"></i> <span>Re-indexing...</span>`;
            try {
                const res = await fetch("/api/documents/reindex", {
                    method: "POST",
                    headers: getAdminAuthHeaders(false)
                });
                const data = await res.json();
                if (res.ok) {
                    if (vdbActionStatus) vdbActionStatus.innerHTML = `<span style="color:#10b981;"><i class="fa-solid fa-check-circle"></i> ${escapeHtmlText(data.message)}</span>`;
                    applyDBStatsToUI(data.stats);
                } else if (vdbActionStatus) {
                    vdbActionStatus.innerHTML = `<span style="color:#ef4444;">${escapeHtmlText(data.detail || "Re-index failed.")}</span>`;
                }
            } catch (err) {
                if (vdbActionStatus) vdbActionStatus.innerHTML = `<span style="color:#ef4444;">Network error while re-indexing.</span>`;
            } finally {
                reindexDocsBtn.disabled = false;
                reindexDocsBtn.innerHTML = origHtml;
            }
        });
    }
    if (backToAdminFromBroadcast && adminScreen) {
        backToAdminFromBroadcast.addEventListener("click", () => {
            fetchDBStats();
            loadAdminAnalytics();
            switchScreen(adminScreen);
            window.scrollTo({ top: 0, behavior: "smooth" });
        });
    }

    // -------------------------------------------------------------
    // 3D-2. USER PROFILE, ACCOUNT SETTINGS & UPLOADED DOCUMENTS
    // -------------------------------------------------------------
    function updateWelcomeHeading() {
        if (!welcomeHeading) return;
        if (currentUser && currentUser.full_name) {
            const firstName = currentUser.full_name.trim().split(/\s+/)[0] || currentUser.full_name.trim();
            const greetingKey = isNewProfileSession ? "welcome" : "welcomeBack";
            welcomeHeading.textContent = `${t(greetingKey, firstName)} 👋`;
        } else if (currentUserRole) {
            welcomeHeading.textContent = `${t("welcome", currentUserRole)} 👋`;
        }
    }

    function syncNavbarProfileChip(user) {
        if (!user) return;
        const displayName = user.full_name || "User";
        const displayRole = user.role || "Student";
        if (activeRoleBadge) {
            activeRoleBadge.innerHTML = `<i class="fa-solid fa-user-check"></i> ${escapeHtmlText(displayName)} (${escapeHtmlText(displayRole)})`;
        }
        updateWelcomeHeading();
        if (sidebarUserName) sidebarUserName.textContent = displayName;
        if (sidebarUserRole) sidebarUserRole.textContent = `${displayRole} Profile`;
        if (sidebarAvatarCircle) {
            const initials = displayName.split(/\s+/).filter(Boolean).map(n => n[0]).join("").toUpperCase().substring(0, 2);
            sidebarAvatarCircle.textContent = initials || "U";
        }
    }

    function clearProfileStatusMessages() {
        [profileAccountStatus, profilePasswordStatus, profileDocsStatus, deleteAccountStatus].forEach(el => {
            if (el) {
                el.textContent = "";
                el.classList.add("hidden");
                el.classList.remove("success", "error", "info");
            }
        });
    }

    function populateProfileOverviewAndForm(user) {
        if (!user) return;
        const name = user.full_name || "User";
        const initials = name.split(/\s+/).filter(Boolean).map(n => n[0]).join("").toUpperCase().substring(0, 2) || "U";
        const profile = user.profile || {};
        const role = user.role || "Student";

        if (profileAvatarLg) profileAvatarLg.textContent = initials;
        if (profileHeroName) profileHeroName.textContent = name;
        if (profileHeroRole) {
            profileHeroRole.textContent = role;
            profileHeroRole.className = `profile-role-badge sm role-${role.toLowerCase()}`;
        }
        if (profileHeaderRoleBadge) {
            profileHeaderRoleBadge.textContent = `${role} Account`;
            profileHeaderRoleBadge.className = `profile-role-badge role-${role.toLowerCase()}`;
        }
        if (profileHeroUsername) profileHeroUsername.textContent = user.username ? user.username : "Not set yet";
        if (profileHeroEmail) profileHeroEmail.textContent = user.email || "—";
        if (profileHeroStream) profileHeroStream.textContent = profile.stream || "Not specified";
        if (profileHeroJoined) {
            if (user.created_at) {
                const d = new Date(String(user.created_at).replace(" ", "T"));
                profileHeroJoined.textContent = isNaN(d.getTime()) ? String(user.created_at) : d.toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" });
            } else {
                profileHeroJoined.textContent = "Active";
            }
        }

        if (profileEditFullName) profileEditFullName.value = user.full_name || "";
        if (profileEditUsername) profileEditUsername.value = user.username || "";
        if (profileEditEmail) profileEditEmail.value = user.email || "";
        if (profileEditStream) profileEditStream.value = profile.stream || "";
    }

    function renderProfileUploadedDocuments(docs, kbDocs) {
        if (profileDocsCountBadge) {
            profileDocsCountBadge.textContent = String((docs || []).length);
        }
        if (profileDocumentsList) {
            if (!docs || docs.length === 0) {
                const pt = PROFILE_TRANSLATIONS[currentLanguage] || PROFILE_TRANSLATIONS["en-IN"];
                profileDocumentsList.innerHTML = `
                    <div class="profile-empty-docs">
                        <i class="fa-regular fa-folder-open"></i>
                        <p>${escapeHtmlText(pt.emptyDocsTitle)}</p>
                        <small>${escapeHtmlText(pt.emptyDocsDesc)}</small>
                    </div>
                `;
            } else {
                profileDocumentsList.innerHTML = docs.map(doc => {
                    const isManual = doc.source_type === "manual_entry";
                    const title = escapeHtmlText(doc.filename || (isManual ? "Manual Profile Entry" : "Uploaded Marksheet"));
                    const dateStr = doc.uploaded_at
                        ? (() => {
                            const d = new Date(doc.uploaded_at);
                            return isNaN(d.getTime()) ? escapeHtmlText(doc.uploaded_at) : escapeHtmlText(d.toLocaleString(undefined, { year: "numeric", month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" }));
                        })()
                        : "Saved earlier";

                    const badges = [];
                    if (doc.stream) badges.push(`<span class="profile-doc-chip stream">${escapeHtmlText(doc.stream)}</span>`);
                    if (doc.class12_marks !== null && doc.class12_marks !== undefined && doc.class12_marks !== "") {
                        badges.push(`<span class="profile-doc-chip overall">Overall: ${escapeHtmlText(doc.class12_marks)}%</span>`);
                    }
                    if (doc.physics !== null && doc.physics !== undefined && doc.physics !== 0) badges.push(`<span class="profile-doc-chip">Phy: ${escapeHtmlText(doc.physics)}</span>`);
                    if (doc.chemistry !== null && doc.chemistry !== undefined && doc.chemistry !== 0) badges.push(`<span class="profile-doc-chip">Chem: ${escapeHtmlText(doc.chemistry)}</span>`);
                    if (doc.math !== null && doc.math !== undefined && doc.math !== 0) badges.push(`<span class="profile-doc-chip">Math: ${escapeHtmlText(doc.math)}</span>`);
                    if (doc.bio !== null && doc.bio !== undefined && doc.bio !== 0) badges.push(`<span class="profile-doc-chip">Bio: ${escapeHtmlText(doc.bio)}</span>`);

                    const snippetText = (doc.snippet || doc.text || "").trim();
                    const snippetHtml = snippetText
                        ? `<details class="profile-doc-details">
                               <summary><i class="fa-solid fa-align-left"></i> View extracted text</summary>
                               <pre>${escapeHtmlText(snippetText)}</pre>
                           </details>`
                        : "";

                    const safeId = escapeHtmlText(doc.id || "");
                    return `
                        <div class="profile-doc-item" data-doc-id="${safeId}">
                            <div class="profile-doc-top">
                                <div class="profile-doc-title-wrap">
                                    <span class="profile-doc-icon ${isManual ? "manual" : "upload"}">
                                        <i class="fa-solid ${isManual ? "fa-pen-to-square" : "fa-file-lines"}"></i>
                                    </span>
                                    <div>
                                        <div class="profile-doc-name">${title}</div>
                                        <div class="profile-doc-meta">
                                            <span>${isManual ? "Manual Entry" : "Extracted Marksheet"}</span>
                                            <span>&bull;</span>
                                            <span>${dateStr}</span>
                                        </div>
                                    </div>
                                </div>
                                <button type="button" class="btn-remove-profile-doc" data-doc-id="${safeId}" title="Remove this saved document record">
                                    <i class="fa-solid fa-trash-can"></i> Remove
                                </button>
                            </div>
                            ${badges.length ? `<div class="profile-doc-chips">${badges.join("")}</div>` : ""}
                            ${snippetHtml}
                        </div>
                    `;
                }).join("");

                profileDocumentsList.querySelectorAll(".btn-remove-profile-doc").forEach(btn => {
                    btn.addEventListener("click", () => {
                        const id = btn.getAttribute("data-doc-id");
                        if (id) removeProfileDocument(id);
                    });
                });
            }
        }

        if (profileTeamKbSection && profileKbDocsList) {
            const isTeam = currentUser && (currentUser.role === "Owner" || currentUser.role === "Editor");
            if (isTeam && Array.isArray(kbDocs)) {
                profileTeamKbSection.classList.remove("hidden");
                if (kbDocs.length === 0) {
                    profileKbDocsList.innerHTML = `<div class="profile-empty-docs" style="padding:14px;">No official brochures indexed yet.</div>`;
                } else {
                    profileKbDocsList.innerHTML = kbDocs.map(doc => `
                        <div class="profile-kb-mini-item">
                            <span><i class="fa-solid fa-file-pdf" style="color:#f87171;"></i> ${escapeHtmlText(doc.name || "")}</span>
                            <span class="profile-doc-chip">${escapeHtmlText(String(doc.chunks || 0))} chunks</span>
                        </div>
                    `).join("");
                }
            } else {
                profileTeamKbSection.classList.add("hidden");
            }
        }
    }

    async function fetchProfileDetailsAndDocuments() {
        if (!authToken) return;
        try {
            const [meRes, docsRes] = await Promise.all([
                fetch("/api/auth/me", { headers: { "X-User-Token": authToken } }),
                fetch("/api/auth/my-documents", { headers: { "X-User-Token": authToken } }),
            ]);
            if (meRes.ok) {
                const meData = await meRes.json();
                if (meData.user) {
                    currentUser = { ...meData.user, token: meData.user.token || authToken };
                    syncNavbarProfileChip(currentUser);
                    populateProfileOverviewAndForm(currentUser);
                }
            }
            if (docsRes.ok) {
                const docsData = await docsRes.json();
                renderProfileUploadedDocuments(docsData.documents || [], docsData.kb_documents || null);
            } else if (profileDocumentsList) {
                profileDocumentsList.innerHTML = `<div class="profile-empty-docs">Could not load your documents right now.</div>`;
            }
        } catch (err) {
            if (profileDocumentsList) {
                profileDocumentsList.innerHTML = `<div class="profile-empty-docs">Server connection error while loading documents.</div>`;
            }
        }
    }

    async function removeProfileDocument(docId) {
        if (!authToken) return;
        if (!confirm("Remove this saved document record from your profile? (Raw files are already deleted on upload.)")) {
            return;
        }
        try {
            const res = await fetch(`/api/auth/my-documents/${encodeURIComponent(docId)}`, {
                method: "DELETE",
                headers: { "X-User-Token": authToken }
            });
            const data = await res.json();
            if (res.ok) {
                if (currentUser) currentUser.profile = data.profile || {};
                renderSavedMarksheetState(data.profile || {});
                renderProfileUploadedDocuments(data.documents || [], null);
                showAuthStatus(profileDocsStatus, data.message || "Document removed.", "success");
            } else {
                showAuthStatus(profileDocsStatus, data.detail || "Could not remove document.", "error");
            }
        } catch (err) {
            showAuthStatus(profileDocsStatus, "Network error while removing document.", "error");
        }
    }

    function openProfileScreen() {
        if (!profileScreen) return;
        if (adminScreen && adminScreen.classList.contains("active")) {
            profileReturnScreen = adminScreen;
        } else {
            profileReturnScreen = landingScreen;
        }
        clearProfileStatusMessages();
        if (profilePasswordForm) profilePasswordForm.reset();
        if (profileDeleteForm) profileDeleteForm.reset();

        switchScreen(profileScreen);
        applyProfileLanguage();
        window.scrollTo({ top: 0, behavior: "smooth" });

        if (!currentUser || !authToken) {
            if (profileGuestNotice) profileGuestNotice.classList.remove("hidden");
            if (profileAuthedContent) profileAuthedContent.classList.add("hidden");
            if (profileHeaderRoleBadge) {
                profileHeaderRoleBadge.textContent = "Guest Mode";
                profileHeaderRoleBadge.className = "profile-role-badge role-guest";
            }
            return;
        }

        if (profileGuestNotice) profileGuestNotice.classList.add("hidden");
        if (profileAuthedContent) profileAuthedContent.classList.remove("hidden");
        populateProfileOverviewAndForm(currentUser);
        if (profileDocumentsList) {
            profileDocumentsList.innerHTML = `<div class="profile-empty-docs"><i class="fa-solid fa-spinner fa-spin"></i> Loading your uploaded documents...</div>`;
        }
        fetchProfileDetailsAndDocuments();
    }

    if (openProfileBtn) {
        openProfileBtn.addEventListener("click", openProfileScreen);
        openProfileBtn.addEventListener("keydown", (e) => {
            if (e.key === "Enter" || e.key === " ") {
                e.preventDefault();
                openProfileScreen();
            }
        });
    }

    if (backFromProfileBtn) {
        backFromProfileBtn.addEventListener("click", () => {
            const target = profileReturnScreen || (currentUser && (currentUser.role === "Owner" || currentUser.role === "Editor") ? adminScreen : landingScreen);
            switchScreen(target || landingScreen);
        });
    }

    if (profileGoToLoginBtn) {
        profileGoToLoginBtn.addEventListener("click", () => {
            switchScreen(loginScreen);
        });
    }

    if (profileOpenVectorDbBtn && vectorDbScreen) {
        profileOpenVectorDbBtn.addEventListener("click", () => {
            if (vdbActionStatus) vdbActionStatus.textContent = "";
            switchScreen(vectorDbScreen);
            fetchDBStats();
        });
    }

    if (profileAccountForm) {
        profileAccountForm.addEventListener("submit", async (e) => {
            e.preventDefault();
            if (!authToken) return;
            const fullName = profileEditFullName ? profileEditFullName.value.trim() : "";
            const username = profileEditUsername ? profileEditUsername.value.trim() : "";
            const email = profileEditEmail ? profileEditEmail.value.trim() : "";
            const stream = profileEditStream ? profileEditStream.value : "";

            if (saveProfileAccountBtn) saveProfileAccountBtn.disabled = true;
            showAuthStatus(profileAccountStatus, "Saving profile changes...", "info");
            try {
                const res = await fetch("/api/auth/account", {
                    method: "PUT",
                    headers: {
                        "Content-Type": "application/json",
                        "X-User-Token": authToken
                    },
                    body: JSON.stringify({
                        full_name: fullName,
                        username: username,
                        email: email,
                        stream: stream
                    })
                });
                const data = await res.json();
                if (res.ok && data.user) {
                    currentUser = { ...data.user, token: data.user.token || authToken };
                    syncNavbarProfileChip(currentUser);
                    populateProfileOverviewAndForm(currentUser);
                    renderSavedMarksheetState(currentUser.profile || {});
                    showAuthStatus(profileAccountStatus, data.message || "Profile updated successfully!", "success");
                } else {
                    showAuthStatus(profileAccountStatus, data.detail || "Could not update profile details.", "error");
                }
            } catch (err) {
                showAuthStatus(profileAccountStatus, "Server connection error while saving profile.", "error");
            } finally {
                if (saveProfileAccountBtn) saveProfileAccountBtn.disabled = false;
            }
        });
    }

    if (profilePasswordForm) {
        profilePasswordForm.addEventListener("submit", async (e) => {
            e.preventDefault();
            if (!authToken) return;
            const currentPassword = profileCurrentPassword ? profileCurrentPassword.value : "";
            const newPassword = profileNewPassword ? profileNewPassword.value : "";
            const confirmPassword = profileConfirmPassword ? profileConfirmPassword.value : "";

            if (newPassword.length < 6) {
                showAuthStatus(profilePasswordStatus, "New password must be at least 6 characters long.", "error");
                return;
            }
            if (newPassword !== confirmPassword) {
                showAuthStatus(profilePasswordStatus, "New password and confirmation do not match.", "error");
                return;
            }

            if (saveProfilePasswordBtn) saveProfilePasswordBtn.disabled = true;
            showAuthStatus(profilePasswordStatus, "Updating password...", "info");
            try {
                const res = await fetch("/api/auth/change-password", {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json",
                        "X-User-Token": authToken
                    },
                    body: JSON.stringify({
                        current_password: currentPassword,
                        new_password: newPassword
                    })
                });
                const data = await res.json();
                if (res.ok && data.user) {
                    currentUser = data.user;
                    if (data.user.token) {
                        authToken = data.user.token;
                        localStorage.setItem("entrance_sahaayi_token", authToken);
                    }
                    profilePasswordForm.reset();
                    showAuthStatus(profilePasswordStatus, data.message || "Password changed successfully!", "success");
                } else {
                    showAuthStatus(profilePasswordStatus, data.detail || "Could not change password.", "error");
                }
            } catch (err) {
                showAuthStatus(profilePasswordStatus, "Server connection error while changing password.", "error");
            } finally {
                if (saveProfilePasswordBtn) saveProfilePasswordBtn.disabled = false;
            }
        });
    }

    if (profileDeleteForm) {
        profileDeleteForm.addEventListener("submit", async (e) => {
            e.preventDefault();
            if (!authToken) return;
            const password = deleteAccountPassword ? deleteAccountPassword.value : "";
            if (!password) {
                showAuthStatus(deleteAccountStatus, "Please enter your current password.", "error");
                return;
            }
            if (!deleteAccountConfirmCheck || !deleteAccountConfirmCheck.checked) {
                showAuthStatus(deleteAccountStatus, "Please check the confirmation box before deleting your profile.", "error");
                return;
            }
            if (!confirm("Are you absolutely sure you want to permanently delete your profile and all saved chats, topics, and marksheet data? This cannot be undone.")) {
                return;
            }

            if (deleteAccountSubmitBtn) deleteAccountSubmitBtn.disabled = true;
            showAuthStatus(deleteAccountStatus, "Deleting your profile permanently...", "info");
            try {
                const res = await fetch("/api/auth/account", {
                    method: "DELETE",
                    headers: {
                        "Content-Type": "application/json",
                        "X-User-Token": authToken
                    },
                    body: JSON.stringify({ password })
                });
                const data = await res.json();
                if (res.ok) {
                    currentUser = null;
                    currentUserRole = null;
                    authToken = null;
                    currentSessionId = null;
                    userSessions = [];
                    localStorage.removeItem("entrance_sahaayi_token");
                    document.body.classList.remove("admin-mode");
                    if (historyTopicsList) {
                        historyTopicsList.innerHTML = `<div class="empty-history-text">Log in to save and resume your conversation topics across sessions.</div>`;
                    }
                    if (adminPanelBtn) adminPanelBtn.classList.add("hidden");
                    renderSavedMarksheetState(null);
                    resetCollegePredictorState();
                    profileDeleteForm.reset();
                    clearAuthCredentialFields();
                    switchScreen(loginScreen);
                    if (loginStatusMessage) {
                        showAuthStatus(loginStatusMessage, data.message || "Your profile has been permanently deleted.", "info");
                    }
                } else {
                    showAuthStatus(deleteAccountStatus, data.detail || "Could not delete profile.", "error");
                }
            } catch (err) {
                showAuthStatus(deleteAccountStatus, "Server connection error while deleting profile.", "error");
            } finally {
                if (deleteAccountSubmitBtn) deleteAccountSubmitBtn.disabled = false;
            }
        });
    }

    // -------------------------------------------------------------
    // 3E. LIST OF COURSES IN INDIA (2-COLUMN FILTERS + CARDS VIEW)
    // -------------------------------------------------------------
    const btnOpenCoursesList = document.getElementById("btnOpenCoursesList");
    const backToLandingFromCourses = document.getElementById("backToLandingFromCourses");
    const clearCourseFiltersBtn = document.getElementById("clearCourseFiltersBtn");
    const courseInterestSearchInput = document.getElementById("courseInterestSearchInput");
    const courseInterestOptions = document.getElementById("courseInterestOptions");
    const coursesMainSearchInput = document.getElementById("coursesMainSearchInput");
    const coursesCountLabel = document.getElementById("coursesCountLabel");
    const coursesListCardsContainer = document.getElementById("coursesListCardsContainer");

    let activeCourseInterest = "All";
    let activeCourseSort = "popularity";
    let allCourseInterests = [];
    let coursesSearchTimer = null;

    if (btnOpenCoursesList && coursesScreen) {
        btnOpenCoursesList.addEventListener("click", () => {
            switchScreen(coursesScreen);
            window.scrollTo({ top: 0, behavior: "smooth" });
            loadCoursesCatalog();
        });
    }

    if (backToLandingFromCourses) {
        backToLandingFromCourses.addEventListener("click", () => {
            switchScreen(landingScreen);
        });
    }

    function renderCourseInterestRadios(filterText = "") {
        if (!courseInterestOptions) return;
        const q = filterText.trim().toLowerCase();
        const totalAll = allCourseInterests.reduce((sum, item) => sum + item.count, 0);
        const filtered = allCourseInterests.filter(item => !q || item.name.toLowerCase().includes(q));

        let html = `
            <label class="courses-radio-option">
                <span class="radio-left">
                    <input type="radio" name="courseInterest" value="All" ${activeCourseInterest === "All" ? "checked" : ""}>
                    <span>All Interests</span>
                </span>
                <span class="interest-count">(${totalAll})</span>
            </label>
        `;
        html += filtered.map(item => `
            <label class="courses-radio-option">
                <span class="radio-left">
                    <input type="radio" name="courseInterest" value="${escapeHtmlText(item.name)}" ${activeCourseInterest === item.name ? "checked" : ""}>
                    <span>${escapeHtmlText(item.name)}</span>
                </span>
                <span class="interest-count">(${item.count})</span>
            </label>
        `).join("");

        courseInterestOptions.innerHTML = html;
        courseInterestOptions.querySelectorAll('input[name="courseInterest"]').forEach(radio => {
            radio.addEventListener("change", () => {
                activeCourseInterest = radio.value;
                loadCoursesCatalog();
            });
        });
    }

    async function loadCoursesCatalog() {
        if (!coursesListCardsContainer) return;
        coursesListCardsContainer.innerHTML = `<div class="loading-box"><i class="fa-solid fa-spinner fa-spin"></i> Loading courses...</div>`;
        try {
            const params = new URLSearchParams({ sort: activeCourseSort });
            if (activeCourseInterest && activeCourseInterest !== "All") {
                params.set("interest", activeCourseInterest);
            }
            const mainSearch = (coursesMainSearchInput?.value || "").trim();
            if (mainSearch) params.set("search", mainSearch);

            const res = await fetch(`/api/courses?${params.toString()}`);
            if (!res.ok) {
                coursesListCardsContainer.innerHTML = `<span style="color:#ef4444;">Unable to load courses catalog right now.</span>`;
                return;
            }
            const data = await res.json();
            allCourseInterests = data.interests || [];
            renderCourseInterestRadios(courseInterestSearchInput?.value || "");

            if (coursesCountLabel) {
                coursesCountLabel.textContent = `Showing ${data.total} of ${data.all_count} Courses`;
            }

            const courses = data.courses || [];
            if (courses.length === 0) {
                coursesListCardsContainer.innerHTML = `<div class="empty-state-box"><p>No courses matched your filters. Click <strong>Clear Filters</strong> to view all courses.</p></div>`;
                return;
            }

            coursesListCardsContainer.innerHTML = courses.map(c => {
                const rolesHtml = (c.career_roles || [])
                    .map(r => `<span class="course-role-chip">${escapeHtmlText(r)}</span>`)
                    .join("");
                return `
                    <article class="course-dir-card">
                        <div class="course-dir-top">
                            <div class="course-dir-icon-box"><i class="fa-solid ${escapeHtmlText(c.icon || "fa-graduation-cap")}"></i></div>
                            <div>
                                <h3 class="course-dir-title">${escapeHtmlText(c.name)}</h3>
                                <div class="course-dir-meta-line"><i class="fa-solid fa-clock"></i> <strong>Duration:</strong> ${escapeHtmlText(c.duration || "Varies")} &nbsp;|&nbsp; <i class="fa-solid fa-layer-group"></i> ${escapeHtmlText(c.interest || "")}</div>
                                <div class="course-dir-meta-line"><i class="fa-solid fa-award"></i> <strong>Degrees offered:</strong> <span class="deg-text">${escapeHtmlText(c.degrees_offered || "")}</span></div>
                                <div class="course-dir-meta-line"><i class="fa-solid fa-file-pen"></i> <strong>Entrance Exams:</strong> ${escapeHtmlText(c.entrance_exams || "")}</div>
                            </div>
                        </div>
                        <hr class="course-dir-divider">
                        <p class="course-dir-desc">${escapeHtmlText(c.description || "")}</p>
                        <div class="course-dir-actions">
                            <button type="button" class="btn-course-readmore" data-course-toggle="${escapeHtmlText(c.id)}">
                                Read More <i class="fa-solid fa-arrow-right"></i>
                            </button>
                        </div>
                        <div class="course-dir-expanded hidden" id="courseDetails_${escapeHtmlText(c.id)}">
                            <div><strong><i class="fa-solid fa-user-check"></i> Eligibility:</strong> ${escapeHtmlText(c.eligibility || "Check official brochure")}</div>
                            <div><strong><i class="fa-solid fa-building-columns"></i> Notable Institutes:</strong> ${escapeHtmlText(c.top_institutes || "Various government & private institutes")}</div>
                            <div><strong><i class="fa-solid fa-briefcase"></i> Career Roles:</strong><div class="course-roles-chips">${rolesHtml}</div></div>
                            <div style="margin-top:4px;">
                                <button type="button" class="btn-web-reviews course-ask-sree-btn" data-course-name="${escapeHtmlText(c.name)}">
                                    <i class="fa-solid fa-robot"></i> Ask Sree AI about ${escapeHtmlText(c.name)}
                                </button>
                            </div>
                        </div>
                    </article>
                `;
            }).join("");

            coursesListCardsContainer.querySelectorAll(".btn-course-readmore").forEach(btn => {
                btn.addEventListener("click", () => {
                    const cid = btn.dataset.courseToggle;
                    const panel = document.getElementById(`courseDetails_${cid}`);
                    if (!panel) return;
                    const isHidden = panel.classList.toggle("hidden");
                    btn.innerHTML = isHidden
                        ? `Read More <i class="fa-solid fa-arrow-right"></i>`
                        : `Show Less <i class="fa-solid fa-chevron-up"></i>`;
                });
            });

            coursesListCardsContainer.querySelectorAll(".course-ask-sree-btn").forEach(btn => {
                btn.addEventListener("click", () => {
                    const name = btn.dataset.courseName || "";
                    openSreeOverlay("type");
                    if (sreeTypedInput) {
                        sreeTypedInput.value = `What are the entrance exams and career options for ${name}?`;
                        sreeTypedInput.focus();
                    }
                });
            });
        } catch (err) {
            coursesListCardsContainer.innerHTML = `<span style="color:#ef4444;">Network error loading courses.</span>`;
        }
    }

    document.querySelectorAll('input[name="courseSort"]').forEach(radio => {
        radio.addEventListener("change", () => {
            activeCourseSort = radio.value;
            loadCoursesCatalog();
        });
    });

    if (courseInterestSearchInput) {
        courseInterestSearchInput.addEventListener("input", () => {
            renderCourseInterestRadios(courseInterestSearchInput.value);
        });
    }

    if (coursesMainSearchInput) {
        coursesMainSearchInput.addEventListener("input", () => {
            clearTimeout(coursesSearchTimer);
            coursesSearchTimer = setTimeout(loadCoursesCatalog, 220);
        });
    }

    if (clearCourseFiltersBtn) {
        clearCourseFiltersBtn.addEventListener("click", () => {
            activeCourseInterest = "All";
            activeCourseSort = "popularity";
            const popRadio = document.querySelector('input[name="courseSort"][value="popularity"]');
            if (popRadio) popRadio.checked = true;
            if (courseInterestSearchInput) courseInterestSearchInput.value = "";
            if (coursesMainSearchInput) coursesMainSearchInput.value = "";
            loadCoursesCatalog();
        });
    }

    // -------------------------------------------------------------
    // 4. CHAT ASSISTANT & STRICT RAG GROUNDING (BOTTOM OF EXAM PAGE)
    // -------------------------------------------------------------
    let lastExamQueryWasVoice = false;

    examChatForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const shouldAutoSpeak = lastExamQueryWasVoice;
        lastExamQueryWasVoice = false;
        const query = userInput.value.trim();
        if (!query) return;

        // Auto-detect regional language from query
        const detectedLang = detectUserLanguage(query);
        if (detectedLang && detectedLang !== currentLanguage) {
            changeLanguage(detectedLang);
        }

        appendMessage("user", query, currentUserRole);
        userInput.value = "";

        const typingElem = appendTypingIndicator();

        const headers = { "Content-Type": "application/json" };
        if (authToken) {
            headers["X-User-Token"] = authToken;
        }

        try {
            const res = await fetch("/api/chat", {
                method: "POST",
                headers: headers,
                body: JSON.stringify({
                    query: query,
                    persona: currentUserRole || "Student",
                    exam_context: currentExamContext,
                    language: currentLanguage,
                    session_id: currentSessionId
                })
            });

            const data = await res.json();
            typingElem.remove();

            if (res.ok) {
                appendMessage("bot", data.answer, currentUserRole, data.sources, data.confidence, data.is_faq_short_circuit);
                if (data.session_id) {
                    currentSessionId = data.session_id;
                    if (authToken) fetchUserSessions();
                }

                // Read out automatically ONLY when the user spoke the question via voice / "Hey Sree",
                // never abruptly for typed queries (even if wake-word mode is active in the background).
                if (shouldAutoSpeak) {
                    const lastMsg = examChatHistory.lastElementChild;
                    if (lastMsg) {
                        const playBtn = lastMsg.querySelector(".audio-play-btn");
                        if (playBtn) {
                            setTimeout(() => speakText(data.answer, playBtn), 200);
                        }
                    }
                }
            } else {
                appendMessage("bot", "Error fetching answer from knowledge base.", currentUserRole);
            }
        } catch (err) {
            if (typingElem) typingElem.remove();
            appendMessage("bot", "Server connection error.", currentUserRole);
        }
    });

    function appendMessage(sender, text, role, sources = [], confidence = 0, isFaq = false) {
        const msgDiv = document.createElement("div");
        const isRegional = /[\u0D00-\u0D7F\u0900-\u097F\u0B80-\u0BFF\u0C00-\u0C7F]/.test(text || "");
        msgDiv.className = `message ${sender}-message ${isRegional ? 'regional-newsprint' : ''}`;

        const isBot = sender === "bot";
        const icon = isBot ? "fa-robot" : "fa-user";
        const senderLabel = isBot ? `Sree (${role || 'Student'} Mode)` : t("you");

        let sourcesHtml = "";
        if (isBot && sources && sources.length > 0) {
            const badges = sources.map(s => `<span class="source-badge"><i class="fa-solid fa-file-contract"></i> ${s.source} (${s.relevance}%)</span>`).join("");
            sourcesHtml = `<div class="sources-card"><div><strong>Verified Brochure Citations:</strong></div>${badges}</div>`;
        }

        let audioBtnHtml = "";
        if (isBot) {
            const safeText = escapeQuotes(text);
            audioBtnHtml = `
                <div class="audio-controls" aria-label="Voice response controls">
                    <button class="audio-play-btn" type="button" onclick="speakText(\`${safeText}\`, this)" title="Play or resume response">
                        <i class="fa-solid fa-play"></i> ${t("listen")}
                    </button>
                    <button class="audio-pause-btn" type="button" onclick="pauseSpeech(this)" title="Pause response" disabled>
                        <i class="fa-solid fa-pause"></i> Pause
                    </button>
                    <button class="audio-resume-btn" type="button" onclick="resumeSpeech(this)" title="Resume response" disabled>
                        <i class="fa-solid fa-play"></i> Resume
                    </button>
                    <button class="audio-restart-btn" type="button" onclick="restartSpeech(this, \`${safeText}\`)" title="Play response from beginning">
                        <i class="fa-solid fa-rotate-left"></i> From Beginning
                    </button>
                </div>`;
        }

        msgDiv.innerHTML = `
            <div class="avatar"><i class="fa-solid ${icon}"></i></div>
            <div class="message-content">
                <div class="sender-name">${senderLabel} ${isFaq ? '<span style="color:#06b6d4;">[Instant FAQ Match]</span>' : ''}</div>
                <div>${formatMarkdown(text)}</div>
                ${sourcesHtml}
                ${audioBtnHtml}
            </div>
        `;

        examChatHistory.appendChild(msgDiv);
        examChatHistory.scrollTop = examChatHistory.scrollHeight;
    }

    function appendTypingIndicator() {
        const typingDiv = document.createElement("div");
        typingDiv.className = "message bot-message";
        typingDiv.innerHTML = `
            <div class="avatar"><i class="fa-solid fa-robot"></i></div>
            <div class="message-content"><i class="fa-solid fa-circle-notch fa-spin"></i> ${t("typing", currentExamContext)}</div>
        `;
        examChatHistory.appendChild(typingDiv);
        examChatHistory.scrollTop = examChatHistory.scrollHeight;
        return typingDiv;
    }

    // -------------------------------------------------------------
    // Hands-Free "Hey Sree" Voice Activation Engine (Siri / Google Assistant Mode)
    // -------------------------------------------------------------
    let wakeWordRecognition = null;
    let isRecognitionRunning = false;
    let isSpeaking = false;
    let activeUtterance = null;
    let sreeQueryTimeout = null;
    let speechRestartTimeout = null;
    let recognitionResumeTimer = null;
    let recognitionCooldownUntil = 0;
    let isConversationPausedByOrb = false;
    let voiceFetchAbortController = null;
    const activeAudioInstances = new Set();
    let audioContextInstance = null;

    const navAskSreeBtn = document.getElementById("navAskSreeBtn");
    const navAskSreeLabel = document.getElementById("navAskSreeLabel");
    const wakeWordToggleBtn = document.getElementById("wakeWordToggleBtn");
    const wakeWordBtnLabel = document.getElementById("wakeWordBtnLabel");
    const siriVoiceBanner = document.getElementById("siriVoiceBanner");
    const siriVoiceText = document.getElementById("siriVoiceText");
    const stopSiriVoiceBtn = document.getElementById("stopSiriVoiceBtn");

    const landingQueryForm = document.getElementById("landingQueryForm");
    const landingQueryInput = document.getElementById("landingQueryInput");
    const landingMicBtn = document.getElementById("landingMicBtn");
    const landingSendBtn = document.getElementById("landingSendBtn");
    const landingQueryResponse = document.getElementById("landingQueryResponse");
    const landingUserQueryText = document.getElementById("landingUserQueryText");
    const landingResponseBody = document.getElementById("landingResponseBody");
    const landingResponseSources = document.getElementById("landingResponseSources");
    const landingListenBtn = document.getElementById("landingListenBtn");
    const landingCopyBtn = document.getElementById("landingCopyBtn");
    const landingOpenChatBtn = document.getElementById("landingOpenChatBtn");
    const landingDismissBtn = document.getElementById("landingDismissBtn");

    const sreeFloatingWidget = document.getElementById("sreeFloatingWidget");
    const sreeWidgetStatus = document.getElementById("sreeWidgetStatus");
    const sreeVoiceOverlay = document.getElementById("sreeVoiceOverlay");
    const sreeOverlayStatus = document.getElementById("sreeOverlayStatus");
    const sreeLiveInterim = document.getElementById("sreeLiveInterim");
    const sreeOverlayTranscript = document.getElementById("sreeOverlayTranscript");
    const sreeOverlayCloseBtn = document.getElementById("sreeOverlayCloseBtn");
    const sreeOverlayMuteBtn = document.getElementById("sreeOverlayMuteBtn");
    const sreeMuteBtnLabel = document.getElementById("sreeMuteBtnLabel");
    const sreeClearChatBtn = document.getElementById("sreeClearChatBtn");
    const sreeTypedForm = document.getElementById("sreeTypedForm");
    const sreeTypedInput = document.getElementById("sreeTypedInput");
    const sreeOrbMicBtn = document.getElementById("sreeOrbMicBtn");
    const siriOrbLarge = document.getElementById("siriOrbLarge");
    const micPermissionToast = document.getElementById("micPermissionToast");
    const enableMicBtn = document.getElementById("enableMicBtn");
    const typeInsteadBtn = document.getElementById("typeInsteadBtn");

    const tabSreeType = document.getElementById("tabSreeType");
    const tabSreeVoice = document.getElementById("tabSreeVoice");
    const sreeVoiceModeSection = document.getElementById("sreeVoiceModeSection");
    const sreeTypeModeBanner = document.getElementById("sreeTypeModeBanner");
    const sreeSwitchToTypeBtn = document.getElementById("sreeSwitchToTypeBtn");

    let currentLandingAnswerText = "";
    let currentModalMode = "type"; // "type" or "voice"
    let landingSpeechRec = null;
    let isLandingMicListening = false;

    function playWakeChime() {
        try {
            if (!audioContextInstance) {
                audioContextInstance = new (window.AudioContext || window.webkitAudioContext)();
            }
            if (audioContextInstance.state === 'suspended') {
                audioContextInstance.resume();
            }
            const osc = audioContextInstance.createOscillator();
            const gain = audioContextInstance.createGain();
            osc.type = 'sine';
            osc.frequency.setValueAtTime(587.33, audioContextInstance.currentTime); // D5
            osc.frequency.exponentialRampToValueAtTime(880, audioContextInstance.currentTime + 0.15); // A5
            gain.gain.setValueAtTime(0.2, audioContextInstance.currentTime);
            gain.gain.exponentialRampToValueAtTime(0.01, audioContextInstance.currentTime + 0.35);
            osc.connect(gain);
            gain.connect(audioContextInstance.destination);
            osc.start();
            osc.stop(audioContextInstance.currentTime + 0.35);
        } catch(e) {
            console.warn("Audio chime play error:", e);
        }
    }

    function getSreeVoiceGreeting() {
        switch (currentLanguage) {
            case "hi-IN":
                return "नमस्ते! मैं Sree हूँ। बताइए मैं आपकी क्या मदद कर सकती हूँ?";
            case "ml-IN":
                return "ഹലോ! ഞാൻ Sree. പറയൂ, ഞാൻ എങ്ങനെ സഹായിക്കണം?";
            case "ta-IN":
                return "வணக்கம்! நான் Sree. சொல்லுங்கள், நான் எவ்வாறு உதவட்டும்?";
            case "te-IN":
                return "నమస్కారం! నేను Sree. చెప్పండి, నేను మీకు ఎలా సహాయపడగలను?";
            default:
                return "Hi there! I am Sree. How can I help you today?";
        }
    }

    function normalizeVoiceText(text) {
        if (!text) return "";
        return text.toLowerCase()
            .replace(/[.,\/#!$%\^&\*;:{}=\-_`~()?"'’]/g, " ")
            .replace(/\s+/g, " ")
            .trim();
    }

    function appendOverlayUserMessage(text) {
        if (!sreeOverlayTranscript) return;
        const hint = sreeOverlayTranscript.querySelector(".sree-placeholder-hint");
        if (hint) hint.remove();

        const isRegional = /[\u0D00-\u0D7F\u0900-\u097F\u0B80-\u0BFF\u0C00-\u0C7F]/.test(text || "");
        const bubble = document.createElement("div");
        bubble.className = `sree-bubble sree-bubble-user ${isRegional ? 'regional-newsprint' : ''}`;
        bubble.innerHTML = `
            <div class="sree-bubble-sender"><i class="fa-solid fa-user"></i> You</div>
            <div class="sree-bubble-text">${escapeQuotes(text)}</div>
        `;
        sreeOverlayTranscript.appendChild(bubble);
        sreeOverlayTranscript.scrollTop = sreeOverlayTranscript.scrollHeight;
    }

    function showOverlayThinking() {
        removeOverlayThinking();
        if (!sreeOverlayTranscript) return;
        const thinking = document.createElement("div");
        thinking.id = "sreeOverlayThinking";
        thinking.className = "sree-bubble sree-bubble-bot sree-bubble-thinking";
        thinking.innerHTML = `
            <div class="sree-bubble-sender"><i class="fa-solid fa-wand-magic-sparkles"></i> Sree AI</div>
            <div class="sree-bubble-text"><i class="fa-solid fa-spinner fa-spin"></i> Sree is analyzing official brochures & preparing your answer...</div>
        `;
        sreeOverlayTranscript.appendChild(thinking);
        sreeOverlayTranscript.scrollTop = sreeOverlayTranscript.scrollHeight;
    }

    function removeOverlayThinking() {
        const thinking = document.getElementById("sreeOverlayThinking");
        if (thinking) thinking.remove();
    }

    function appendOverlayBotMessage(answer, sources) {
        removeOverlayThinking();
        if (!sreeOverlayTranscript) return;

        const isRegional = /[\u0D00-\u0D7F\u0900-\u097F\u0B80-\u0BFF\u0C00-\u0C7F]/.test(answer || "");
        const bubble = document.createElement("div");
        bubble.className = `sree-bubble sree-bubble-bot ${isRegional ? 'regional-newsprint' : ''}`;
        let sourcesHtml = "";
        if (sources && Array.isArray(sources) && sources.length > 0) {
            sourcesHtml = `
                <div class="sree-bubble-sources">
                    <i class="fa-solid fa-book-bookmark"></i> Sources:
                    ${sources.map(s => `<span class="sree-bubble-badge">${escapeQuotes(typeof s === 'string' ? s : s.title || s.source || 'Official Brochure')}</span>`).join(' ')}
                </div>
            `;
        }

        bubble.innerHTML = `
            <div class="sree-bubble-sender"><i class="fa-solid fa-wand-magic-sparkles"></i> Sree AI</div>
            <div class="sree-bubble-text">${formatMarkdown(answer)}</div>
            ${sourcesHtml}
        `;
        sreeOverlayTranscript.appendChild(bubble);
        sreeOverlayTranscript.scrollTop = sreeOverlayTranscript.scrollHeight;
    }

    function clearOverlayTranscript() {
        if (!sreeOverlayTranscript) return;
        const st = getSreeT();
        sreeOverlayTranscript.innerHTML = `
            <div class="sree-placeholder-hint">
                <p style="color:var(--text-muted); font-style:italic;"><i class="fa-solid fa-circle-info"></i> ${st.placeholderHint}</p>
            </div>
        `;
        if (sreeOverlayStatus) {
            sreeOverlayStatus.innerHTML = isWakeWordMode
                ? st.listeningHeySree
                : st.readyStatus;
        }
    }

    let speechSilenceDebounceTimer = null;

    function initWakeWordEngine() {
        const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
        if (!SpeechRecognition) {
            console.warn("SpeechRecognition not supported in this browser.");
            if (sreeOverlayStatus) {
                sreeOverlayStatus.innerHTML = `<span style="color:#f59e0b;"><i class="fa-solid fa-keyboard"></i> Voice mic not supported in this browser. Please type your question below! ⌨️</span>`;
            }
            if (wakeWordBtnLabel) wakeWordBtnLabel.textContent = `Type with Sree 💬`;
            return null;
        }

        if (wakeWordRecognition) {
            return wakeWordRecognition;
        }

        const rec = new SpeechRecognition();
        rec.continuous = true;
        rec.interimResults = true;
        rec.lang = currentLanguage || "en-IN";

        rec.onstart = () => {
            isRecognitionRunning = true;
            console.log("Sree continuous recognition active. Lang:", rec.lang);
            if (isSpeaking || Date.now() < recognitionCooldownUntil) {
                safeStopRecognition(true);
                return;
            }
            updateVoiceUIState(true);
            const st = getSreeT();
            setAssistantVisualState("listening", isSreeListeningForQuery
                ? st.listeningNewQuestion
                : st.listeningHeySree);
        };

        rec.onresult = (event) => {
            // Never transcribe anything while Sree is speaking or inside the post-interrupt echo cooldown
            if (!isWakeWordMode || isSpeaking || Date.now() < recognitionCooldownUntil) return;

            let interimTranscript = "";
            let finalTranscript = "";

            for (let i = event.resultIndex; i < event.results.length; i++) {
                const res = event.results[i];
                if (res.isFinal) {
                    finalTranscript += res[0].transcript + " ";
                } else {
                    interimTranscript += res[0].transcript;
                }
            }

            const rawCombined = (finalTranscript + interimTranscript).trim();
            if (!rawCombined) return;
            const clean = normalizeVoiceText(rawCombined);

            // 1. Interrupt / Pause commands
            const waitKeywords = ["wait", "hold on", "stop speaking", "pause", "നിൽക്കൂ", "കാത്തിരിക്കൂ", "ഒരു നിമിഷം", "രുകോ"];
            if (waitKeywords.some(kw => clean.includes(kw))) {
                pauseConversationAndWaitForNewQuestion(true);
                return;
            }

            // Real-Time Live Transcript Preview: User sees their words instantaneously!
            if (sreeLiveInterim) {
                sreeLiveInterim.classList.remove("hidden");
                sreeLiveInterim.innerHTML = `<i class="fa-solid fa-waveform-lines"></i> Hearing: "<em>${escapeQuotes(rawCombined)}</em>"`;
            }

            // 2. Wake Word Detection Keywords (Instant triggering on interim text!)
            const wakeKeywords = [
                "hey sree", "hi sree", "hello sree", "ok sree",
                "hey shree", "hi shree", "hello shree", "ok shree",
                "hey sri", "hi sri", "hello sri", "ok sri",
                "hey siri", "hi siri", "hello siri",
                "hey three", "hey 3", "a3",
                "sree", "shree", "sri", "siri",
                // Malayalam wake words
                "ശ്രീ", "ഹലോ ശ്രീ", "ഹായ് ശ്രീ", "നമസ്കാരം ശ്രീ", "ഹലോ sree", "ഹായ് sree",
                // Hindi, Tamil, Telugu wake words
                "नमस्ते श्री", "வணக்கம் ஸ்ரீ", "నమస్కారం శ్రీ"
            ];

            let matchedKeyword = null;
            let matchIndex = -1;
            for (const kw of wakeKeywords) {
                const idx = clean.indexOf(kw);
                if (idx !== -1) {
                    matchedKeyword = kw;
                    matchIndex = idx;
                    break;
                }
            }

            // A. Wake word called alone (e.g. user says "Hey Sree" or "ശ്രീ")
            if (matchedKeyword) {
                let queryAfter = clean.substring(matchIndex + matchedKeyword.length).trim();
                queryAfter = queryAfter.replace(/^[,\s.:?]+/, '').trim();

                // Spoke wake word alone -> chime and greet immediately
                if (queryAfter.length <= 1 && !isSreeListeningForQuery) {
                    clearTimeout(speechSilenceDebounceTimer);
                    playWakeChime();
                    openSreeOverlay("voice");
                    isSreeListeningForQuery = true;
                    const greeting = getSreeVoiceGreeting();
                    setAssistantVisualState("speaking", `<strong>Sree:</strong> "${greeting}"`);
                    appendOverlayBotMessage(greeting, []);

                    speakAssistantVoice(greeting, () => {
                        isSreeListeningForQuery = true;
                        setAssistantVisualState("listening", `Sree is listening to you... Speak your question now! 🎙️`);
                        if (sreeLiveInterim) sreeLiveInterim.classList.add("hidden");
                        clearTimeout(sreeQueryTimeout);
                        sreeQueryTimeout = setTimeout(() => {
                            if (isSreeListeningForQuery && !isSpeaking) {
                                isSreeListeningForQuery = false;
                                setAssistantVisualState("standby", `Ready • Say "Hey Sree" or speak your question 🎙️`);
                            }
                        }, 12000);
                    });
                    return;
                }
            }

            // B. User is speaking a query (with wake word in one breath, or in active voice mode)
            if (isSreeListeningForQuery || currentModalMode === "voice" || matchedKeyword) {
                let actualQuery = rawCombined.trim();
                if (matchedKeyword) {
                    actualQuery = clean.substring(matchIndex + matchedKeyword.length).trim();
                    actualQuery = actualQuery.replace(/^[,\s.:?]+/, '').trim();
                }

                if (actualQuery.length > 2) {
                    setAssistantVisualState("listening", `Hearing: "<em>${escapeQuotes(actualQuery)}</em>" 🎙️`);

                    // Fast Snappy Endpointing: 900ms silence or immediate on isFinal
                    clearTimeout(speechSilenceDebounceTimer);
                    const lastResult = event.results[event.results.length - 1];
                    const isFinalEvent = lastResult && lastResult.isFinal;
                    const delay = isFinalEvent ? 150 : 900;

                    speechSilenceDebounceTimer = setTimeout(() => {
                        clearTimeout(speechSilenceDebounceTimer);
                        isSreeListeningForQuery = false;
                        if (sreeLiveInterim) sreeLiveInterim.classList.add("hidden");
                        processSreeVoiceQuery(actualQuery);
                    }, delay);
                }
            }
        };

        rec.onerror = (e) => {
            console.warn("SpeechRecognition error:", e.error);
            // DO NOT stop on normal pauses or silence timeouts!
            if (e.error === "no-speech" || e.error === "aborted") {
                return;
            }
            if (e.error === "network") {
                // Smooth reconnect after transient network drop
                clearTimeout(speechRestartTimeout);
                speechRestartTimeout = setTimeout(() => {
                    if (isWakeWordMode && !isSpeaking && !isRecognitionRunning) {
                        safeStartRecognition();
                    }
                }, 600);
                return;
            }
            if (e.error === "not-allowed" || e.error === "service-not-allowed") {
                stopWakeWordEngine(false);
                setSreeModalMode("type");
                if (sreeTypeModeBanner) {
                    sreeTypeModeBanner.innerHTML = `<i class="fa-solid fa-circle-info" style="color:#f59e0b;"></i> <span>Microphone blocked or not allowed. Switched to Keyboard Typing mode — type your question freely below! ⌨️</span>`;
                }
                if (sreeOverlayStatus) {
                    sreeOverlayStatus.innerHTML = `<span style="color:#f59e0b;"><i class="fa-solid fa-keyboard"></i> Switched to Typing Mode. Type your question below! ⌨️</span>`;
                }
                if (micPermissionToast) micPermissionToast.classList.add("hidden");
            }
        };

        rec.onend = () => {
            isRecognitionRunning = false;
            // Always keep continuous assistant listening loop alive if active and not currently speaking
            if (isWakeWordMode && !isSpeaking && Date.now() >= recognitionCooldownUntil) {
                clearTimeout(speechRestartTimeout);
                speechRestartTimeout = setTimeout(() => {
                    if (isWakeWordMode && !isSpeaking && !isRecognitionRunning && Date.now() >= recognitionCooldownUntil) {
                        safeStartRecognition();
                    }
                }, 250);
            }
        };

        wakeWordRecognition = rec;
        return wakeWordRecognition;
    }

    function safeStartRecognition() {
        if (!isWakeWordMode || isSpeaking || isRecognitionRunning) return;
        if (Date.now() < recognitionCooldownUntil) {
            clearTimeout(recognitionResumeTimer);
            const waitMs = Math.max(50, recognitionCooldownUntil - Date.now() + 20);
            recognitionResumeTimer = setTimeout(() => {
                if (isWakeWordMode && !isSpeaking && !isRecognitionRunning && Date.now() >= recognitionCooldownUntil) {
                    safeStartRecognition();
                }
            }, waitMs);
            return;
        }
        if (!wakeWordRecognition) initWakeWordEngine();
        if (!wakeWordRecognition) return;

        try {
            wakeWordRecognition.lang = currentLanguage || "en-IN";
            wakeWordRecognition.start();
        } catch (e) {
            console.warn("safeStartRecognition start error:", e.message);
            clearTimeout(speechRestartTimeout);
            speechRestartTimeout = setTimeout(() => {
                if (isWakeWordMode && !isSpeaking && !isRecognitionRunning && wakeWordRecognition && Date.now() >= recognitionCooldownUntil) {
                    try { wakeWordRecognition.start(); } catch (err) {}
                }
            }, 600);
        }
    }

    function safeStopRecognition(abortImmediately = true) {
        clearTimeout(speechRestartTimeout);
        if (wakeWordRecognition && isRecognitionRunning) {
            try {
                // Use abort() so buffered speaker audio is discarded instead of flushed into onresult
                if (abortImmediately && typeof wakeWordRecognition.abort === "function") {
                    wakeWordRecognition.abort();
                } else {
                    wakeWordRecognition.stop();
                }
            } catch (e) {}
            if (abortImmediately) {
                isRecognitionRunning = false;
            }
        }
    }

    // -------------------------------------------------------------
    // Regional Voice & Multi-Lingual Speech Processing Engine
    // -------------------------------------------------------------
    function detectUserLanguage(text) {
        if (!text || typeof text !== "string") return currentLanguage || "en-IN";
        const clean = text.trim();

        // 1. Script checks
        if (/[\u0D00-\u0D7F]/.test(clean)) return "ml-IN";
        if (/[\u0900-\u097F]/.test(clean)) return "hi-IN";
        if (/[\u0B80-\u0BFF]/.test(clean)) return "ta-IN";
        if (/[\u0C00-\u0C7F]/.test(clean)) return "te-IN";

        // 2. Phonetic / Romanized regional keywords (e.g. Manglish, Hinglish)
        const mlPhonetic = /\b(enthanu|entha|eppozhanu|eppol|eppozha|engane|parayamo|parayu|parayum|ariyaamo|ariyumo|chodikkan|padikkan|padikuka|njan|ente|enikku|makkal|makkalkku|pariiksha|pareeksha|parixa|sahayikku|sahayam|aaranu|enthokkeyanu|kooduthal|marupadi|keralathile|keralam|malayalam|malayalathil|silabas|yogyatha|markukal|vidyarthikal|rakshithakkal)\b/i;
        if (mlPhonetic.test(clean)) return "ml-IN";

        const hiPhonetic = /\b(kya|kaise|kab|kahan|kyon|batao|bataiye|namaste|padhai|chahiye|hindi|hindimein|pariksha|patrata|bachhon)\b/i;
        if (hiPhonetic.test(clean)) return "hi-IN";

        const taPhonetic = /\b(eppadi|eppothu|enna|sollunga|vanakkam|theriyuma|padikka|tamil|tamilil|thervu|thakuthi)\b/i;
        if (taPhonetic.test(clean)) return "ta-IN";

        const tePhonetic = /\b(eppudu|ela|enti|cheppandi|namaskaram|teliyali|telugu|telugulo|pariksha|arhatha)\b/i;
        if (tePhonetic.test(clean)) return "te-IN";

        return currentLanguage || "en-IN";
    }

    function prepareTextForSpeech(rawText) {
        if (!rawText) return "";
        return rawText
            .replace(/https?:\/\/\S+/g, "")
            .replace(/[*#_`>~]/g, "")
            .replace(/[\u{1F300}-\u{1FAFF}\u{2600}-\u{27BF}]/gu, "") // Strip emoji symbols for clean diction
            .replace(/\b(NTA|CBT|OMR|CEE|CAP|DU|BHU|JNU|NIT|IIIT|AIIMS|MBBS|BDS)\b/g, (m) => m.split("").join(" "))
            .replace(/\s+/g, " ")
            .trim();
    }

    function getBestVoiceForLanguage(targetLang, sampleText) {
        if (!('speechSynthesis' in window)) return null;
        const voices = window.speechSynthesis.getVoices() || [];
        if (voices.length === 0) return null;

        let lang = targetLang || currentLanguage || "en-IN";
        if (sampleText) {
            if (/[\u0D00-\u0D7F]/.test(sampleText)) lang = "ml-IN";
            else if (/[\u0900-\u097F]/.test(sampleText)) lang = "hi-IN";
            else if (/[\u0B80-\u0BFF]/.test(sampleText)) lang = "ta-IN";
            else if (/[\u0C00-\u0C7F]/.test(sampleText)) lang = "te-IN";
        }

        const prefix = lang.split("-")[0].toLowerCase();
        const langNames = {
            "ml": ["malayalam", "മലയാളം"],
            "hi": ["hindi", "हिन्दी", "हिंदी"],
            "ta": ["tamil", "தமிழ்"],
            "te": ["telugu", "తెలుగు"],
            "en": ["english"]
        };
        const keywords = langNames[prefix] || [];

        // 1. Exact match on BCP-47 tag (e.g. 'ml-IN', 'hi-IN', 'ta-IN')
        let match = voices.find(v => v.lang && v.lang.toLowerCase().replace('_', '-') === lang.toLowerCase());
        if (match) return { voice: match, lang: lang };

        // 2. Prefix match on language code (e.g. 'ml', 'hi', 'ta', 'te')
        match = voices.find(v => v.lang && v.lang.toLowerCase().startsWith(prefix));
        if (match) return { voice: match, lang: lang };

        // 3. Name match on voice name (e.g. 'Google മലയാളം', 'Microsoft Hemant')
        for (const kw of keywords) {
            match = voices.find(v => v.name && v.name.toLowerCase().includes(kw));
            if (match) return { voice: match, lang: lang };
        }

        // 4. Fallback to Indian English / Indian voice for authentic subcontinental pronunciation
        const indianVoice = voices.find(v => v.lang && (v.lang.toLowerCase().includes("in") || v.name.toLowerCase().includes("india")));
        if (indianVoice) return { voice: indianVoice, lang: lang };

        // 5. Default browser voice
        const defaultVoice = voices.find(v => v.default) || voices[0];
        return { voice: defaultVoice, lang: lang };
    }

    // Pre-warm voices list on initial load
    if ('speechSynthesis' in window) {
        window.speechSynthesis.onvoiceschanged = () => {
            window.speechSynthesis.getVoices();
        };
        window.speechSynthesis.getVoices();
    }

    let currentTtsAudio = null;
    let speechSessionId = 0;
    let fallbackSpeechTimeout = null;
    let voiceQueryVersion = 0;

    function shouldUseBackendTTS(text, lang) {
        if (!text) return false;
        const isMalayalam = /[\u0D00-\u0D7F]/.test(text) || (lang && lang.startsWith("ml"));
        if (isMalayalam) return true; // Windows has no offline Malayalam TTS voice; backend gTTS produces fluent Malayalam speech!

        // For other regional scripts, if speechSynthesis has no native voice installed, use backend TTS
        const isHindi = /[\u0900-\u097F]/.test(text) || (lang && lang.startsWith("hi"));
        const isTamil = /[\u0B80-\u0BFF]/.test(text) || (lang && lang.startsWith("ta"));
        const isTelugu = /[\u0C00-\u0C7F]/.test(text) || (lang && lang.startsWith("te"));

        if (isHindi || isTamil || isTelugu) {
            const voices = ('speechSynthesis' in window) ? (window.speechSynthesis.getVoices() || []) : [];
            const prefix = isHindi ? "hi" : (isTamil ? "ta" : "te");
            const hasVoice = voices.some(v => v.lang && v.lang.toLowerCase().startsWith(prefix));
            return !hasVoice;
        }
        return false;
    }

    function stopSingleAudioElement(audioObj) {
        if (!audioObj) return;
        try {
            audioObj.onended = null;
            audioObj.onerror = null;
            audioObj.pause();
            audioObj.currentTime = 0;
            audioObj.removeAttribute("src");
            audioObj.load();
        } catch (e) {}
        activeAudioInstances.delete(audioObj);
    }

    function stopAllSpeechAudio() {
        speechSessionId += 1;
        if (fallbackSpeechTimeout) {
            clearTimeout(fallbackSpeechTimeout);
            fallbackSpeechTimeout = null;
        }
        if (currentTtsAudio) {
            stopSingleAudioElement(currentTtsAudio);
            currentTtsAudio = null;
        }
        if (activeAudioInstances.size > 0) {
            Array.from(activeAudioInstances).forEach(a => stopSingleAudioElement(a));
            activeAudioInstances.clear();
        }
        if (activeUtterance) {
            try {
                activeUtterance.onend = null;
                activeUtterance.onerror = null;
            } catch (e) {}
            activeUtterance = null;
        }
        if ('speechSynthesis' in window) {
            try {
                // Calling pause() before cancel() ensures Chromium on Windows flushes audio immediately
                window.speechSynthesis.pause();
                window.speechSynthesis.cancel();
            } catch (e) {}
        }
        if (typeof activeSpeech !== "undefined" && activeSpeech) {
            try {
                resetSpeechControls(activeSpeech);
            } catch (e) {}
        }
        isSpeaking = false;
    }

    function speakAssistantVoice(text, onComplete) {
        if (!text || !text.trim()) {
            if (onComplete) onComplete();
            return;
        }

        try {
            stopAllSpeechAudio();
            const sessionId = speechSessionId;
            isSpeaking = true;
            safeStopRecognition();

            const cleanText = prepareTextForSpeech(text);
            const effectiveLang = currentLanguage || "en-IN";

            if (shouldUseBackendTTS(cleanText, effectiveLang)) {
                let langCode = "ml";
                if (/[\u0900-\u097F]/.test(cleanText) || effectiveLang.startsWith("hi")) langCode = "hi";
                else if (/[\u0B80-\u0BFF]/.test(cleanText) || effectiveLang.startsWith("ta")) langCode = "ta";
                else if (/[\u0C00-\u0C7F]/.test(cleanText) || effectiveLang.startsWith("te")) langCode = "te";

                // Extract first 380 chars for snappy spoken audio response
                const snippet = cleanText.substring(0, 380);
                const audioUrl = `/api/tts?text=${encodeURIComponent(snippet)}&lang=${encodeURIComponent(langCode)}`;
                const audio = new Audio(audioUrl);
                activeAudioInstances.add(audio);
                currentTtsAudio = audio;

                let finished = false;
                const handleFinish = () => {
                    if (finished || sessionId !== speechSessionId) return;
                    finished = true;
                    isSpeaking = false;
                    activeAudioInstances.delete(audio);
                    currentTtsAudio = null;
                    if (onComplete) onComplete();
                    if (isWakeWordMode) {
                        recognitionCooldownUntil = Date.now() + 450;
                        setTimeout(() => {
                            if (sessionId === speechSessionId && !isSpeaking && Date.now() >= recognitionCooldownUntil) {
                                safeStartRecognition();
                            }
                        }, 500);
                    }
                };

                audio.onended = handleFinish;
                audio.onerror = (err) => {
                    if (finished || sessionId !== speechSessionId) return;
                    console.warn("Backend TTS playback error, falling back to browser voice:", err);
                    currentTtsAudio = null;
                    fallbackBrowserSpeak(cleanText, effectiveLang, onComplete, sessionId);
                };

                const playPromise = audio.play();
                if (playPromise !== undefined) {
                    playPromise.catch(err => {
                        if (finished || sessionId !== speechSessionId) return;
                        console.warn("Audio play() blocked:", err);
                        currentTtsAudio = null;
                        fallbackBrowserSpeak(cleanText, effectiveLang, onComplete, sessionId);
                    });
                }
                return;
            }

            fallbackBrowserSpeak(cleanText, effectiveLang, onComplete, sessionId);
        } catch (e) {
            console.warn("speakAssistantVoice exception:", e);
            stopAllSpeechAudio();
            if (onComplete) onComplete();
            if (isWakeWordMode) setTimeout(() => safeStartRecognition(), 300);
        }
    }

    function fallbackBrowserSpeak(cleanText, effectiveLang, onComplete, expectedSessionId = null) {
        if (expectedSessionId !== null && expectedSessionId !== speechSessionId) return;
        const sessionId = expectedSessionId !== null ? expectedSessionId : speechSessionId;

        if (!('speechSynthesis' in window)) {
            if (sessionId === speechSessionId) {
                isSpeaking = false;
                if (onComplete) onComplete();
            }
            return;
        }

        try {
            window.speechSynthesis.cancel();
            const utterance = new SpeechSynthesisUtterance(cleanText);
            const voiceInfo = getBestVoiceForLanguage(effectiveLang, cleanText);
            if (voiceInfo && voiceInfo.voice) {
                utterance.voice = voiceInfo.voice;
                utterance.lang = voiceInfo.lang;
            } else {
                utterance.lang = effectiveLang;
            }
            utterance.rate = 0.95;
            utterance.pitch = 1.0;
            activeUtterance = utterance;

            let finished = false;
            const handleFinish = () => {
                if (finished || sessionId !== speechSessionId) return;
                finished = true;
                if (fallbackSpeechTimeout) {
                    clearTimeout(fallbackSpeechTimeout);
                    fallbackSpeechTimeout = null;
                }
                isSpeaking = false;
                activeUtterance = null;
                if (onComplete) onComplete();
                if (isWakeWordMode) {
                    setTimeout(() => {
                        if (sessionId === speechSessionId) safeStartRecognition();
                    }, 300);
                }
            };

            utterance.onend = handleFinish;
            utterance.onerror = () => handleFinish();

            const durationEstimate = Math.max(3000, Math.min(30000, cleanText.length * 90));
            fallbackSpeechTimeout = setTimeout(() => {
                if (sessionId === speechSessionId && isSpeaking && activeUtterance === utterance) {
                    window.speechSynthesis.cancel();
                    handleFinish();
                }
            }, durationEstimate + 2500);

            window.speechSynthesis.speak(utterance);
        } catch (e) {
            console.warn("fallbackBrowserSpeak exception:", e);
            if (sessionId === speechSessionId) {
                isSpeaking = false;
                if (onComplete) onComplete();
            }
        }
    }

    function processSreeVoiceQuery(query) {
        if (!query || !query.trim()) return;
        const cleanQuery = query.trim();

        openSreeOverlay("voice");
        setAssistantVisualState("thinking", `Sree is thinking & consulting official brochures... ⚡`);
        if (sreeLiveInterim) sreeLiveInterim.classList.add("hidden");
        appendOverlayUserMessage(cleanQuery);
        showOverlayThinking();

        if (userInput) userInput.value = cleanQuery;
        safeStopRecognition();

        submitGlobalSreeVoiceChat(cleanQuery);
    }

    async function submitGlobalSreeVoiceChat(queryText) {
        const reqVersion = ++voiceQueryVersion;
        const headers = { "Content-Type": "application/json" };
        if (authToken) headers["X-User-Token"] = authToken;

        // Auto-detect regional language from spoken or typed query
        const detectedLang = detectUserLanguage(queryText);
        if (detectedLang && detectedLang !== currentLanguage) {
            changeLanguage(detectedLang);
        }

        // If currently in exam detail screen with chat history visible, append user query
        if (examChatHistory && currentExamContext) {
            appendMessage("user", queryText, currentUserRole);
        }

        try {
            const abortCtrl = new AbortController();
            voiceFetchAbortController = abortCtrl;
            const res = await fetch("/api/chat", {
                method: "POST",
                headers: headers,
                signal: abortCtrl.signal,
                body: JSON.stringify({
                    query: queryText,
                    persona: currentUserRole || "Student",
                    exam_context: currentExamContext || null,
                    language: currentLanguage,
                    session_id: currentSessionId
                })
            });

            const data = await res.json();
            if (reqVersion !== voiceQueryVersion) return;
            if (voiceFetchAbortController === abortCtrl) voiceFetchAbortController = null;
            if (res.ok) {
                updateSreeStatus(`<strong>Sree AI Response</strong>`);
                appendOverlayBotMessage(data.answer, data.sources);

                if (data.session_id) {
                    currentSessionId = data.session_id;
                    if (authToken) fetchUserSessions();
                }

                // Also append to exam chat history if visible
                if (examChatHistory && currentExamContext) {
                    appendMessage("bot", data.answer, currentUserRole, data.sources, data.confidence, data.is_faq_short_circuit);
                }

                // Assistant speaking state with audio waves
                setAssistantVisualState("speaking", `Sree is speaking... (Click orb or say "Wait" to pause) 🔊`);

                // Read aloud response in regional voice
                speakAssistantVoice(data.answer, () => {
                    // Continuous Turn-Taking Conversation Loop (Google Assistant / Siri Style!)
                    if (isWakeWordMode || currentModalMode === "voice") {
                        isSreeListeningForQuery = true;
                        setAssistantVisualState("listening", `Listening for your next question... Speak freely! 🎙️`);
                        if (sreeLiveInterim) sreeLiveInterim.classList.add("hidden");
                        safeStartRecognition();

                        clearTimeout(sreeQueryTimeout);
                        sreeQueryTimeout = setTimeout(() => {
                            if (isSreeListeningForQuery && !isSpeaking) {
                                isSreeListeningForQuery = false;
                                setAssistantVisualState("standby", `Ready • Say "Hey Sree" or speak your question 🎙️`);
                            }
                        }, 10000); // 10 second active follow-up conversational window
                    } else {
                        setAssistantVisualState("standby", `Sree AI Ready. Ask another question by voice or typing! 💬`);
                    }
                });
            } else {
                const errDetail = data.detail || "Unable to get an answer from entrance database.";
                updateSreeStatus(`<span style="color:#ef4444;">Could not process request</span>`);
                appendOverlayBotMessage(`⚠️ ${errDetail}`, []);
                speakAssistantVoice("Sorry, I could not retrieve information for that query. Please try asking again.", () => {
                    if (isWakeWordMode) updateSreeStatus(`Listening for <strong>"Hey Sree"</strong> (or type below)... 🎙️`);
                });
            }
        } catch (err) {
            if (err && err.name === "AbortError") {
                return;
            }
            if (reqVersion !== voiceQueryVersion) return;
            console.error("Voice chat API error:", err);
            updateSreeStatus(`<span style="color:#ef4444;">Connection error</span>`);
            appendOverlayBotMessage(`⚠️ Error connecting to Entrance Sahaayi AI. Please check your connection.`, []);
            speakAssistantVoice("I am having trouble connecting to the server. Please try again.", () => {
                if (isWakeWordMode) updateSreeStatus(`Listening for <strong>"Hey Sree"</strong> (or type below)... 🎙️`);
            });
        }
    }

    function setSreeModalMode(mode) {
        currentModalMode = mode;
        if (mode === "type") {
            if (tabSreeType) tabSreeType.classList.add("active");
            if (tabSreeVoice) tabSreeVoice.classList.remove("active");
            if (sreeTypeModeBanner) sreeTypeModeBanner.classList.remove("hidden");
            if (sreeVoiceModeSection) sreeVoiceModeSection.classList.add("hidden");
            stopWakeWordEngine(false);
            if (sreeWidgetStatus) sreeWidgetStatus.textContent = "Type or Speak 💬🎙️";
            setTimeout(() => {
                if (sreeTypedInput) sreeTypedInput.focus();
            }, 100);
        } else {
            if (tabSreeVoice) tabSreeVoice.classList.add("active");
            if (tabSreeType) tabSreeType.classList.remove("active");
            if (sreeVoiceModeSection) sreeVoiceModeSection.classList.remove("hidden");
            if (sreeTypeModeBanner) sreeTypeModeBanner.classList.add("hidden");
            isSreeListeningForQuery = true;
            setAssistantVisualState("listening", `Sree is listening to you... Speak your question now! 🎙️`);
            if (!isWakeWordMode) {
                if (localStorage.getItem("sree_mic_permission") === "granted") {
                    startWakeWordEngine();
                } else {
                    requestMicrophoneAccess(() => startWakeWordEngine());
                }
            } else {
                safeStartRecognition();
            }
        }
    }

    function openSreeOverlay(initialMode = "type", freshStart = false) {
        if (freshStart) {
            stopAllSpeechAudio();
            currentSessionId = null;
            if (sreeTypedInput) sreeTypedInput.value = "";
            if (sreeLiveInterim) sreeLiveInterim.classList.add("hidden");
            clearOverlayTranscript();
        }
        if (sreeVoiceOverlay) {
            sreeVoiceOverlay.classList.remove("hidden");
            setSreeModalMode(initialMode);
        }
    }

    function closeSreeOverlay() {
        clearTimeout(recognitionResumeTimer);
        clearTimeout(sreeQueryTimeout);
        clearTimeout(speechSilenceDebounceTimer);
        isSreeListeningForQuery = false;
        if (sreeVoiceOverlay) sreeVoiceOverlay.classList.add("hidden");
        stopAllSpeechAudio();
        safeStopRecognition(true);
    }

    function updateVoiceUIState(isActive) {
        if (wakeWordToggleBtn) {
            if (isActive) {
                wakeWordToggleBtn.classList.add("active");
                if (wakeWordBtnLabel) wakeWordBtnLabel.textContent = `"Hey Sree" Active 🎙️`;
            } else {
                wakeWordToggleBtn.classList.remove("active");
                if (wakeWordBtnLabel) wakeWordBtnLabel.textContent = `"Hey Sree" Voice`;
            }
        }
        if (sreeFloatingWidget) {
            if (isActive) {
                sreeFloatingWidget.classList.add("active");
                if (sreeWidgetStatus) sreeWidgetStatus.textContent = "Active ('Hey Sree') 🎙️";
            } else {
                sreeFloatingWidget.classList.remove("active");
                if (sreeWidgetStatus) sreeWidgetStatus.textContent = `Type or Speak 💬🎙️`;
            }
        }
        if (siriVoiceBanner) {
            if (isActive) siriVoiceBanner.classList.remove("hidden");
            else siriVoiceBanner.classList.add("hidden");
        }
        if (sreeMuteBtnLabel) {
            const st = getSreeT();
            sreeMuteBtnLabel.textContent = isActive ? st.muteMic : st.unmuteMic;
        }
    }

    function setAssistantVisualState(state, statusHtml) {
        if (siriOrbLarge) {
            siriOrbLarge.className = `siri-orb-large state-${state}`;
        }
        if (statusHtml) {
            updateSreeStatus(statusHtml);
        }
    }

    function updateSreeStatus(html) {
        if (sreeOverlayStatus) sreeOverlayStatus.innerHTML = html;
        if (siriVoiceText) siriVoiceText.innerHTML = html;
        if (sreeWidgetStatus) sreeWidgetStatus.textContent = isWakeWordMode ? "Active ('Hey Sree') 🎙️" : "Type or Speak 💬🎙️";
    }

    function updateSreeTranscript(html) {
        if (sreeOverlayTranscript) sreeOverlayTranscript.innerHTML = html;
    }

    function toggleWakeWordMode() {
        if (isWakeWordMode) {
            stopWakeWordEngine(true);
        } else {
            openSreeOverlay("voice", true);
        }
    }

    function startWakeWordEngine() {
        isWakeWordMode = true;
        localStorage.setItem("sree_mic_permission", "granted");
        if (micPermissionToast) micPermissionToast.classList.add("hidden");

        updateVoiceUIState(true);
        if (siriVoiceText) siriVoiceText.innerHTML = `Listening for <strong>"Hey Sree"</strong>... Say <em>"Hey Sree"</em> to speak!`;

        if (!wakeWordRecognition) initWakeWordEngine();
        safeStartRecognition();
    }

    function stopWakeWordEngine(fullTurnOff = true) {
        if (fullTurnOff) {
            isWakeWordMode = false;
            updateVoiceUIState(false);
            closeSreeOverlay();
        } else {
            isWakeWordMode = false;
            updateVoiceUIState(false);
        }
        clearTimeout(recognitionResumeTimer);
        clearTimeout(sreeQueryTimeout);
        clearTimeout(speechSilenceDebounceTimer);
        safeStopRecognition(true);
        stopAllSpeechAudio();
        voiceQueryVersion += 1;
    }

    function requestMicrophoneAccess(callback) {
        if (navigator.mediaDevices && navigator.mediaDevices.getUserMedia) {
            navigator.mediaDevices.getUserMedia({ audio: true }).then(stream => {
                localStorage.setItem("sree_mic_permission", "granted");
                if (micPermissionToast) micPermissionToast.classList.add("hidden");
                stream.getTracks().forEach(t => t.stop());
                startWakeWordEngine();
                if (callback) callback(true);
            }).catch(err => {
                console.warn("Microphone access prompt rejected or unavailable:", err);
                setSreeModalMode("type");
                if (sreeTypeModeBanner) {
                    sreeTypeModeBanner.innerHTML = `<i class="fa-solid fa-circle-info" style="color:#f59e0b;"></i> <span>Microphone not available or blocked. Switched to Keyboard Typing mode — type your question freely below! ⌨️</span>`;
                }
                openSreeOverlay("type");
                if (callback) callback(false);
            });
        } else {
            startWakeWordEngine();
            if (callback) callback(true);
        }
    }

    function pauseConversationAndWaitForNewQuestion(fromVoiceCommand = false) {
        // 1. Cancel any in-flight voice chat request and pending timers
        voiceQueryVersion += 1;
        if (voiceFetchAbortController) {
            try { voiceFetchAbortController.abort(); } catch (e) {}
            voiceFetchAbortController = null;
        }
        removeOverlayThinking();
        clearTimeout(speechSilenceDebounceTimer);
        clearTimeout(sreeQueryTimeout);
        clearTimeout(speechRestartTimeout);
        clearTimeout(recognitionResumeTimer);

        // 2. Hard-stop all TTS audio and browser speech synthesis
        stopAllSpeechAudio();

        // 3. Discard any currently buffered microphone audio so Sree cannot hear her own voice
        safeStopRecognition(true);

        // 4. Enforce a quiet echo-drain cooldown before reopening the mic (no chime played into mic!)
        isConversationPausedByOrb = true;
        isSreeListeningForQuery = false;
        recognitionCooldownUntil = Date.now() + 850;
        if (sreeLiveInterim) sreeLiveInterim.classList.add("hidden");

        setAssistantVisualState(
            "standby",
            fromVoiceCommand
                ? `Conversation paused — waiting for your new question... ⏸️`
                : `Paused — waiting for your new question... ⏸️`
        );

        // 5. After speaker echo completely dies down, reopen mic cleanly for the user's new question
        if (!isWakeWordMode) {
            isWakeWordMode = true;
            localStorage.setItem("sree_mic_permission", "granted");
            updateVoiceUIState(true);
            if (!wakeWordRecognition) initWakeWordEngine();
        }

        const pauseToken = speechSessionId;
        recognitionResumeTimer = setTimeout(() => {
            if (pauseToken !== speechSessionId || isSpeaking) return;
            isConversationPausedByOrb = false;
            isSreeListeningForQuery = true;
            setAssistantVisualState("listening", getSreeT().listeningNewQuestion);
            safeStartRecognition();

            clearTimeout(sreeQueryTimeout);
            sreeQueryTimeout = setTimeout(() => {
                if (isSreeListeningForQuery && !isSpeaking) {
                    isSreeListeningForQuery = false;
                    setAssistantVisualState("standby", `Ready • Click orb or say "Hey Sree" to ask a question 🎙️`);
                }
            }, 20000);
        }, 900);
    }

    function triggerSreeListenImmediate() {
        pauseConversationAndWaitForNewQuestion(false);
    }

    // -------------------------------------------------------------
    // LANDING PAGE DIRECT AI QUERY SEARCH & CHAT ENGINE
    // -------------------------------------------------------------
    function detectExamFromQuery(queryText) {
        const q = (queryText || "").toLowerCase();
        if (q.includes("keam") || q.includes("കീം") || q.includes("cee kerala")) return "KEAM";
        if (q.includes("cusat")) return "CUSAT CAT";
        if (q.includes("jee advanced") || q.includes("iit admission")) return "JEE Advanced";
        if (q.includes("bitsat") || q.includes("bits pilani")) return "BITSAT";
        if (q.includes("viteee") || q.includes("vit vellore")) return "VITEEE";
        if (q.includes("srmjeee")) return "SRMJEEE";
        if (q.includes("mht cet") || q.includes("mhtcet")) return "MHT CET";
        if (q.includes("comedk")) return "COMEDK UGET";
        if (q.includes("kcet")) return "KCET";
        if (q.includes("ts eamcet") || q.includes("tg eapcet")) return "TS EAMCET";
        if (q.includes("ap eamcet") || q.includes("ap eapcet")) return "AP EAMCET";
        if (q.includes("wbjee")) return "WBJEE";
        if (q.includes("jee") || q.includes("ജെഇഇ") || q.includes("जेईई") || q.includes("nit")) return "JEE Main";
        if (q.includes("neet pg") || q.includes("ini-cet") || q.includes("inicet")) return "NEET PG";
        if (q.includes("aiims") && q.includes("nursing")) return "AIIMS B.Sc Nursing";
        if (q.includes("neet") || q.includes("നീറ്റ്") || q.includes("नीट") || q.includes("mbbs")) return "NEET-UG";
        if (q.includes("iiser") || q.includes("iat")) return "IISER IAT";
        if (q.includes("nest") || q.includes("niser")) return "NEST";
        if (q.includes("isi ") || q.includes("b.stat") || q.includes("b.math")) return "ISI Admission Test";
        if (q.includes("cuet pg") || q.includes("cuet-pg")) return "CUET-PG";
        if (q.includes("cuet") || q.includes("ക്യൂറ്റ്") || q.includes("സിയുഇടി") || q.includes("delhi university") || q.includes("central universit")) return "CUET-UG";
        if (q.includes("ailet") || q.includes("nlu delhi")) return "AILET";
        if (q.includes("slat") || q.includes("mh cet law")) return "MH CET Law / SLAT";
        if (q.includes("clat") || q.includes("nlu") || q.includes("law")) return "CLAT";
        if (q.includes("uceed")) return "UCEED";
        if (q.includes("nid dat") || q.includes("nid ")) return "NID DAT";
        if (q.includes("nata") || q.includes("nift") || q.includes("architecture")) return "NATA / NIFT";
        if (q.includes("ipmat") || q.includes("jipmat")) return "IPMAT / JIPMAT";
        if (q.includes("cat ") || q.includes("xat ") || q.includes("mba")) return "CAT";
        if (q.includes("ca foundation") || q.includes("cseet") || q.includes("cma foundation")) return "CA / CS / CMA Foundation";
        if (q.includes("nchm")) return "NCHM JEE";
        if (q.includes("nda") || q.includes("ssb")) return "NDA & NA";
        if (q.includes("imu cet") || q.includes("merchant navy")) return "IMU CET";
        if (q.includes("iit jam")) return "IIT JAM";
        if (q.includes("gate") || q.includes("psu")) return "GATE";
        if (q.includes("upsc") || q.includes("ias") || q.includes("ips")) return "UPSC CSE";
        if (q.includes("ssc chsl") || q.includes("ssc cgl")) return "SSC CHSL / CGL";
        return null;
    }

    async function submitLandingQuery(queryText, wasVoiceInput = false) {
        if (!queryText || !queryText.trim()) return;
        const cleanQuery = queryText.trim();

        // Auto-detect language from user input (spoken or typed)
        const detectedLang = detectUserLanguage(cleanQuery);
        if (detectedLang && detectedLang !== currentLanguage) {
            changeLanguage(detectedLang);
        }

        // Start a fresh chat session for a new Welcome page query so prior topics don't bleed into FAQ matching
        currentSessionId = null;

        // Chat-only redirection page: hide explainer video & official brochure summary (shown only when a course/exam is selected in Path 1)
        const detectedExam = detectExamFromQuery(cleanQuery);
        const topicLabel = cleanQuery.length > 44 ? `${cleanQuery.slice(0, 44)}...` : cleanQuery;

        if (landingQueryInput) landingQueryInput.value = "";
        if (landingQueryResponse) landingQueryResponse.classList.add("hidden");
        if (landingSendBtn) {
            landingSendBtn.disabled = true;
            landingSendBtn.innerHTML = `<i class="fa-solid fa-spinner fa-spin"></i> <span>Opening...</span>`;
        }

        currentExamContext = detectedExam;
        setExamDetailMediaVisibility(false);
        if (detailExamTitle) detailExamTitle.textContent = detectedExam ? `${detectedExam} — Sree AI Chat` : topicLabel;
        if (detailExamStream) detailExamStream.textContent = detectedExam ? "AI Chat Mode" : "AI Guidance Topic";
        if (chatExamContextName) chatExamContextName.textContent = detectedExam || topicLabel;
        if (chatExamWelcomeName) chatExamWelcomeName.textContent = detectedExam || topicLabel;
        switchScreen(examDetailScreen);

        if (examChatHistory) {
            examChatHistory.innerHTML = "";
        }
        appendMessage("user", cleanQuery, currentUserRole);
        const typingElem = appendTypingIndicator();
        window.scrollTo({ top: 0, behavior: "smooth" });

        try {
            const headers = { "Content-Type": "application/json" };
            if (authToken) headers["X-User-Token"] = authToken;

            const res = await fetch("/api/chat", {
                method: "POST",
                headers: headers,
                body: JSON.stringify({
                    query: cleanQuery,
                    persona: currentUserRole || "Student",
                    exam_context: detectedExam,
                    language: currentLanguage,
                    session_id: currentSessionId
                })
            });

            if (typingElem) typingElem.remove();
            const data = await res.json();
            if (res.ok) {
                currentLandingAnswerText = data.answer;
                appendMessage("bot", data.answer, currentUserRole, data.sources, data.confidence, data.is_faq_short_circuit);

                if (data.session_id) {
                    currentSessionId = data.session_id;
                    if (authToken) fetchUserSessions();
                }

                if (wasVoiceInput) {
                    speakAssistantVoice(data.answer);
                }
            } else {
                const errDetail = data.detail || "Unable to retrieve information from brochures.";
                appendMessage("bot", `⚠️ ${errDetail}`, currentUserRole);
            }
        } catch (err) {
            if (typingElem) typingElem.remove();
            console.error("Landing query error:", err);
            appendMessage("bot", "Error connecting to Entrance Sahaayi AI. Please check your connection.", currentUserRole);
        } finally {
            if (landingSendBtn) {
                landingSendBtn.disabled = false;
                landingSendBtn.innerHTML = `<span>${t("askSreeBtn")}</span> <i class="fa-solid fa-paper-plane"></i>`;
            }
        }
    }

    function initLandingSpeech() {
        const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
        if (!SpeechRecognition) {
            if (landingMicBtn) {
                landingMicBtn.title = "Microphone not supported in this browser (Typing works anytime!)";
                landingMicBtn.addEventListener("click", () => {
                    alert("Voice recognition is not supported in this browser. Please type your query in the box!");
                    if (landingQueryInput) landingQueryInput.focus();
                });
            }
            return;
        }

        landingSpeechRec = new SpeechRecognition();
        landingSpeechRec.continuous = false;
        landingSpeechRec.interimResults = false;
        landingSpeechRec.lang = currentLanguage || "en-IN";

        landingSpeechRec.onstart = () => {
            isLandingMicListening = true;
            if (landingMicBtn) landingMicBtn.classList.add("listening");
        };

        landingSpeechRec.onresult = (e) => {
            const transcript = e.results[0][0].transcript;
            if (landingQueryInput) landingQueryInput.value = transcript;
            submitLandingQuery(transcript, true);
        };

        landingSpeechRec.onend = () => {
            isLandingMicListening = false;
            if (landingMicBtn) landingMicBtn.classList.remove("listening");
        };

        landingSpeechRec.onerror = (e) => {
            console.warn("Landing speech error:", e.error);
            isLandingMicListening = false;
            if (landingMicBtn) landingMicBtn.classList.remove("listening");
            if (landingQueryInput) landingQueryInput.focus();
        };

        if (landingMicBtn) {
            landingMicBtn.addEventListener("click", () => {
                if (isLandingMicListening) {
                    landingSpeechRec.stop();
                } else {
                    landingSpeechRec.lang = currentLanguage || "en-IN";
                    try {
                        landingSpeechRec.start();
                    } catch (err) {
                        console.warn("Landing speech start error:", err);
                    }
                }
            });
        }
    }

    initLandingSpeech();

    // Attach listeners
    if (navAskSreeBtn) navAskSreeBtn.addEventListener("click", () => openSreeOverlay("type", true));
    if (wakeWordToggleBtn) wakeWordToggleBtn.addEventListener("click", toggleWakeWordMode);
    if (stopSiriVoiceBtn) stopSiriVoiceBtn.addEventListener("click", () => stopWakeWordEngine(true));
    if (enableMicBtn) enableMicBtn.addEventListener("click", () => requestMicrophoneAccess());

    if (typeInsteadBtn) {
        typeInsteadBtn.addEventListener("click", () => {
            if (micPermissionToast) micPermissionToast.classList.add("hidden");
            openSreeOverlay("type");
        });
    }

    if (tabSreeType) tabSreeType.addEventListener("click", () => setSreeModalMode("type"));
    if (tabSreeVoice) tabSreeVoice.addEventListener("click", () => setSreeModalMode("voice"));
    if (sreeSwitchToTypeBtn) sreeSwitchToTypeBtn.addEventListener("click", () => setSreeModalMode("type"));

    if (landingQueryForm) {
        landingQueryForm.addEventListener("submit", (e) => {
            e.preventDefault();
            if (!landingQueryInput) return;
            const query = landingQueryInput.value.trim();
            if (query) submitLandingQuery(query);
        });
    }

    document.querySelectorAll(".landing-chip").forEach(chip => {
        chip.addEventListener("click", () => {
            const query = chip.getAttribute("data-query");
            if (query) submitLandingQuery(query);
        });
    });

    if (landingListenBtn) {
        landingListenBtn.addEventListener("click", () => {
            if (currentLandingAnswerText) {
                speakAssistantVoice(currentLandingAnswerText);
            }
        });
    }

    if (landingCopyBtn) {
        landingCopyBtn.addEventListener("click", () => {
            if (currentLandingAnswerText) {
                navigator.clipboard.writeText(currentLandingAnswerText).then(() => {
                    const originalHtml = landingCopyBtn.innerHTML;
                    landingCopyBtn.innerHTML = `<i class="fa-solid fa-check"></i> <span>Copied!</span>`;
                    setTimeout(() => { landingCopyBtn.innerHTML = originalHtml; }, 2000);
                }).catch(() => {});
            }
        });
    }

    if (landingOpenChatBtn) {
        landingOpenChatBtn.addEventListener("click", () => openSreeOverlay("type"));
    }

    if (landingDismissBtn) {
        landingDismissBtn.addEventListener("click", () => {
            if (landingQueryResponse) landingQueryResponse.classList.add("hidden");
        });
    }

    if (sreeFloatingWidget) {
        sreeFloatingWidget.addEventListener("click", () => {
            openSreeOverlay("type", true);
        });
    }

    if (siriOrbLarge) {
        siriOrbLarge.addEventListener("click", triggerSreeListenImmediate);
        siriOrbLarge.addEventListener("keydown", (e) => {
            if (e.key === "Enter" || e.key === " ") {
                e.preventDefault();
                triggerSreeListenImmediate();
            }
        });
    }

    if (sreeOrbMicBtn) {
        sreeOrbMicBtn.addEventListener("click", triggerSreeListenImmediate);
    }

    // Form submit for typing queries directly
    if (sreeTypedForm) {
        sreeTypedForm.addEventListener("submit", (e) => {
            e.preventDefault();
            if (!sreeTypedInput) return;
            const query = sreeTypedInput.value.trim();
            if (!query) return;
            sreeTypedInput.value = "";
            processSreeVoiceQuery(query);
        });
    }

    // Quick chips click handlers
    document.querySelectorAll(".sree-chip").forEach(chip => {
        chip.addEventListener("click", () => {
            const query = chip.getAttribute("data-query");
            if (query) {
                processSreeVoiceQuery(query);
            }
        });
    });

    if (sreeClearChatBtn) {
        sreeClearChatBtn.addEventListener("click", clearOverlayTranscript);
    }

    if (sreeOverlayCloseBtn) sreeOverlayCloseBtn.addEventListener("click", closeSreeOverlay);

    if (sreeOverlayMuteBtn) {
        sreeOverlayMuteBtn.addEventListener("click", () => {
            const st = getSreeT();
            if (isWakeWordMode) {
                stopWakeWordEngine(false); // keep overlay open so user can type!
                updateSreeStatus(`<span style="color:var(--text-muted);"><i class="fa-solid fa-microphone-slash"></i> ${escapeHtmlText(st.mutedStatus)}</span>`);
                if (sreeMuteBtnLabel) sreeMuteBtnLabel.textContent = st.unmuteMic;
            } else {
                startWakeWordEngine();
                updateSreeStatus(st.listeningHeySree);
                if (sreeMuteBtnLabel) sreeMuteBtnLabel.textContent = st.muteMic;
            }
        });
    }

    // Auto-bootstrap on first user interaction if permission was previously granted
    function checkAutoMicPermission() {
        if (localStorage.getItem("sree_mic_permission") === "granted") {
            const onFirstInteraction = () => {
                window.removeEventListener("click", onFirstInteraction);
                window.removeEventListener("keydown", onFirstInteraction);
                window.removeEventListener("touchstart", onFirstInteraction);
                if (!isWakeWordMode) {
                    startWakeWordEngine();
                }
            };
            window.addEventListener("click", onFirstInteraction, { once: true });
            window.addEventListener("keydown", onFirstInteraction, { once: true });
            window.addEventListener("touchstart", onFirstInteraction, { once: true });
        } else {
            if (micPermissionToast) micPermissionToast.classList.remove("hidden");
        }
    }

    checkAutoMicPermission();

    function updateLanguageTypography(language) {
        const lang = language || currentLanguage || "en-IN";
        const prefix = lang.substring(0, 2).toLowerCase();
        document.documentElement.lang = prefix;
        document.body.classList.remove("lang-ml", "lang-hi", "lang-ta", "lang-te", "lang-en");
        document.body.classList.add(`lang-${prefix}`);
    }

    // Speech Recognition for manual button
    function changeLanguage(language) {
        currentLanguage = language;
        updateLanguageTypography(language);
        speechLanguageSelect.value = language;
        if (loginLanguageSelect) loginLanguageSelect.value = language;
        const selectedText = speechLanguageSelect.options[speechLanguageSelect.selectedIndex].text;
        if (currentLangLabel) currentLangLabel.textContent = selectedText.split(" ")[0];
        if (recognition) recognition.lang = currentLanguage;
        if (wakeWordRecognition) wakeWordRecognition.lang = currentLanguage;
        applyLanguage();
        renderLiveNews();
        renderAdminLiveNews();
        if (currentExamContext) examSummaryBody.innerHTML = getExamSummary(currentExamContext);
        if (currentExamContext && examDetailScreen && !examDetailScreen.classList.contains("chat-only-mode")) {
            renderExamVideoForLanguage(currentExamContext);
        }
        if (currentExamContext) {
            const welcome = examChatHistory.querySelector(".bot-message p");
            if (welcome) welcome.textContent = t("greeting", currentExamContext);
        }
    }

    speechLanguageSelect.addEventListener("change", (e) => changeLanguage(e.target.value));
    if (loginLanguageSelect) {
        loginLanguageSelect.addEventListener("change", (e) => changeLanguage(e.target.value));
        loginLanguageSelect.addEventListener("input", (e) => changeLanguage(e.target.value));
    }

    function initSpeechRecognition() {
        const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
        if (SpeechRecognition) {
            recognition = new SpeechRecognition();
            recognition.continuous = false;
            recognition.interimResults = false;
            recognition.lang = currentLanguage;

            recognition.onstart = () => {
                isRecording = true;
                micBtn.classList.add("recording");
                if (voiceBanner) voiceBanner.classList.remove("hidden");
            };

            recognition.onresult = (event) => {
                const transcript = event.results[0][0].transcript;
                userInput.value = transcript;
                stopRecording();
                lastExamQueryWasVoice = isWakeWordMode;
                setTimeout(() => examChatForm.dispatchEvent(new Event("submit")), 300);
            };

            recognition.onend = () => stopRecording();

            micBtn.addEventListener("click", () => {
                if (isRecording) stopRecording();
                else { recognition.lang = currentLanguage; recognition.start(); }
            });

            if (cancelVoiceBtn) cancelVoiceBtn.addEventListener("click", () => stopRecording());
        }
    }

    function stopRecording() {
        if (recognition && isRecording) recognition.stop();
        isRecording = false;
        if (micBtn) micBtn.classList.remove("recording");
        if (voiceBanner) voiceBanner.classList.add("hidden");
    }

    window.speakText = function(text, button) {
        stopAllSpeechAudio();
        const sessionId = speechSessionId;
        isSpeaking = true;
        safeStopRecognition();

        const cleanText = prepareTextForSpeech(text);
        const effectiveLang = currentLanguage || "en-IN";
        const pauseButton = button ? button.parentElement.querySelector(".audio-pause-btn") : null;
        const resumeButton = button ? button.parentElement.querySelector(".audio-resume-btn") : null;

        if (shouldUseBackendTTS(cleanText, effectiveLang)) {
            let langCode = "ml";
            if (/[\u0900-\u097F]/.test(cleanText) || effectiveLang.startsWith("hi")) langCode = "hi";
            else if (/[\u0B80-\u0BFF]/.test(cleanText) || effectiveLang.startsWith("ta")) langCode = "ta";
            else if (/[\u0C00-\u0C7F]/.test(cleanText) || effectiveLang.startsWith("te")) langCode = "te";

            const snippet = cleanText.substring(0, 380);
            const audioUrl = `/api/tts?text=${encodeURIComponent(snippet)}&lang=${encodeURIComponent(langCode)}`;
            const audio = new Audio(audioUrl);
            activeAudioInstances.add(audio);
            currentTtsAudio = audio;

            const speech = { button, pauseButton, resumeButton, audio, isAudio: true, isPaused: false };
            activeSpeech = speech;
            setSpeechControls(speech, true);

            const handleFinish = () => {
                if (sessionId !== speechSessionId) return;
                resetSpeechControls(speech);
                stopAllSpeechAudio();
                if (isWakeWordMode) {
                    setTimeout(() => safeStartRecognition(), 400);
                }
            };

            audio.onended = handleFinish;
            audio.onerror = () => {
                if (sessionId !== speechSessionId) return;
                resetSpeechControls(speech);
                stopAllSpeechAudio();
            };

            const playPromise = audio.play();
            if (playPromise !== undefined) {
                playPromise.catch(e => {
                    if (sessionId !== speechSessionId) return;
                    console.warn("Audio play error:", e);
                    resetSpeechControls(speech);
                    stopAllSpeechAudio();
                });
            }
            return;
        }

        if ('speechSynthesis' in window) {
            const utterance = new SpeechSynthesisUtterance(cleanText);
            const voiceInfo = getBestVoiceForLanguage(currentLanguage, cleanText);
            if (voiceInfo && voiceInfo.voice) {
                utterance.voice = voiceInfo.voice;
                utterance.lang = voiceInfo.lang;
            } else {
                utterance.lang = effectiveLang;
            }
            utterance.rate = 0.95;
            utterance.pitch = 1.0;
            activeUtterance = utterance;

            const speech = { button, pauseButton, resumeButton, utterance, isAudio: false, isPaused: false };
            activeSpeech = speech;
            setSpeechControls(speech, true);

            utterance.onend = () => {
                if (sessionId !== speechSessionId) return;
                resetSpeechControls(speech);
                stopAllSpeechAudio();
                if (isWakeWordMode) {
                    setTimeout(() => safeStartRecognition(), 400);
                }
            };
            utterance.onerror = () => {
                if (sessionId !== speechSessionId) return;
                resetSpeechControls(speech);
                stopAllSpeechAudio();
            };
            window.speechSynthesis.speak(utterance);
        }
    };

    window.pauseSpeech = function(button) {
        if (activeSpeech && activeSpeech.pauseButton === button && !activeSpeech.isPaused) {
            if (activeSpeech.isAudio && activeSpeech.audio) {
                activeSpeech.audio.pause();
            } else if ('speechSynthesis' in window) {
                window.speechSynthesis.pause();
            }
            activeSpeech.isPaused = true;
            setSpeechControls(activeSpeech, false);
        }
    };

    window.resumeSpeech = function(button) {
        if (activeSpeech && activeSpeech.resumeButton === button && activeSpeech.isPaused) {
            if (activeSpeech.isAudio && activeSpeech.audio) {
                activeSpeech.audio.play();
            } else if ('speechSynthesis' in window) {
                window.speechSynthesis.resume();
            }
            activeSpeech.isPaused = false;
            setSpeechControls(activeSpeech, true);
        }
    };

    window.restartSpeech = function(button, text) {
        const controls = button.parentElement;
        const playButton = controls.querySelector(".audio-play-btn");
        if (playButton) {
            // Start one fresh session; speakText resets the previous response.
            speakText(text, playButton);
        }
    };

    function setSpeechControls(speech, isPlaying) {
        if (!speech || !speech.button || !speech.pauseButton) return;
        speech.button.disabled = false;
        speech.button.innerHTML = '<i class="fa-solid fa-play"></i> Listen';
        speech.pauseButton.disabled = !isPlaying;
        if (speech.resumeButton) speech.resumeButton.disabled = isPlaying;
    }

    function resetSpeechControls(speech) {
        if (!speech) return;
        if (speech.button) {
            speech.button.disabled = false;
            speech.button.innerHTML = `<i class="fa-solid fa-play"></i> ${t("listen")}`;
        }
        if (speech.pauseButton) speech.pauseButton.disabled = true;
        if (speech.resumeButton) speech.resumeButton.disabled = true;
        if (activeSpeech === speech) activeSpeech = null;
    }

    // Initialize Manual Speech Recognition
    initSpeechRecognition();

    // -------------------------------------------------------------
    // 5. ADMIN CONTROL PANEL LOGIC (PROGRAMMER ROLE ONLY)
    // -------------------------------------------------------------
    async function loadUploadedVideos() {
        try {
            const res = await fetch("/api/videos");
            if (res.ok) {
                uploadedVideos = await res.json();
                renderAdminUploadedVideosList();
                if (currentExamContext && examDetailScreen && !examDetailScreen.classList.contains("chat-only-mode")) {
                    renderExamVideoForLanguage(currentExamContext);
                }
            }
        } catch (err) {
            console.error("Error loading explainer videos:", err);
        }
    }

    const videoExamSelect = document.getElementById("videoExam");
    const videoStreamSelect = document.getElementById("videoStream");

    const EXAM_TO_STREAM_MAP = {
        "JEE Main": "Engineering (PCM)",
        "JEE Advanced": "Engineering (PCM)",
        "BITSAT": "Engineering (PCM)",
        "VITEEE": "Engineering (PCM)",
        "SRMJEEE": "Engineering (PCM)",
        "MET": "Engineering (PCM)",
        "KEAM": "State Engineering & Pharmacy",
        "CUSAT CAT": "State Engineering & Pharmacy",
        "MHT CET": "State Engineering & Pharmacy",
        "KCET": "State Engineering & Pharmacy",
        "COMEDK UGET": "State Engineering & Pharmacy",
        "TS EAMCET": "State Engineering & Pharmacy",
        "AP EAMCET": "State Engineering & Pharmacy",
        "WBJEE": "State Engineering & Pharmacy",
        "NEET-UG": "Medical, Dental, Nursing & Allied Health (PCB)",
        "AIIMS B.Sc Nursing": "Medical, Dental, Nursing & Allied Health (PCB)",
        "NEET PG": "Medical, Dental, Nursing & Allied Health (PCB)",
        "CUET-UG": "All Streams",
        "IISER IAT": "Pure Sciences & Research",
        "NEST": "Pure Sciences & Research",
        "ISI Admission Test": "Pure Sciences & Research",
        "CLAT": "Integrated Law",
        "AILET": "Integrated Law",
        "MH CET Law / SLAT": "Integrated Law",
        "NATA / NIFT": "Architecture & Design",
        "UCEED": "Architecture & Design",
        "NID DAT": "Architecture & Design",
        "IPMAT / JIPMAT": "Management & Commerce",
        "CAT": "Management & Commerce",
        "CA / CS / CMA Foundation": "Management & Commerce",
        "NCHM JEE": "Hospitality & Hotel Management",
        "NDA & NA": "Defence & Maritime",
        "IMU CET": "Defence & Maritime",
        "GATE": "Postgraduate Engineering & Science",
        "IIT JAM": "Postgraduate Engineering & Science",
        "CUET-PG": "Postgraduate (General)",
        "UPSC CSE": "Civil Services & Government Jobs",
        "SSC CHSL / CGL": "Civil Services & Government Jobs"
    };

    if (videoExamSelect && videoStreamSelect) {
        videoExamSelect.addEventListener("change", () => {
            const suggestedStream = EXAM_TO_STREAM_MAP[videoExamSelect.value];
            if (suggestedStream) {
                videoStreamSelect.value = suggestedStream;
            }
        });
    }

    const videoFileInputEl = document.getElementById("videoFileInput");
    const removeVideoFileBtn = document.getElementById("removeVideoFileBtn");

    function updateRemoveVideoFileBtn() {
        if (!removeVideoFileBtn || !videoFileInputEl) return;
        const hasFile = !!(videoFileInputEl.files && videoFileInputEl.files.length > 0);
        removeVideoFileBtn.classList.toggle("hidden", !hasFile);
    }

    if (videoFileInputEl) {
        videoFileInputEl.addEventListener("change", updateRemoveVideoFileBtn);
    }

    if (removeVideoFileBtn && videoFileInputEl) {
        removeVideoFileBtn.addEventListener("click", () => {
            videoFileInputEl.value = "";
            updateRemoveVideoFileBtn();
            if (videoUploadStatus) {
                videoUploadStatus.textContent = "Selected video removed. Choose another file to upload.";
            }
        });
    }

    if (videoUploadForm) {
        videoUploadForm.addEventListener("reset", () => {
            setTimeout(updateRemoveVideoFileBtn, 0);
        });
        videoUploadForm.addEventListener("submit", async (e) => {
            e.preventDefault();
            const file = document.getElementById("videoFileInput").files[0];
            if (!file) return;

            const selectedVideoLanguage = videoLanguageSelect ? videoLanguageSelect.value : "";
            if (!selectedVideoLanguage) {
                videoUploadStatus.textContent = "Please select the language of the video before uploading.";
                if (videoLanguageSelect) videoLanguageSelect.focus();
                return;
            }

            const formData = new FormData();
            formData.append("file", file);
            formData.append("title", document.getElementById("videoTitle").value);
            formData.append("exam", document.getElementById("videoExam").value);
            formData.append("stream", document.getElementById("videoStream").value);
            formData.append("language", selectedVideoLanguage);
            formData.append("duration", document.getElementById("videoDuration").value);
            formData.append("summary", document.getElementById("videoSummary").value);
            formData.append("tags", document.getElementById("videoTags").value);
            videoUploadStatus.textContent = "Uploading video...";

            try {
                const res = await fetch("/api/upload-video", {
                    method: "POST",
                    headers: getAdminAuthHeaders(false),
                    body: formData
                });
                const data = await res.json();
                if (!res.ok) throw new Error(data.detail || "Video upload failed.");
                uploadedVideos.push(data.video);
                renderAdminUploadedVideosList();
                videoUploadStatus.textContent = data.message;
                videoUploadForm.reset();
                fetchDBStats();
            } catch (err) {
                videoUploadStatus.textContent = err.message;
            }
        });
    }

    if (dropZone) dropZone.addEventListener("click", () => pdfFileInput.click());

    if (pdfFileInput) {
        pdfFileInput.addEventListener("change", (e) => {
            if (e.target.files.length > 0) uploadFile(e.target.files[0]);
        });
    }

    async function uploadFile(file) {
        uploadStatus.innerHTML = `<span style="color:var(--primary-text);"><i class="fa-solid fa-spinner fa-spin"></i> Admin Ingesting '${file.name}'...</span>`;
        const formData = new FormData();
        formData.append("file", file);

        try {
            const res = await fetch("/api/upload-pdf", {
                method: "POST",
                headers: getAdminAuthHeaders(false),
                body: formData
            });

            const data = await res.json();
            if (res.ok) {
                uploadStatus.innerHTML = `<span style="color:#00d26a;"><i class="fa-solid fa-check-circle"></i> ${data.message}</span>`;
                fetchDBStats();
            } else {
                uploadStatus.innerHTML = `<span style="color:#ef4444;">${data.detail || 'Upload failed.'}</span>`;
            }
        } catch (err) {
            uploadStatus.innerHTML = `<span style="color:#ef4444;">Upload error.</span>`;
        }
    }

    if (faqForm) {
        faqForm.addEventListener("submit", async (e) => {
            e.preventDefault();
            const q = document.getElementById("faqQuestion").value;
            const a = document.getElementById("faqAnswer").value;
            const cat = document.getElementById("faqCategory").value;

            try {
                const res = await fetch("/api/faqs", {
                    method: "POST",
                    headers: getAdminAuthHeaders(true),
                    body: JSON.stringify({ question: q, answer: a, category: cat })
                });

                if (res.ok) {
                    alert("FAQ saved by Admin!");
                    faqForm.reset();
                    fetchDBStats();
                }
            } catch (err) { alert("Error adding FAQ."); }
        });
    }

    function formatFileSize(bytes) {
        const b = Number(bytes || 0);
        if (b >= 1024 * 1024) return `${(b / (1024 * 1024)).toFixed(2)} MB`;
        if (b >= 1024) return `${(b / 1024).toFixed(1)} KB`;
        return `${b} B`;
    }

    function applyDBStatsToUI(data) {
        if (!data) return;
        const pairs = [
            ["statDocs", data.total_documents || 0],
            ["statChunks", data.total_chunks || 0],
            ["statFaqs", data.total_faqs || 0],
            ["statVideos", data.total_videos || 0],
            ["vdbStatDocs", data.total_documents || 0],
            ["vdbStatChunks", data.total_chunks || 0],
            ["vdbStatFaqs", data.total_faqs || 0],
            ["vdbStatVideos", data.total_videos || 0],
        ];
        pairs.forEach(([id, val]) => {
            const el = document.getElementById(id);
            if (el) el.textContent = String(val);
        });

        if (Array.isArray(data.document_details)) {
            cachedDocDetails = data.document_details;
        } else if (data.documents) {
            cachedDocDetails = Object.entries(data.documents).map(([file_name, chunks]) => ({
                file_name,
                extension: (file_name.split(".").pop() || "FILE").toUpperCase(),
                chunks,
                size_bytes: 0,
                modified_at: null,
            }));
        } else {
            cachedDocDetails = [];
        }
        renderVectorDbTable();
    }

    function renderVectorDbTable() {
        if (!vdbTableBody) return;
        const q = (vdbSearchInput?.value || "").trim().toLowerCase();
        const sortMode = vdbSortSelect?.value || "name";

        let rows = cachedDocDetails.filter(d => {
            if (activeVdbExt !== "ALL" && (d.extension || "").toUpperCase() !== activeVdbExt) return false;
            if (q && !(d.file_name || "").toLowerCase().includes(q) && !(d.extension || "").toLowerCase().includes(q)) return false;
            return true;
        });

        rows = [...rows];
        if (sortMode === "chunks") {
            rows.sort((a, b) => (b.chunks || 0) - (a.chunks || 0));
        } else if (sortMode === "size") {
            rows.sort((a, b) => (b.size_bytes || 0) - (a.size_bytes || 0));
        } else if (sortMode === "recent") {
            rows.sort((a, b) => new Date(b.modified_at || 0).getTime() - new Date(a.modified_at || 0).getTime());
        } else {
            rows.sort((a, b) => (a.file_name || "").localeCompare(b.file_name || ""));
        }

        if (vdbFooterCount) {
            vdbFooterCount.textContent = `Showing ${rows.length} of ${cachedDocDetails.length} documents`;
        }

        if (rows.length === 0) {
            vdbTableBody.innerHTML = `<tr><td colspan="6" style="text-align:center; padding:26px; color:#94a3b8;">No documents matched your current filter.</td></tr>`;
            return;
        }

        vdbTableBody.innerHTML = rows.map(d => {
            const ext = (d.extension || "FILE").toUpperCase();
            const iconClass = ext === "PDF" ? "fa-file-pdf vdb-icon-pdf" : (ext === "MD" ? "fa-file-code vdb-icon-md" : "fa-file-lines vdb-icon-txt");
            const dateStr = d.modified_at ? new Date(d.modified_at).toLocaleDateString() : "—";
            return `
                <tr>
                    <td>
                        <div class="vdb-doc-name-cell">
                            <i class="fa-solid ${iconClass}"></i>
                            <span>${escapeHtmlText(d.file_name)}</span>
                        </div>
                    </td>
                    <td><span class="vdb-type-badge ${ext.toLowerCase()}">${escapeHtmlText(ext)}</span></td>
                    <td><span class="source-badge">${Number(d.chunks || 0)} chunks</span></td>
                    <td>${escapeHtmlText(formatFileSize(d.size_bytes))}</td>
                    <td>${escapeHtmlText(dateStr)}</td>
                    <td style="text-align:right;">
                        <button type="button" class="btn-pref-action danger" data-vdb-delete="${escapeHtmlText(d.file_name)}" title="Delete document and re-index">
                            <i class="fa-solid fa-trash-can"></i> Delete
                        </button>
                    </td>
                </tr>
            `;
        }).join("");

        vdbTableBody.querySelectorAll("[data-vdb-delete]").forEach(btn => {
            btn.addEventListener("click", async () => {
                const fname = btn.dataset.vdbDelete;
                if (!confirm(`Delete '${fname}' from the vector database and rebuild the index?`)) return;
                try {
                    const res = await fetch(`/api/documents/${encodeURIComponent(fname)}`, {
                        method: "DELETE",
                        headers: getAdminAuthHeaders(false)
                    });
                    const data = await res.json();
                    if (res.ok) {
                        if (vdbActionStatus) vdbActionStatus.innerHTML = `<span style="color:#10b981;"><i class="fa-solid fa-check-circle"></i> ${escapeHtmlText(data.message)}</span>`;
                        applyDBStatsToUI(data.stats);
                    } else if (vdbActionStatus) {
                        vdbActionStatus.innerHTML = `<span style="color:#ef4444;">${escapeHtmlText(data.detail || "Delete failed.")}</span>`;
                    }
                } catch (err) {
                    if (vdbActionStatus) vdbActionStatus.innerHTML = `<span style="color:#ef4444;">Network error deleting document.</span>`;
                }
            });
        });
    }

    async function fetchDBStats() {
        try {
            const res = await fetch("/api/documents");
            const data = await res.json();
            applyDBStatsToUI(data);
        } catch (err) { console.error("Error fetching stats:", err); }
    }

    // -------------------------------------------------------------
    // ADMIN ANALYTICS: PROFILES & EXAM QUERY CHARTS (Pure Inline SVG)
    // -------------------------------------------------------------
    const ANALYTICS_PALETTE = [
        "#1E3A8A", // Deep Navy
        "#0D9488", // Teal
        "#D97706", // Amber
        "#16A34A", // Green
        "#2563EB", // Royal Blue
        "#7C3AED", // Violet
        "#DB2777", // Rose
        "#0284C7", // Sky
        "#65A30D", // Olive Green
        "#DC2626"  // Soft Red
    ];

    let cachedAnalyticsData = null;
    let analyticsMetricMode = "queries"; // "queries" | "profiles"
    let analyticsChartType = "bar";      // "bar" | "donut"

    const refreshAnalyticsBtn = document.getElementById("refreshAnalyticsBtn");
    const analyticsLastUpdated = document.getElementById("analyticsLastUpdated");
    const analyticsTotalProfiles = document.getElementById("analyticsTotalProfiles");
    const analyticsProfilesBreakdown = document.getElementById("analyticsProfilesBreakdown");
    const analyticsLearnerProfiles = document.getElementById("analyticsLearnerProfiles");
    const analyticsActiveProfilesSub = document.getElementById("analyticsActiveProfilesSub");
    const analyticsTotalQueries = document.getElementById("analyticsTotalQueries");
    const analyticsSessionsSub = document.getElementById("analyticsSessionsSub");
    const analyticsTopExam = document.getElementById("analyticsTopExam");
    const analyticsTopExamSub = document.getElementById("analyticsTopExamSub");
    const analyticsExamCountSub = document.getElementById("analyticsExamCountSub");
    const analyticsExamChartBody = document.getElementById("analyticsExamChartBody");
    const analyticsProfilesChartBody = document.getElementById("analyticsProfilesChartBody");

    function buildDonutChartHtml(slices, centerValue, centerLabel, unitLabel = "") {
        const total = slices.reduce((acc, s) => acc + Number(s.value || 0), 0);
        const radius = 58;
        const circumference = 2 * Math.PI * radius;
        let offset = 0;

        const segmentsSvg = total > 0
            ? slices.filter(s => s.value > 0).map(s => {
                const frac = s.value / total;
                const dash = frac * circumference;
                const seg = `<circle cx="84" cy="84" r="${radius}" fill="none" stroke="${s.color}" stroke-width="24"
                    stroke-dasharray="${dash.toFixed(2)} ${(circumference - dash).toFixed(2)}"
                    stroke-dashoffset="${(-offset).toFixed(2)}"
                    transform="rotate(-90 84 84)">
                    <title>${escapeHtmlText(s.label)}: ${s.value}${unitLabel ? ` ${escapeHtmlText(unitLabel)}` : ""} (${Math.round(frac * 1000) / 10}%)</title>
                </circle>`;
                offset += dash;
                return seg;
            }).join("")
            : `<circle cx="84" cy="84" r="${radius}" fill="none" stroke="var(--border-color)" stroke-width="24" />`;

        const legendHtml = slices.map(s => {
            const pct = total > 0 ? Math.round((s.value / total) * 1000) / 10 : 0;
            return `<div class="analytics-legend-item">
                <div class="analytics-legend-left">
                    <span class="analytics-legend-dot" style="background:${s.color};"></span>
                    <span class="analytics-legend-label" title="${escapeHtmlText(s.label)}">${escapeHtmlText(s.label)}</span>
                </div>
                <span class="analytics-legend-val">${s.value} (${pct}%)</span>
            </div>`;
        }).join("");

        return `<div class="analytics-donut-layout">
            <div class="analytics-donut-svg-wrap">
                <svg viewBox="0 0 168 168" width="168" height="168" role="img" aria-label="${escapeHtmlText(centerLabel)} chart">
                    ${segmentsSvg}
                </svg>
                <div class="analytics-donut-center">
                    <strong>${escapeHtmlText(String(centerValue))}</strong>
                    <span>${escapeHtmlText(centerLabel)}</span>
                </div>
            </div>
            <div class="analytics-legend">${legendHtml}</div>
        </div>`;
    }

    function renderExamAnalyticsChart(data) {
        if (!analyticsExamChartBody) return;
        const exams = Array.isArray(data.exams) ? data.exams : [];
        if (analyticsExamCountSub) {
            analyticsExamCountSub.textContent = `${exams.length} exam${exams.length === 1 ? "" : "s"} queried by created profiles`;
        }
        if (exams.length === 0) {
            analyticsExamChartBody.innerHTML = `<div class="analytics-empty-state"><i class="fa-solid fa-chart-simple" style="font-size:1.3rem; margin-bottom:6px; display:block;"></i>No exam queries recorded from registered profiles yet. Once students or parents ask questions, graphical charts will appear here.</div>`;
            return;
        }

        const useProfiles = analyticsMetricMode === "profiles";
        const sorted = exams.slice().sort((a, b) => {
            const va = useProfiles ? a.unique_profiles : a.query_count;
            const vb = useProfiles ? b.unique_profiles : b.query_count;
            return vb - va || b.query_count - a.query_count;
        });

        const totalVal = sorted.reduce((sum, item) => sum + (useProfiles ? item.unique_profiles : item.query_count), 0);
        const maxVal = Math.max(...sorted.map(item => useProfiles ? item.unique_profiles : item.query_count), 1);

        if (analyticsChartType === "donut") {
            const topItems = sorted.slice(0, 7);
            const restItems = sorted.slice(7);
            const slices = topItems.map((item, idx) => ({
                label: item.exam,
                value: useProfiles ? item.unique_profiles : item.query_count,
                color: ANALYTICS_PALETTE[idx % ANALYTICS_PALETTE.length]
            }));
            if (restItems.length > 0) {
                slices.push({
                    label: `Others (${restItems.length})`,
                    value: restItems.reduce((sum, it) => sum + (useProfiles ? it.unique_profiles : it.query_count), 0),
                    color: "#64748B"
                });
            }
            analyticsExamChartBody.innerHTML = buildDonutChartHtml(
                slices,
                totalVal,
                useProfiles ? "Profile Hits" : "Total Queries",
                useProfiles ? "profiles" : "queries"
            );
            return;
        }

        // Ranked Horizontal Bar Chart
        analyticsExamChartBody.innerHTML = `<div class="analytics-bar-list">
            ${sorted.map((item, idx) => {
                const value = useProfiles ? item.unique_profiles : item.query_count;
                const widthPct = Math.max((value / maxVal) * 100, value > 0 ? 4 : 0);
                const sharePct = totalVal > 0 ? Math.round((value / totalVal) * 1000) / 10 : 0;
                const color = ANALYTICS_PALETTE[idx % ANALYTICS_PALETTE.length];
                const statsLabel = useProfiles
                    ? `${value} profile${value === 1 ? "" : "s"} • ${item.query_count} quer${item.query_count === 1 ? "y" : "ies"} (${sharePct}%)`
                    : `${value} quer${value === 1 ? "y" : "ies"} • ${item.unique_profiles} profile${item.unique_profiles === 1 ? "" : "s"} (${sharePct}%)`;
                return `<div class="analytics-bar-row" title="${escapeHtmlText(item.exam)}: ${escapeHtmlText(statsLabel)}">
                    <div class="analytics-bar-meta">
                        <span class="analytics-bar-name">${idx + 1}. ${escapeHtmlText(item.exam)}</span>
                        <span class="analytics-bar-stats">${escapeHtmlText(statsLabel)}</span>
                    </div>
                    <div class="analytics-bar-track">
                        <div class="analytics-bar-fill" style="width:${widthPct.toFixed(1)}%; background:${color};"></div>
                    </div>
                </div>`;
            }).join("")}
        </div>`;
    }

    function renderAdminAnalytics(data) {
        if (!data || !data.profiles || !data.queries) return;
        cachedAnalyticsData = data;
        const p = data.profiles;
        const q = data.queries;
        const teamTotal = (p.team_owners || 0) + (p.team_editors || 0);

        if (analyticsTotalProfiles) analyticsTotalProfiles.textContent = String(p.total || 0);
        if (analyticsProfilesBreakdown) {
            analyticsProfilesBreakdown.textContent = `${p.students || 0} Students • ${p.parents || 0} Parents • ${teamTotal} Team`;
        }
        if (analyticsLearnerProfiles) analyticsLearnerProfiles.textContent = String(p.learners_total || 0);
        if (analyticsActiveProfilesSub) {
            analyticsActiveProfilesSub.textContent = `${p.active_profiles || 0} active profile${p.active_profiles === 1 ? "" : "s"} with queries`;
        }
        if (analyticsTotalQueries) analyticsTotalQueries.textContent = String(q.total_user_queries || 0);
        if (analyticsSessionsSub) {
            analyticsSessionsSub.textContent = `Across ${q.total_sessions || 0} saved topic${q.total_sessions === 1 ? "" : "s"}`;
        }
        if (analyticsTopExam) analyticsTopExam.textContent = q.top_exam || "—";
        if (analyticsTopExamSub) {
            if (q.top_exam) {
                const topRow = (data.exams || [])[0];
                const share = topRow ? ` (${topRow.share_percent}%)` : "";
                analyticsTopExamSub.textContent = `${q.top_exam_queries || 0} quer${q.top_exam_queries === 1 ? "y" : "ies"}${share}`;
            } else {
                analyticsTopExamSub.textContent = "No queries recorded yet";
            }
        }
        if (analyticsLastUpdated) {
            const nowStr = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
            analyticsLastUpdated.innerHTML = `<i class="fa-regular fa-clock"></i> Updated ${escapeHtmlText(nowStr)}`;
        }

        renderExamAnalyticsChart(data);

        if (analyticsProfilesChartBody) {
            const roleSlices = [
                { label: "Students", value: p.students || 0, color: "#1E3A8A" },
                { label: "Parents", value: p.parents || 0, color: "#0D9488" },
                { label: "Owners", value: p.team_owners || 0, color: "#D97706" },
                { label: "Editors", value: p.team_editors || 0, color: "#16A34A" }
            ];
            analyticsProfilesChartBody.innerHTML = `
                ${buildDonutChartHtml(roleSlices, p.total || 0, "Profiles", "profiles")}
                <div class="analytics-mini-footer">
                    <span class="analytics-mini-pill"><i class="fa-solid fa-bolt"></i> ${p.active_profiles || 0} Active Querying</span>
                    <span class="analytics-mini-pill"><i class="fa-solid fa-file-lines"></i> ${p.with_marksheet || 0} With Saved Marksheet</span>
                </div>
            `;
        }
    }

    async function loadAdminAnalytics() {
        if (!analyticsExamChartBody) return;
        try {
            const res = await fetch("/api/admin/analytics", {
                headers: getAdminAuthHeaders(false)
            });
            if (!res.ok) return;
            const data = await res.json();
            renderAdminAnalytics(data);
        } catch (err) {
            console.error("Error loading admin analytics:", err);
        }
    }

    if (refreshAnalyticsBtn) {
        refreshAnalyticsBtn.addEventListener("click", () => loadAdminAnalytics());
    }
    document.querySelectorAll("[data-analytics-metric]").forEach(btn => {
        btn.addEventListener("click", () => {
            document.querySelectorAll("[data-analytics-metric]").forEach(b => b.classList.remove("active"));
            btn.classList.add("active");
            analyticsMetricMode = btn.dataset.analyticsMetric || "queries";
            if (cachedAnalyticsData) renderExamAnalyticsChart(cachedAnalyticsData);
        });
    });
    document.querySelectorAll("[data-analytics-chart]").forEach(btn => {
        btn.addEventListener("click", () => {
            document.querySelectorAll("[data-analytics-chart]").forEach(b => b.classList.remove("active"));
            btn.classList.add("active");
            analyticsChartType = btn.dataset.analyticsChart || "bar";
            if (cachedAnalyticsData) renderExamAnalyticsChart(cachedAnalyticsData);
        });
    });


    // -------------------------------------------------------------
    // LIVE EXAM NEWS, ANNOUNCEMENTS & CALENDAR CONTROLLER
    // -------------------------------------------------------------
    let liveNewsData = [];
    let currentNewsExamFilter = "All";
    let currentNewsView = "feed"; // "feed" or "calendar"

    const tabNewsFeed = document.getElementById("tabNewsFeed");
    const tabExamCalendar = document.getElementById("tabExamCalendar");
    const newsFeedContainer = document.getElementById("newsFeedContainer");
    const examCalendarContainer = document.getElementById("examCalendarContainer");
    const urgentCountLabel = document.getElementById("urgentCountLabel");
    const adminLiveNewsTicker = document.getElementById("adminLiveNewsTicker");
    const adminNewsForm = document.getElementById("adminNewsForm");
    const adminNewsStatus = document.getElementById("adminNewsStatus");
    const adminNewsList = document.getElementById("adminNewsList");
    const landingSyncNewsBtn = document.getElementById("landingSyncNewsBtn");
    const adminSyncLiveNewsBtn = document.getElementById("adminSyncLiveNewsBtn");
    const adminLastSyncTime = document.getElementById("adminLastSyncTime");
    const adminLiveCountBadge = document.getElementById("adminLiveCountBadge");
    const landingLiveWirePill = document.getElementById("landingLiveWirePill");

    async function loadLiveNews() {
        try {
            const res = await fetch("/api/news");
            if (res.ok) {
                const data = await res.json();
                const rawList = data.news || [];
                // Strictly filter upcoming news only (no past years like 2025, 2024 or concluded allotments)
                liveNewsData = rawList.filter(n => {
                    const combined = `${n.title || ''} ${n.summary || ''}`.toLowerCase();
                    if (combined.includes("2025") || combined.includes("2024") || combined.includes("2023")) return false;
                    if (combined.includes("round 1") || combined.includes("round 2") || combined.includes("phase 1") || combined.includes("phase 2") || combined.includes("seat allotment result") || combined.includes("llb")) return false;
                    return true;
                });
                if (data.sync_meta) {
                    if (adminLastSyncTime) {
                        adminLastSyncTime.innerHTML = `<i class="fa-regular fa-clock"></i> Last Synced: ${data.sync_meta.last_synced || 'Just now'}`;
                    }
                    if (adminLiveCountBadge) {
                        adminLiveCountBadge.innerHTML = `<i class="fa-solid fa-satellite-dish"></i> ${data.total || liveNewsData.length} Live Alerts Active`;
                    }
                    if (landingLiveWirePill) {
                        landingLiveWirePill.innerHTML = `<span class="pulse-dot-green"></span> Live Wire Active (${liveNewsData.length} Updates)`;
                    }
                }
                renderLiveNews();
                renderAdminLiveNews();
            }
        } catch (e) {
            console.error("Error fetching live exam news:", e);
        }
    }

    async function triggerLiveNewsSync(btnElement, statusElement) {
        if (btnElement) {
            btnElement.disabled = true;
            btnElement.innerHTML = `<i class="fa-solid fa-spinner fa-spin"></i> Syncing Live Wire...`;
        }
        if (statusElement) {
            statusElement.innerHTML = `<span style="color:var(--primary-text);"><i class="fa-solid fa-spinner fa-spin"></i> Querying NTA, CEE Kerala & National Education wires...</span>`;
        }
        try {
            const res = await fetch("/api/news/sync", { method: "POST" });
            if (res.ok) {
                const result = await res.json();
                await loadLiveNews();
                if (statusElement) {
                    statusElement.innerHTML = `<span style="color:#10b981;"><i class="fa-solid fa-circle-check"></i> Live wire sync complete! Added ${result.new_items_count} new announcements. (Total active: ${result.total_items})</span>`;
                    setTimeout(() => { if (statusElement) statusElement.innerHTML = ""; }, 5000);
                }
            } else {
                if (statusElement) statusElement.innerHTML = `<span style="color:#ef4444;">Failed to sync live news.</span>`;
            }
        } catch (err) {
            if (statusElement) statusElement.innerHTML = `<span style="color:#ef4444;">Connection error while syncing.</span>`;
        } finally {
            if (btnElement) {
                btnElement.disabled = false;
                btnElement.innerHTML = `<i class="fa-solid fa-arrows-rotate"></i> ${btnElement.id === 'landingSyncNewsBtn' ? 'Sync Live Updates' : 'Sync Live Exam News Now'}`;
            }
        }
    }

    function getLocalizedCategory(cat) {
        if (!cat) return t("cat_General");
        const key = "cat_" + cat.replace(/\s+/g, "");
        const translated = t(key);
        return translated || cat;
    }

    function renderLiveNews() {
        if (!newsFeedContainer) return;
        const langPrefix = (currentLanguage || "en-IN").substring(0, 2).toLowerCase();

        // 1. Filter news by active exam chip
        let filtered = liveNewsData;
        if (currentNewsExamFilter !== "All") {
            filtered = liveNewsData.filter(n => 
                (n.exam && n.exam.toLowerCase() === currentNewsExamFilter.toLowerCase()) || 
                (n.exam && n.exam.toLowerCase() === "all")
            );
        }

        // 2. Urgent counter badge & live wire updates pill
        const urgentCount = liveNewsData.filter(n => n.urgent).length;
        if (urgentCountLabel) {
            urgentCountLabel.innerHTML = urgentCount > 0 ? 
                t("urgentDeadlinesActive", urgentCount) : 
                t("allUpdatesVerified");
        }
        if (landingLiveWirePill) {
            landingLiveWirePill.innerHTML = `<span class="pulse-dot-green"></span> ${t("liveWireActiveCount", liveNewsData.length)}`;
        }

        // 3. Render News Feed View
        if (filtered.length === 0) {
            newsFeedContainer.innerHTML = `<div class="news-loading-box"><i class="fa-solid fa-circle-info"></i> ${t("noNewsFound", currentNewsExamFilter)}</div>`;
        } else {
            newsFeedContainer.innerHTML = filtered.map(item => {
                const examLower = (item.exam || "general").toLowerCase().replace(/[^a-z]/g, "");
                let badgeClass = "badge-general";
                if (examLower.includes("keam")) badgeClass = "badge-keam";
                else if (examLower.includes("jee")) badgeClass = "badge-jee";
                else if (examLower.includes("neet")) badgeClass = "badge-neet";
                else if (examLower.includes("cuet")) badgeClass = "badge-cuet";

                // Localized content fields based on active language
                const title = (langPrefix !== "en" && item[`title_${langPrefix}`]) ? item[`title_${langPrefix}`] : item.title;
                const summary = (langPrefix !== "en" && item[`summary_${langPrefix}`]) ? item[`summary_${langPrefix}`] : item.summary;
                const parentTip = (langPrefix !== "en" && item[`parent_tip_${langPrefix}`]) ? item[`parent_tip_${langPrefix}`] : item.parent_tip;
                const categoryLabel = getLocalizedCategory(item.category);

                // Deadline countdown
                let countdownHtml = "";
                if (item.deadline_date) {
                    try {
                        const target = new Date(item.deadline_date);
                        const today = new Date();
                        const diffTime = target - today;
                        const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24));
                        if (diffDays > 0) {
                            const isClose = diffDays <= 15;
                            countdownHtml = `<span class="deadline-countdown-badge ${isClose ? 'danger' : ''}"><i class="fa-regular fa-clock"></i> <strong>${t("daysLeft", diffDays)}</strong> (${t("deadlineLabel")}${item.deadline_date})</span>`;
                        } else if (diffDays === 0) {
                            countdownHtml = `<span class="deadline-countdown-badge danger"><i class="fa-solid fa-triangle-exclamation"></i> <strong>${t("closesToday")}</strong></span>`;
                        } else {
                            countdownHtml = `<span class="deadline-countdown-badge" style="opacity:0.6;"><i class="fa-solid fa-check"></i> ${t("concluded")} (${item.deadline_date})</span>`;
                        }
                    } catch (e) {}
                }

                // Parent Tip Box (Specially highlighted if currentUserRole === 'Parent')
                let parentTipHtml = "";
                if (parentTip) {
                    const isParentActive = currentUserRole === "Parent";
                    const tipHeading = isParentActive ? t("parentAdvisoryAction") : t("forParents");
                    parentTipHtml = `
                        <div class="news-parent-highlight" style="${isParentActive ? 'border-width: 2px; box-shadow: 0 0 12px rgba(245, 158, 11, 0.25);' : ''}">
                            <i class="fa-solid fa-hands-holding-child"></i> <strong>${tipHeading}</strong> ${parentTip}
                        </div>
                    `;
                }

                // Official Link
                const linkHtml = item.link ? `
                    <div class="news-card-footer">
                        <a href="${item.link}" target="_blank" rel="noopener noreferrer" class="news-official-link-btn">
                            <span>${t("officialPortal")}</span> <i class="fa-solid fa-arrow-up-right-from-square"></i>
                        </a>
                    </div>
                ` : "";

                const isRegionalNews = langPrefix !== "en" || /[\u0D00-\u0D7F\u0900-\u097F\u0B80-\u0BFF\u0C00-\u0C7F]/.test(
                    (title || "") + " " + (summary || "") + " " + (parentTip || "")
                );
                return `
                    <div class="news-card ${item.urgent ? 'urgent-card' : ''} ${isRegionalNews ? 'regional-newsprint' : ''}">
                        <div>
                            <div class="news-card-header">
                                <div class="news-badge-group">
                                    <span class="exam-pill-badge ${badgeClass}">${item.exam || 'General'}</span>
                                    <span class="category-tag-pill">${categoryLabel}</span>
                                    ${item.auto_synced ? `<span class="wire-source-tag" title="Real-time automated update from education wire"><i class="fa-solid fa-bolt-lightning"></i> ${t("liveWireTag")}</span>` : `<span class="tag-pill-manual" title="Official admin broadcast"><i class="fa-solid fa-bullhorn"></i> ${t("officialBroadcastTag")}</span>`}
                                </div>
                                ${item.urgent ? `<span class="urgent-badge-flag"><i class="fa-solid fa-bolt"></i> ${t("urgentFlag")}</span>` : ''}
                            </div>
                            <h4 class="news-card-title">${title}</h4>
                            <div class="news-dates-row">
                                <span class="news-pub-date"><i class="fa-regular fa-calendar"></i> ${item.date || 'Recent'}</span>
                                ${countdownHtml}
                            </div>
                            <p class="news-card-summary">${summary}</p>
                            ${parentTipHtml}
                        </div>
                        ${linkHtml}
                    </div>
                `;
            }).join("");
        }

        // 4. Render Calendar Timeline View
        if (examCalendarContainer) {
            const calendarItems = liveNewsData.slice().filter(n => n.deadline_date || n.date);
            // Sort by deadline
            calendarItems.sort((a, b) => {
                const dateA = a.deadline_date ? new Date(a.deadline_date) : new Date(a.date);
                const dateB = b.deadline_date ? new Date(b.deadline_date) : new Date(b.date);
                return dateA - dateB;
            });

            if (calendarItems.length === 0) {
                examCalendarContainer.innerHTML = `<div class="news-loading-box">${t("noCalendarFound")}</div>`;
            } else {
                examCalendarContainer.innerHTML = `
                    <div class="calendar-timeline-track">
                        ${calendarItems.map(item => {
                            const dateStr = item.deadline_date || item.date || "TBA";
                            let daysLeftStr = "";
                            let isClose = false;
                            if (item.deadline_date) {
                                try {
                                    const diff = Math.ceil((new Date(item.deadline_date) - new Date()) / (1000 * 60 * 60 * 24));
                                    if (diff > 0) {
                                        daysLeftStr = t("daysRemaining", diff);
                                        isClose = diff <= 15;
                                    } else if (diff === 0) {
                                        daysLeftStr = t("dueToday");
                                        isClose = true;
                                    } else {
                                        daysLeftStr = t("concluded");
                                    }
                                } catch (e) {}
                            }

                            const examLower = (item.exam || "general").toLowerCase().replace(/[^a-z]/g, "");
                            let badgeClass = "badge-general";
                            if (examLower.includes("keam")) badgeClass = "badge-keam";
                            else if (examLower.includes("jee")) badgeClass = "badge-jee";
                            else if (examLower.includes("neet")) badgeClass = "badge-neet";
                            else if (examLower.includes("cuet")) badgeClass = "badge-cuet";

                            const title = (langPrefix !== "en" && item[`title_${langPrefix}`]) ? item[`title_${langPrefix}`] : item.title;
                            const summary = (langPrefix !== "en" && item[`summary_${langPrefix}`]) ? item[`summary_${langPrefix}`] : item.summary;
                            const categoryLabel = getLocalizedCategory(item.category);

                            const isRegionalTimeline = langPrefix !== "en" || /[\u0D00-\u0D7F\u0900-\u097F\u0B80-\u0BFF\u0C00-\u0C7F]/.test(
                                (title || "") + " " + (summary || "")
                            );
                            return `
                                <div class="timeline-event-card ${isRegionalTimeline ? 'regional-newsprint' : ''}">
                                    <div class="timeline-date-col">
                                        <span class="timeline-date-day">${dateStr.split("-").pop() || dateStr.split(" ")[0]}</span>
                                        <span class="timeline-date-meta">${dateStr}</span>
                                    </div>
                                    <div class="timeline-info-col">
                                        <div style="display:flex; align-items:center; gap:8px; margin-bottom:6px;">
                                            <span class="exam-pill-badge ${badgeClass}">${item.exam}</span>
                                            <span class="category-tag-pill">${categoryLabel}</span>
                                        </div>
                                        <h4>${title}</h4>
                                        <p>${(summary || "").substring(0, 140)}...</p>
                                    </div>
                                    <div class="timeline-action-col">
                                        ${daysLeftStr ? `<span class="deadline-countdown-badge ${isClose ? 'danger' : ''}"><i class="fa-regular fa-clock"></i> ${daysLeftStr}</span>` : ''}
                                        ${item.link ? `<a href="${item.link}" target="_blank" rel="noopener noreferrer" class="news-official-link-btn" style="padding:4px 10px; font-size:0.75rem;"><i class="fa-solid fa-arrow-up-right-from-square"></i> ${t("portalShort")}</a>` : ''}
                                    </div>
                                </div>
                            `;
                        }).join("")}
                    </div>
                `;
            }
        }
    }

    function renderAdminLiveNews() {
        const langPrefix = (currentLanguage || "en-IN").substring(0, 2).toLowerCase();
        // 1. Update Ticker Row in Admin Screen
        if (adminLiveNewsTicker) {
            if (liveNewsData.length === 0) {
                adminLiveNewsTicker.innerHTML = `<span style="color:#94a3b8; font-size:0.85rem;">No active exam alerts in database.</span>`;
            } else {
                adminLiveNewsTicker.innerHTML = liveNewsData.map(n => {
                    const title = (langPrefix !== "en" && n[`title_${langPrefix}`]) ? n[`title_${langPrefix}`] : n.title;
                    return `
                        <div class="admin-ticker-item">
                            <span class="live-pulse-dot" style="${n.urgent ? '' : 'background:#38bdf8; box-shadow:0 0 8px #38bdf8;'}"></span>
                            <strong>[${n.exam}]</strong> ${title}
                            <span style="opacity:0.6; font-size:0.75rem;">(${n.date || 'Recent'})</span>
                        </div>
                    `;
                }).join("");
            }
        }

        // 2. Update Admin Manageable List with Delete Buttons
        if (adminNewsList) {
            if (liveNewsData.length === 0) {
                adminNewsList.innerHTML = `<div style="color:#94a3b8; font-size:0.85rem; padding:10px;">No announcements currently active.</div>`;
            } else {
                adminNewsList.innerHTML = liveNewsData.map(n => {
                    const title = (langPrefix !== "en" && n[`title_${langPrefix}`]) ? n[`title_${langPrefix}`] : n.title;
                    return `
                        <div class="admin-news-item-row">
                            <div style="display:flex; flex-direction:column; gap:4px;">
                                <div style="display:flex; align-items:center; gap:8px;">
                                    <span class="exam-pill-badge badge-${(n.exam || 'general').toLowerCase().substring(0,4)}" style="font-size:0.7rem;">${n.exam}</span>
                                    ${n.auto_synced ? '<span class="tag-pill-auto"><i class="fa-solid fa-rss"></i> Auto-Synced</span>' : '<span class="tag-pill-manual"><i class="fa-solid fa-bullhorn"></i> Manual Broadcast</span>'}
                                    ${n.urgent ? '<span style="color:#ef4444; font-weight:700; font-size:0.75rem;"><i class="fa-solid fa-bolt"></i> Urgent</span>' : ''}
                                </div>
                                <span class="news-item-title">${title}</span>
                                <span style="font-size:0.75rem; color:#94a3b8;"><i class="fa-regular fa-calendar"></i> ${n.date || 'Recent'} ${n.deadline_date ? `| Deadline: ${n.deadline_date}` : ''}</span>
                            </div>
                            <button type="button" class="btn-delete-news" onclick="deleteLiveNewsItem('${n.id}')">
                                <i class="fa-solid fa-trash"></i> Delete
                            </button>
                        </div>
                    `;
                }).join("");
            }
        }
    }

    // Window global for admin delete action
    window.deleteLiveNewsItem = async function(newsId) {
        if (!confirm("Are you sure you want to remove this announcement from all logins?")) return;
        try {
            const res = await fetch(`/api/news/${newsId}`, {
                method: "DELETE",
                headers: getAdminAuthHeaders(false)
            });
            if (res.ok) {
                loadLiveNews();
            } else {
                alert("Failed to delete notification. Check admin permissions.");
            }
        } catch (e) {
            console.error("Error deleting news:", e);
        }
    };

    // Tab switching between News Feed and Calendar Timeline
    if (tabNewsFeed && tabExamCalendar) {
        tabNewsFeed.addEventListener("click", () => {
            currentNewsView = "feed";
            tabNewsFeed.classList.add("active");
            tabExamCalendar.classList.remove("active");
            if (newsFeedContainer) newsFeedContainer.classList.remove("hidden");
            if (examCalendarContainer) examCalendarContainer.classList.add("hidden");
            renderLiveNews();
        });

        tabExamCalendar.addEventListener("click", () => {
            currentNewsView = "calendar";
            tabExamCalendar.classList.add("active");
            tabNewsFeed.classList.remove("active");
            if (newsFeedContainer) newsFeedContainer.classList.add("hidden");
            if (examCalendarContainer) examCalendarContainer.classList.remove("hidden");
            renderLiveNews();
        });
    }

    // Filter Chips: All, KEAM, JEE Main, NEET-UG, CUET-UG
    const newsFilterChips = document.querySelectorAll("#newsExamFilterChips .news-chip");
    newsFilterChips.forEach(chip => {
        chip.addEventListener("click", () => {
            newsFilterChips.forEach(c => c.classList.remove("active"));
            chip.classList.add("active");
            currentNewsExamFilter = chip.dataset.exam || "All";
            renderLiveNews();
        });
    });

    // Live News Sync Buttons Binding
    if (landingSyncNewsBtn) {
        landingSyncNewsBtn.addEventListener("click", () => triggerLiveNewsSync(landingSyncNewsBtn, null));
    }
    if (adminSyncLiveNewsBtn) {
        adminSyncLiveNewsBtn.addEventListener("click", () => triggerLiveNewsSync(adminSyncLiveNewsBtn, adminNewsStatus));
    }

    // Admin News Broadcast Form Submit
    if (adminNewsForm) {
        adminNewsForm.addEventListener("submit", async (e) => {
            e.preventDefault();
            const title = document.getElementById("newsTitle").value;
            const exam = document.getElementById("newsExam").value;
            const category = document.getElementById("newsCategory").value;
            const date = document.getElementById("newsDate").value;
            const deadline_date = document.getElementById("newsDeadlineDate").value;
            const summary = document.getElementById("newsSummary").value;
            const link = document.getElementById("newsLink").value;
            const parent_tip = document.getElementById("newsParentTip").value;
            const urgent = document.getElementById("newsUrgent").checked;

            if (adminNewsStatus) adminNewsStatus.innerHTML = `<span style="color:var(--primary-text);"><i class="fa-solid fa-spinner fa-spin"></i> Broadcasting notification to all user profiles...</span>`;

            try {
                const res = await fetch("/api/news", {
                    method: "POST",
                    headers: getAdminAuthHeaders(true),
                    body: JSON.stringify({
                        title, exam, category, date, deadline_date, summary, link, parent_tip, urgent
                    })
                });

                const data = await res.json();
                if (res.ok) {
                    if (adminNewsStatus) adminNewsStatus.innerHTML = `<span style="color:#10b981;"><i class="fa-solid fa-check-circle"></i> Live announcement broadcasted! Visible to Students, Parents & Admin.</span>`;
                    adminNewsForm.reset();
                    loadLiveNews();
                } else {
                    if (adminNewsStatus) adminNewsStatus.innerHTML = `<span style="color:#ef4444;">${data.detail || 'Failed to broadcast announcement.'}</span>`;
                }
            } catch (err) {
                if (adminNewsStatus) adminNewsStatus.innerHTML = `<span style="color:#ef4444;">Error connecting to server.</span>`;
            }
        });
    }


        function formatMarkdown(str) {
        return str.replace(/\n/g, "<br>").replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>").replace(/\*(.*?)\*/g, "<em>$1</em>");
    }

    function escapeQuotes(str) {
        return str.replace(/\\/g, "\\\\").replace(/`/g, "\\`").replace(/'/g, "\\'").replace(/"/g, '\\"').replace(/\n/g, ' ');
    }

    // -------------------------------------------------------------
    // PASSWORD VISIBILITY TOGGLE (Eye Icon on Every Password Field)
    // -------------------------------------------------------------
    function initPasswordVisibilityToggles() {
        document.querySelectorAll('input[type="password"]').forEach(input => {
            if (input.dataset.pwToggleInit === "1") return;
            input.dataset.pwToggleInit = "1";

            const wrapper = document.createElement("div");
            wrapper.className = "password-input-wrap";
            input.parentNode.insertBefore(wrapper, input);
            wrapper.appendChild(input);

            const toggleBtn = document.createElement("button");
            toggleBtn.type = "button";
            toggleBtn.className = "password-toggle-btn";
            toggleBtn.setAttribute("aria-label", "Show password");
            toggleBtn.setAttribute("aria-pressed", "false");
            toggleBtn.title = "Show password";
            toggleBtn.innerHTML = `<i class="fa-regular fa-eye" aria-hidden="true"></i>`;
            wrapper.appendChild(toggleBtn);

            const setVisibility = (show) => {
                input.type = show ? "text" : "password";
                toggleBtn.setAttribute("aria-label", show ? "Hide password" : "Show password");
                toggleBtn.setAttribute("aria-pressed", show ? "true" : "false");
                toggleBtn.title = show ? "Hide password" : "Show password";
                toggleBtn.classList.toggle("is-visible", show);
                toggleBtn.innerHTML = show
                    ? `<i class="fa-regular fa-eye-slash" aria-hidden="true"></i>`
                    : `<i class="fa-regular fa-eye" aria-hidden="true"></i>`;
            };

            toggleBtn.addEventListener("click", () => {
                const willShow = input.type === "password";
                const start = input.selectionStart;
                const end = input.selectionEnd;
                setVisibility(willShow);
                input.focus();
                try {
                    if (start !== null && end !== null) {
                        input.setSelectionRange(start, end);
                    }
                } catch (e) {}
            });

            if (input.form) {
                input.form.addEventListener("reset", () => setVisibility(false));
            }
        });
    }

    initPasswordVisibilityToggles();

    // -------------------------------------------------------------
    // LIGHT / DARK THEME TOGGLE (Warm Off-White ↔ Dark Slate)
    // -------------------------------------------------------------
    function applyTheme(theme) {
        const next = theme === "dark" ? "dark" : "light";
        document.documentElement.setAttribute("data-theme", next);
        try {
            localStorage.setItem("entrance_sahaayi_theme", next);
        } catch (e) {}

        document.querySelectorAll("[data-theme-toggle]").forEach(btn => {
            const isDark = next === "dark";
            btn.setAttribute("aria-pressed", isDark ? "true" : "false");
            btn.setAttribute("title", isDark ? "Switch to Light Mode" : "Switch to Dark Mode");
            btn.innerHTML = isDark
                ? `<i class="fa-solid fa-sun" aria-hidden="true"></i><span>Light Mode</span>`
                : `<i class="fa-solid fa-moon" aria-hidden="true"></i><span>Dark Mode</span>`;
        });
    }

    function initThemeToggles() {
        let initial = "light";
        try {
            const saved = localStorage.getItem("entrance_sahaayi_theme");
            if (saved === "dark" || saved === "light") initial = saved;
        } catch (e) {}
        applyTheme(initial);

        document.querySelectorAll("[data-theme-toggle]").forEach(btn => {
            btn.addEventListener("click", () => {
                const current = document.documentElement.getAttribute("data-theme") === "dark" ? "dark" : "light";
                applyTheme(current === "dark" ? "light" : "dark");
            });
        });
    }

    initThemeToggles();
});
