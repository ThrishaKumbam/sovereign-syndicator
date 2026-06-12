# 🏛️ The Sovereign Syndicator
**Autonomous Multi-Agent Thought Leadership System**

A final semester Master's project demonstrating a multi-agent system powered by LangGraph, OpenAI, and Tavily. The system autonomously researches industry trends and generates persona-specific thought leadership content for social media platforms (LinkedIn, Twitter/X, Discord).

---

> **⚠️ DEFAULT LOGIN CREDENTIALS**
> To access the Streamlit Dashboard at `http://localhost:8501`, use the following:
> - **Username**: `[Your own username]`
> - **Password**: `[Password]`

---

## 🔐 1. Authentication & Security (How Logins Work)

There are **two entirely separate layers of authentication** in this project:

1. **The Streamlit UI Login (`app.py`)**: This is an application-level gate. It prevents random users from accessing your dashboard and maliciously racking up OpenAI API charges on your credit card. *This login has absolutely nothing to do with your social media accounts.*
2. **The Social Media API Credentials (The `.env` file)**: These are the actual keys that allow the AI agents to physically post to LinkedIn, Twitter, and Reddit. You supply these globally in the backend via your `.env` file. 

If this application was set up for hundreds of users, the backend would use an OAuth database instead of a `.env` file to map specific User Logins to specific LinkedIn accounts. For this Master's demonstration, a single global `.env` file represents the "System Owner".

---

## 🔑 2. Obtaining Your API Keys

You must create a `.env` file in the root folder (or rename `.env.example` to `.env`) and add your keys.

### Essential Keys (Required)
The system **cannot run without these two keys** because they power the brain and the eyes of the agents:
1. **`OPENAI_API_KEY`**: 
   - Go to [platform.openai.com/api-keys](https://platform.openai.com/api-keys), create an account, and generate a new secret key. You will need a few dollars of credit in your account.
2. **`TAVILY_API_KEY`**: 
   - Go to [tavily.com](https://tavily.com/), sign up for a free account (which gives 1000 free searches/month), and grab your API key.

### Social Media Keys (Optional — Fallback to Mock)
If you **leave any of these blank**, the system will automatically enter **[MOCK MODE]** for that specific platform, simulating a successful post and generating a fake URL without crashing. Only fill these out when you are ready to post live to the internet.

* **LinkedIn (`LINKEDIN_ACCESS_TOKEN`)**: Go to LinkedIn Developer Portal, create an App, request "Share on LinkedIn" permissions, and generate an OAuth 2.0 Access Token.
* **X/Twitter (`TWITTER_API_KEY` etc.)**: Go to Twitter Developer Portal, create a Free Tier App, and generate your Consumer Keys and Authentication Tokens.
* **Discord (`DISCORD_WEBHOOK_URL`)**: Go to your Discord Server settings -> Integrations -> Webhooks, create a new webhook, and copy the URL. No API approval is required for this platform!

---

## 🛠️ 3. Automated Setup (Windows)

For the easiest setup experience on a fresh computer, double-click the `setup.bat` file in the main folder.

It will automatically:
1. Create a Python Virtual Environment (`.venv`).
2. Install all required dependencies from `requirements.txt`.
3. Create a `.env` configuration file from the template.

**Next step after running `setup.bat`**: Open the newly created `.env` file and add your `OPENAI_API_KEY` and `TAVILY_API_KEY`.

---

## 🚀 4. How to Run the System (Two Methods)

You can visualize and interact with this project in two different ways depending on what you want to demonstrate to your professor.

### Method A: Streamlit UI (Human-In-The-Loop Dashboard)
This is the consumer-facing application where a human approves the AI's drafts.

1. Open your terminal in the project folder and run:
   ```cmd
   .venv\Scripts\python.exe -m streamlit run app.py
   ```
2. Navigate to `http://localhost:8501`.
3. **Login Details:**
   - **Username:** `thrisha`
   - **Password:** `syndicator2025`

### Method B: LangGraph Studio (Agent Visualizer)
This shows the literal backend nodes, graphs, state mappings, and time-travel debugging. Perfect for demonstrating the technical infrastructure of the AI.

1. You must have **Docker Desktop** installed and running on your Windows machine.
2. Install the `langgraph-cli` if you haven't globally:
   ```cmd
   pip install langgraph-cli
   ```
3. Run the studio server:
   ```cmd
   langgraph dev
   ```
4. This will open a browser window to LangGraph Studio UI linked directly to the `src/graph.py` structure. You can type in an initial payload (e.g. `{"topic": "AI advancements"}`) and visually watch the nodes orchestrate and self-correct!

---

## 📊 5. Running Academic Metrics

This project includes an independent `evaluate.py` script. It processes a batch of test topics to provide latency benchmarks, failure/self-correction rates, and an LLM-as-a-judge score evaluating factual grounding and persona tone.

Run the evaluation engine in the terminal:
```cmd
.venv\Scripts\python.exe evaluate.py
```
This will output a formatted evaluation summary ready to be included in an academic report.

---

## Architecture Diagram
You can review the full node flow and system architecture details in the `Docs/Architecture.md` file.
