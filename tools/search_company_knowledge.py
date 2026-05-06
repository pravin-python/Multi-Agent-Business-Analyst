import os
import json
from pydantic import BaseModel, Field
from langchain_core.tools import tool
from langchain_chroma import Chroma
from langchain_google_genai import GoogleGenerativeAIEmbeddings

class SearchCompanyKnowledgeInput(BaseModel):
    """Input for searching company knowledge."""
    query: str = Field(..., description="The topic, technology, or module you want to search our company database for (e.g., 'Magento estimation', 'tech stack').")

@tool("search_company_knowledge", args_schema=SearchCompanyKnowledgeInput)
def search_company_knowledge(query: str) -> str:
    """
    Search the company's internal Vector Database for knowledge about technology stacks, 
    estimation policies, and previous project hours. 
    Use this to ensure your recommendations align with company capabilities.
    """
    try:
        embeddings = GoogleGenerativeAIEmbeddings(model="models/embedding-001")
        db_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "chroma_db")
        
        if not os.path.exists(db_dir):
            return json.dumps({"status": "error", "message": "Company knowledge database not found. Please run seed_knowledge.py first."})

        vector_store = Chroma(
            collection_name="company_knowledge",
            embedding_function=embeddings,
            persist_directory=db_dir,
        )
        
        results = vector_store.similarity_search(query, k=3)
        
        if not results:
            return json.dumps({"status": "no_results", "message": "No specific company policy found for this query."})
            
        data = [{"content": doc.page_content, "metadata": doc.metadata} for doc in results]
        return json.dumps({"status": "success", "results": data})
        
    except Exception as e:
        return json.dumps({"status": "error", "message": str(e)})
