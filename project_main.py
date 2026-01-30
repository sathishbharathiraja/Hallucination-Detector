import ollama
from difflib import SequenceMatcher
import re
import sys

# 1. CONFIGURATION
MODEL_NAME = "phi3:medium"

def check_connection():
    """Ensures Ollama is running before we start."""
    print(f"🔄 Connecting to Edge AI ({MODEL_NAME})...")
    try:
        ollama.list()
        print("✅ Connection Successful. GPU Ready.")
    except Exception:
        print("\n❌ CRITICAL ERROR: Could not connect to Ollama.")
        print("   -> Open a new terminal and type: ollama serve")
        sys.exit(1)

def clean_text(text):
    """
    The 'Muzzle': Forces text to be simple and short.
    """
    if not text: return ""
    
    # FIX 1: Take only the first line! (Ignores "Explanation: ...")
    text = text.split('\n')[0]
    
    # FIX 2: If it's still too long (AI yapping), cut it off at 30 chars
    if len(text) > 30:
        text = text[:30]

    text = text.lower()
    # Remove 'the', 'a' from start
    text = re.sub(r'^(the|a|an)\s+', '', text)
    # Remove special chars (keeps only letters/numbers)
    text = re.sub(r'[^a-z0-9]', '', text)
    
    return text

def get_similarity(a, b):
    """
    Smart Logic: Handles 'Musk' vs 'Elon Musk'
    """
    if not a or not b: return 0.0
    if a == b: return 1.0
    
    # Substring Match (The Musk Fix)
    if len(a) > 2 and len(b) > 2:
        if a in b or b in a:
            return 1.0
            
    return SequenceMatcher(None, a, b).ratio()

def detect_hallucination(question):
    print(f"\n🔎 ANALYZING: '{question}'")
    print("------------------------------------------------")
    
    cleaned_answers = []
    
    for i in range(3):
        # Strict Instruction
        prompt = f"Question: {question}\nInstruction: Answer with the ENTITY NAME ONLY. One word. Do not explain."
        
        try:
            print(f"   -> Asking internal model (Attempt {i+1}/3)...")
            response = ollama.chat(model=MODEL_NAME, messages=[
                {'role': 'user', 'content': prompt}
            ])
            
            raw_text = response['message']['content'].strip()
            
            # Use the "Muzzle" cleaner
            final_clean = clean_text(raw_text)
            
            # Fallback: If AI gives empty text, mark as unknown
            if not final_clean: final_clean = "unknown"
            
            cleaned_answers.append(final_clean)
            print(f"      (Logic sees: '{final_clean}')") 
            
        except Exception as e:
            print(f"   ⚠️ Error: {e}")
            cleaned_answers.append("error")

    # ANALYSIS
    score1 = get_similarity(cleaned_answers[0], cleaned_answers[1])
    score2 = get_similarity(cleaned_answers[1], cleaned_answers[2])
    avg_consistency = (score1 + score2) / 2

    # REPORT
    print("\n📊 FINAL REPORT")
    print(f"   Consistency Score: {avg_consistency:.2f}")
    
    if avg_consistency > 0.7: 
        print("   ✅ VERDICT: FACT (High Confidence)")
    else:
        print("   ❌ VERDICT: HALLUCINATION RISK (Inconsistent Answers)")
    print("------------------------------------------------")

# USER INTERFACE
if __name__ == "__main__":
    check_connection()
    while True:
        try:
            user_input = input("\n📝 Enter a question (or 'exit'): ")
            if user_input.lower() in ['exit', 'quit']: break
            detect_hallucination(user_input)
        except KeyboardInterrupt:
            break