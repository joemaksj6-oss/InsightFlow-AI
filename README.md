# InsightFlow AI — Blueprint & Antigravity Starter Kit

**InsightFlow AI** is an **Autonomous AI Data Analytics Department** built in lightweight **Streamlit**, powered by a **Main Orchestrator (AI Manager)** coordinating **6 specialized agents** over a well-known historical dataset (**Sample Superstore Retail Sales**) with live **Historical vs. New Data** reactive analytics.

## Included Starter Kit Files

```text
InsightFlow AI/
├── description.md                      # Plain-English overview of what the project does & architecture
├── prd.md                              # Product Requirements Document (FRs, dataset spec, NFRs)
├── implementation.md                   # Technical architecture, PipelineContext & agent specs
├── AGENTS.md                           # Antigravity workspace rules
├── PROMPT.md                           # Copy-pasteable prompt to build the entire app in Antigravity
├── README.md                           # This guide & target file structure
└── .agents/
    └── skills/                         # Modular Antigravity skills discovered automatically
        ├── insightflow-orchestrator/
        │   └── SKILL.md
        ├── data-ingestion-cleaning/
        │   └── SKILL.md
        ├── analytics-bi-engine/
        │   └── SKILL.md
        ├── executive-insights-reporting/
        │   └── SKILL.md
        └── streamlit-lightweight-deploy/
            └── SKILL.md
```

## How to Build in Antigravity

1. Extract this `.zip` into your project folder (or open the folder directly if already extracted).
2. Open the folder in **Antigravity** — Antigravity automatically discovers `AGENTS.md` and `.agents/skills/*/SKILL.md`.
3. Open [PROMPT.md](./PROMPT.md), copy the prompt inside the code block, and paste it into Antigravity chat.
4. Once built, run locally with:
   ```bash
   pip install -r requirements.txt
   python data/generate_superstore_data.py
   streamlit run app.py
   ```
5. Deploy effortlessly to **Streamlit Community Cloud** by pointing it to `app.py` and `requirements.txt`.
"# InsightFlow-AI" 
"# InsightFlow-AI" 
"# InsightFlow-AI" 
