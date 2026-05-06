# MABA System — AI Multi-Agent Business Analyst

**IT / Software Project Requirements → Professional Deliverables**

Welcome to the MABA (Multi-Agent Business Analyst) System. This project automates the entire business analysis workflow—from requirement gathering to estimating and generating professional corporate documents like BRD, FRD, and SRS.

What makes this system unique is its **Company-Specific Knowledge Base (RAG)**. It doesn't just generate generic documents; it actively searches your company's historical capabilities, specific standard operating procedures (SOP), and estimation rules before making any technical or timeline recommendations.

---

## 🏗️ Architecture

```text
Entry points
  - main.py (CLI) OR api.py (FastAPI)
            │
            ▼
┌──────────────────────────────────────────────────────────────────────┐
│           MABA Executor (DeepAgents create_deep_agent + LangGraph)    │
│           LLM: Gemini (configurable via .env / config/settings.py)    │
│                                                                      │
│  Step 1  ─► planner_agent                                            │
│            └─ if CONFIDENCE_LOW → request_clarification (HITL)        │
│  Step 2  ─► requirement_analyzer_agent                                │
│  Step 3  ─► task_decomposer_agent                                     │
│                                                                      │
│  Step 4  ─► PARALLEL specialists (run together):                      │
│            - documentation_agent   (uses templates/company_sop.md)     │
│            - architecture_agent    (RAG: chroma_db/ via Chroma)        │
│            - research_agent        (web_search / web_search_batch)     │
│            - risk_agent            (Markdown + Excel)                  │
│            - compliance_agent      (Markdown)                          │
│            - user_journey_agent    (Markdown)                          │
│            - database_schema_agent (Markdown)                          │
│                                                                      │
│  Step 5  ─► estimation_agent     (RAG + Excel)                         │
│  Step 6  ─► stakeholder_agent    (Excel RACI)                          │
│  Step 7  ─► test_plan_agent      (Markdown)                            │
│  Step 8  ─► qa_review_agent      (final QA gate + master report)       │
└──────────────────────────────────────────────────────────────────────┘
            │
            ├─ outputs/<run_id>/      (all generated deliverables)
            ├─ maba_history.db        (SQLite run + per-agent output history)
            └─ logs/                 (pipeline + token logs)
```

## 🚀 How It Works (The Workflow)

The MABA system leverages **14 specialist AI sub-agents** orchestrated by a main **Executor Agent** (powered by **DeepAgents + LangGraph streaming**). It can run via the **CLI** (`main.py`) or via the **REST API** (`api.py`).

Here is the step-by-step workflow:

1. **Intake & SOP Check**: The system receives the raw client requirement. It immediately loads your company's formatting rules from `templates/company_sop.md`.
2. **Planning**: `planner_agent` produces project vision/scope/objectives and a confidence score. If confidence is low, the executor calls `request_clarification` before continuing.
3. **Requirements Analysis**: `requirement_analyzer_agent` extracts user stories + NFRs and identifies gaps/open questions.
4. **Task Decomposition**: `task_decomposer_agent` creates a work breakdown and assigns work to specialist agents.
5. **Parallel Specialist Execution**: these run together: `documentation_agent`, `architecture_agent`, `research_agent`, `risk_agent`, `compliance_agent`, `user_journey_agent`, `database_schema_agent`.
6. **Company Knowledge Retrieval (RAG)**: `architecture_agent` and `estimation_agent` query `chroma_db/` through `search_company_knowledge` so recommendations follow company standards.
7. **Estimation + Stakeholders + Testing**: `estimation_agent` (Excel), then `stakeholder_agent` (RACI Excel), then `test_plan_agent`.
8. **Quality Assurance**: `qa_review_agent` validates completeness/consistency and saves the final consolidated report.

---

## 📂 Project Structure

```text
ba_agent/
├── main.py                      ← CLI entry point (interactive + flags)
├── api.py                       ← FastAPI entry point (run/poll history + status)
├── requirements.txt             ← Project dependencies
├── seed_knowledge.py            ← Initialize ChromaDB knowledge base (creates chroma_db/)
├── add_knowledge.py             ← Manage knowledge base (add/list/search/delete/import)
├── .env.example                 ← Environment template
│
├── config/
│   └── settings.py              ← Env-based config (models, OUTPUT_DIR, checkpointing, keys)
├── models/
│   └── schemas.py               ← Pydantic schemas (ClientRequirement, enums, report models)
│
├── graph/
│   └── workflow.py              ← Builds the DeepAgents/LangGraph executor graph
│
├── agents/
│   └── subagents.py             ← All 14 SubAgent definitions + prompts + tool wiring
│
├── tools/                       ← LangChain tools used by sub-agents
│   ├── registry.py              ← Tool registry used for consistent wiring
│   ├── search_company_knowledge.py ← RAG search (ChromaDB)
│   ├── web_search.py            ← Live web research tools
│   ├── save_*                   ← Save Markdown / DOCX / Excel deliverables
│   └── extract_*                ← Requirement extraction helpers (FR/NFR/gaps)
│
├── templates/
│   └── company_sop.md           ← SOP formatting rules injected into documentation_agent
│
├── db/
│   ├── database.py              ← SQLite schema + connection (maba_history.db)
│   └── crud.py                  ← Save run metadata + per-agent outputs (auto DOCX export)
│
├── utils/
│   ├── logger.py                ← Rich progress UI + token tracking callbacks
│   ├── docx_writer.py           ← Shared Markdown → DOCX converter
│   └── helpers.py               ← Run-dir + console helpers
│
├── chroma_db/                  ← (Auto-generated) ChromaDB vector store (company knowledge)
├── outputs/                    ← (Auto-created) run folders with deliverables
├── logs/                       ← Runtime logs (pipeline + tokens)
└── maba_history.db             ← (Auto-created) SQLite history store (runs + agent outputs)
```

