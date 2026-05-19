# TravelGuide: Autonomous Multi-Agent Orchestrator 🌐

TravelGuide is a full-stack, autonomous AI travel orchestration system. It leverages a multi-agent architecture to process complex travel constraints, perform dynamic data retrieval (RAG), and generate structured, markdown-formatted itineraries. 

The system is decoupled into a high-performance Python/FastAPI backend and a highly responsive React/Vite frontend.

## 🚀 System Architecture

* **The Brain (Backend):** Built with Python and FastAPI, utilizing **LangGraph** for autonomous agent state routing and decision-making.
* **The Face (Frontend):** A localized **React + Vite** environment capable of natively parsing and rendering complex markdown tables and dynamic agent logs.
* **Security:** API keys and environment variables are strictly vaulted locally via `.env` and `.gitignore`.

## 🛠️ Tech Stack

**Backend:**
* Python 3.x
* FastAPI
* LangGraph (Multi-Agent Orchestration)
* Retrieval-Augmented Generation (RAG)

**Frontend:**
* React.js
* Vite (Build Tool)
* Tailwind CSS (Styling & Dark Mode)
* React Markdown (Dynamic Data Rendering)

## ⚙️ Local Development Setup

### 1. Clone the Repository
```bash
git clone [https://github.com/koushik061106/travelguide-agent.git](https://github.com/koushik061106/travelguide-agent.git)
cd travelguide-agent
2. Backend Environment
Create a .env file in the root directory and securely add your LLM API keys:

Plaintext
OPENAI_API_KEY=your_secure_api_key_here
Install the core Python dependencies:

Bash
pip install -r requirements.txt
Launch the FastAPI server:

Bash
uvicorn main:app --reload
3. Frontend Environment
Open a second terminal and navigate to the frontend directory:

Bash
cd frontend
npm install
npm run dev