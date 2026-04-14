"""
Freelance job scorer — uses Groq Llama 3.3 70B (free, primary) with Groq Llama 3.1 8B fallback.
"""

import os
import json

RELEVANT_KEYWORDS = [
    # Core Azure Integration — must be present
    "logic apps", "azure functions", "service bus", "azure integration",
    "api management", "apim", "event grid", "event hub", "durable functions",
    # Azure identity / graph
    "microsoft graph", "graph api", "entra", "azure ad",
    "managed identity", "managed identities",
    # Exchange / mail
    "exchange online", "spf", "dkim", "dmarc",
    # BizTalk migration
    "biztalk",
    # M365 admin (specific, not generic "microsoft")
    "microsoft 365 admin", "m365 admin", "office 365 admin",
    "power automate",
]

import re as _re

# Parse hourly rate from HN post text — returns float or None
_RATE_PATTERN = _re.compile(
    r'\$\s*(\d+(?:\.\d+)?)\s*(?:[-–]\s*\$?\s*(\d+(?:\.\d+)?))?\s*(?:/\s*h(?:ou?r?)?|per\s+h(?:ou?r?)?)',
    _re.IGNORECASE
)

def _below_min_rate(text, min_rate=20):
    """
    Return True if an explicit hourly rate is mentioned AND it's below min_rate.
    If no hourly rate is mentioned (fixed price), return False (allow it).
    """
    matches = _RATE_PATTERN.findall(text)
    for low, high in matches:
        rate = float(high) if high else float(low)
        if rate < min_rate:
            return True
    return False

DEVELOPER_PROFILE = """
Microsoft 365 & Azure Integration Specialist with these skills:
- Microsoft 365 administration and troubleshooting
- Azure Logic Apps (Standard & Consumption), Service Bus, Azure Functions
- Microsoft Graph API — custom automation, governance, reporting
- Entra ID (Azure AD), App Registrations, Managed Identities
- Exchange Online — connectors, mail flow, tenant management
- Email deliverability — SPF, DKIM, DMARC expert
- BizTalk to Logic Apps migrations
- Cloud migrations, Azure integration
- Minimum budget: $100 per project
"""

def keyword_filter(jobs):
    passed = []
    rejected_kw = 0
    rejected_rate = 0

    for job in jobs:
        text = (job["title"] + " " + job["description"]).lower()
        full_text = job["title"] + " " + job["description"]

        # Stage 1: must match at least one core skill keyword
        if not any(kw in text for kw in RELEVANT_KEYWORDS):
            rejected_kw += 1
            continue

        # Stage 2: if hourly rate is mentioned, must be >= $20/hr
        if _below_min_rate(full_text):
            rejected_rate += 1
            continue

        passed.append(job)

    print(f"[Filter] {len(passed)} / {len(jobs)} passed "
          f"(rejected {rejected_kw} off-skill, {rejected_rate} below $20/hr)")
    return passed

def _build_prompt(simplified):
    return f"""You are a freelance job matcher. Evaluate these opportunities for the following specialist:

{DEVELOPER_PROFILE}

For each job, respond with a JSON array. Each item must have:
- "id": the job id
- "score": 0-100 (how well it matches the profile; 0 = irrelevant, 100 = perfect match)
- "reason": one short sentence explaining the score

Only respond with the JSON array, no other text.

Jobs:
{json.dumps(simplified, ensure_ascii=False)}"""

def _score_with_groq(jobs, model="llama-3.3-70b-versatile"):
    from groq import Groq

    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise ValueError("GROQ_API_KEY not set")

    client = Groq(api_key=api_key)
    results = []
    for i in range(0, len(jobs), 10):
        batch = jobs[i:i+10]
        simplified = [
            {"id": j["id"], "title": j["title"], "description": j["description"][:800]}
            for j in batch
        ]
        try:
            response = client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": _build_prompt(simplified)}],
                max_tokens=1000,
            )
            text = response.choices[0].message.content.strip()
            if text.startswith("```"):
                text = text.split("```")[1]
                if text.startswith("json"):
                    text = text[4:]
            scored = json.loads(text)
            print(f"[Groq:{model}] Scored {len(scored)} jobs")
            results.extend(scored)
        except Exception as e:
            print(f"[Groq:{model}] Batch error: {e}")
    return results

def _score_with_gemini(jobs):
    import google.generativeai as genai

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY not set")

    genai.configure(api_key=api_key)
    model = genai.GenerativeModel("gemini-2.0-flash")
    results = []

    for i in range(0, len(jobs), 10):
        batch = jobs[i:i+10]
        simplified = [
            {"id": j["id"], "title": j["title"], "description": j["description"][:800]}
            for j in batch
        ]
        try:
            response = model.generate_content(_build_prompt(simplified))
            text = response.text.strip()
            if text.startswith("```"):
                text = text.split("```")[1]
                if text.startswith("json"):
                    text = text[4:]
            scored = json.loads(text)
            print(f"[Gemini 2.0 Flash Lite] Scored {len(scored)} jobs")
            results.extend(scored)
        except Exception as e:
            print(f"[Gemini] Batch error: {e}")

    return results

def score_jobs(jobs):
    """
    Fallback chain (all free):
    1. Groq Llama 3.3 70B      — primary   (100K tokens/day)
    2. Gemini 2.0 Flash Lite   — fallback  (free tier)
    3. Groq Llama 3.1 8B       — emergency (14,400 req/day)
    """
    if not jobs:
        return []

    try:
        results = _score_with_groq(jobs, model="llama-3.3-70b-versatile")
        if results:
            return results
        print("[Scorer] Groq 3.3 70B returned empty, trying Gemini...")
    except Exception as e:
        print(f"[Scorer] Groq 3.3 70B failed: {e}. Trying Gemini...")

    try:
        results = _score_with_gemini(jobs)
        if results:
            return results
        print("[Scorer] Gemini returned empty, trying Groq 3.1 8B...")
    except Exception as e:
        print(f"[Scorer] Gemini failed: {e}. Trying Groq 3.1 8B...")

    try:
        return _score_with_groq(jobs, model="llama-3.1-8b-instant")
    except Exception as e:
        print(f"[Scorer] All providers failed: {e}")
        return []