---

## 🧠 Agent Roster (14 Sub-Agents)

- **planner_agent**: project vision, scope boundary, assumptions, early risks, confidence scoring; triggers clarification if needed.
- **requirement_analyzer_agent**: extracts functional requirements (user stories + ACs), NFRs, gaps, open questions.
- **task_decomposer_agent**: breaks work into tasks, dependencies, and routes tasks to specialist agents.
- **documentation_agent**: generates BRD/FRD/SRS in Markdown and DOCX (injects `templates/company_sop.md`).
- **architecture_agent**: proposes system architecture + stack; checks company preferences via RAG (`search_company_knowledge`).
- **research_agent**: live feasibility + integration research via web search tools.
- **risk_agent**: risk register + mitigations; exports Excel via `save_excel_report`.
- **compliance_agent**: compliance applicability and requirements (GDPR/SOC2/HIPAA/PCI-DSS).
- **user_journey_agent**: personas, journey maps, key screen inventory, UX recommendations.
- **database_schema_agent**: entities/relationships, ERD text, table definitions, indexing notes.
- **estimation_agent**: hours/cost/timeline + roadmap; uses RAG + exports Excel.
- **stakeholder_agent**: RACI matrix + communication plan; exports Excel.
- **test_plan_agent**: test strategy + test cases mapped to FR IDs.
- **qa_review_agent**: final validation gate + consolidated report (and master Excel summary).

---

## ⚙️ Setup & Installation

Follow these steps to get the MABA system running on your local machine:

### 1. Install Dependencies
Make sure you have Python 3.10+ installed. Activate your virtual environment and install the required packages:
```bash
pip install -r requirements.txt
```

### 2. Configure the Environment
You need a Google Gemini API Key to power the agents and the embedding models.
```bash
# Rename .env.example to .env (or create a new .env file)
cp .env.example .env

# Open .env and add your key:
GOOGLE_API_KEY="your-google-gemini-api-key"
```

### 3. Initialize Company Knowledge (Vector DB)
Before running the agent, you must populate the RAG database so the agents know your company's tech stack and estimation policies.
```bash
python seed_knowledge.py
```
*Note: You can open `seed_knowledge.py` to modify the mock company data with your actual historical data and run the script again to update the database.*

### 4. Customize Your SOP (Optional but Recommended)
Open `templates/company_sop.md` and modify the headers and rules to match your company's exact document templates. The Documentation agent will strictly follow this structure.

---

## ▶️ Running the Project

### Interactive Mode (Default)
Starts a CLI wizard to collect project details step-by-step.
```bash
python main.py
```

### File Mode
Specify a project name and a text file containing the requirements.
```bash
python main.py --name "My Project" --requirement path/to/my_requirement.txt
```

### Automated Mode (Power User)
Run the entire pipeline without any prompts by providing all details via flags:
```bash
python main.py --name "E-Commerce Site" --type "new_build" --priority "high" --text "I want a custom Shopify store with 10 pages."
```

| Flag | Description |
| :--- | :--- |
| `--name` | The name of the project (Required for automated mode). |
| `--text` | Direct requirement text (Required if `--requirement` is not used). |
| `--type` | Choices: `new_build`, `enhancement`, `migration`, `integration`. |
| `--priority` | Choices: `critical`, `high`, `medium`, `low`. |
| `--client` | Name of the client (Optional). |
| `--deadline` | Project deadline description (Optional). |

---

## 📄 Deliverables Output

Once the execution completes, the agent will save all generated files in the `./outputs/` directory.

| File | Description |
|------|-------------|
| `BRD_<project>.md` | Business Requirements Document |
| `FRD_<project>.md` | Functional Requirements Document |
| `SRS_<project>.md` | Software Requirements Specification |
| `MABA_Report_<project>.json` | Master aggregated report |
