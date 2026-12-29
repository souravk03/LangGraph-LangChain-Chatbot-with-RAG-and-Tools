# LangGraph-LangChain-Chatbot-with-RAG-and-Tools
# 🤖 Multi-Utility AI Chatbot

A LangGraph chatbot with PDF question answering (RAG), tool calling and saved chat history, built with Gemini and Streamlit.

![Python](https://img.shields.io/badge/Python-3.11+-blue)
![LangGraph](https://img.shields.io/badge/LangGraph-agent-green)
![Streamlit](https://img.shields.io/badge/Streamlit-UI-red)
![Gemini](https://img.shields.io/badge/LLM-Gemini-orange)

**[Features](#-features) · [How it works](#-how-it-works) · [Setup](#-setup) · [Versions](#-versions-in-this-repo) · [Limitations](#-limitations)**

<!-- After deploying, remove the comment marks and add your link:
🚀 **[Live demo](https://YOUR-APP.streamlit.app)**
-->

## ✨ Features

- 📄 Ask questions about an uploaded PDF
- 🔎 Web search with DuckDuckGo
- 📈 Stock price lookup with Alpha Vantage
- 🧮 Calculator tool
- 💬 Multiple chats with automatic titles
- ⚡ Streamed replies with tool status

## 🧠 How it works

```mermaid
flowchart LR
    U[User] --> UI[Streamlit UI]
    UI --> A[LangGraph chat node]
    A -->|needs a tool| T[Tools]
    T --> A
    A -->|final answer| UI
    T --> S[Web search]
    T --> P[Stock price]
    T --> C[Calculator]
    T --> R[PDF retriever: FAISS]
    A <--> DB[(SQLite history)]
```

<details>
<summary><b>📄 What happens when you upload a PDF?</b></summary>

1. `PyPDFLoader` reads the pages.
2. The text is split into chunks of up to 1500 characters, with up to 150 overlapping.
3. Gemini creates an embedding for each chunk.
4. FAISS stores them in a separate index for that chat.
5. For a question about the PDF, the agent can retrieve the 4 closest chunks.

</details>

## 🚀 Setup

**You need:** Python 3.11+, a Google Gemini API key and an Alpha Vantage API key.

<details open>
<summary><b>1. Clone the repository</b></summary>

```bash
git clone https://github.com/souravk03/YOUR-REPO.git
cd YOUR-REPO
```

</details>

<details>
<summary><b>2. Create a virtual environment</b></summary>

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

</details>

<details>
<summary><b>3. Install dependencies</b></summary>

```bash
pip install -r requirements.txt
```

</details>

<details>
<summary><b>4. Add your API keys</b></summary>

Create a `.env` file in the project folder:

```env
GOOGLE_API_KEY=your-key
ALPHAVANTAGE_API_KEY=your-key
```

Never commit this file.

</details>

<details>
<summary><b>5. Run the app</b></summary>

```bash
streamlit run streamlit_rag_frontend.py
```

</details>

## 🗂 Versions in this repo

The project was built in stages. Each frontend has a matching backend.

| Run this | What it shows |
|---|---|
| `streamlit_frontend.py` | Basic chat with in-memory history |
| `streamlit_database_frontend.py` | SQLite history and streaming |
| `streamlit_mcp_frontend.py` | Async agent with MCP tools |
| `streamlit_rag_frontend.py` | **Main app:** PDF RAG and tools |

`main.py` is a small local MCP server with `add` and `multiply` tools. Before running the MCP version, update its path in `langgraph_mcp_backend.py`.

## ⚠️ Limitations

- PDF indexes are held in memory, so PDFs must be uploaded again after a restart.
- There is no user login.

## 👤 Author

**Sourav Kumar** · [GitHub](https://github.com/souravk03) · [LinkedIn](https://linkedin.com/in/sourav-kumar-aiml)
