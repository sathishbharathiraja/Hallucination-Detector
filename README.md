# 🔍 Veritas Edge: AI Hallucination Detection System

**Veritas Edge** is an advanced AI diagnostics tool designed to detect "hallucinations" (false information) in Large Language Models (LLMs). It uses **Self-Consistency logic** to cross-reference multiple AI responses and determine factual accuracy.

## 🚀 Key Features
* **Hallucination Detection:** Identifies when an AI is making up facts by comparing consistency across multiple generation attempts.
* **Self-Consistency Engine:** Queries the model (Gemini 1.5 Flash) multiple times with high temperature to test response stability.
* **Real-time Analytics:** Provides a "Consistency Score" and a verdict (Fact vs. Hallucination) instantly.
* **Streamlit UI:** A clean, user-friendly interface for testing queries.

## 🛠️ Tech Stack
* **Language:** Python 3.x
* **AI Model:** Google Gemini 1.5 Flash
* **Frontend:** Streamlit
* **Logic:** Multi-shot Self-Consistency Verification

## ⚙️ Installation

1.  **Clone the repository:**
    ```bash
    git clone [https://github.com/sathishbharathiraja/Hallucination-Detector.git](https://github.com/sathishbharathiraja/Hallucination-Detector.git)
    cd Hallucination-Detector
    ```

2.  **Install dependencies:**
    ```bash
    pip install streamlit google-generativeai
    ```

3.  **Configure API Key:**
    Open `app.py` and replace `YOUR_API_KEY_HERE` with your actual Google Gemini API Key.

## 🏃‍♂️ How to Run
Run the application using Streamlit:
```bash
streamlit run app.py
