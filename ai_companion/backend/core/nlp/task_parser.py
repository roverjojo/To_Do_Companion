import os
import re
import json
from pathlib import Path
import anthropic
from api.models import KeywordWeights
from core.llm.prompts import TASK_CLASSIFIER_PROMPT
from django.conf import settings

# Load JSON fallback
BASE_DIR = Path(__file__).resolve().parent
with open(os.path.join(BASE_DIR, 'keywords.json'), 'r', encoding='utf-8') as f:
    JSON_KEYWORDS = json.load(f)

def _normalize_and_tokenize(text: str) -> list:
    text = text.lower()
    text = re.sub(r'[^\w\s]', '', text)
    tokens = re.split(r'\b(?:and|then|aur phir|aur|phir)\b', text)
    return [t.strip() for t in tokens if t.strip()]

def _db_match(token: str, user_id=None):
    if user_id:
        kw = KeywordWeights.objects.filter(user_id=user_id, keyword__iexact=token).first()
        if kw: return kw
    kw_global = KeywordWeights.objects.filter(user__isnull=True, keyword__iexact=token).first()
    return kw_global

def _json_match(token: str):
    for category, data in JSON_KEYWORDS.items():
        if any(token == kw or kw in token.split() for kw in data["keywords"]):
            # Capitalize to match model choices format and provide neat titles
            return {
                "title": token.title(),
                "category": category,
                "estimated_time": data["default_time"]
            }
    return None

def _llm_fallback(token: str, user_patterns: dict = None):
    client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
    
    prompt = TASK_CLASSIFIER_PROMPT
    if user_patterns:
        prompt += f"\nUser Patterns: {json.dumps(user_patterns)}\nPlease factor in their average delays."
        
    try:
        response = client.messages.create(
            model="claude-3-haiku-20240307",
            max_tokens=100,
            system=prompt,
            messages=[{"role": "user", "content": token}]
        )
        content = response.content[0].text.strip()
        if content == "null" or "null" in content.lower() and len(content) < 10:
            return None
        return json.loads(content)
    except Exception:
        # Failsafe if API is down or JSON parsing fails
        return {
            "title": token.title(),
            "category": "personal",
            "estimated_time": 30
        }

def parse(text: str, user_id=None, user_patterns=None) -> list:
    tokens = _normalize_and_tokenize(text)
    raw_tasks = []
    
    for token in tokens:
        # Step 2: DB match
        db_res = _db_match(token, user_id)
        if db_res:
            raw_tasks.append({
                "title": db_res.keyword.title(),
                "category": db_res.category,
                "estimated_time": db_res.estimated_time
            })
            continue
            
        # Step 3: JSON match
        json_res = _json_match(token)
        if json_res:
             raw_tasks.append(json_res)
             continue
             
        # Step 4: LLM match
        llm_res = _llm_fallback(token, user_patterns)
        if llm_res:
             raw_tasks.append(llm_res)

    # Step 5: Deduplicate and preserve order
    seen_titles = set()
    final_tasks = []
    for task in raw_tasks:
        title_norm = task["title"].lower()
        if title_norm not in seen_titles:
            seen_titles.add(title_norm)
            final_tasks.append(task)
            
    return final_tasks
