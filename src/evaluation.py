from groq import Groq
import os
import re
import json
from dotenv import load_dotenv
load_dotenv()




#     return response.choices[0].message.content

def judge_output(results, goal_type, db_retriever):
    # client = Groq()

    # # Updated: iterate over each company for individual judgment
    # judged_results = []
    # for company in results:
    #     company_text = f"{company['Company Name']} - {company.get('rationale', '')}"
    #     # Retrieve company context
    #     company_context_docs = db_retriever.invoke(f"{goal_type} prospecting criteria")
    #     company_context = " ".join([doc.page_content for doc in company_context_docs])

    #     prompt = f"""
    #     You are an expert AI business analyst judging the quality of {goal_type} companies.

    #     Your company's context (FAISS retrieval summary):
    #     {company_context}

    #     Evaluate each company in the following list:
    #     {company_text}

    #     For each company, return a JSON object with:
    #     - company_name
    #     - website_url
    #     - llm_score (0.0–1.0, alignment with company goals)
    #     - llm_accepted (true if a good fit, false otherwise)
    #     - llm_reasoning (brief rationale for your decision)

    #     Include all companies in the output, even those that are a poor fit.
    #     Return the final output as a JSON array, one object per company.
    #     """

    #     response = client.chat.completions.create(
    #         model="meta-llama/llama-4-scout-17b-16e-instruct",
    #         messages=[{"role": "user", "content": prompt}],
    #         response_format={
    #             "type": "json_schema",
    #             "json_schema": {
    #                 "name": "single_company_evaluation",
    #                 "schema": {
    #                     "type": "object",
    #                     "properties": {
    #                         "score": {"type": "number", "minimum": 0.0, "maximum": 1.0},
    #                         "accepted": {"type": "boolean"},
    #                         "reasoning": {"type": "string"}
    #                     },
    #                     "required": ["score", "accepted", "reasoning"],
    #                     "additionalProperties": False
    #                 }
    #             }
    #         }
    #     )
    #     llm_content = json.loads(response.choices[0].message.content)
    #     judged_results.append({
    #         "company_name": company["Company Name"],
    #         "website_url": company.get("Website URL"),
    #         "llm_score": llm_content["score"],
    #         "llm_accepted": llm_content["accepted"],
    #         "llm_reasoning": llm_content["reasoning"]
    #     })

    # return judged_results


    client = Groq()

    # Retrieve company context from FAISS
    company_context_docs = db_retriever.invoke(f"{goal_type} prospecting criteria")
    company_context = " ".join([doc.page_content for doc in company_context_docs])

    # Construct candidate info text
    # companies_text = "\n".join([
    #     f"{r.get('Company Name', 'Unknown')} - {r.get('Website URL', '')}\nDescription: {r.get('Rationale', '')}"
    #     for r in results
    # ])
    companies_text = "\n".join([
        f"{r.get('Company Name', 'Unknown')} - {r.get('Website URL', '')}\n"
        f"Description/Rationale: {r.get('Rationale', '')}\n"
        f"Agent decision: {'ACCEPTED' if r.get('is_match') else 'REJECTED'}"
        for r in results
    ])

    # Prompt the LLM to judge each company individually
    prompt = f"""
You are an expert AI business analyst. For each company below, the analysis agent has made a decision to accept or reject it as a {goal_type} prospect.

Your company's context (FAISS retrieval summary):
{company_context}

Candidate list with agent decisions:
{companies_text}

For each company, evaluate whether the analysis agent's decision is correct in light of the company context.
Return a JSON array of objects with the following fields:
- company_name
- website_url
- agent_decision (ACCEPTED/REJECTED)
- llm_score (0.0–1.0 confidence in your assessment)
- llm_agrees (true if LLM agrees with agent decision, false otherwise)
- llm_reasoning (brief explanation for agreement/disagreement)
Include all companies in the output.
"""

    response = client.chat.completions.create(
        model="meta-llama/llama-4-scout-17b-16e-instruct",
        messages=[{"role": "user", "content": prompt}],
        response_format={
            "type": "json_schema",
            "json_schema": {
                "name": "agent_decision_evaluation",
                "schema": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "company_name": {"type": "string"},
                            "website_url": {"type": "string"},
                            "agent_decision": {"type": "string"},
                            "llm_score": {"type": "number", "minimum": 0.0, "maximum": 1.0},
                            "llm_agrees": {"type": "boolean"},
                            "llm_reasoning": {"type": "string"}
                        },
                        "required": ["company_name", "website_url", "agent_decision", "llm_score", "llm_agrees", "llm_reasoning"]
                    }
                }
            }
        }
    )

    # Parse LLM response JSON
    try:
        return json.loads(response.choices[0].message.content)
    except Exception:
        return [{
            "company_name": r.get("Company Name", ""),
            "website_url": r.get("Website URL", ""),
            "agent_decision": "ACCEPTED" if r.get("is_match") else "REJECTED",
            "llm_score": 0.0,
            "llm_agrees": False,
            "llm_reasoning": "Failed to parse LLM response"
        } for r in results]
