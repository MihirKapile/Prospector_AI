from agno.agent import Agent
from agno.models.groq import Groq
import os
from dotenv import load_dotenv
load_dotenv()

llm = Groq()

PROFILER_PROMPT = """
You are a world-class business strategist. Your task is to analyze the provided company information to create a structured profile for finding new {prospect_type}.

**Company Information & Context:**
---
{company_context}
---

Based ONLY on the information above, generate a structured "Ideal {prospect_type} Profile". The profile must be a JSON object with the following keys:
- "ideal_customer_profile": A detailed, 2-3 paragraph description of the perfect customer.
- "search_keywords": A list of 5-7 specific keywords or phrases that describe this ideal prospect (e.g., "fintech startups Series B", "e-commerce logistics platforms").
- "value_proposition": A single sentence explaining the core value the company offers to this prospect.

Output ONLY the raw JSON object and nothing else.
"""
profiler_agent = Agent(name="ProfilerAgent", model=llm, instructions=PROFILER_PROMPT)

ANALYSIS_PROMPT = """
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


analysis_agent = Agent(name="AnalysisAgent", model=llm, instructions=ANALYSIS_PROMPT)