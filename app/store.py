"""Small local SQLite session store; no resume bytes retained."""
import sqlite3,json,uuid
from pathlib import Path
from threading import RLock
from app.bank import choose_question,get_question,public_question
from app.evaluator import evaluate

class SessionStore:
    def __init__(self,path,evaluator=evaluate):
        self.path=Path(path);self.path.parent.mkdir(parents=True,exist_ok=True);self.lock=RLock();self.evaluator=evaluator
        with self.connect() as c:c.execute("CREATE TABLE IF NOT EXISTS sessions (id TEXT PRIMARY KEY, payload TEXT NOT NULL)")
    def connect(self):return sqlite3.connect(self.path)
    def _load(self,id):
        with self.connect() as c:row=c.execute("SELECT payload FROM sessions WHERE id=?",(id,)).fetchone()
        if not row:raise KeyError("Session not found.")
        return json.loads(row[0])
    def _save(self,s):
        with self.connect() as c:c.execute("INSERT OR REPLACE INTO sessions VALUES (?,?)",(s["id"],json.dumps(s,ensure_ascii=False)))
    def view(self,id):
        s=self._load(id)
        return {**s,"current_question":public_question(get_question(s["current_id"])) if s["current_id"] else None}
    def create(self,topics,limit):
        q=choose_question(topics,1,[])
        if not q:raise ValueError("No question available.")
        s={"id":str(uuid.uuid4()),"topics":topics,"limit":limit,"level":1,"current_id":q["id"],"history":[],"finished":False}
        with self.lock:self._save(s)
        return self.view(s["id"])
    def answer(self,id,question_id,answer,use_llm):
        with self.lock:
            s=self._load(id)
            if s["finished"] or s["current_id"]!=question_id:raise ValueError("The question is no longer active.")
            q=get_question(question_id);grade=self.evaluator(q,answer,use_llm)
            s["history"].append({"question":public_question(q),"answer":answer,"grade":grade})
            # Adapt practice sequence, not an automated hiring decision.
            score=grade["score"];s["level"]=min(3,s["level"]+1) if score>=8 else max(1,s["level"]-1) if score<4 else s["level"]
            asked=[h["question"]["id"] for h in s["history"]]
            nxt=choose_question(s["topics"],s["level"],asked,q["topic"] if score<8 else None)
            s["finished"]=len(asked)>=s["limit"] or nxt is None
            s["current_id"]=None if s["finished"] else nxt["id"];self._save(s)
            return {"grade":grade,"session":self.view(id)}
    def report(self,id):
        s=self._load(id);h=s["history"];topics={}
        for row in h:topics.setdefault(row["question"]["topic"],[]).append(row["grade"]["score"])
        return {"session_id":id,"completed":len(h),"finished":s["finished"],"average":round(sum(x["grade"]["score"] for x in h)/len(h),2) if h else None,
                "topic_scores":{k:round(sum(v)/len(v),2) for k,v in topics.items()},"grading_modes":sorted(set(x["grade"]["mode"] for x in h)),"history":h,
                "note":"Practice feedback only. Scores are not validated hiring recommendations."}
    def delete(self,id):
        with self.lock,self.connect() as c:
            if not c.execute("DELETE FROM sessions WHERE id=?",(id,)).rowcount:raise KeyError("Session not found.")
