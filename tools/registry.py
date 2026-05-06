from .extract_functional_requirements import extract_functional_requirements
from .extract_nfr_checklist import extract_nfr_checklist
from .identify_gaps_and_assumptions import identify_gaps_and_assumptions
from .save_brd_document import save_brd_document
from .save_frd_document import save_frd_document
from .save_srs_document import save_srs_document
from .calculate_story_points import calculate_story_points
from .generate_project_roadmap import generate_project_roadmap
from .assess_project_risks import assess_project_risks
from .recommend_tech_stack import recommend_tech_stack
from .build_raci_matrix import build_raci_matrix
from .validate_deliverable_completeness import validate_deliverable_completeness
from .save_final_report import save_final_report
from .search_company_knowledge import search_company_knowledge
from .web_search import web_search, web_search_batch
from .save_docx_document import save_docx_document
from .save_excel_report import save_excel_report
from .save_test_plan_document import save_test_plan_document
from .save_compliance_report import save_compliance_report
from .save_user_journey_document import save_user_journey_document
from .save_database_schema import save_database_schema
from .request_clarification import request_clarification

TOOL_REGISTRY = {
    "extract_functional_requirements": extract_functional_requirements,
    "extract_nfr_checklist":           extract_nfr_checklist,
    "identify_gaps_and_assumptions":   identify_gaps_and_assumptions,
    "save_brd_document":               save_brd_document,
    "save_frd_document":               save_frd_document,
    "save_srs_document":               save_srs_document,
    "calculate_story_points":          calculate_story_points,
    "generate_project_roadmap":        generate_project_roadmap,
    "assess_project_risks":            assess_project_risks,
    "recommend_tech_stack":            recommend_tech_stack,
    "build_raci_matrix":               build_raci_matrix,
    "validate_deliverable_completeness": validate_deliverable_completeness,
    "save_final_report":               save_final_report,
    "search_company_knowledge":        search_company_knowledge,
    "web_search":                      web_search,
    "web_search_batch":                web_search_batch,
    "save_docx_document":              save_docx_document,
    "save_excel_report":               save_excel_report,
    "save_test_plan_document":         save_test_plan_document,
    "save_compliance_report":          save_compliance_report,
    "save_user_journey_document":      save_user_journey_document,
    "save_database_schema":            save_database_schema,
    "request_clarification":           request_clarification,
}
