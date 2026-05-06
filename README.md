# MABA System — AI Multi-Agent Business Analyst

**IT / Software Project Requirements → Professional Deliverables**

Welcome to the MABA (Multi-Agent Business Analyst) System. This project automates the entire business analysis workflow—from requirement gathering to estimating and generating professional corporate documents like BRD, FRD, and SRS.

What makes this system unique is its **Company-Specific Knowledge Base (RAG)**. It doesn't just generate generic documents; it actively searches your company's historical capabilities, specific standard operating procedures (SOP), and estimation rules before making any technical or timeline recommendations.

---

## 🏗️ Architecture

```text
Client Requirement + templates/company_sop.md
       │
       ▼
┌─────────────────────────────────────────────────────────┐
│              EXECUTOR AGENT (Gemini 2.0 Flash)          │
│                  via create_deep_agent                  │
│                                                         │
│  Step 1 ──► planner_agent                               │
│  Step 2 ──► requirement_analyzer_agent                  │
│  Step 3 ──► task_decomposer_agent                       │
│                                                         │
│             ┌─────────────────────────┐                 │
│  Step 4 ──► │ documentation_agent     │ ◄── (Reads SOP) │
│  (Parallel) │ architecture_agent      │ ◄──┐            │
│             │ research_agent          │    │            │
│             │ risk_agent              │    │            │
│             └─────────────────────────┘    │            │
│                                            │(Queries)   │
│  Step 5 ──► estimation_agent  ◄────────────┘            │
│  Step 6 ──► stakeholder_agent                           │
│                                                         │
│  Step 7 ──► qa_review_agent  (final QA gate)            │
└─────────────────────────────────────────────────────────┘
       │                               ▲
       ▼                               │
Final Deliverables           chroma_db/ (Vector DB)
(saved to ./outputs/)        Company Knowledge (RAG)
```

## 🚀 How It Works (The Workflow)

The MABA system leverages a team of 10 specialized AI sub-agents orchestrated by a main Executor Agent (powered by DeepAgents & LangGraph). 

Here is the step-by-step workflow:

1. **Intake & SOP Check**: The system receives the raw client requirement. It immediately loads your company's formatting rules from `templates/company_sop.md`.
2. **Analysis**: The `PlannerAgent` and `RequirementAnalyzer` break down the requirement into functional user stories, non-functional requirements (NFRs), and identify any gaps or assumptions.
3. **Task Routing**: The `TaskDecomposer` assigns specific responsibilities to specialized agents.
4. **Company Knowledge Retrieval (RAG)**:
   - Before suggesting a tech stack, the `ArchitectureAgent` queries the **ChromaDB Vector Database** using the `search_company_knowledge` tool to ensure it only recommends technologies your company actively uses.
   - The `EstimationAgent` also queries the database to find standard hour logs (e.g., "how long does our company take to build a Magento e-commerce page?").
5. **Parallel Execution**: Specialized agents (Risk, Stakeholder, Research) run simultaneously to build their respective sections.
6. **Documentation**: The `DocumentationAgent` drafts the formal BRD, FRD, and SRS, strictly following the injected SOP guidelines.
7. **Quality Assurance**: The `QAReviewAgent` verifies that all generated deliverables map perfectly to the original requirement and outputs a final confidence score.

---

## 📂 Project Structure

```text
ba_agent/
├── main.py                    ← Entry point (interactive CLI)
├── requirements.txt           ← Project dependencies
├── seed_knowledge.py          ← Script to initialize the ChromaDB vector database
├── .env.example               ← Environment template
│
├── templates/
│   └── company_sop.md         ← Fixed SOP formatting rules. Update this with your company's guidelines!
│
├── chroma_db/                 ← (Auto-generated) Local Vector Database storage
│
├── tools/                     ← Modular LangChain Tools directory
│   ├── models.py              ← Pydantic schemas for tool inputs
│   ├── registry.py            ← Central tool registry 
│   ├── search_company_knowledge.py  ← RAG tool for ChromaDB querying
│   └── [tool_files.py]        ← Individual tool logics (e.g., extract_nfr, save_brd)
│
├── agents/                    (Framework specific logic)
├── graph/                     (LangGraph orchestrator logic)
├── utils/                     (Helpers, Logger)
└── outputs/                   ← Auto-created: all generated markdown deliverables are saved here
```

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
