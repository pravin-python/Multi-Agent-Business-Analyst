"""
tools/validate_policy_compliance.py
-------------------------------------
Checks a plan/output against company policies stored in ChromaDB.

Queries the company_knowledge collection for records of type:
  • tech_stack  — approved/preferred technologies
  • policy      — billing rates, working standards
  • compliance  — GDPR, security, licensing

Returns ChromaDB results and instructs the LLM to compare the plan's choices
against those policies, flagging any non-compliant or unapproved items.
"""

import json
import os

from langchain_core.tools import tool

from .models import ValidatePolicyComplianceInput

_DB_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "chroma_db")

# Mapping of check_type → ChromaDB query templates
_QUERY_TEMPLATES: dict[str, list[str]] = {
    "tech_stack":   ["approved technology stack", "preferred tech stack web mobile AI"],
    "billing":      ["billing rate hourly price policy", "billing policy per hour"],
    "estimation":   ["estimation hours module baseline", "hours policy estimate"],
    "compliance":   ["GDPR compliance data protection", "security compliance SOC2 HIPAA PCI-DSS"],
    "architecture": ["architecture guidelines microservices monolith cloud", "system design policy"],
}


def _query_chroma(check_types: list[str]) -> dict[str, list[dict]]:
    """Return {check_type: [docs]} from ChromaDB for each requested check type."""
    results: dict[str, list[dict]] = {}
    try:
        from langchain_chroma import Chroma
        from langchain_google_genai import GoogleGenerativeAIEmbeddings

        if not os.path.exists(_DB_DIR):
            return {}

        embeddings = GoogleGenerativeAIEmbeddings(model="models/embedding-001")
        vector_store = Chroma(
            collection_name="company_knowledge",
            embedding_function=embeddings,
            persist_directory=_DB_DIR,
        )

        for check_type in check_types:
            queries = _QUERY_TEMPLATES.get(check_type, [check_type])
            docs: list[dict] = []
            seen: set[str] = set()
            for q in queries:
                for doc in vector_store.similarity_search(q, k=3):
                    if doc.page_content not in seen:
                        seen.add(doc.page_content)
                        docs.append({
                            "content": doc.page_content,
                            "type":    doc.metadata.get("type", "unknown"),
                            "module":  doc.metadata.get("module", ""),
                        })
            results[check_type] = docs[:5]

    except Exception as exc:  # noqa: BLE001
        results["_error"] = [{"error": str(exc)}]

    return results


@tool("validate_policy_compliance", args_schema=ValidatePolicyComplianceInput)
def validate_policy_compliance(
    plan_content: str,
    check_types: str,
    project_type: str,
) -> str:
    """
    Check the plan's technology choices, billing rates, and standards against
    company policies stored in ChromaDB.

    Args:
        plan_content:  Combined output of relevant previous agents (Markdown).
                       Should include tech stack choices, architectural decisions,
                       hourly rate mentions, and compliance notes.
        check_types:   Comma-separated areas to validate.
                       Supported: tech_stack, billing, estimation, compliance, architecture.
                       Example: "tech_stack,billing,compliance,architecture"
        project_type:  Project category — e.g. "web", "mobile", "AI".

    Returns:
        JSON with ChromaDB policy records per check_type and LLM instructions
        for generating the Policy Compliance section of the validation report.
    """
    requested = [t.strip().lower() for t in check_types.split(",") if t.strip()]

    chroma_available = os.path.exists(_DB_DIR)
    policy_data = _query_chroma(requested) if chroma_available else {}

    if not chroma_available:
        db_note = "ChromaDB not initialised. Run seed_knowledge.py to enable policy lookups."
    elif not any(policy_data.values()):
        db_note = "No matching policy records found in ChromaDB."
    else:
        total = sum(len(v) for v in policy_data.values() if isinstance(v, list))
        db_note = f"{total} policy record(s) retrieved across {len(policy_data)} check type(s)."

    return json.dumps({
        "status": "validation_requested",
        "db_status": db_note,
        "project_type": project_type,
        "check_types_requested": requested,
        "policy_records": policy_data,
        "plan_content_preview": plan_content[:1000],
        "instruction": (
            "Using plan_content_preview and policy_records, produce a 'Policy Compliance' "
            "section in the report with one subsection per check_type.\n\n"
            "For each subsection:\n"
            "1. State the company policy from ChromaDB (or 'No baseline found').\n"
            "2. State what the plan currently does (from plan_content_preview).\n"
            "3. Determine compliance: ✓ COMPLIANT | ⚠ PARTIAL | ✗ NON-COMPLIANT.\n"
            "4. For non-compliant/partial items, write a specific actionable recommendation.\n\n"
            "Tech Stack check: flag any technology NOT in the approved company list.\n"
            "Billing check: confirm standard company rates are applied.\n"
            "Compliance check: flag missing GDPR/SOC2/HIPAA/PCI-DSS clauses.\n"
            "Architecture check: verify design aligns with company architecture guidelines.\n\n"
            "End with: Policy Verdict — FULLY COMPLIANT / PARTIALLY COMPLIANT / NON-COMPLIANT."
        ),
    }, ensure_ascii=False)
