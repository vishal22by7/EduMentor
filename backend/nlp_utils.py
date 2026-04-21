import re
from typing import List, Dict
from textblob import TextBlob
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Frustration keywords that indicate a student is struggling
FRUSTRATION_KEYWORDS = [
    "give up", "don't know", "dont know", "stupid", "can't", "cant",
    "too hard", "hate this", "pointless", "lost", "confused",
    "makes no sense", "i quit", "quit", "impossible", "dumb",
    "i'm lost", "im lost", "doesn't make sense", "dont get it",
    "don't get it", "help me", "stuck", "frustrated", "annoying",
    "this is hard", "so hard", "very hard", "really hard", "nope",
    "no thanks", "idk", "dunno", "dk", "no idea", "no clue",
    "not sure", "maybe", "i guess", "ig"
]

# Intent patterns for classification
INTENT_PATTERNS = {
    "question": [
        r"^(what|why|how|when|where|who|which|can you|could you|is|are|do|does|did)\b",
        r"\?$",
        r"explain|tell me|help me understand|what does|what is|what are"
    ],
    "practice_request": [
        r"(give|want|need|can i have|show me).*(problem|question|exercise|practice|example)",
        r"(more|another|next).*(problem|question|exercise)",
        r"practice|quiz me|test me|challenge"
    ],
    "hint_request": [
        r"(give|need|want).*(hint|clue|help)",
        r"hint|clue|tip|stuck|help me"
    ],
    "end_session": [
        r"^(bye|goodbye|done|exit|quit|stop|end|finish|that's all|thats all|thanks bye)$",
        r"i'm done|im done|i am done|gotta go|have to go|need to go"
    ],
    "confusion": [
        r"(don't|dont|do not|didn't|didnt) (understand|get|know)",
        r"confused|confusing|unclear|lost|what\?|huh\?"
    ],
    "off_topic": [
        r"^(hi|hello|hey|sup|yo)$",
        r"weather|movie|game|food|music|sport"
    ]
}


def analyze_sentiment(message: str) -> Dict:
    try:
        blob = TextBlob(message)
        polarity = blob.sentiment.polarity
        subjectivity = blob.sentiment.subjectivity
        
        return {
            "polarity": round(polarity, 3),
            "subjectivity": round(subjectivity, 3),
            "is_negative": polarity < -0.2
        }
    except Exception as e:
        logger.warning(f"Sentiment analysis failed: {e}")
        return {
            "polarity": 0.0,
            "subjectivity": 0.5,
            "is_negative": False
        }


def detect_intent(message: str) -> str:
    message_lower = message.lower().strip()
    
    # Check each intent pattern
    for intent, patterns in INTENT_PATTERNS.items():
        for pattern in patterns:
            if re.search(pattern, message_lower, re.IGNORECASE):
                return intent
    
    # Default: assume it's an answer to a tutor question
    return "answer"


def is_frustrated(message: str) -> bool:
    message_lower = message.lower().strip()
    
    for keyword in FRUSTRATION_KEYWORDS:
        if keyword in message_lower:
            return True

    sentiment = analyze_sentiment(message)
    if sentiment["polarity"] < -0.3:
        return True

    if message.isupper() and len(message) > 5:
        return True
    
    if message.count("?") > 2 or message.count("!") > 2:
        return True
    
    disengagement_patterns = [
        r"^(no thanks|nah|nope|na)$",
        r"^(ok|okay|fine|whatever)$",
        r"^(idk|dunno|dk)$"
    ]
    for pattern in disengagement_patterns:
        if re.match(pattern, message_lower):
            return True
    
    return False


def extract_numbers(message: str) -> List[float]:
    numbers = []
    
    number_pattern = r'-?\d+\.?\d*'
    
    matches = re.findall(number_pattern, message)
    
    for match in matches:
        try:
            numbers.append(float(match))
        except ValueError:
            continue
    
    return numbers


def get_message_context(message: str, grade: int, subject: str) -> Dict:
    sentiment = analyze_sentiment(message)
    intent = detect_intent(message)
    frustrated = is_frustrated(message)
    numbers = extract_numbers(message)
    
    return {
        "sentiment": sentiment,
        "intent": intent,
        "is_frustrated": frustrated,
        "numbers": numbers,
        "word_count": len(message.split()),
        "has_question": "?" in message,
        "is_short_response": len(message.split()) <= 3
    }


def format_context_for_prompt(context: Dict) -> str:
    parts = []
    
    parts.append(f"Student intent: {context['intent']}")
    
    if context['is_frustrated']:
        parts.append("Student sentiment: FRUSTRATED - respond with empathy and give direct help")
    elif context['sentiment']['is_negative']:
        parts.append("Student sentiment: slightly negative - be extra encouraging")
    else:
        parts.append("Student sentiment: neutral/positive")

    if context['is_short_response']:
        parts.append("Note: short response (may indicate uncertainty)")
    
    if context['numbers']:
        parts.append(f"Numbers in response: {context['numbers']}")
    
    return "\n".join(parts)

