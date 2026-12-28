"""Original, optional, ordinary textual pause. No induction, diagnosis, voice, sound or flashing."""
from pathlib import Path
from contextlib import closing
import hashlib,json,os,sqlite3,subprocess,uuid,random,shutil
P=Path(__file__).parent/"cain_r24"
BLOCKS=[
 ("Se estiver em um lugar seguro, reserve este momento para uma pausa. Você pode parar quando quiser.",
  "Escolha uma posição confortável, sem esforço. Mantenha os olhos abertos se preferir.",
  "Leia no seu ritmo, em um local seguro. Não há uma maneira certa de fazer esta pausa."),
 ("Observe uma forma e uma cor em um objeto cotidiano perto de você.",
  "Note um detalhe simples do ambiente, como a luz em uma parede.",
  "Perceba um ponto de apoio, como a cadeira ou a superfície sob os pés."),
 ("Se quiser, pense em uma tarefa pequena que gostaria de fazer depois.",
  "Considere algo cotidiano que apreciou hoje, sem precisar encontrar uma resposta.",
  "Escolha uma palavra neutra que descreva o momento, como tarde, luz ou janela."),
 ("Quando quiser, encerre a pausa e volte à sua atividade.",
  "Você pode terminar agora ou ficar alguns instantes em silêncio, por escolha própria.",
  "Retome seu ritmo normal quando estiver pronto. Esta foi apenas uma pausa textual.")
]
GOALS=("general","relax","focus","rest")
def sha(x):return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()
def call(path,data):
    n=Path(os.environ.get("ProgramFiles",r"C:\\Program Files"))/"nodejs/node.exe"
    if os.name!="nt":
        found=shutil.which("node")
        if not found:raise ValueError("Node.js local indisponível")
        n=Path(found).resolve()
    if not n.is_file():raise ValueError("Node.js local indisponível")
    for rel,h in json.loads((P/"MANIFEST.json").read_text(encoding="utf8")).items():
        f=(P/rel).resolve()
        if not f.is_relative_to(P.resolve()) or hashlib.sha256(f.read_bytes()).hexdigest()!=h:raise ValueError("CAIN integridade inválida")
    try:proc=subprocess.run([str(n),str(path)],input=json.dumps(data),text=True,encoding="utf8",capture_output=True,timeout=7,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    except subprocess.TimeoutExpired:raise ValueError("CAIN excedeu o tempo limite")
    if proc.returncode:raise ValueError("CAIN não conseguiu gerar alternativa")
    return json.loads(proc.stdout)
def connect(base):
    d=Path(base)/"cain-r24";d.mkdir(exist_ok=True,parents=True)
    db=sqlite3.connect(d/"hem-text.sqlite",timeout=5)
    db.execute("CREATE TABLE IF NOT EXISTS proposals (id TEXT PRIMARY KEY, goal TEXT, duration INTEGER, roles TEXT, steps TEXT)")
    db.execute("CREATE TABLE IF NOT EXISTS feedback (id TEXT PRIMARY KEY, useful INTEGER)")
    return db
def graph(db,goal):
    rows=[{"id":i,"roles":json.loads(r),"useful":bool(u)} for i,r,u in db.execute("SELECT p.id,p.roles,f.useful FROM proposals p JOIN feedback f ON p.id=f.id WHERE p.goal=? ORDER BY f.rowid DESC LIMIT 500",(goal,))]
    return call(Path(__file__).with_name("cain_pausa_graph.cjs"),{"goal":goal,"rows":rows})
def variants(base,goal,seconds,n):
    if goal not in GOALS or type(seconds) is not int or seconds not in (60,90,120) or type(n) is not int or not 1<=n<=3:raise ValueError("Opções fora dos limites")
    ticks=seconds//15
    # Known ordinary text template first; goal is preference metadata, not a health outcome.
    times=[1+(i<ticks-4) for i in range(4)]
    baseline={"id":None,"source":"roteiro conhecido","steps":[{"text":BLOCKS[i][0],"seconds":times[i]*15} for i in range(4)],"duration":seconds}
    out=[baseline];known={sha(baseline["steps"])}
    if n==1:return out
    with closing(connect(base)) as db,db:
        g=graph(db,goal);scores=g["scores"];actions=[];mapping={}
        rng=random.SystemRandom()
        for i in range(4):
            opts=[(j,t) for j in range(3) for t in (1,2)]
            rng.shuffle(opts);opts.sort(key=lambda x:-scores.get("text_"+str(i)+"_"+str(x[0]),0))
            for j,t in opts:
                remaining=3-i;low=max(i,ticks-t-2*remaining);high=min(2*i,ticks-t-remaining)
                if low>high:continue
                aid=f"step{i}_{j}_{t}";role=f"text_{i}_{j}";mapping[aid]=(i,j,t)
                actions.append({"id":aid,"role":role,"requires":[[0,i,i],[1,low,high]],"delta":[[0,1],[1,t]],"assign":[[i+2,j+1]]})
        q={"version":3,"goal":"plan","id":"hem-"+uuid.uuid4().hex[:16],"context":{"domain":"hem_text_pause","initial":[0]*6,"limits":[4,ticks,3,3,3,3],"target":[[0,4,4],[1,ticks,ticks]],"actions":actions,"horizon":4},"constraints":{"budget":1200,"alternatives":8}}
        rr=call(P/"bridge-r24.cjs",{"action":"request","request":q,"memory":{}})
        if rr.get("ok") is not True:raise ValueError("CAIN recusou")
        result=rr["result"]
        if result.get("version")!=3 or not 0<=result.get("used",-1)<=1200:raise ValueError("Recibo inválido")
        for a in result.get("alternatives",[]):
            if len(a.get("path",[]))!=4:continue
            state=[0]*6;steps=[];roles=[]
            for aid in a["path"]:
                if aid not in mapping:break
                i,j,t=mapping[aid]
                if i!=state[0]:break
                state[0]+=1;state[1]+=t;state[i+2]=j+1;roles.append(f"text_{i}_{j}")
                steps.append({"text":BLOCKS[i][j],"seconds":t*15})
            if state[:2]!=[4,ticks] or state!=a.get("state") or roles!=a.get("roles") or sum(x["seconds"] for x in steps)!=seconds:continue
            sig=sha(steps)
            if sig in known:continue
            known.add(sig);rid=uuid.uuid4().hex
            db.execute("INSERT INTO proposals VALUES (?,?,?,?,?)",(rid,goal,seconds,json.dumps(roles),json.dumps(steps,ensure_ascii=False)))
            out.append({"id":rid,"source":"CAIN R24","steps":steps,"duration":seconds,"used":result["used"],"graph_events":g["stats"]["eventos"]})
            if len(out)>=n:break
    return out
def feedback(base,rid,useful):
    if not isinstance(rid,str) or type(useful) is not bool:raise ValueError("Avaliação inválida")
    with closing(connect(base)) as db,db:
        if not db.execute("SELECT id FROM proposals WHERE id=?",(rid,)).fetchone():raise ValueError("Proposta desconhecida")
        try:db.execute("INSERT INTO feedback VALUES (?,?)",(rid,int(useful)))
        except sqlite3.IntegrityError:raise ValueError("Avaliação já registrada")
    return {"ok":True}
def load(base,rid):
    if not isinstance(rid,str):raise ValueError("ID inválido")
    with closing(connect(base)) as db:
        row=db.execute("SELECT duration,steps FROM proposals WHERE id=?",(rid,)).fetchone()
    if not row:raise ValueError("Proposta desconhecida")
    duration,raw=row;steps=json.loads(raw)
    if len(steps)!=4 or sum(x["seconds"] for x in steps)!=duration or not all(x["text"] in BLOCKS[i] and x["seconds"] in (15,30) for i,x in enumerate(steps)):raise ValueError("Roteiro inválido")
    return duration,steps
