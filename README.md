# Multimodal Document Intelligence Assistant

> RAG-powered chat system that understands **both text and visuals** (charts, tables, diagrams) inside PDF documents — built with LangChain, pgvector, PostgreSQL and GPT-4o Vision.

---

## Results

| Metric | Value |
|--------|:---:|
| Evaluation questions | **20** |
| Keyword-based accuracy | **30% (6/20)** |
| Average keyword coverage | **0.675** |
| LLM Judge — Correctness | **4.30/5** |
| LLM Judge — Completeness | **4.45/5** |
| LLM Judge — Faithfulness | **4.35/5** |
| Supported chunk types | Text + Image (GPT-4o Vision) |
| Multi-document support | Yes — isolated conversations per document |
| Supported document types | PDF (reports, CVs, lecture slides) |

---

## Architecture

```
PDF input
    │
    ├─► Page-as-image (PyMuPDF) ──► GPT-4o Vision ──► Image description chunks
    │
    └─► Text extraction ──────────► Text splitter ──► Text chunks
                                                            │
                                                    OpenAI Embeddings
                                                    (text-embedding-3-small)
                                                            │
                                                       pgvector
                                                      (PostgreSQL)
                                                            │
                                              LangChain Retriever
                                              + History-aware chain
                                                            │
                                                    GPT-4o (answer generation)
                                                            │
                                                  Streamlit chat UI
                                                            │
                                                PostgreSQL chat history


                    Evaluation Pipeline
                            │
                    20 Evaluation Questions
                            │
                       RAG Pipeline
                            │
                    Generated Answers
                            │
                 ┌──────────┴──────────┐
                 │                     │
          Keyword Evaluation    LLM-as-a-Judge
                                      │
                                  GPT-4o-mini
                                      │
                         Correctness / Completeness
                                / Faithfulness
                                      │
                              Evaluation Results
```

**Key design decision:** Each PDF page is rendered as an image *and* parsed as text. The retriever decides at query time which representation is more useful — text chunks for prose, image descriptions for charts, tables, and diagrams.

---

## Tech Stack

| Layer | Technology | Why |
|-------|-----------|-----|
| Orchestration | LangChain 0.3 (LCEL) | Chains, retrievers, memory production standard |
| Vision LLM | GPT-4o Vision | Understands charts, tables, diagrams |
| Answer Generation | GPT-4o | Generates answers grounded in retrievedcontext |
| Evaluation LLM | GPT-4o-mini | Evaluates answer quality usingLLM-as-a-Judge |
| Embeddings | `text-embedding-3-small` (OpenAI) | Fast, cheap, high quality |
| Vector DB | PostgreSQL + pgvector | No extra infra — SQL you already know |
| PDF parsing | PyMuPDF (fitz) | Reliable page-to-image rendering |
| Chat memory | LangChain `RunnableWithMessageHistory` | Per-session conversation memory |
| UI | Streamlit | Fast to build, easy to demo |
| Infra | Docker Compose | One command to run everything |

---

## Project Structure

```
multimodal-doc-assistant/
│
├── app/
│   ├── main.py                  # Streamlit UI — upload PDF, chat, multi-doc support
│   ├── chat.py                  # LangChain LCEL chain + history-aware retriever
│   ├── ingestion/
│   │   ├── pdf_parser.py        # PyMuPDF: extract text + render pages as images
│   │   ├── image_describer.py   # GPT-4o Vision: describe each page image
│   │   └── chunker.py           # RecursiveCharacterTextSplitter + metadata tagging
│   ├── retrieval/
│   │   └── vectorstore.py       # pgvector setup + document ingestion
│   └── memory/
│       └── chat_history.py      # Chat history utilities
│
├── eval/
│   ├── questions.json           # 20 ground-truth Q&A pairs
│   ├── judge.py                 # GPT-4o-mini LLM-as-a-Judge evaluation
│   ├── evaluate.py              # Keyword-based and LLM-as-a-Judge evaluation
│   └── results.json             # Evaluation results
│
├── docker/
│   ├── Dockerfile
│   └── init.sql                 # pgvector extension + schema
│
├── tests/
│   ├── test_parser.py
│   ├── test_vectorstore.py
│   ├── test_ingest.py
│   ├── test_ingest_slides.py
│   ├── test_multidoc.py
│   └── test_chat.py
│
├── sample_docs/                 # Example PDFs for demo
├── docker-compose.yml
├── requirements.txt
├── .env.example
└── README.md
```

