"""
ease-proto-groq: Agent and prompt definitions

Defines:
- Profiler Agent: Generates a structured JSON profile for ideal customer or partner, enforcing schema and prospect-type differences.
- Analysis Agent: Qualifies companies by analyzing their website content against the ideal profile, returning a match decision and rationale.
Uses agno Agent and Groq LLM wrapper.
"""

import json
from agno.agent import Agent
from agno.models.groq import Groq
import os
from pathlib import Path
from dotenv import load_dotenv
load_dotenv()

llm = Groq(id="meta-llama/llama-4-scout-17b-16e-instruct")  # LLM used for both agents
PROMPTS_PATH = Path("src/prompts.json")

FALLBACK_PROFILER_PROMPT = """
You are a world-class business strategist. Your task is to analyze the provided company information and produce a single, structured JSON object describing the "Ideal {prospect_type} Profile" — tailored either for a "customer" or a "partner" depending on the provided {prospect_type} variable.

Guidelines (important):
- Use ONLY the information contained in the Company Information & Context block below.
- Output MUST be valid JSON (no surrounding markdown, commentary, or explanation).
- Keep fields concise where indicated, but include examples where it helps the downstream discovery agents.

Company Information & Context:
---
{company_context}
---

Schema requirements (produce exactly these keys):
- "prospect_type": string — echo the input prospect type exactly ("customer" or "partner").
- "industry": string — the industry or industries this prospect operates in (e.g., "SaaS - Fintech").
- "company_size": string — one of: "Startup (<50)", "Small (50-250)", "Medium (250-2000)", "Large (2000+)"). Use best guess from the context.
- "geography": string — primary regions or countries (e.g., "US, UK, EU" or "Global").
- "ideal_customer_profile": string — a 2-3 paragraph narrative describing the ideal customer/company for this product (for prospect_type=="customer") or ideal partner profile if prospect_type=="partner".
- "primary_user_persona": object — with keys:
		- "role": string (e.g., "Head of Growth", "VP of Supply Chain")
		- "responsibilities": string (short list or sentence)
		- "decision_criteria": string (what matters most when they buy / partner)
- "pain_points": array of strings — top 3-6 pain points this prospect faces that our product/partnership solves.
- "priority_features_or_offering": array of strings — 3-6 features/offering elements most important to this prospect.
- "value_proposition": string — one clear sentence describing the core value the company delivers to this prospect.
- "search_keywords": array of 3-5 short keywords or search phrases designed to find companies that match this profile online (phrases should be reasonable to use in web/engine queries).
- "lead_qualification_signals": array of strings — observable signals on a website or company page that strongly indicate a match (e.g., "mentions Series B", "has e-commerce integrations", "lists freight/shipping APIs").


Notes on differences between prospect types (MUST be followed):
- If `prospect_type` is "customer":
	- Emphasize buyer personas, buying triggers, product features, concrete use-cases, and ROI.
	- `search_keywords` should be market/buyer-focused (e.g., "fintech startups Series B", "ecommerce shipping API").
	- `lead_qualification_signals` should be buyer-oriented (e.g., "pricing page", "customer case studies", "Series B funding").

- If `prospect_type` is "partner":
	- Add and populate additional keys (see below):
		- "partnership_model": string — how a partner would work with us (e.g., "integration + revenue share", "referral reseller").
		- "integration_requirements": array of strings — technical/integration points the partner would need (e.g., "REST API", "OAuth2", "Shopify app").
		- "partner_benefits": array of strings — benefits the partner would receive (e.g., "recurring revenue share", "co-marketing").
	- Emphasize technical fit, integration surface, and business alignment.
	- `search_keywords` should be partnership-focused (e.g., "logistics integration partner", "Shopify app agency").
	- `lead_qualification_signals` should be partner-oriented (e.g., "lists integrations", "partner program", "offers developer API").

Example output (for formatting reference only — DO NOT output this example in the result):
{
	"prospect_type": "customer",
	"industry": "SaaS - Logistics",
	"company_size": "Small (50-250)",
	"geography": "US, Canada",
	"ideal_customer_profile": "Two short paragraphs describing ideal customer...",
	"primary_user_persona": {"role": "Head of Ops", "responsibilities": "manages logistics and vendor integrations", "decision_criteria": "cost reduction and reliability"},
	"pain_points": ["manual order reconciliation", "lack of real-time ETA"],
	"priority_features_or_offering": ["real-time tracking API", "automated reconciliation"],
	"value_proposition": "We reduce shipping costs and delivery times by integrating directly with carriers...",
	"search_keywords": ["logistics startup shipping API", "ecommerce shipping integrations"],
	"lead_qualification_signals": ["Integrations: Shopify", "Series B"]
}

Produce only the JSON object complying with the schema above.
"""

FALLBACK_ANALYSIS_PROMPT = """
You are a meticulous business analyst. Your goal is to determine if a company is a good potential {prospect_type} based on the Ideal Profile and the company's website content.

**Ideal {prospect_type} Profile:**
{profile_json}

**Company Website Content:**
---
{website_content}
---

Carefully analyze the website content to identify the primary company being described. 
**CRITICAL RULE: If you cannot confidently identify one single company from the text, or if the text is a list of multiple companies (like a blog post or directory), you MUST return a JSON object where "is_match" is false and "company_name" is null.**

Otherwise, return a single JSON object with the following fields:
- "company_name": string (The single, primary company's name identified from the text)
- "website_url": string (The company's website URL)
- "locations": string (List known locations or "Remote". If unknown, say "Not specified".)
- "estimated_size": string ("Small", "Medium", or "Large", based on clues like "careers" pages, number of offices, "enterprise" language, etc.)
- "rationale": string (A detailed 2-3 sentence explanation of EXACTLY why this company is a strong fit, referencing BOTH the ideal profile and specific text from the website content.)
- "is_match": boolean (true if it's a good match, false otherwise)

Output ONLY the raw JSON object and nothing else.
"""
# profiler_agent = Agent(name="ProfilerAgent", model=llm, instructions=PROFILER_PROMPT)  # Generates ideal profile


# analysis_agent = Agent(name="AnalysisAgent", model=llm, instructions=ANALYSIS_PROMPT)  # Qualifies companies

def load_prompts():
    prompts = {}
    if PROMPTS_PATH.exists():
        try:
            with open(PROMPTS_PATH, "r", encoding="utf-8") as f:
                prompts = json.load(f)
        except json.JSONDecodeError:
            print(f"Warning: {PROMPTS_PATH} is not valid JSON. Using fallback prompts.")
    else:
        print(f"Warning: {PROMPTS_PATH} not found. Using fallback prompts.")

    # Ensure fallback prompts are used if missing
    prompts.setdefault("PROFILER_PROMPT", FALLBACK_PROFILER_PROMPT)
    prompts.setdefault("ANALYSIS_PROMPT", FALLBACK_ANALYSIS_PROMPT)
    return prompts

prompts = load_prompts()

# Initialize agents using prompts from JSON or fallback
profiler_agent = Agent(
    name="ProfilerAgent",
    model=llm,
    instructions=prompts["PROFILER_PROMPT"]
)

analysis_agent = Agent(
    name="AnalysisAgent",
    model=llm,
    instructions=prompts["ANALYSIS_PROMPT"]
)