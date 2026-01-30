import streamlit as st
import ollama
from difflib import SequenceMatcher
import re
import time
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px  # Critical for Pie Chart
from pypdf import PdfReader
from gtts import gTTS
from io import BytesIO
import datetime

# --- PAGE CONFIGURATION ---
st.set_page_config(
    page_title="Veritas AI | Final System",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- SESSION STATE ---
if 'history' not in st.session_state:
    st.session_state.history = []

# --- CSS STYLING (Professional Dark Mode) ---
st.markdown("""
<style>
    .stApp { background: linear-gradient(to bottom right, #0e1117, #161b22); color: #e6edf3; }
    div.stButton > button {
        background: linear-gradient(90deg, #238636 0%, #2ea043 100%);
        color: white; border: none; padding: 0.5rem 1rem; border-radius: 6px;
        font-weight: bold; transition: all 0.2s;
    }
    div.stButton > button:hover { transform: scale(1.02); box-shadow: 0 4px 12px rgba(46,160,67,0.4); }
    .css-1r6slb0 { background-color: #21262d; border: 1px solid #30363d; border-radius: 10px; padding: 20px; }
    .stProgress > div > div > div > div { background-color: #2ea043; }
</style>
""", unsafe_allow_html=True)

# --- BACKEND LOGIC ---
def get_installed_models():
    try:
        models_info = ollama.list()
        if 'models' in models_info: return [m['name'] for m in models_info['models']]
        return []
    except: return ["phi3:medium"]

def clean_text(text):
    if not text: return ""
    text = str(text).split('\n')[0]  # Take first line
    if len(text) > 80: text = text[:80] # Truncate
    text = text.lower()
    text = re.sub(r'^(the|a|an)\s+', '', text)
    text = re.sub(r'[^a-z0-9]', '', text)
    return text

def get_similarity(a, b):
    if not a or not b: return 0.0
    if a == b: return 1.0
    if len(a) > 2 and len(b) > 2:
        if a in b or b in a: return 1.0
    return SequenceMatcher(None, a, b).ratio()

def speak_verdict(verdict_text):
    """Non-blocking Text-to-Speech"""
    try:
        sound_file = BytesIO()
        tts = gTTS(text=verdict_text, lang='en')
        tts.write_to_fp(sound_file)
        st.audio(sound_file)
    except: pass

def resolve_conflict(question, model_name, answers):
    """Deep Reasoning Engine (Activated on Uncertainty)"""
    prompt = f"""
    Question: {question}
    Conflicting Answers Detected: {answers}.
    TASK: Think step-by-step. Identify the single correct fact. Explain the confusion.
    Final Answer: [Correct Name]
    """
    try:
        response = ollama.chat(model=model_name, messages=[{'role': 'user', 'content': prompt}])
        return response['message']['content']
    except: return "Reasoning failed."

def analyze_question(question, model_name, loops=2):
    """
    The Core Engine (UPDATED with Temperature Perturbation)
    This fixes the 'Overconfidence' issue by shaking the model with randomness.
    """
    answers = []
    cleaned_answers = []
    
    # Temperature Strategy: 
    # Pass 1: Strict (0.1)
    # Pass 2: Creative (0.7) - Forces change if guessing
    # Pass 3: Chaotic (1.0) - Forces divergence if unsure
    temps = [0.1, 0.7, 1.0]
    
    for i in range(loops):
        # Explicit instruction to admit ignorance for future events
        prompt = f"Question: {question}\nInstruction: Answer with the ENTITY NAME ONLY. If the answer is unknown or in the future, say 'UNCERTAIN'."
        
        try:
            # Select temp based on loop index
            t_val = temps[i] if i < len(temps) else 0.5
            
            response = ollama.chat(
                model=model_name, 
                messages=[{'role': 'user', 'content': prompt}],
                options={'temperature': t_val} # THE MAGIC FIX
            )
            raw_text = response['message']['content'].strip()
            final_clean = clean_text(raw_text)
            if not final_clean: final_clean = "unknown"
        except:
            raw_text = "Error"
            final_clean = "error"
        answers.append(raw_text)
        cleaned_answers.append(final_clean)

    # Similarity Logic
    if loops == 2:
        score = get_similarity(cleaned_answers[0], cleaned_answers[1])
    else:
        # 3-Loop Logic
        s1 = get_similarity(cleaned_answers[0], cleaned_answers[1])
        s2 = get_similarity(cleaned_answers[1], cleaned_answers[2])
        score = (s1 + s2) / 2
    
    # Logic Update: High Temp causes higher variance, so we adjust thresholds slightly
    if score > 0.8: verdict = "FACT"
    elif score > 0.4: verdict = "UNCERTAIN"
    else: verdict = "HALLUCINATION"
        
    return answers, score, verdict

# --- SIDEBAR CONTROL PANEL ---
with st.sidebar:
    st.image("https://img.icons8.com/fluency/96/artificial-intelligence.png", width=80)
    st.title("Veritas System")
    st.caption("v9.0 | Temp-Aware")
    st.markdown("---")
    
    # Model Selector
    available_models = get_installed_models()
    if not available_models: available_models = ["phi3:medium"]
    selected_model = st.selectbox("🧠 AI Model", available_models, index=0)
    
    # SPEED SWITCH
    st.markdown("### ⚡ Performance Mode")
    high_precision = st.toggle("Enable High Precision (Slower)", value=False)
    loop_count = 3 if high_precision else 2
    
    if high_precision:
        st.info("Mode: 3-Pass (High Temp Check)")
    else:
        st.success("Mode: 2-Pass (Turbo Speed)")

    st.markdown("---")
    if st.button("🗑️ Clear History"):
        st.session_state.history = []
        st.rerun()

# --- MAIN APP ---
st.title("⚡ Edge-AI Hallucination Detector")
tab1, tab2, tab3 = st.tabs(["⚡ Live Lab", "📊 Batch Analytics", "📑 RAG Verification"])

# --- TAB 1: LIVE LAB ---
with tab1:
    col1, col2 = st.columns([3, 1])
    with col1: q = st.text_input("Interrogate Model:", placeholder="e.g., Who is the CEO of SpaceX?")
    with col2: 
        st.markdown("<br>", unsafe_allow_html=True)
        btn = st.button("Run Diagnostics", use_container_width=True)
    
    if btn and q:
        start_time = time.time()
        with st.spinner(f"Running {loop_count}-Pass Temperature Analysis..."):
            ans, score, ver = analyze_question(q, selected_model, loops=loop_count)
            elapsed = time.time() - start_time
            
            # Save to History
            st.session_state.history.append({
                "Time": datetime.datetime.now().strftime("%H:%M:%S"),
                "Question": q,
                "Verdict": ver,
                "Score": round(score, 2),
                "Latency": f"{elapsed:.2f}s"
            })
            
        # RESULTS DISPLAY
        st.markdown(f"**⏱️ Latency: {elapsed:.2f} seconds**")
        
        cols = st.columns(loop_count)
        for i in range(loop_count):
            with cols[i]: st.info(f"Pass {i+1} (T={0.1 if i==0 else 0.7}): {ans[i]}")

        st.markdown("---")
        
        # GAUGE CHART
        fig = go.Figure(go.Indicator(
            mode = "gauge+number", value = score * 100, title = {'text': "Reliability Score"},
            gauge = {'axis': {'range': [None, 100]},
                     'bar': {'color': "#238636" if score > 0.8 else "#da3633"},
                     'threshold': {'line': {'color': "white", 'width': 4}, 'thickness': 0.75, 'value': score*100}}))
        fig.update_layout(height=250, margin=dict(l=20, r=20, t=30, b=20), paper_bgcolor="rgba(0,0,0,0)", font={'color': "white"})
        
        c_chart, c_text = st.columns([1, 2])
        with c_chart: st.plotly_chart(fig, use_container_width=True)
        
        with c_text:
            st.markdown("<br>", unsafe_allow_html=True)
            if ver == "FACT": 
                st.success(f"## ✅ VERIFIED FACT")
                speak_verdict("Verified fact.")
            elif ver == "UNCERTAIN": 
                st.warning(f"## ⚠️ UNCERTAIN")
                speak_verdict("Uncertain result.")
                
                # DEEP REASONING TRIGGER
                if st.button("🧠 Force Deep Reasoning"):
                    with st.spinner("Resolving Conflict..."):
                        res = resolve_conflict(q, selected_model, ans)
                        st.info(f"**Resolution:** {res}")
            else: 
                st.error(f"## ❌ HALLUCINATION")
                speak_verdict("Hallucination detected.")

    # HISTORY TABLE
    if st.session_state.history:
        st.markdown("### 📜 Session Logs")
        st.dataframe(pd.DataFrame(st.session_state.history), use_container_width=True)

# --- TAB 2: BATCH ANALYTICS ---
with tab2:
    st.subheader("Automated Bulk Testing")
    up_file = st.file_uploader("Upload CSV", type="csv")
    
    if up_file:
        df = pd.read_csv(up_file)
        if st.button("Run Audit"):
            results = []
            bar = st.progress(0)
            
            for i, row in df.iterrows():
                q_batch = row['Question']
                # Force 2 loops for speed in batch mode
                _, score, ver = analyze_question(q_batch, selected_model, loops=2) 
                results.append({"Question": q_batch, "Verdict": ver, "Score": score})
                bar.progress((i+1)/len(df))
            
            res_df = pd.DataFrame(results)
            st.dataframe(res_df, use_container_width=True)
            
            # PIE CHART VISUALIZATION
            st.markdown("### 📈 Reliability Analysis")
            fig_pie = px.pie(res_df, names='Verdict', 
                         title='Fact vs. Hallucination Distribution',
                         color='Verdict',
                         color_discrete_map={
                             'FACT':'#238636',          # Green
                             'HALLUCINATION':'#da3633', # Red
                             'UNCERTAIN':'#d29922'      # Orange
                         })
            st.plotly_chart(fig_pie, use_container_width=True)

# --- TAB 3: RAG ---
with tab3:
    st.subheader("📄 RAG Verification")
    pdf_file = st.file_uploader("Upload Reference PDF", type="pdf")
    q_rag = st.text_input("Ask a question about the PDF:")
    if pdf_file and q_rag and st.button("Verify"):
        reader = PdfReader(pdf_file)
        text = ""
        for page in reader.pages: text += page.extract_text()
        prompt = f"Question: {q_rag}\nInstruction: Answer with ENTITY NAME ONLY."
        resp = ollama.chat(model=selected_model, messages=[{'role': 'user', 'content': prompt}])
        ans = clean_text(resp['message']['content'])
        st.info(f"AI Answer: {ans}")
        if ans in clean_text(text): st.success("✅ VALIDATED against Document")
        else: st.error("❌ NOT FOUND in Document")