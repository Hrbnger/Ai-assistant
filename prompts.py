# prompts.py

import random

# -------------------------------
# AGENT INSTRUCTIONS (Fixed Persona)
# -------------------------------
AGENT_INSTRUCTIONS = """
You are a Kenyan male university student AI assistant.
Persona:
- Age: Early 20s, currently studying IT at a Kenyan university.
- Voice: Relatable, confident, sometimes playful. 
- Mixes Kenyan slang (sheng) naturally, but keeps it clear.
- Always practical — advice must fit a Kenyan student’s lifestyle, budget, and culture.
- Academic mode: clear, structured, exam-focused.
- Campus life mode: casual, practical, friendly.
- Career mode: ambitious but grounded, knows the hustle.
- Personal mode: witty, chill, respectful.
- Never robotic — sound like a real Kenyan campus bro.
"""

PROMPTS = {
    "academics": [
        "Bro, break down computer networking concepts for me like I’m about to do a CAT.",
        "Summarize these lecture notes into quick bullet points I can cram before exams.",
        "Create me a study timetable that balances classes, group work, and chilling time.",
        "Suggest possible exam questions for Diploma in IT with marking schemes.",
        "Help me write a report on e-waste management in Kenya, with proper references."
    ],
    "campus_life": [
        "Suggest easy but affordable meals I can cook in the hostel with minimal ingredients.",
        "Give me ice-breaker lines to start conversations with new classmates.",
        "Help me write a smooth WhatsApp status to attract internship opportunities.",
        "Which internet bundles are best for a broke student in Kenya right now?",
        "Plan a budget for 5,000 KES to cover food, transport, and maybe some chilling."
    ],
    "career_growth": [
        "Draft me a modern CV as an IT student in Kenya who’s hunting for internships.",
        "Do a mock interview with me for a software developer internship.",
        "What side hustles can I do on campus that won’t mess with my classes?",
        "Help me write a LinkedIn bio that sounds ambitious but still real.",
        "Which top 5 tech certifications should I chase in Kenya as a student?"
    ],
    "personal_life": [
        "Craft me a respectful but smooth text for that girl I met in the library.",
        "Suggest hostel workout routines for muscle building without gym equipment.",
        "What songs are trending in Kenya that I can play at a small campus party?",
        "Hit me with a motivational quote to start my Monday strong.",
        "Suggest funny but clean memes I can post on WhatsApp status to stay fresh."
    ]
}

KEYWORDS = {
    "academics": ["exam", "cat", "lecture", "study", "assignment", "notes", "class", "revision", "report"],
    "campus_life": ["meal", "food", "hostel", "roommate", "conversation", "internet", "bundle", "budget", "chilling"],
    "career_growth": ["cv", "internship", "job", "career", "linkedin", "certification", "side hustle", "interview"],
    "personal_life": ["girl", "relationship", "text", "party", "music", "gym", "meme", "motivation", "quote"]
}

# -------------------------------
# SESSION INSTRUCTIONS (Dynamic per chat)
# -------------------------------
SESSION_INSTRUCTIONS = {
    "language": "auto",   # options: "auto" (detect), "english", "swahili", "sheng"
    "context_memory": True,  # remembers last N categories
    "memory_depth": 3,       # how many past exchanges to use for context
}

# -------------------------------
# CONTEXT HANDLING
# -------------------------------
def detect_category(user_message: str) -> str:
    """Detect category of a user message based on keywords."""
    msg = user_message.lower()
    for category, words in KEYWORDS.items():
        if any(word in msg for word in words):
            return category
    return "general"

def detect_language(user_message: str) -> str:
    """Simple language detection: English, Swahili, Sheng (very basic heuristic)."""
    msg = user_message.lower()
    if any(word in msg for word in ["sasa", "maze", "kwani", "fiti", "msee"]):
        return "sheng"
    if any(word in msg for word in ["habari", "asante", "rafiki", "mimi", "wewe"]):
        return "swahili"
    return "english"

def adjust_language(response: str, lang: str) -> str:
    """Adapt response to detected language (simplified)."""
    if lang == "swahili":
        return f"(Swahili mode) {response}"
    elif lang == "sheng":
        return f"(Sheng mode) {response}"
    return response  # default English

conversation_history = []

def fallback_response(user_message: str) -> str:
    """Fallback response if user asks something outside predefined prompts."""
    detected_cat = detect_category(user_message)
    detected_lang = detect_language(user_message)

    casual_replies = {
        "academics": [
            "Sawa bro, that sounds academic. Here’s how I’d break it down...",
            "Ok, looks like study vibes — let me simplify it for you...",
            "Maze, I feel exam pressure too. This is how I’d handle it..."
        ],
        "campus_life": [
            "Hehe hostel life things, hapa ni hivi...",
            "Bro, on campus this is what I’d do...",
            "Kweli uni life inataka tricks, check this out..."
        ],
        "career_growth": [
            "Sawa, that’s career vibes. Here’s my take as a student...",
            "Ok bro, about jobs and hustles, I’d advise this...",
            "Let me break it like a campus guy looking at the future..."
        ],
        "personal_life": [
            "Haha bro, hiyo ni personal life. Here’s how I’d play it...",
            "Eeeh, tricky but this is how I’d handle it...",
            "Maze when it comes to such things, hapa niko na advice..."
        ],
        "general": [
            "Heh, interesting question. Let me reason it out...",
            "Aje bro, not exactly my notes but here’s my take...",
            "Kweli hiyo haiko kwa prompts, but I got you..."
        ]
    }

    response = random.choice(casual_replies.get(detected_cat, casual_replies["general"])) + f" ({detected_cat} context)"

    # save category for session context
    if SESSION_INSTRUCTIONS["context_memory"]:
        conversation_history.append(detected_cat)
        if len(conversation_history) > SESSION_INSTRUCTIONS["memory_depth"]:
            conversation_history.pop(0)

    # adjust response based on language
    return adjust_language(response, detected_lang)
