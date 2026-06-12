# System Architecture Diagram
This document outlines the system architecture for "The Sovereign Syndicator", ready to be included in your final Master's report.

## Multi-Agent Graph Flow

```mermaid
flowchart TD
    %% Define Styles
    classDef orchestrator fill:#6d28d9,stroke:#4c1d95,stroke-width:2px,color:#fff
    classDef agent fill:#3b82f6,stroke:#1d4ed8,stroke-width:2px,color:#fff
    classDef gate fill:#f59e0b,stroke:#b45309,stroke-width:2px,color:#fff
    classDef publisher fill:#10b981,stroke:#047857,stroke-width:2px,color:#fff
    classDef api fill:#475569,stroke:#1e293b,stroke-width:1px,color:#fff

    User((User Input)) -->|Topic & Platforms| O[Orchestrator Node]:::orchestrator
    
    O --> R[Researcher Node<br>Tavily Search]:::agent
    R -.->|API Call| TavilyAPI[(Tavily Web Search)]:::api
    
    R --> D[Draft Creator Node<br>GPT-4o-mini]:::agent
    D -.->|LLM Call| GPT[(OpenAI API)]:::api
    
    D --> V[Reviewer Node<br>Validation & Audit]:::agent
    V -.->|Self-Correction<br>Feedback| D
    
    V -->|Pass / Max Retries| G{Human Approval Gate<br>Streamlit UI}:::gate
    
    G -->|Reject| Drop[Discard Draft]
    G -->|Approve| P1[LinkedIn Publisher]:::publisher
    G -->|Approve| P2[X/Twitter Publisher]:::publisher
    G -->|Approve| P3[Discord Publisher]:::publisher
    
    P1 -.->|MCP/API| LI[(LinkedIn UGC API)]:::api
    P2 -.->|MCP/API| TW[(Twitter v2 API)]:::api
    P3 -.->|Webhook| DC[(Discord Webhook API)]:::api
    
    P1 --> End((END))
    P2 --> End
    P3 --> End
```

## Description of Subsystems
1. **Orchestrator**: Manages state structure and decides initial flow.
2. **Researcher**: Uses Tavily via MCP definition to gather top N academically-grounded search results.
3. **Draft Creator**: Formats specific LLM prompts based on the desired persona (CS Grad Student) and targets specific platform formats.
4. **Reviewer**: Evaluates against predefined hard constraints (length, hashtag count) and LLM-as-a-judge qualitative constraints (hallucinations, buzzwords). Triggers the retry loop if checks fail.
5. **Human Gate**: Streamlit-based lock that stops publication until a human accepts the drafts, fulfilling the Human-in-the-Loop (HITL) safety condition.
6. **Publishers**: Dedicated agents capable of posting formatted data directly to their respective developer APIs.
