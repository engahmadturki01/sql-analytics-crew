import os
import sqlite3
import streamlit as st
from dotenv import load_dotenv
from crewai import Agent, Crew, Process, Task
from crewai.tools import tool

load_dotenv()
DB_FILE = "company.db"

# -------------------------------------------------------------
# إعداد الصفحة وتطبيق تنسيقات مكملة نظيفة
# -------------------------------------------------------------
st.set_page_config(
    page_title="DataPulse AI | Autonomous Enterprise BI",
    page_icon="🔮",
    layout="wide",
    initial_sidebar_state="expanded"
)

# دعم اتجاه القراءة العربي وتحسين التباعد بدون كسر عناصر الإدخال
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800&family=JetBrains+Mono:wght@400;500&display=swap');
    
    html, body, [class*="css"] {
        font-family: 'Cairo', sans-serif !important;
    }
    
    /* بطاقات المؤشرات العلوية */
    div[data-testid="stMetric"] {
        background-color: #131D31 !important;
        border: 1px solid #23324D !important;
        border-radius: 10px !important;
        padding: 14px 18px !important;
    }
    div[data-testid="stMetricValue"] {
        color: #38BDF8 !important;
        font-weight: 800 !important;
    }
    
    /* جعل الزر عريضاً وواضحاً تماماً بدون قطع النص */
    .stButton button {
        width: 100% !important;
        padding: 10px 24px !important;
        font-weight: 700 !important;
        font-size: 1rem !important;
        border-radius: 8px !important;
        margin-top: 10px !important;
    }
    
    /* شارة النظام */
    .brand-badge {
        display: inline-block;
        padding: 3px 10px;
        border-radius: 20px;
        background: rgba(99, 102, 241, 0.2);
        color: #818CF8;
        border: 1px solid rgba(99, 102, 241, 0.4);
        font-size: 0.75rem;
        font-weight: 700;
        margin-bottom: 6px;
    }
    
    code, pre {
        font-family: 'JetBrains Mono', monospace !important;
    }
