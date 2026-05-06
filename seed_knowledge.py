import os
from typing import List
from dotenv import load_dotenv
from langchain_chroma import Chroma
from langchain_core.documents import Document
from google import genai

load_dotenv()

# Check if GOOGLE_API_KEY is available
if not os.getenv("GOOGLE_API_KEY"):
    print("WARNING: GOOGLE_API_KEY not found in environment. Please set it.")
    exit(1)

class CustomGeminiEmbeddings:
    def __init__(self, model_name="gemini-embedding-2-preview"):
        self.client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))
        self.model_name = model_name

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        embeddings = []
        for text in texts:
            response = self.client.models.embed_content(
                model=self.model_name,
                contents=text
            )
            embeddings.append(response.embeddings[0].values)
        return embeddings

    def embed_query(self, text: str) -> List[float]:
        return self.embed_documents([text])[0]


# Sample Company Knowledge
COMPANY_KNOWLEDGE = [
    Document(
        page_content="Our company primary tech stack for web development includes Laravel, Magento, and Shopware for E-commerce. For frontend we use React and Vue.js.",
        metadata={"category": "tech_stack", "type": "web"}
    ),
    Document(
        page_content="For mobile app development, our company exclusively uses React Native and Flutter.",
        metadata={"category": "tech_stack", "type": "mobile"}
    ),
    Document(
        page_content="For AI products and machine learning, we use Python, LangChain, TensorFlow, and OpenAI/Gemini models.",
        metadata={"category": "tech_stack", "type": "ai"}
    ),
    Document(
        page_content="Estimation Policy: A standard login/authentication module in Laravel takes 15 hours. In React Native it takes 20 hours.",
        metadata={"category": "estimation", "module": "auth"}
    ),
    Document(
        page_content="Estimation Policy: E-commerce product listing and detail pages in Magento usually take 40 hours. In Shopware, it takes 35 hours.",
        metadata={"category": "estimation", "module": "ecommerce"}
    ),
    Document(
        page_content="Our company charges an average rate of $15 per hour for web development and $20 per hour for AI development.",
        metadata={"category": "policy", "type": "billing"}
    ),
]

def seed_database():
    print("Initializing embedding model...")
    embeddings = CustomGeminiEmbeddings(model_name="gemini-embedding-2-preview")
    
    db_dir = os.path.join(os.path.dirname(__file__), "chroma_db")
    print(f"Creating vector database at {db_dir}...")
    
    vector_store = Chroma(
        collection_name="company_knowledge",
        embedding_function=embeddings,
        persist_directory=db_dir,
    )
    
    print("Adding documents to ChromaDB...")
    vector_store.add_documents(documents=COMPANY_KNOWLEDGE)
    print("✅ Seeded successfully! Database is ready to use.")

if __name__ == "__main__":
    seed_database()
