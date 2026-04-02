import anthropic
import json
from django.conf import settings
from .prompts import COMPANION_SYSTEM_PROMPT, REVIEW_INSIGHT_PROMPT, RAG_PLANNING_PROMPT

def generate_review_insight(user_id, review_data):
    client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
    try:
        data_str = json.dumps(review_data)
        prompt = REVIEW_INSIGHT_PROMPT.replace("{review_data}", data_str)
        response = client.messages.create(
            model="claude-3-haiku-20240307",
            max_tokens=200,
            messages=[{"role": "user", "content": prompt}]
        )
        return response.content[0].text.strip()
    except Exception:
        return "You did great today, keep it up!"

def chat_companion(user_id, message, intent="free"):
    client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
    
    try:
        from core.rag.retriever import retrieve_relevant_patterns
        patterns = retrieve_relevant_patterns(user_id, message, top_k=3)
    except ImportError:
        patterns = ""
        
    sys_prompt = COMPANION_SYSTEM_PROMPT
    if intent == "planning":
        sys_prompt = RAG_PLANNING_PROMPT.replace("{rag_context}", patterns)
    elif intent == "override":
        sys_prompt += "\nThe user wants to lighten their schedule. Suggest specifically what they can skip."
        
    try:
        response = client.messages.create(
            model="claude-3-haiku-20240307",
            max_tokens=300,
            system=sys_prompt,
            messages=[{"role": "user", "content": message}]
        )
        return response.content[0].text.strip()
    except Exception:
        return "Main abhi thoda thak gaya hoon, please try later!"
