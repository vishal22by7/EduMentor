import re
import logging
from typing import Dict, List, Optional
from datetime import datetime

from dotenv import load_dotenv

from llm_provider import get_llm_manager
from prompts import (
    get_system_prompt, 
    format_conversation_history, 
    get_hint_prompt,
    get_summary_prompt
)
from memory import get_singleton as get_memory
from nlp_utils import (
    analyze_sentiment,
    detect_intent,
    is_frustrated,
    get_message_context,
    format_context_for_prompt
)

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class TutorAgent:
    
    def __init__(self):
        self.llm = get_llm_manager()
        self.memory = get_memory()
    
    def get_tutor_response(
        self,
        session_id: str,
        message: str,
        grade: int,
        subject: str,
        topic: str = None
    ) -> str:
        
        try:
            history = self.memory.get_history(session_id, limit=15)
            
            system_prompt = get_system_prompt(grade, subject, topic)

            conversation_context = format_conversation_history(history)
 
            nlp_context = get_message_context(message, grade, subject)
            context_str = format_context_for_prompt(nlp_context)

            frustrated = is_frustrated(message)
            intent = detect_intent(message)

            lesson_state = self.memory.get_lesson_state(session_id)
            learning_goal = lesson_state.get("learning_goal")
            lesson_phase = lesson_state.get("lesson_phase", "goal")
            mastery_score = lesson_state.get("mastery_score", 0)
            diagnostic_count = lesson_state.get("diagnostic_count", 0)
            last_concept = lesson_state.get("last_concept")

            updated_goal = learning_goal
            updated_phase = lesson_phase
            updated_mastery = mastery_score
            updated_diagnostic = diagnostic_count
            updated_last_concept = last_concept

            if lesson_phase == "goal":
                if learning_goal:
                    updated_phase = "diagnostic"
                elif self._message_sets_goal(message, intent):
                    updated_goal = message.strip()[:200]
                    updated_last_concept = updated_goal
                    updated_phase = "diagnostic"

            elif lesson_phase == "diagnostic":
                updated_diagnostic = diagnostic_count + 1
                if updated_diagnostic >= 2:
                    updated_phase = "explain"

            elif lesson_phase == "explain":
                if intent in ["practice_request", "answer"]:
                    updated_phase = "guided_practice"

            elif lesson_phase == "guided_practice":
                updated_mastery = self._update_mastery_score(mastery_score, nlp_context, intent)
                if frustrated or intent == "confusion":
                    updated_phase = "explain"
                elif updated_mastery >= 2:
                    updated_phase = "independent_practice"

            elif lesson_phase == "independent_practice":
                updated_mastery = self._update_mastery_score(mastery_score, nlp_context, intent)
                if frustrated or intent == "confusion":
                    updated_phase = "guided_practice"
                elif updated_mastery >= 3:
                    updated_phase = "mastery_check"

            elif lesson_phase == "mastery_check":
                updated_mastery = self._update_mastery_score(mastery_score, nlp_context, intent)
                if frustrated or intent == "confusion":
                    updated_phase = "guided_practice"
                elif updated_mastery >= 4:
                    updated_phase = "next_topic"

            if updated_goal != learning_goal or updated_phase != lesson_phase or updated_mastery != mastery_score or updated_diagnostic != diagnostic_count or updated_last_concept != last_concept:
                self.memory.set_lesson_state(
                    session_id,
                    learning_goal=updated_goal,
                    lesson_phase=updated_phase,
                    mastery_score=updated_mastery,
                    diagnostic_count=updated_diagnostic,
                    last_concept=updated_last_concept
                )
            
            recent_questions = self._count_recent_questions(session_id)
            question_budget_exceeded = recent_questions >= 3
            
            frustration_note = ""
            if frustrated:
                frustration_note = """

⚠️ FRUSTRATION DETECTED ⚠️
The student is frustrated. You MUST:
1. Start with empathy: "Hey, feeling stuck is completely normal!"
2. Give the answer directly - no more guiding questions
3. Explain simply in 2-3 lines
4. End with encouragement: "You're doing great by asking questions"
5. Do NOT ask any questions after this response"""
                # Reset question counter on frustration
                self.memory.set_question_count(session_id, 0)
            
            elif question_budget_exceeded:
                frustration_note = """

⚠️ QUESTION BUDGET EXCEEDED ⚠️
You've asked 3+ questions recently. The student needs a break from questions.
1. Give clear, direct explanation
2. Provide helpful information without interrogating
3. End with supportive offer: "Let me know if you want examples/practice!"
4. Do NOT ask a question this turn — explanations are valuable too"""
                
                self.memory.set_question_count(session_id, 0)
            
            
            needs_diagram = bool(re.search(r"\b(diagram|flowchart|chart|graph|visual|draw|figure|schematic|map)\b", message, re.IGNORECASE))
            diagram_note = ""
            if needs_diagram:
                diagram_note = """

⚠️ DIAGRAM REQUESTED ⚠️
You must provide a Mermaid diagram in a single ```mermaid code block.
Do NOT use ASCII art. Keep any explanation to 1-2 lines, then show the diagram.
Include the specific values from the question (angles/lengths) in the diagram labels.
"""

            last_tutor_msg = ""
            for msg in reversed(history):
                if msg["role"] == "tutor":
                    last_tutor_msg = msg["content"][:200]
                    break
            
           
            user_message = f"""
{system_prompt}

═══ NLP ANALYSIS ═══
{context_str}
{frustration_note}
{diagram_note}

═══ LESSON STATE ═══
Learning goal: {updated_goal or "Not set yet"}
Current phase: {updated_phase}
Mastery score: {updated_mastery}/4
Diagnostic count: {updated_diagnostic}
Last concept: {updated_last_concept or "None"}

{conversation_context}

{"YOUR LAST MESSAGE WAS: " + last_tutor_msg + "..." if last_tutor_msg else "This is the start of the conversation."}

═══ STUDENT'S NEW MESSAGE ═══
{message}

═══ YOUR RESPONSE INSTRUCTIONS ═══
1. First, acknowledge what the student just said (1 line)
2. Give your explanation or feedback (2-3 lines)
3. End with ONE question or prompt (1 line) - ONLY if student is NOT frustrated
4. MAXIMUM one question mark in your entire response
            5. Sound like a professional tutor: warm, respectful, and concise
            """
            
            
            result = self.llm.generate(
                prompt=user_message,
                max_tokens=600,
                temperature=0.7
            )
            
            # Step 12: Post-process response
            result = self._post_process_response(result, frustrated)
            
            # Step 13: Update question tracker
            if not frustrated and not question_budget_exceeded:
                if "?" in result:
                    self.memory.set_question_count(session_id, recent_questions + 1)
                else:
                    # Reset if no question asked
                    self.memory.set_question_count(session_id, 0)
            
            logger.info(f"✓ Generated response ({len(result)} chars)")
            
            return result
            
        except Exception as e:
            logger.error(f"Error generating tutor response: {e}")
            
            return (
                "I'm having a little trouble thinking right now. "
                "Can you ask me that again? 🤔"
            )
    
    def _post_process_response(self, response: str, frustrated: bool = False) -> str:
        if not response:
            return response
        
        cleaned = response.strip()
        
        repetitive_openers = [
            r"^you're asking[^.?!]*[.?!]\s*",
            r"^you mentioned[^.?!]*[.?!]\s*",
            r"^you said[^.?!]*[.?!]\s*",
            r"^i see you're asking[^.?!]*[.?!]\s*",
            r"^i understand[^.?!]*[.?!]\s*",
        ]
        for pattern in repetitive_openers:
            cleaned = re.sub(pattern, "", cleaned, flags=re.IGNORECASE)
        
        # Enforce ONE question rule
        question_marks = cleaned.count("?")
        if question_marks > 1:
            first_q = cleaned.find("?")
            before = cleaned[:first_q + 1]
            after = cleaned[first_q + 1:].replace("?", ".")
            cleaned = before + after
        
        if frustrated:
            cleaned = cleaned.replace("?", ".")

        cleaned = self._ensure_mermaid_fences(cleaned)
        
        lines = [line.strip() for line in cleaned.split("\n") if line.strip()]
        if len(lines) > 5:
            cleaned = "\n".join(lines[:5])
        
        return cleaned.strip()

    def _message_sets_goal(self, message: str, intent: str) -> bool:
        text = message.strip()
        if not text:
            return False
        if intent == "question":
            return True
        if len(text.split()) < 3:
            return False
        if re.search(r"\b(learn|study|topic|about|help with|need help)\b", text, re.IGNORECASE):
            return True
        return len(text.split()) >= 4

    def _update_mastery_score(self, mastery_score: int, nlp_context: Dict, intent: str) -> int:
        updated = mastery_score
        if intent == "confusion" or nlp_context.get("is_frustrated"):
            updated -= 1
        elif intent == "answer":
            if nlp_context.get("is_short_response"):
                updated += 0
            else:
                updated += 1

        updated = max(0, min(4, updated))
        return updated

    def _ensure_mermaid_fences(self, text: str) -> str:
        if "```mermaid" in text:
            if not re.search(r"```mermaid[\s\S]*?```", text):
                return f"{text.rstrip()}\n```"
            return text

        lines = text.splitlines()
        mermaid_index = None
        for i, line in enumerate(lines):
            if line.strip().lower() == "mermaid":
                mermaid_index = i
                break

        if mermaid_index is None:
            return text

        lines[mermaid_index] = "```mermaid"
        if not any(line.strip() == "```" for line in lines[mermaid_index + 1:]):
            lines.append("```")
        return "\n".join(lines)
    
    def _count_recent_questions(self, session_id: str) -> int:
        return self.memory.get_question_count(session_id)
    
    def get_hint(
        self,
        session_id: str,
        context: str,
        grade: int,
        subject: str
    ) -> str:
        try:
            history = self.memory.get_history(session_id, limit=5)
            
            prompt = get_hint_prompt(context, grade, subject)
            
            if history:
                recent_context = "\n".join([
                    f"{'Student' if m['role'] == 'student' else 'Tutor'}: {m['content']}"
                    for m in history[-3:]
                ])
                prompt = f"Recent conversation:\n{recent_context}\n\n{prompt}"
            
            result = self.llm.generate(
                prompt=prompt,
                max_tokens=150,
                temperature=0.6
            )
            
            return result.strip()
            
        except Exception as e:
            logger.error(f"Error generating hint: {e}")
            return "Think about what we discussed earlier and try breaking the problem into smaller steps! 💡"
    
    def get_session_summary(
        self,
        session_id: str,
        grade: int,
        subject: str
    ) -> str:
       
        try:
            history = self.memory.get_full_history(session_id)
            
            if not history:
                return "Great job taking time to learn today! Keep up the curiosity! 🌟"
            
            prompt = get_summary_prompt(history, grade, subject)

            result = self.llm.generate(
                prompt=prompt,
                max_tokens=200,
                temperature=0.7
            )
            
            return result.strip()
            
        except Exception as e:
            logger.error(f"Error generating summary: {e}")
            return "Great session! You worked hard today and that's what matters most. Keep learning! 🌟"
    
    def process_message(
        self,
        session_id: str,
        message: str
    ) -> Dict:

        session = self.memory.get_session(session_id)
        if not session:
            raise ValueError(f"Session {session_id} not found or expired")
        
        grade = session['grade']
        subject = session['subject']
        topic = session.get('topic')
        

        self.memory.save_message(session_id, "student", message)
        
        response = self.get_tutor_response(
            session_id, message, grade, subject, topic
        )
        

        self.memory.save_message(session_id, "tutor", response)
        
        return {
            "response": response,
            "session_id": session_id,
            "timestamp": datetime.utcnow(),
            "hint_available": True
        }


_agent_instance = None


def get_agent() -> TutorAgent:
    global _agent_instance
    if _agent_instance is None:
        _agent_instance = TutorAgent()
    return _agent_instance


def check_llm_available() -> Dict[str, bool]:
    try:
        llm = get_llm_manager()
        return llm.check_availability()
    except Exception as e:
        logger.error(f"LLM availability check failed: {e}")
        return {}
