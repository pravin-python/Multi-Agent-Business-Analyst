# MABA (Multi-Agent Business Analyst) System Explainer

MABA ek advanced multi-agent system hai jo IT project requirements ko analyze karne aur saare professional documentation (BRD, FRD, SRS, Estimation, etc.) generate karne ke liye banaya gaya hai. Yeh system **Gemini 2.0 Flash** aur **LangGraph** ka use karta hai.

---

## 1. Project Workflow (Kaam Kaise Karta Hai?)

MABA ek "Step-by-Step" pipeline follow karta hai:

1.  **Requirement Intake:** User project ki basic details deta hai.
2.  **Planning:** `planner_agent` dekhta hai ki requirement clear hai ya nahi. Agar kuch missing hai, toh woh turant clarification mangta hai.
3.  **Analysis:** `requirement_analyzer_agent` project ka scope aur features define karta hai.
4.  **Decomposition:** `task_decomposer_agent` bade project ko chhote tasks mein todta hai.
5.  **Parallel Execution (Saare Agents Ek Saath):**
    *   **Documentation:** BRD/FRD/SRS banata hai.
    *   **Architecture:** Tech stack (Magento, Laravel, etc.) decide karta hai.
    *   **Research:** Web search karke feasibility check karta hai.
    *   **Risk:** Project ke risks dhoondhta hai.
    *   **Compliance:** GDPR/SOC2 security check karta hai.
    *   **User Journey:** Personas aur flow banata hai.
    *   **Database:** DB schema design karta hai.
6.  **Estimation & Roadmap:** Hours calculate karta hai aur project timeline banata hai.
7.  **Final Review (QA):** `qa_review_agent` check karta hai ki sab sahi hai ya nahi, aur ek final report save karta hai.

---

## 2. File Structure Explanation (Kon Si File Kya Karti Hai?)

### Root Directory
- **`main.py`**: Yeh system ka entry point hai. Aap `python main.py` chala kar CLI se pipeline start karte hain. Yeh orchestration aur progress tracking handles karta hai.
- **`api.py`**: Agar aapko is system ko kisi website ya mobile app se connect karna hai, toh yeh FastAPI based API deta hai.
- **`subagents.py`**: Sabse important file! Isme saare 14 agents ke "Dimaag" (System Prompts) hain. Yahan se unki behaviour control hoti hai.
- **`seed_knowledge.py`**: ChromaDB (Vector DB) mein company ki policy aur purani knowledge store karne ke liye use hota hai.

### Directories
- **`graph/`**:
    - `workflow.py`: Isme agents ke beech ki "baatcheet" ka logic hai. Kaun kab chalega, woh yahan define hai.
- **`tools/`**:
    - Isme woh saare "Hathiyar" (Tools) hain jo agents use karte hain. Jaise file save karna, web search karna, calculation karna.
    - `registry.py`: Saare tools ko ek jagah register karta hai taaki agents unhe pehchan sakein.
- **`models/`**:
    - `schemas.py`: Data ka structure define karta hai (jaise Project name, Priority, etc.) use karke **Pydantic**.
- **`utils/`**:
    - `logger.py`: Saare logs `logs/maba_system.log` mein save karta hai aur LLM calls ke **Token Usage** track karta hai.
- **`templates/`**:
    - `company_sop.md`: Isme aapki company ke rules hain. Agents isse read karke usi style mein document banate hain.
- **`outputs/`**:
    - Saare generated documents (Markdown, Word, Excel) yahan `run_XXXX` folder ke andar save hote hain.
- **`logs/`**:
    - `maba_system.log`: General logs.
    - `tokens.log`: LLM ne kitne paise (tokens) kharch kiye, uska hisab.

---

## 3. Important Library Dependencies

- **LangGraph**: Agents ko manage karne ke liye.
- **LangChain**: LLM (Gemini) ke sath interaction ke liye.
- **ChromaDB**: RAG (Knowledge retrieval) ke liye.
- **FastAPI**: API banane ke liye.
- **Rich**: Terminal par sundar progress bar aur tables dikhane ke liye.

---

## 4. Run Kaise Karein?

1. `.env` file mein apni `GOOGLE_API_KEY` daalein.
2. Sabse pehle knowledge seed karein: `python seed_knowledge.py`
3. Pipeline chalayein: `python main.py`

---
*Created for MABA Refactoring Project*
