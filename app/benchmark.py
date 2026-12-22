"""Evaluate heuristic grade agreement on manually specified practice ranges."""
import argparse,json
from pathlib import Path
from app.bank import get_question,ROOT
from app.evaluator import evaluate
def run(cases,use_llm=False):
    rows=json.loads(Path(cases).read_text())
    details=[]
    for row in rows:
        result=evaluate(get_question(row["question_id"]),row["answer"],use_llm)
        details.append({**row,"score":result["score"],"mode":result["mode"],"within_range":row["min_score"]<=result["score"]<=row["max_score"],"warning":result["warning"]})
    return {"cases":len(details),"within_range":sum(x["within_range"] for x in details),"agreement":sum(x["within_range"] for x in details)/len(details),"local_llm_grades":sum(x["mode"]=="local_llm_rubric" for x in details),"details":details}
def main():
    parser=argparse.ArgumentParser();parser.add_argument("--llm",action="store_true");parser.add_argument("--output",type=Path,default=ROOT/"results/grade_benchmark.json")
    args=parser.parse_args();report=run(ROOT/"data/grade_cases.json",args.llm);args.output.write_text(json.dumps(report,indent=2)+"\n");print({k:v for k,v in report.items() if k!="details"})
if __name__=="__main__":main()
