"""
evolution.py: Evolution agent for updating prompts based on LLM judge feedback.

This agent takes the feedback.json produced by the judge (llm_accepted, llm_reasoning, etc.)
and updates the Profiler and Analysis prompts in prompts.json to improve future prospect discovery.
"""

from agno.agent import Agent
from groq import Groq
import json
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

PROMPTS_PATH = Path("src/prompts.json")
FEEDBACK_PATH = Path("src/feedback.json")  # LLM judge feedback

llm = Groq()  # Use Groq LLM

def load_prompts():
    if PROMPTS_PATH.exists():
        try:
            with open(PROMPTS_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except json.JSONDecodeError:
            print(f"Warning: {PROMPTS_PATH} is invalid JSON. Using empty prompts.")
    return {}

def save_prompts(prompts):
    with open(PROMPTS_PATH, "w", encoding="utf-8") as f:
        json.dump(prompts, f, indent=2)
    print(f"Prompts updated in {PROMPTS_PATH}")

def load_feedback():
    if FEEDBACK_PATH.exists():
        try:
            with open(FEEDBACK_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except json.JSONDecodeError:
            print(f"Warning: {FEEDBACK_PATH} is invalid JSON. Skipping evolution.")
    return []

def evolve_prompts():
    prompts = load_prompts()
    feedback = load_feedback()

    if not feedback or "items" not in feedback or len(feedback["items"]) == 0:
        print("No judge feedback found. Skipping evolution.")
        return

    # Construct feedback summary for LLM
    feedback_summary = "\n".join([
        f"- URL: {f.get('website_url')} | Accepted: {f.get('llm_accepted')} | Reason: {f.get('llm_reasoning')}"
        for f in feedback["items"]
    ])
    old_prompts = prompts.copy()
    # Prompt the LLM to rewrite the Profiler and Analysis prompts
    evolution_prompt = f"""
You are an expert prompt engineer optimizing two interlinked AI agents: Profiler and Analysis.

The system evaluates both **potential partners** and **potential customers**. 
Your goal is to evolve the prompts so they perform well across both types — 
without biasing toward one group or ignoring the other.

Given the following judge feedback from previous prospect discovery runs:

{feedback_summary}

Here are the current prompts:
prompts = {old_prompts}

Your task:
1. Improve the Profiler Agent prompt so it can effectively generate Ideal Profiles for both partners and customers.
2. Improve the Analysis Agent prompt so it can fairly and accurately accept/reject both partners and customers.
3. Preserve generalization — do not specialize toward only one category (e.g., only customers or only partners).
4. Keep instructions clear, concise, and JSON schema–compatible.

Output a JSON object with keys:
- "PROFILER_PROMPT": "<updated prompt>"
- "ANALYSIS_PROMPT": "<updated prompt>"
"""
    response = llm.chat.completions.create(
        model="meta-llama/llama-4-scout-17b-16e-instruct",
        messages=[{"role": "user", "content": evolution_prompt}],
        response_format={
            "type": "json_schema",
            "json_schema": {
                "name": "evolved_prompts",
                "schema": {
                    "type": "object",
                    "properties": {
                        "PROFILER_PROMPT": {"type": "string"},
                        "ANALYSIS_PROMPT": {"type": "string"}
                    },
                    "required": ["PROFILER_PROMPT", "ANALYSIS_PROMPT"],
                    "additionalProperties": False
                }
            }
        }
    )

    try:
        updated_prompts = json.loads(response.choices[0].message.content)
        new_prompts = prompts.copy()
        new_prompts.update(updated_prompts)
        save_prompts(new_prompts)
        print(old_prompts)
        print(updated_prompts)
        return old_prompts, updated_prompts
    except Exception as e:
        print(f"Failed to parse evolved prompts from LLM: {e}")
        return old_prompts, old_prompts

if __name__ == "__main__":
    evolve_prompts()