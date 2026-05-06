import os
from dotenv import load_dotenv
from langchain_chroma import Chroma
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_core.documents import Document

load_dotenv()

# Check if GOOGLE_API_KEY is available
if not os.getenv("GOOGLE_API_KEY"):
    print("WARNING: GOOGLE_API_KEY not found in environment. Please set it.")
    exit(1)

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
    embeddings = GoogleGenerativeAIEmbeddings(model="models/embedding-001")
    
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
