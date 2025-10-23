# AI Prospect Discovery Engine

This repository contains a prototype solution for an AI-powered **B2B discovery engine**. It leverages a **multi-agent AI system** and **Retrieval-Augmented Generation (RAG)** to discover and qualify potential business customers and partners based on a client's company documents.
This project was built for the **Ease Vertical AI, Inc.** take-home assignment.

---

## Core Features

* **Multi-Agent System:**
  Utilizes a ProfilerAgent to understand your business and an AnalysisAgent to qualify external prospects.

* **Retrieval-Augmented Generation (RAG):**
  Ingests company documents (`.docx`, `.pdf`, `.xlsx`) into a **FAISS vector database**, providing deep contextual grounding to the AI agents.

* **Differentiated Logic:**
  Distinct RAG queries and prompts for Customers vs. Partners to ensure tailored discovery criteria.

* **Real-Time Web Discovery:**
  Uses `duckduckgo-search` to find live company websites based on AI-generated keywords.

* **Intelligent Filtering & Analysis:**
  Scrapes and analyzes web content using AI to filter out irrelevant leads (blogs, lists, news).

* **Interactive UI:**
  A simple **Streamlit** interface for running the discovery pipeline.


---

## Technology Stack

| Category                  | Technology                    | Purpose                                               |
| ------------------------- | ----------------------------- | ----------------------------------------------------- |
| **AI & Machine Learning** | Groq            | High-speed, high-quality LLM for all agent reasoning  |
|                           | agno-py                       | AI agent framework for structuring prompts and models |
|                           | Hugging Face all-MiniLM-L6-v2 | Text embeddings                                       |
|                           | FAISS                         | Local high-speed vector search and storage            |
|                           | LangChain                     | Document chunking and vector store interfacing        |
| **Backend & Data**        | Python 3.10+                  | Core application language                             |
|                           | duckduckgo-search             | Real-time web search API                              |
|                           | BeautifulSoup4                | Web scraper for website analysis                      |
|                           | openpyxl, PyPDF2, python-docx | Document text extraction                              |
| **Frontend**              | Streamlit                     | Interactive web UI                                    |
| **Development**           | VS Code, Git, GitHub          | Development and version control                       |

---

## Installation & Setup

Follow these steps to run the application locally.

### 1. Clone the Repository

```bash
git clone https://github.com/MihirKapile/ease-proto-groq.git
cd ease-proto-groq
cd src
```

### 2. Create and Activate a Virtual Environment

```bash
# macOS / Linux
python3 -m venv venv
source venv/bin/activate

# Windows
python -m venv venv
.\venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Set Up Environment Variables

Create a `.env` file in the project root:

```
GROQ_API_KEY="gsk_YourSecretGroqApiKeyGoesHere"
```

You can obtain a free API key from the **Groq Console**.

### 5. Add Your Company’s Documents

Place your client’s documents (e.g., `product_spec.pdf`, `sales_deck.pptx`, `pricing.xlsx`) into the `/data/docs/` folder.

### 6. Build the Vector Index (Offline Indexing)

This is a **one-time setup step** that processes your documents and creates a FAISS vector database.

```bash
python extract_client_context.py
python vector_store.py
```

You’ll see progress logs as files are processed and indexed into `/data/faiss_index/`.

### 7. Run the Streamlit Application

```bash
cd ..
streamlit run app.py
```

Your default browser will open the app interface.

---

## How It Works: The Discovery Workflow

The logic is orchestrated by `src/main.py` and follows a two-stage architecture:

### **Stage 1: Offline Indexing**

1. **Process Documents:**
   `extract_client_context.py` reads all files from `/data/docs/`, extracts their text, and consolidates it into `data/client_context.txt`.

2. **Create Vector Store:**
   `vector_store.py` splits text into chunks, generates embeddings using Hugging Face, and stores vectors in a local FAISS index.

### **Stage 2: Online Discovery (`app.py`)**

1. **User Input:** Select "Customers" or "Partners" in the Streamlit UI.
2. **RAG Query:** Fetches relevant context from FAISS based on the user’s choice.
3. **Profile Generation:** ProfilerAgent creates a detailed JSON profile (with search keywords).
4. **Web Search:** Performs targeted searches using `duckduckgo-search`.
5. **Filtering:** Removes irrelevant links (e.g., blogs, lists, news).
6. **Analysis:** AnalysisAgent evaluates site content against the generated profile.
7. **Qualification:** Returns a structured JSON with `is_match` and `rationale`.
8. **Display:** Final qualified companies are de-duplicated and shown in the UI.

---

## Project Structure

```
/prospect-discovery-engine/
├── data/
│   ├── docs/             # Place client documents here (.docx, .pdf, etc.)
│   ├── faiss_index/      # Generated FAISS index
│   └── client_context.txt
├── src/
│   ├── agents.py         # Defines Groq models and agent prompts
│   ├── extract_client_context.py  # Extracts text from various file types
│   ├── vector_store.py   # Create Vector Store with Given company details
│   ├── main.py           # Core orchestration logic (RAG + Agents)
├── app.py                # Streamlit web application
├── requirements.txt      # Python dependencies
├── .env                  # Environment variables (GROQ_API_KEY)
└── README.md             # Project documentation
```
