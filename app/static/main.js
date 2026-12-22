const $=id=>document.getElementById(id);
let session=null;
async function api(path,method="GET",data=null){
 const request={method,headers:{}};if(data instanceof FormData){request.body=data;}else if(data!==null){request.headers["Content-Type"]="application/json";request.body=JSON.stringify(data);}
 const r=await fetch(path,request);let result;try{result=await r.json()}catch{throw new Error("Local API did not return a valid response.");}
 if(!r.ok)throw new Error(typeof result.detail==="string"?result.detail:"Invalid request.");return result;
}
function status(message){$("status").textContent=message}
function topics(){return [...$("topics").querySelectorAll("input:checked")].map(x=>x.value)}
function show(s){session=s;localStorage.setItem("smarthire-session",s.id);$("progress").textContent=s.history.length+" / "+s.limit;$("sessionActions").hidden=false;
 $("questionArea").hidden=s.finished;if(s.current_question){$("topic").textContent=s.current_question.topic+" · Level "+s.current_question.difficulty;$("question").textContent=s.current_question.question;$("answer").value="";status("Answer the current question.");}else status("Interview complete. Download your practice report.");
 if(s.history.length){const last=s.history.at(-1).grade;feedback(last)}else $("feedback").hidden=true;
}
function fillList(id,items){const node=$(id);node.replaceChildren(...items.map(x=>{const li=document.createElement("li");li.textContent=x;return li;}))}
function feedback(g){$("feedback").hidden=false;$("score").textContent=g.score.toFixed(2)+" / 10";$("mode").textContent=g.mode.replaceAll("_"," ")+" — practice only";$("warning").textContent=g.warning||g.feedback;fillList("matched",g.matched_points.length?g.matched_points:["None detected"]);fillList("missing",g.missing_points.length?g.missing_points:["None detected"]);$("reference").textContent=g.reference_answer;}
async function act(button,callback){button.disabled=true;try{await callback()}catch(e){status(e.message)}finally{button.disabled=false}}
$("start").onclick=()=>act($("start"),async()=>{if(!topics().length)throw Error("Choose at least one topic.");show(await api("/sessions","POST",{topics:topics(),question_limit:Number($("limit").value)}));});
$("resumeSession").onclick=()=>act($("resumeSession"),async()=>{const id=localStorage.getItem("smarthire-session");if(!id)throw Error("No saved session on this browser.");show(await api("/sessions/"+id));});
$("submit").onclick=()=>act($("submit"),async()=>{if(!$("answer").value.trim())throw Error("Please enter an answer.");status("Evaluating locally…");const r=await api("/sessions/"+session.id+"/answer","POST",{question_id:session.current_id,answer:$("answer").value,use_llm:$("llm").checked});show(r.session);});
$("suggest").onclick=()=>act($("suggest"),async()=>{if(!$("resume").files[0])throw Error("Select a resume first.");const data=new FormData();data.append("file",$("resume").files[0]);const r=await api("/profile","POST",data);for(const x of $("topics").querySelectorAll("input"))x.checked=r.topics.includes(x.value);status("Topics suggested from resume keywords. Review before starting.");});
$("report").onclick=()=>act($("report"),async()=>{const report=await api("/sessions/"+session.id+"/report");const url=URL.createObjectURL(new Blob([JSON.stringify(report,null,2)],{type:"application/json"}));const a=document.createElement("a");a.href=url;a.download="SmartHire-report.json";a.click();URL.revokeObjectURL(url);});
$("remove").onclick=()=>act($("remove"),async()=>{if(!confirm("Delete this local interview permanently?"))return;await api("/sessions/"+session.id,"DELETE");session=null;localStorage.removeItem("smarthire-session");$("questionArea").hidden=true;$("feedback").hidden=true;$("sessionActions").hidden=true;$("progress").textContent="";status("Deleted. Start a new interview.");});
(async()=>{try{for(const t of await api("/topics")){const label=document.createElement("label"),input=document.createElement("input");input.type="checkbox";input.value=t;input.checked=true;label.append(input,document.createTextNode(t));$("topics").append(label)}}catch(e){status(e.message)}})();
