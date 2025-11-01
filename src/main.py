"""
ease-proto-groq: Multi-agent pipeline orchestration

This module coordinates the prospect discovery workflow:
1. Retrieves company context from FAISS index.
2. Generates ideal prospect profile using Profiler Agent.
3. Searches web for companies using profile keywords.
4. Scrapes and analyzes each candidate website with Analysis Agent.
5. Deduplicates results by normalized URL and company name.
6. Returns up to 10 qualified prospects.
"""

import json
import requests
from bs4 import BeautifulSoup
from ddgs import DDGS
from .agents import profiler_agent, analysis_agent
from .vector_store import load_vector_store, get_embeddings_model
from agno.models.message import Message
import os

def parse_agent_json(run_output):
    """
    Extract and parse JSON text from an Agent RunOutput safely.

    Tries several fallback strategies:
    - Examines common response attributes (content, output_text, text)
    - Strips code fences (``` or ```json)
    - Extracts the first JSON object/array using a regex
    - If parsing fails, raises a ValueError with a short preview of the raw response
    """
    import re

    def _candidates(obj):
        # yield possible string representations from the run_output
        if obj is None:
            return
        if isinstance(obj, str):
            yield obj
            return
        # common attribute names used by agent run outputs
        for attr in ("content", "output_text", "text", "result", "response"):
            val = getattr(obj, attr, None)
            if val:
                yield str(val)
        # fallback to str(obj)
        yield str(obj)

    def _strip_fences(s: str) -> str:
        s = s.strip()
        if s.startswith("```"):
            # get between the first and last code fence
            # handle ```json and ```
            if "```json" in s:
                parts = s.split("```json", 1)[1]
            else:
                parts = s.split("```", 1)[1]
            # remove trailing fences if present
            if "```" in parts:
                parts = parts.rsplit("```", 1)[0]
            return parts.strip("` \n")
        return s

    def _try_parse(s: str):
        s = _strip_fences(s)
        if not s:
            return None
        # direct attempt
        try:
            return json.loads(s)
        except Exception:
            pass
        # attempt to extract first JSON object/array
        m = re.search(r"(\{.*\}|\[.*\])", s, re.S)
        if m:
            candidate = m.group(1)
            try:
                return json.loads(candidate)
            except Exception:
                # fall through
                pass
        return None

    for cand in _candidates(run_output):
        parsed = _try_parse(cand)
        if parsed is not None:
            return parsed

    # If we get here, parsing failed — provide helpful debug context
    preview = None
    for cand in _candidates(run_output):
        if cand and cand.strip():
            preview = cand.strip()[:1000]
            break
    raise ValueError(f"Could not parse JSON from agent response. Response preview: {preview!r}")

def responsible_scrape(url: str) -> str:
    """
    Scrapes and truncates website text for analysis.
    Returns up to 4000 characters of visible text.
    """
    try:
        headers = {'User-Agent': 'Mozilla/5.0'}
        response = requests.get(url, timeout=10, headers=headers)
        response.raise_for_status()
        soup = BeautifulSoup(response.content, 'html.parser')
        return soup.get_text(separator='\n', strip=True)[:4000]
    except Exception as e:
        print(f"Error scraping {url}: {e}")
        return ""

