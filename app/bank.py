"""Question bank and lightweight resume topic selection."""
import json,re
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
QUESTIONS=json.loads((ROOT/"data/questions.json").read_text(encoding="utf-8"))
TOPICS=tuple(dict.fromkeys(q["topic"] for q in QUESTIONS))
KEYWORDS={
"Python":["python","pandas","numpy","fastapi","decorator","generator"],
"OOP":["object oriented","oop","class","java","encapsulation"],
"Machine Learning":["machine learning","scikit-learn","sklearn","classification","regression","tf-idf"],
"Deep Learning":["deep learning","pytorch","tensorflow","neural network","cnn"],
"Transformers":["transformer","attention","bert","tokenizer"],
"LLMs":["llm","large language model","ollama","prompt engineering","llama"],
"RAG":["rag","retrieval augmented generation","faiss","embedding","vector search"],
"AI Agents":["ai agent","agentic","tool calling","agent orchestration"],
}
def select_topics(text):
    lower=text.casefold()
    counts={topic:sum(bool(re.search(r"(?<!\w)"+re.escape(word)+r"(?!\w)",lower)) for word in words) for topic,words in KEYWORDS.items()}
    return [t for t in sorted(TOPICS,key=lambda t:-counts[t]) if counts[t]>0] or list(TOPICS)

def choose_question(topics, level, asked, preferred=None):
    pool=[q for q in QUESTIONS if q["topic"] in topics and q["id"] not in asked]
    if not pool:return None
    # Prefer a topic follow-up after a weak answer; otherwise alternate to broaden coverage.
    seen=Counter(q['topic'] for q in QUESTIONS if q['id'] in asked)
    return min(pool,key=lambda q:(0 if preferred and q['topic']==preferred else 1,seen[q['topic']] if not preferred else 0,abs(q['difficulty']-level),q['id']))

def public_question(q):
    return {k:q[k] for k in ("id","topic","difficulty","question")}

def get_question(id):
    return next(q for q in QUESTIONS if q["id"]==id)
