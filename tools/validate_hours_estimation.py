"""
tools/validate_hours_estimation.py
------------------------------------
Validates the hours estimation from estimation_agent against ChromaDB baseline data.

Queries the company knowledge base (collection: company_knowledge, type: estimation / policy)
for each mentioned module, then instructs the LLM to compare estimated hours against those
baselines and flag deviations beyond the accepted ±30% tolerance.
"""

import json
import os

from langchain_core.tools import tool

from .models import ValidateHoursEstimationInput

_DB_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "chroma_db")


def _query_chroma(queries: list[str]) -> list[dict]:
    """Return estimation / policy docs from ChromaDB for the given queries."""
    try:
        from langchain_chroma import Chroma
        from langchain_google_genai import GoogleGenerativeAIEmbeddings

        if not os.path.exists(_DB_DIR):
            return []

        embeddings = GoogleGenerativeAIEmbeddings(model="models/embedding-001")
        vector_store = Chroma(
            collection_name="company_knowledge",
            embedding_function=embeddings,
            persist_directory=_DB_DIR,
        )

        findings: list[dict] = []
        seen: set[str] = set()
        for query in queries:
            results = vector_store.similarity_search(query, k=3)
            for doc in results:
                if doc.page_content in seen:
                    continue
                if doc.metadata.get("type") in ("estimation", "policy"):
                    seen.add(doc.page_content)
                    findings.append({
                        "content": doc.page_content,
                        "type": doc.metadata.get("type"),
                        "module": doc.metadata.get("module", ""),
                    })
        return findings

    except Exception as exc:  # noqa: BLE001
        return [{"error": str(exc)}]


@tool("validate_hours_estimation", args_schema=ValidateHoursEstimationInput)
def validate_hours_estimation(
    estimation_content: str,
    project_type: str,
    modules: str,
) -> str:
    """
    Validate the hours estimation produced by the estimation_agent against
    company ChromaDB baseline data.

    Steps performed by this tool:
      1. Queries ChromaDB for known estimation baselines for each module.
      2. Returns the baselines alongside the submitted estimation content.
      3. Instructs the LLM to produce a comparison table and flag deviations.

    Args:
        estimation_content: The 'Estimated Effort by Topic' table or section
                            from the estimation_agent or planner_agent output.
        project_type:       Project category — e.g. "web", "mobile", "AI", "e-commerce".
        modules:            Comma-separated list of modules in the estimation
                            (e.g. "Authentication, Dashboard, Payment, Notifications").

    Returns:
        JSON with ChromaDB baseline findings and step-by-step LLM instructions.
    """
    module_list = [m.strip() for m in modules.split(",") if m.strip()][:10]

    queries = [f"estimation hours {m} {project_type}" for m in module_list]
    queries.append(f"hours estimation {project_type} billing policy")

    chroma_available = os.path.exists(_DB_DIR)
    baseline_findings = _query_chroma(queries) if chroma_available else []

    if not chroma_available:
        db_status = "ChromaDB not initialised — run seed_knowledge.py to enable baseline validation."
    elif not baseline_findings:
        db_status = "No matching estimation baselines found in ChromaDB for the provided modules."
    else:
        db_status = f"{len(baseline_findings)} baseline record(s) retrieved from ChromaDB."

    return json.dumps({
        "status": "validation_requested",
        "db_status": db_status,
        "project_type": project_type,
        "modules_to_check": module_list,
        "chromadb_baselines": baseline_findings,
        "estimation_content_preview": estimation_content[:1000],
        "instruction": (
            "Using the estimation_content_preview and chromadb_baselines, produce an "
            "Hours Estimation Validation table in your report:\n\n"
            "| Module | Estimated Hours | ChromaDB Baseline | Variance % | Status |\n"
            "|--------|----------------|-------------------|------------|--------|\n\n"
            "Rules:\n"
            "• If variance ≤ ±30%: Status = ✓ WITHIN RANGE\n"
            "• If variance 31–50%: Status = ⚠ DEVIATION_WARNING\n"
            "• If variance > 50%:  Status = ✗ DEVIATION_CRITICAL\n"
            "• If no baseline exists: Status = 🔍 UNVERIFIED\n\n"
            "After the table, write an 'Estimation Verdict' paragraph: "
            "ACCURATE / NEEDS_REVIEW / INACCURATE with brief rationale."
        ),
    }, ensure_ascii=False)