</style>
""", unsafe_allow_html=True)

# -------------------------------------------------------------
# القائمة الجانبية (Sidebar)
# -------------------------------------------------------------
with st.sidebar:
    st.markdown("""
        <div style="padding-bottom: 10px;">
            <span class="brand-badge">ENTERPRISE SYSTEM</span>
            <h2 style="margin: 0; font-size: 1.3rem; font-weight: 800; color: #FFFFFF;">DataPulse Core</h2>
            <p style="margin: 0; font-size: 0.8rem; color: #94A3B8;">Autonomous Multi-Agent Database Fabric</p>
        </div>
    """, unsafe_allow_html=True)
    
    st.markdown("### 🔑 إعدادات مزود الذكاء الاصطناعي")
    
    provider = st.selectbox(
        "مزود الخدمة النشط:",
        ["Google Gemini", "Groq (High-Speed)", "OpenAI"],
        index=0
    )
    
    default_key = ""
    if "Gemini" in provider:
        default_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or ""
        default_model = "gemini/gemini-3.5-flash-lite"
    elif "Groq" in provider:
        default_key = os.getenv("GROQ_API_KEY") or ""
        default_model = "groq/llama-3.3-70b-versatile"
    else:
        default_key = os.getenv("OPENAI_API_KEY") or ""
        default_model = "gpt-4o-mini"
        
    custom_api_key = st.text_input(
        "مفتاح الـ API:",
        value=default_key,
        type="password"
    )
    
    model_name = st.text_input(
        "معرف النموذج (Model):",
        value=default_model
    )
    
    if custom_api_key:
        if "Gemini" in provider:
            os.environ["GEMINI_API_KEY"] = custom_api_key
            os.environ["GOOGLE_API_KEY"] = custom_api_key
        elif "Groq" in provider:
            os.environ["GROQ_API_KEY"] = custom_api_key
        elif "OpenAI" in provider:
            os.environ["OPENAI_API_KEY"] = custom_api_key
        st.success("🟢 المفتاح نشط والمحرك جاهز")
    else:
        st.error("🔴 يرجى تزويد مفتاح API")

    st.markdown("---")
    
    st.markdown("### 🗄️ معاينة جداول البيانات")
    try:
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name != 'sqlite_sequence';")
        tables = [row[0] for row in c.fetchall()]
        conn.close()
        
        selected_table = st.selectbox("اختر جدولاً لمعاينته:", tables)
        if selected_table:
            conn = sqlite3.connect(DB_FILE)
            cursor = conn.cursor()
            cursor.execute(f"SELECT * FROM {selected_table} LIMIT 4")
            rows = cursor.fetchall()
            col_names = [d[0] for d in cursor.description]
            conn.close()
            st.dataframe({col_names[i]: [r[i] for r in rows] for i in range(len(col_names))}, use_container_width=True)
    except Exception as e:
        st.error(f"خطأ في قراءة الجدول: {e}")

# -------------------------------------------------------------
# أدوات الوكلاء البرمجية (Custom Tools)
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

def transcribe_audio_file(audio_bytes):
    """تفريغ الأوامر الصوتية بدقة"""
    try:
        import google.genai as genai
        client = genai.Client()
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=[
                genai.types.Part.from_bytes(data=audio_bytes, mime_type='audio/wav'),
                "Transcribe this speech accurately. Return only the transcription text, nothing else."
            ]
        )
        return response.text.strip()
    except Exception as e:
        st.error(f"خطأ أثناء تفريغ الصوت: {e}")
        return ""

# -------------------------------------------------------------
# الترويسة الرئيسية ولوحة الإحصاءات العلوية
# -------------------------------------------------------------
st.title("منصة تحليل قواعد البيانات الذاتية")
st.markdown("معمارية ذكاء اصطناعي متعددة الوكلاء لتحويل الاستفسارات الطبيعية (صوتية أو نصية) إلى عمليات SQL آمنة مع تقارير متزامنة لغوياً.")

m_col1, m_col2, m_col3, m_col4 = st.columns(4)
with m_col1:
    conn = sqlite3.connect(DB_FILE)
    c_count = conn.execute("SELECT COUNT(*) FROM customers").fetchone()[0]
    conn.close()
    st.metric(label="إجمالي العملاء", value=c_count, delta="Accounts")

with m_col2:
    conn = sqlite3.connect(DB_FILE)
    p_count = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    conn.close()
    st.metric(label="أصناف المنتجات", value=p_count, delta="Catalog")

with m_col3:
    conn = sqlite3.connect(DB_FILE)
    rev_total = conn.execute("SELECT SUM(total_amount) FROM orders WHERE order_status = 'Completed'").fetchone()[0] or 0
    conn.close()
    st.metric(label="الإيرادات المكتملة", value=f"${rev_total:,.2f}", delta="Completed")

with m_col4:
    st.metric(label="حالة الوكلاء", value="2 Active Agents", delta="Ready")

st.markdown("---")

# -------------------------------------------------------------
# نافذة استقبال الأوامر (صوت / نص)
# -------------------------------------------------------------
tab_voice, tab_text = st.tabs(["🎙️ الأوامر الصوتية (Voice)", "⌨️ الاستعلام النصي (Text)"])
prompt_input = ""

with tab_voice:
    st.write("سجّل استفسارك بصوتك عبر المايكروفون (بالعربية أو الإنجليزية):")
    audio_data = st.audio_input("تسجيل استفسار صوتي")
    if audio_data:
        with st.spinner("⚡ جاري تفريغ الصوت وفهم السؤال..."):
            prompt_input = transcribe_audio_file(audio_data.read())
            if prompt_input:
                st.success(f"🗣️ السؤال الملتقط: {prompt_input}")

with tab_text:
    text_val = st.text_input(
        "اكتب سؤالك لقاعدة البيانات هنا:",
        value=prompt_input,
        placeholder="مثال: من هو العميل الأكثر إنفاقاً؟ أو List revenue per country"
    )
    if text_val:
        prompt_input = text_val

execute_button = st.button("🚀 تشغيل الفريق التحليلي وتنفيذ الاستعلام", type="primary")

# -------------------------------------------------------------
# التنفيذ وعرض النتائج
# -------------------------------------------------------------
if execute_button:
    if not custom_api_key.strip():
        st.error("⚠️ يرجى تزويد مفتاح API نشط في الشريط الجانبي أولاً.")
    elif not prompt_input.strip():
        st.warning("⚠️ يرجى إدخال سؤال نصي أو تسجيل استفسار صوتي للبدء.")
    else:
        st.markdown("---")
        status_box = st.status("🔮 جاري تهيئة الوكلاء ومزامنة المهام...", expanded=True)
        
        sql_architect = Agent(
            role="Principal Database Architect",
            goal="Understand questions in Arabic or English, inspect schema, and generate valid optimized SQL.",
            backstory="Senior Database Architect specializing in relational schemas, indexing, and optimal joins.",
            tools=[get_db_schema],
            llm=model_name,
            verbose=True
        )

        dba_analyst = Agent(
            role="Database Administrator & Data Analyst",
            goal="Validate query safety, execute it, and provide executive insights. Detect user language and match it strictly.",
            backstory="Expert DBA ensuring read-only safety while producing clear business metrics in user language.",
            tools=[run_safe_sql],
            llm=model_name,
            verbose=True
        )

        task_desc_1 = (
            f"Carefully parse the user question: '{prompt_input}'. "
            "Inspect the database schema using your tool. Then, write an optimized SQL query that accurately extracts the data."
        )

        task_generate_sql = Task(
            description=task_desc_1,
            expected_output="A single clean SQL query string without markdown code fences.",
            agent=sql_architect
        )

        task_desc_2 = (
            f"User original question: '{prompt_input}'. "
            "Take the generated SQL query from the architect. Validate its safety, "
            "execute it using the 'Safe Read-Only SQL Executor' tool, and interpret the returned rows to answer the question. "
            "STRICT LANGUAGE RULE: If the user asked in Arabic, write the full executive summary in professional Arabic. "
            "If the user asked in English, write the full executive summary in professional English. Clearly highlight exact numbers."
        )

        task_execute_and_analyze = Task(
            description=task_desc_2,
            expected_output="An executive summary detailing exact figures, written in the EXACT same language as the user's question.",
            agent=dba_analyst
        )

        crew = Crew(
            agents=[sql_architect, dba_analyst],
            tasks=[task_generate_sql, task_execute_and_analyze],
            process=Process.sequential,
            verbose=True
        )

        status_box.update(label="الوكيل 1: يقوم بفحص بنية الجداول وصياغة استعلام SQL الأمثل...", state="running")
        result = crew.kickoff()
        status_box.update(label="الوكيل 2: نفّذ الاستعلام واكتمل التحليل النهائي بنجاح!", state="complete")

        st.markdown("### 📊 مخرجات التحليل التنفيذي")
        
        sql_output = task_generate_sql.output.raw if hasattr(task_generate_sql, 'output') else "SELECT ..."
        
        res_col1, res_col2 = st.columns(2, gap="medium")
        
        with res_col1:
            st.markdown("#### 💻 استعلام SQL المنفذ")
            st.code(sql_output, language="sql")

        with res_col2:
            st.markdown("#### 📈 التقرير التنفيذي")
            st.info(str(result))