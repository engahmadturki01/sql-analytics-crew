import os
import sqlite3
from dotenv import load_dotenv
from crewai import Agent, Crew, Process, Task
from crewai.tools import tool

load_dotenv()

DB_FILE = "company.db"

# -------------------------------------------------------------
# 1. الأدوات (Tools)
# -------------------------------------------------------------
@tool("Database Schema Inspector")
def get_db_schema() -> str:
    """Returns the SQL schema structure for all tables in the local database."""
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        cursor.execute("SELECT sql FROM sqlite_master WHERE type='table';")
        tables = cursor.fetchall()
        conn.close()
        return "\n\n".join([table[0] for table in tables if table[0] is not None])
    except Exception as error:
        return f"Error reading schema: {str(error)}"

@tool("Safe Read-Only SQL Executor")
def run_safe_sql(query: str) -> str:
    """Safely executes read-only SQL queries (SELECT) and returns column headers and rows."""
    cleaned = query.strip().rstrip(";")
    forbidden = ["drop", "delete", "insert", "update", "alter", "truncate", "grant"]
    
    if any(keyword in cleaned.lower().split() for keyword in forbidden):
        return "SECURITY REJECTION: Only read-only operations (SELECT) are authorized."
        
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        cursor.execute(cleaned)
        rows = cursor.fetchall()
        cols = [desc[0] for desc in cursor.description] if cursor.description else []
        conn.close()
        return f"Columns: {cols}\nReturned Rows ({len(rows)}):\n{rows}"
    except Exception as error:
        return f"Database Error: {str(error)}"

# -------------------------------------------------------------
# 2. إعداد النموذج والوكلاء
# -------------------------------------------------------------
MODEL_NAME = "gemini/gemini-3.5-flash-lite"

sql_architect = Agent(
    role="Principal Database Architect",
    goal="Understand questions asked in Arabic or English, inspect the schema, and construct valid, optimized SQL queries.",
    backstory="You specialize in relational data modeling, joins, and aggregations. You accurately translate Arabic and English requests into SQL.",
    tools=[get_db_schema],
    llm=MODEL_NAME,
    verbose=True
)

dba_analyst = Agent(
    role="Database Administrator & Data Analyst",
    goal="Validate SQL safety, execute it via execution tools, and translate raw tabular rows into clear, professional business insights in English.",
    backstory="You ensure data safety, run read-only queries, and summarize the data into clear, executive English reports regardless of the input language.",
    tools=[run_safe_sql],
    llm=MODEL_NAME,
    verbose=True
)

# -------------------------------------------------------------
# 3. إدخال السؤال والمهام
# -------------------------------------------------------------
if __name__ == "__main__":
    print("\n" + "="*50)
    user_question = input("📝 أدخل سؤالك لقاعدة البيانات (بالعربية): ")
    print("="*50 + "\n")

    task_generate_sql = Task(
        description=(
            f"Carefully parse the user question (which may be in Arabic): '{user_question}'. "
            f"Inspect the database schema using your tool. Then, write an optimized SQL query "
            f"that accurately extracts the requested data."
        ),
        expected_output="A single clean SQL query string without markdown fences.",
        agent=sql_architect
    )

    task_execute_and_analyze = Task(
        description=(
            "Take the generated SQL query from the architect. Validate its safety, "
            "execute it using the 'Safe Read-Only SQL Executor' tool, and interpret the returned rows to answer the question. "
            "Deliver the final executive summary entirely in professional English, clearly highlighting the key numbers and metrics."
        ),
        expected_output="An executive business summary written in clear, professional English detailing exact figures and insights.",
        agent=dba_analyst
    )

    crew = Crew(
        agents=[sql_architect, dba_analyst],
        tasks=[task_generate_sql, task_execute_and_analyze],
        process=Process.sequential,
        verbose=True
    )

    print("--- Processing query and running agents ---\n")
    result = crew.kickoff()
    print("\n================== Final Answer (English) ==================\n")
    print(result)