"""
tools/validate_sop_compliance.py
---------------------------------
Checks whether an agent's output document follows the company SOP structure.
Reads the required section checklist from templates/company_sop.md and
returns a scored compliance result for the LLM to include in its report.
"""

import json
from pathlib import Path

from langchain_core.tools import tool

from .models import ValidateSOPComplianceInput

# Path to the company SOP file
_SOP_PATH = Path(__file__).parent.parent / "templates" / "company_sop.md"

# Required section keywords per document type (must appear in output)
_SOP_SECTIONS: dict[str, list[str]] = {
    "BRD": [
        "executive summary",
        "business objectives",
        "current state",
        "scope",
        "business requirements",
        "assumptions",
        "approvals",
    ],
    "FRD": [
        "introduction",
        "user personas",
        "user stories",
        "acceptance criteria",
        "ui",
        "data",
    ],
    "SRS": [
        "system overview",
        "architecture",
        "non-functional",
        "api",
        "database",
        "deployment",
    ],
    "PLANNER": [
        "project vision",
        "objectives",
        "scope",
        "assumptions",
        "risks",
        "estimated effort",
        "roadmap",
        "confidence",
    ],
    "REQUIREMENTS": [
        "functional requirements",
        "non-functional requirements",
        "integration",
        "data requirements",
        "open questions",
    ],
    "ARCHITECTURE": [
        "tech stack",
        "system design",
        "components",
        "scalability",
        "security",
    ],
    "RISK": [
        "risk",
        "probability",
        "impact",
        "mitigation",
        "owner",
    ],
    "COMPLIANCE": [
        "gdpr",
        "compliance",
        "data protection",
        "security",
    ],
    "ESTIMATION": [
        "module",
        "hours",
        "grand total",
        "sprint",
        "roadmap",
    ],
    "TEST_PLAN": [
        "test strategy",
        "test cases",
        "acceptance criteria",
        "test environment",
    ],
    "DOCUMENTATION": [
        "brd",
        "frd",
        "srs",
        "requirements",
        "scope",
    ],
}

# Alias map: raw agent/doc name → checklist key
_ALIASES: dict[str, str] = {
    "PLANNER_AGENT":              "PLANNER",
    "REQUIREMENT_ANALYZER":       "REQUIREMENTS",
    "REQUIREMENT_ANALYZER_AGENT": "REQUIREMENTS",
    "REQUIREMENTS_ANALYSIS":      "REQUIREMENTS",
    "DOCUMENTATION_AGENT":        "DOCUMENTATION",
    "ARCHITECTURE_AGENT":         "ARCHITECTURE",
    "RISK_AGENT":                 "RISK",
    "COMPLIANCE_AGENT":           "COMPLIANCE",
    "ESTIMATION_AGENT":           "ESTIMATION",
    "TEST_PLAN_AGENT":            "TEST_PLAN",
}


def _resolve_doc_type(document_type: str) -> str:
    key = document_type.strip().upper().replace(" ", "_").replace("-", "_")
    return _ALIASES.get(key, key)


@tool("validate_sop_compliance", args_schema=ValidateSOPComplianceInput)
def validate_sop_compliance(
    document_type: str,
    document_content: str,
    agent_name: str,
) -> str:
    """
    Check if an agent's output follows the company SOP structure.

    Reads the required section list for the given document_type, scans
    document_content for each section keyword, and returns a compliance
    score 0–100 together with found/missing section lists.

    Call once per agent output you want to validate.

    Args:
        document_type: Type of document to validate against. One of:
                        BRD, FRD, SRS, PLANNER, REQUIREMENTS, ARCHITECTURE,
                        RISK, COMPLIANCE, ESTIMATION, TEST_PLAN, DOCUMENTATION.
                        Agent names (e.g. "planner_agent") are also accepted.
        document_content: Full Markdown output produced by the agent.
        agent_name: Human-readable agent name for the report label.

    Returns:
        JSON with compliance_score, sections_found, sections_missing, status,
        and a narrated instruction for the LLM.
    """
    doc_key = _resolve_doc_type(document_type)
    required = _SOP_SECTIONS.get(doc_key, _SOP_SECTIONS["PLANNER"])

    content_lower = document_content.lower()
    found: list[str] = []
    missing: list[str] = []

    for section in required:
        if all(word in content_lower for word in section.split()):
            found.append(section)
        else:
            missing.append(section)

    score = round(len(found) / len(required) * 100) if required else 100
    if score >= 80:
        status = "PASS"
    elif score >= 60:
        status = "WARNING"
    else:
        status = "FAIL"

    # Pull SOP text for the LLM's reference (first 1000 chars)
    sop_reference = ""
    if _SOP_PATH.exists():
        sop_reference = _SOP_PATH.read_text(encoding="utf-8")[:1000]

    return json.dumps({
        "status": status,
        "agent_name": agent_name,
        "document_type": doc_key,
        "compliance_score": score,
        "sections_found": found,
        "sections_missing": missing,
        "sop_reference_excerpt": sop_reference,
        "instruction": (
            f"The {agent_name} output achieved {score}% SOP compliance (status: {status}). "
            f"Sections present: {found}. "
            f"Sections missing: {missing}. "
            "In your Validation Report, list each missing section under "
            f"'### {agent_name}' and recommend the agent include them in future runs. "
            "Mark the row with ✓ PASS, ⚠ WARNING, or ✗ FAIL accordingly."
        ),
    }, ensure_ascii=False)