def run_discovery_pipeline(prospect_type: str, db_retriever):
    """
    Orchestrates the multi-agent prospect discovery workflow.

    Steps:
    1. Retrieve company context from FAISS index.
    2. Generate ideal prospect profile using Profiler Agent.
    3. Search web for companies using profile keywords.
    4. Scrape and analyze each candidate website with Analysis Agent.
    5. Deduplicate results by normalized URL and company name.
    6. Return up to 10 qualified prospects.
    """
    
    # Step 1: Retrieve company context from FAISS index
    print(f"Step 1: Accessing knowledge base for ideal '{prospect_type}' profile...")
    if prospect_type.lower() == "customer":
        rag_query = "Detailed overview of our company, our main products, and our ideal customer profile"
    else:
        rag_query = "Detailed overview of our company and our ideal technology or channel partner profile"
    
    context_docs = db_retriever.invoke(rag_query)
    company_context = "\n".join([doc.page_content for doc in context_docs])

    # Step 2: Generate ideal prospect profile using Profiler Agent
    print("Step 2: Profiler Agent is creating the ideal profile...")
    profiler_input = {
        "company_context": company_context,
        "prospect_type": prospect_type
        }
    # Agent.run expects Messages (or strings). When passing dicts directly
    # agno attempts to coerce to a Message and requires a 'role' field.
    # Wrap the payload in a Message with role='user' to avoid validation errors.
    profiler_message = Message(role="user", content=json.dumps(profiler_input))
    profile_response = profiler_agent.run(profiler_message)
    profile_json = parse_agent_json(profile_response)
    #profile_json = json.loads(profile_response.output_text.strip())
    print(f"Profile generated: {profile_json['value_proposition']}")

    search_queries = profile_json.get("search_keywords", [])
    # Step 3: Search web for companies using profile keywords
    print(f"\nStep 3: Discovering companies using queries: {search_queries}")
    
    discovered_urls = set()
    with DDGS() as ddgs:
        for query in search_queries:
            results = [r for r in ddgs.text(query, max_results=5)]
            for r in results:
                discovered_urls.add(r['href'])
    
    filtered_urls = []
    bad_keywords = ['/blog/', '/news/', '/article/', 'list', 'directory', 'top-']
    for url in discovered_urls:
        if not any(keyword in url for keyword in bad_keywords):
            filtered_urls.append(url)
    
    # Filter out irrelevant URLs
    print(f"Found {len(discovered_urls)} URLs, {len(filtered_urls)} remain after filtering.")

    # Step 4: Scrape and analyze each candidate website with Analysis Agent
    print("\nStep 4: AnalysisAgent is qualifying prospects...")
    # Collect and deduplicate results
    final_results = []
    all_candidates = []
    for i, url in enumerate(list(filtered_urls)):
        if len(final_results) >= 10:
            break
        print(f"  -> Analyzing ({i+1}/{len(filtered_urls)}): {url}")
        content = responsible_scrape(url)
        if content:
            #company_name = url.split('//')[-1].split('/')[0].replace('www.', '').split('.')[0]
            
            try:
                analysis_input = {
                    "prospect_type": prospect_type,
                    "profile_json": json.dumps(profile_json, indent=2),
                    "website_content": content
                }
                analysis_message = Message(role="user", content=json.dumps(analysis_input))
                analysis_response = analysis_agent.run(analysis_message)
                analysis_json = parse_agent_json(analysis_response)
                #analysis_json = json.loads(analysis_response)
                analysis_json["website_url"] = url

                company_entry = {
                    "Company Name": analysis_json.get("company_name"),
                    "Website URL": analysis_json.get("website_url"),
                    "Locations": analysis_json.get("locations"),
                    "Estimated Size": analysis_json.get("estimated_size"),
                    "Rationale": analysis_json.get("rationale"),
                    "is_match": analysis_json.get("is_match", False)
                }
                all_candidates.append(company_entry)
                
                if analysis_json.get("is_match"):
                    # normalize URL and company name for deduplication
                    def _normalize_url(u: str) -> str:
                        if not u:
                            return ""
                        u = u.lower().strip()
                        # remove common tracking params and fragments
                        if '?' in u:
                            u = u.split('?', 1)[0]
                        u = u.rstrip('/')
                        if u.startswith('http://'):
                            u = u[len('http://'):]
                        if u.startswith('https://'):
                            u = u[len('https://'):]
                        if u.startswith('www.'):
                            u = u[len('www.'):]
                        return u

                    def _normalize_name(n: str) -> str:
                        if not n:
                            return ""
                        import re
                        n = n.lower()
                        # remove punctuation and common suffixes
                        n = re.sub(r"[^a-z0-9 ]", "", n)
                        n = n.replace('incorporated', '').replace('inc', '').replace('llc', '').replace('ltd', '')
                        return ' '.join(n.split())

                    company_name = analysis_json.get("company_name") or ""
                    website_url = analysis_json.get("website_url") or url
                    url_key = _normalize_url(website_url)
                    name_key = _normalize_name(company_name)

                    # check if this company already in results
                    duplicate = False
                    for existing in final_results:
                        ex_url = _normalize_url(existing.get('Website URL') or "")
                        ex_name = _normalize_name(existing.get('Company Name') or "")
                        if (url_key and ex_url == url_key) or (name_key and ex_name == name_key):
                            duplicate = True
                            break

                    if not duplicate:
                        final_results.append({
                            "Company Name": analysis_json.get("company_name"),
                            "Website URL": analysis_json.get("website_url"),
                            "Locations": analysis_json.get("locations"),
                            "Estimated Size": analysis_json.get("estimated_size"),
                            "Rationale": analysis_json.get("rationale"),
                        })
                        print(f"    ✅ Match found: {analysis_json.get('company_name')}")
                    else:
                        print(f"    ⚠️ Duplicate company skipped: {company_name} / {website_url}")
            except (json.JSONDecodeError, KeyError) as e:
                print(f"    ❌ Failed to parse or analyze {url}: {e}")
                
    # Return up to 10 qualified, deduplicated prospects
    return final_results, all_candidates