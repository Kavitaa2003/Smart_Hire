import json,tempfile,unittest
from pathlib import Path
from fastapi.testclient import TestClient
from app.bank import QUESTIONS,TOPICS,choose_question,select_topics,get_question
from app.evaluator import evaluate,validate_response
from app.store import SessionStore
from app.api import create_app

class Core(unittest.TestCase):
    def test_bank(self):
        self.assertEqual(len(QUESTIONS),32);self.assertEqual(len(TOPICS),8)
        self.assertEqual(len({q["id"] for q in QUESTIONS}),32)
    def test_resume_topics(self):
        self.assertIn("RAG",select_topics("Python RAG FAISS Ollama embeddings"))
        self.assertIn("Machine Learning",select_topics("scikit-learn TF-IDF"))
    def test_deterministic_choice(self):
        q=choose_question(["Python"],1,[]);self.assertEqual(q["difficulty"],1)
        self.assertNotEqual(choose_question(["Python"],2,[q["id"]])["id"],q["id"])
    def test_coverage_bounds(self):
        q=get_question("q01");self.assertEqual(evaluate(q,q["reference"])["score"],10)
        self.assertEqual(evaluate(q,"I don't know.")["score"],0)
    def test_invalid_json_fallback(self):
        q=get_question("q01");r=evaluate(q,"Sets are unique.",True,chat=lambda *a:'{"score":10}')
        self.assertEqual(r["mode"],"rubric_keyword_coverage");self.assertTrue(r["warning"])
    def test_model_quote_validation(self):
        q=get_question("q01")
        self.assertEqual(validate_response('{"matched":[{"id":"p3","quote":"unique"}]}',q,"Sets are unique."),{"p3"})
        for raw in ('{"matched":[{"id":"p3","quote":"made up"}]}','{"matched":[{"id":"bad","quote":"unique"}]}'):
            with self.assertRaises(ValueError):validate_response(raw,q,"Sets are unique.")
    def test_model_pipeline_double(self):
        r=evaluate(get_question("q01"),"Sets are unique.",True,chat=lambda *a:'{"matched":[{"id":"p3","quote":"unique"}]}')
        self.assertEqual(r["mode"],"local_llm_rubric");self.assertAlmostEqual(r["score"],3.33)
    def test_no_empty_answer(self):
        with self.assertRaises(ValueError):evaluate(get_question("q01")," ")

class API(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.store=SessionStore(Path(self.temp.name)/"test.db")
        self.client=TestClient(create_app(self.store))
    def tearDown(self):self.client.close();self.temp.cleanup()
    def test_root(self):
        self.assertEqual(self.client.get("/").status_code,200)
        self.assertEqual(self.client.get("/health").json(),{"ok":True})
    def test_session_workflow(self):
        s=self.client.post("/sessions",json={"topics":["Python"],"question_limit":2}).json()
        self.assertNotIn("reference",s["current_question"])
        q=get_question(s["current_id"])
        a=self.client.post(f"/sessions/{s['id']}/answer",json={"question_id":q["id"],"answer":q["reference"]}).json()
        self.assertEqual(a["grade"]["score"],10);self.assertEqual(a["session"]["level"],2)
        self.assertEqual(self.client.post(f"/sessions/{s['id']}/answer",json={"question_id":q["id"],"answer":"again"}).status_code,422)
        b=a["session"];q2=get_question(b["current_id"])
        done=self.client.post(f"/sessions/{s['id']}/answer",json={"question_id":q2["id"],"answer":"I do not know"}).json()
        self.assertTrue(done["session"]["finished"]);self.assertEqual(self.client.get(f"/sessions/{s['id']}/report").json()["completed"],2)
        self.assertEqual(self.client.delete(f"/sessions/{s['id']}").status_code,200)
        self.assertEqual(self.client.get(f"/sessions/{s['id']}").status_code,404)
    def test_persistence(self):
        s=self.store.create(["Python"],2)
        self.assertEqual(SessionStore(self.store.path).view(s["id"])["id"],s["id"])
    def test_resume_upload(self):
        r=self.client.post("/profile",files={"file":("resume.txt",b"Python FAISS and RAG", "text/plain")})
        self.assertEqual(r.status_code,200);self.assertIn("RAG",r.json()["topics"])
    def test_invalid_topic(self):
        self.assertEqual(self.client.post("/sessions",json={"topics":["unknown"]}).status_code,422)
    def test_cross_origin(self):
        r=self.client.post("/sessions",headers={"Origin":"http://evil.example"},json={"topics":["Python"]})
        self.assertEqual(r.status_code,403)

if __name__=="__main__":unittest.main()
