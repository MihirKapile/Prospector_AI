from groq import Groq
import os
import re
import json
from dotenv import load_dotenv
load_dotenv()


# def judge_output(results, goal_type, db_retriever):
#     client = Groq()
#     companies_text = "\n".join([r["Company Name"] + " - " + r.get("description", "") for r in results])

#     company_context_docs = db_retriever.invoke(f"{goal_type} prospecting criteria")
#     company_context = " ".join([doc.page_content for doc in company_context_docs])

#     prompt = f"""
#     You are an expert AI business analyst judging the quality of AI-discovered {goal_type} companies.

#     Your company's context (FAISS retrieval summary):
#     {company_context}

#     Candidate list:
#     {companies_text}

#     Evaluate this list in light of the company’s goals and context. 
#     Return a JSON object with:
#     - score (0.0–1.0): overall alignment with company’s strategy
#     - strengths: list of key positives in this prospect list
#     - weaknesses: list of gaps, mismatches, or irrelevancies
#     - suggested_improvement: 1–2 lines on how discovery could be improved
#     """

#     # response = client.chat.completions.create(
#     #     model="meta-llama/llama-4-scout-17b-16e-instruct",
#     #     messages=[
#     #         {"role": "user", "content": prompt}
#     #     ],
#     #     schema={
#     #         "type": "object",
#     #         "properties": {
#     #             "score": {
#     #                 "type": "number",
#     #                 "minimum": 0.0,
#     #                 "maximum": 1.0,
#     #                 "description": "Overall alignment with company’s strategy"
#     #             },
#     #             "strengths": {
#     #                 "type": "array",
#     #                 "items": {"type": "string"},
#     #                 "description": "Key positives in this prospect list"
#     #             },
#     #             "weaknesses": {
#     #                 "type": "array",
#     #                 "items": {"type": "string"},
#     #                 "description": "Gaps, mismatches, or irrelevancies in the prospect list"
#     #             },
#     #             "suggested_improvement": {
#     #                 "type": "string",
#     #                 "description": "1–2 lines on how discovery could be improved"
#     #             }
#     #         },
#     #         "required": ["score", "strengths", "weaknesses", "suggested_improvement"]
#     #     }
#     # )
#     response = client.chat.completions.create(
#         model="meta-llama/llama-4-scout-17b-16e-instruct",
#         messages=[{"role": "user", "content": prompt}],
#         response_format={
#             "type": "json_schema",
#             "json_schema": {
#                 "name": "prospect_evaluation",
#                 "schema": {
#                     "type": "object",
#                     "properties": {
#                         "score": {
#                             "type": "number",
#                             "minimum": 0.0,
#                             "maximum": 1.0,
#                             "description": "Overall alignment with company’s strategy"
#                         },
#                         "strengths": {
#                             "type": "array",
#                             "items": {"type": "string"},
#                             "description": "Key positives in this prospect list"
#                         },
#                         "weaknesses": {
#                             "type": "array",
#                             "items": {"type": "string"},
#                             "description": "Gaps, mismatches, or irrelevancies in the prospect list"
#                         },
#                         "suggested_improvement": {
#                             "type": "string",
#                             "description": "1–2 lines on how discovery could be improved"
#                         }
#                     },
#                     "required": ["score", "strengths", "weaknesses", "suggested_improvement"],
#                     "additionalProperties": False
#                 }
#             }
#         }
#     )




#     return response.choices[0].message.content

def judge_output(results, goal_type, db_retriever):
    client = Groq()

    # Updated: iterate over each company for individual judgment
    judged_results = []
    for company in results:
        company_text = f"{company['Company Name']} - {company.get('rationale', '')}"
        # Retrieve company context
        company_context_docs = db_retriever.invoke(f"{goal_type} prospecting criteria")
        company_context = " ".join([doc.page_content for doc in company_context_docs])

        prompt = f"""
        You are an expert AI business analyst judging the quality of a single AI-discovered {goal_type} company.

        Your company's context (FAISS retrieval summary):
        {company_context}

        Candidate company:
        {company_text}

        Evaluate this company in light of the company’s goals and context. 
        Return a JSON object with:
        - score (0.0–1.0): alignment with company’s strategy
        - accepted: true if this company is a good match, false otherwise
        - reasoning: 2–3 sentence explanation
        """

        response = client.chat.completions.create(
            model="meta-llama/llama-4-scout-17b-16e-instruct",
            messages=[{"role": "user", "content": prompt}],
            response_format={
                "type": "json_schema",
                "json_schema": {
                    "name": "single_company_evaluation",
                    "schema": {
                        "type": "object",
                        "properties": {
                            "score": {"type": "number", "minimum": 0.0, "maximum": 1.0},
                            "accepted": {"type": "boolean"},
                            "reasoning": {"type": "string"}
                        },
                        "required": ["score", "accepted", "reasoning"],
                        "additionalProperties": False
                    }
                }
            }
        )
        llm_content = json.loads(response.choices[0].message.content)
        judged_results.append({
            "company_name": company["Company Name"],
            "website_url": company.get("Website URL"),
            "llm_score": llm_content["score"],
            "llm_accepted": llm_content["accepted"],
            "llm_reasoning": llm_content["reasoning"]
        })

    return judged_results

