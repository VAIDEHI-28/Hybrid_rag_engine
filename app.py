from dotenv import load_dotenv
load_dotenv()

import pandas as pd
import json

# -----------------------------
# Core Imports
# -----------------------------
from data.loader import load_excel_files
from schema.schema_builder import build_schema
from core.planner import Planner
from core.analytics_engine import AnalyticsEngine
from llm.llm_client import generate

# -----------------------------
# RAG Imports
# -----------------------------
from rag.schema_docs import build_schema_docs
from rag.dataset_summary import build_dataset_summary
from rag.embeddings import embed
from rag.vectorstore import VectorStore
from rag.retriever import Retriever

# -----------------------------
# Referential Analytical Memory
# -----------------------------
last_query_state = None

def is_followup(question: str):
    q = question.lower().strip()
    return q in [
        "why", "why?", "explain", "explain?", "how", "how?", 
        "compare", "compare?", "what about this", "what about it",
        "more details", "details"
    ]

# -----------------------------
# Load Planner Prompt
# -----------------------------
with open("prompts/planner_prompt.txt", "r", encoding="utf-8") as f:
    planner_prompt = f.read()

# -----------------------------
# Load Excel Files
# -----------------------------
excel_files = ["data/uploads/large_supply_chain_dataset_01.xlsx"]
df = load_excel_files(excel_files)

print("\n📊 DATA LOADED")
print(df.head())
print()

# -----------------------------
# Build Semantic Schema
# -----------------------------
schema = build_schema(df)

print("🧠 SEMANTIC SCHEMA")
for k, v in schema.items():
    print(f"{k} → {v}")
print()

# -----------------------------
# Initialize Planner + Analytics
# -----------------------------
planner = Planner(schema, planner_prompt)
engine = AnalyticsEngine(df, schema)

# -----------------------------
# Build RAG Memory
# -----------------------------
print("📚 Building RAG memory...")

schema_docs = build_schema_docs(schema)
dataset_doc = build_dataset_summary(df)

rag_texts = schema_docs + [dataset_doc]

# Protect against Gemini quota crash
try:
    rag_embeddings = embed(rag_texts)
except Exception as e:
    print("⚠️ Embeddings unavailable (Gemini quota). RAG disabled.")
    rag_embeddings = None

if rag_embeddings:
    vectorstore = VectorStore(rag_embeddings, rag_texts)
    retriever = Retriever(vectorstore)
else:
    retriever = None

print("\n🧠 Hybrid RAG Engine Ready!")
print("Type 'exit' to quit.\n")

# -----------------------------
# Interactive Loop
# -----------------------------
while True:
    question = input("Ask a question: ").strip()

    if question.lower() == "exit":
        print("👋 Exiting.")
        break

    # -----------------------------
    # Follow-up memory
    # -----------------------------
    if is_followup(question) and last_query_state:
        explain_prompt = f"""
You are a business analyst.

Previous question:
{last_query_state['question']}

Computed result:
{last_query_state['result']}

User follow-up:
{question}

Explain clearly what this means and why.
"""
        answer = generate(explain_prompt)
        print("\n", answer, "\n")
        continue

    # -----------------------------
    # Planner
    # -----------------------------
    plan = planner.plan(question)

    print("\n===== PLANNER OUTPUT =====")
    print(plan)
    print("==========================")

    # -----------------------------
    # EXPLAIN Queries (RAG)
    # -----------------------------
    if plan["type"] == "explain":
        if retriever is None:
            print("\n⚠️ RAG not available due to embedding quota.\n")
            continue

        context = retriever.get_context(question)

        prompt = f"""
You are a business analyst.

Context:
{context}

Question:
{question}

Explain clearly based only on the context.
"""

        answer = generate(prompt)
        print("\n", answer, "\n")
        continue

    # -----------------------------
    # ANALYTICS Queries
    # -----------------------------
    result = engine.run(plan)

    if result is None:
        print("\nNo data matches your question.\n")
        continue

    # Store analytical memory
    last_query_state = {
        "question": question,
        "plan": plan,
        "result": result
    }

    # -----------------------------
    # Explain numbers
    # -----------------------------
    explain_prompt = f"""
You are a financial analyst.

User question:
{question}

Computed result:
{result}

Explain this in clear business language.
Do not change numbers.
"""

    final_answer = generate(explain_prompt)
    print("\n", final_answer, "\n")
