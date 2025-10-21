import json
import requests
from bs4 import BeautifulSoup
from ddgs import DDGS
from .agents import profiler_agent, analysis_agent
from .vector_store import load_vector_store, get_embeddings_model
import os

def parse_agent_json(run_output):
    """Extract and parse JSON text from Agent RunOutput safely."""
    text = str(run_output.content).strip()
    if text.startswith("```"):
        text = text.split("```json")[-1] if "```json" in text else text.split("```")[-1]
        text = text.strip("` \n")
    return json.loads(text)

def responsible_scrape(url: str) -> str:
    """A simple scraper to get text content from a URL."""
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
    """Orchestrates the entire agentic workflow."""
    
    print("Step 1: Querying vector store for company context...")
    context_docs = db_retriever.invoke(
        f"Provide a detailed overview of our company, our main products, and our ideal customer."
    )
    company_context = "\n".join([doc.page_content for doc in context_docs])

    print("Step 2: ProfilerAgent is creating the ideal profile...")
    profiler_input = {
        "company_context": company_context,
        "prospect_type": prospect_type
        }
    profile_response = profiler_agent.run(profiler_input)
    profile_json = parse_agent_json(profile_response)
    #profile_json = json.loads(profile_response.output_text.strip())
    print(f"Profile generated: {profile_json['value_proposition']}")

    search_queries = profile_json.get("search_keywords", [])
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
    
    print(f"Found {len(discovered_urls)} URLs, {len(filtered_urls)} remain after filtering.")

    print("\nStep 4: AnalysisAgent is qualifying prospects...")
    final_results = []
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
                analysis_response = analysis_agent.run(analysis_input)
                analysis_json = parse_agent_json(analysis_response)
                #analysis_json = json.loads(analysis_response)
                analysis_json["website_url"] = url
                
                if analysis_json.get("is_match"):
                    final_results.append({
                        "Company Name": analysis_json.get("company_name"),
                        "Website URL": analysis_json.get("website_url"),
                        "Locations": analysis_json.get("locations"),
                        "Estimated Size": analysis_json.get("estimated_size"),
                        "Rationale": analysis_json.get("rationale"),
                    })
                    print(f"    ✅ Match found: {analysis_json.get('company_name')}")
            except (json.JSONDecodeError, KeyError) as e:
                print(f"    ❌ Failed to parse or analyze {url}: {e}")
                
    return final_results