---

## Getting Started

### Prerequisites

- Docker + Docker Compose
- OpenAI API key (`platform.openai.com`)
- Python 3.11+

### 1. Clone and configure

```bash
git clone https://github.com/Ha-Khoa/multimodal-doc-assistant
cd multimodal-doc-assistant
cp .env.example .env
# Edit .env — add OPENAI_API_KEY and Postgres credentials
```

### 2. Start the database

```bash
docker compose up db -d
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Run the app

```bash
streamlit run app/main.py
```

Open `http://localhost:8501`, upload a PDF, and start chatting.

---

## How It Works

### Ingestion pipeline (one-time per document)

1. **PDF → pages**: PyMuPDF renders every page as a 150 DPI PNG image
2. **Vision description**: Each page image is sent to GPT-4o Vision with a detailed prompt asking it to transcribe text, describe charts, tables, and diagrams
3. **Text extraction**: Standard text layer is also extracted from the same page
4. **Chunking**: Text chunks use `RecursiveCharacterTextSplitter` (1000 chars, 150 overlap); lecture slides use smaller chunks (400 chars)
5. **Metadata tagging**: Every chunk stores `{source_file, page_number, chunk_type: "text"|"image"}`
6. **Embedding + storage**: `text-embedding-3-small` → pgvector with HNSW index

### Query pipeline

1. User sends a question
2. History-aware retriever rewrites follow-up questions as standalone queries
3. LangChain retriever fetches top-5 most relevant chunks (mixed text + image)
4. GPT-4o generates an answer citing `[filename, page X, chunk_type]`
5. Conversation stored per-session for multi-turn memory

---

## Evaluation

The evaluation pipeline uses a manually created dataset of **20 questions** covering four PDF documents.

It combines two complementary evaluation methods:

### 1. Keyword-based Evaluation

Keyword-based evaluation checks whether expected keywords appear in the generated answers.

| Metric | Result |
|--------|:---:|
| Evaluation questions | 20 |
| Keyword-based accuracy | 30% (6/20) |
| Average keyword coverage | 0.675 |

Keyword matching provides a simple baseline. However, it has limitations: semantically correct answers may not contain the exact expected keywords, while keyword presence alone does not guarantee that an answer is correct.

### 2. LLM-as-a-Judge

To evaluate answer quality beyond keyword matching, the project implements an LLM-as-a-Judge approach using **GPT-4o-mini**.

The judge receives:
- The original question
- The expected answer
- The generated answer
- The retrieved document context

It evaluates each answer based on three criteria:

| Criterion | Description |
|-----------|-------------|
| Correctness | Is the generated answer factually correct? |
| Completeness | Does the answer cover the important information required by the question? |
| Faithfulness | Is the answer supported by the retrieved document context? |

Each criterion receives a score from **1 to 5**. The judge also provides explanations and identifies missing information and unsupported claims.

#### LLM-as-a-Judge Results

| Criterion | Average Score |
|-----------|:---:|
| Correctness | **4.30/5** |
| Completeness | **4.45/5** |
| Faithfulness | **4.35/5** |

The evaluation results are saved in `eval/results.json`.

**Note:** Running the complete evaluation pipeline makes OpenAI API calls for answer generation (GPT-4o) and answer evaluation (GPT-4o-mini).


```bash
# Ingest sample documents first
python3 tests/test_ingest.py
python3 tests/test_ingest_slides.py

# Run evaluation
python3 eval/evaluate.py
```

---

## Environment Variables

```bash
# .env.example
OPENAI_API_KEY=sk-...

POSTGRES_USER=your_username
POSTGRES_PASSWORD=your_password
POSTGRES_DB=docassistant
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
```

---

## Roadmap

- [x] Docker + PostgreSQL + pgvector setup
- [x] PDF text extraction (PyMuPDF)
- [x] GPT-4o Vision integration for image understanding
- [x] Full ingestion pipeline (text + image chunks)
- [x] LangChain conversational chain with memory
- [x] Multi-document support with session isolation
- [x] Streamlit UI with multi-file chat
- [x] Evaluation framework with 20 questions
- [x] Keyword-based evaluation
- [x] LLM-as-a-Judge evaluation (GPT-4o-mini)

---

## License

MIT
