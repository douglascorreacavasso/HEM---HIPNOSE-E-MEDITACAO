"""HEM candidate R461: synthetic preference statistics only; no audio, treatment, or pretrained inference."""
import os,sys,json,hashlib,sqlite3,subprocess,time,math,re,importlib.util
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
sys.dont_write_bytecode=True
import numpy as np
from pathlib import Path
ROOT=Path(__file__).parent;PINS=json.loads((ROOT/'SOURCE-PINS.json').read_text());F=ROOT/'factories';CONTRACT=ROOT/'PORTABLE-CONTRACT.json';REV='hem-r461-preference-statistics/1'
def enc(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False)
def digest(x):return hashlib.sha256(enc(x).encode()).hexdigest()
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m);return m
for name,h in PINS['native'].items():assert sha(ROOT/'native'/name)==h
for x in PINS['factories']:assert sha(F/x['dest'])==x['sha256']
sys.path.insert(0,str(F/'receita'));import receitas_v31 as rec31,receitas_v32 as rec32
formula=load('hem_formula',F/'formula/engine.py');rules=load('hem_rules',F/'regras/mre.py');meta=load('hem_meta',F/'meta/evolucao.py')
PIN=digest({'pins':PINS,'contract':sha(CONTRACT),'revision':REV});METHODS=('visual','text','quiet'); GOALS=('general','relax','focus','rest')
def valid_row(r):return type(r) is dict and set(r)=={'goal','method','comfort','focus','repeat'} and r['goal'] in GOALS and r['method'] in METHODS and all(type(r[k]) is int and 1<=r[k]<=5 for k in ('comfort','focus','repeat'))
def oracle(p):
 out=[];inputs=[]
 for m in METHODS:
  xs=[r for r in p['rows'] if r['goal']==p['goal'] and r['method']==m];n=len(xs);sums=[sum(x[k] for x in xs) for k in ('comfort','focus','repeat')];score=sum(sums)/(3*n) if n else None
  out.append({'method':m,'n':n,'score':score,'lowComfort':sum(x['comfort']<=2 for x in xs)});inputs.append([*sums,n])
 return out,inputs
class Native:
 def __init__(self):self.p=subprocess.Popen(['node',str(ROOT/'worker.js')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding='utf-8',creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0));self.calls=0
 def run(self,p):self.calls+=1;self.p.stdin.write(enc(p)+'\n');self.p.stdin.flush();return json.loads(self.p.stdout.readline())
 def close(self):self.p.stdin.close();self.p.wait(timeout=10)
class Adapter:
 def __init__(self,path):
  self.db=sqlite3.connect(path);self.native=Native();self.db.executescript('''CREATE TABLE IF NOT EXISTS config(id TEXT PRIMARY KEY,pin TEXT);CREATE TABLE IF NOT EXISTS preflight(key TEXT PRIMARY KEY,receipt TEXT);CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY,digest TEXT,receipt TEXT);CREATE TABLE IF NOT EXISTS pulses(job TEXT,ordinal INTEGER,state TEXT,PRIMARY KEY(job,ordinal));CREATE TABLE IF NOT EXISTS nodes(id TEXT PRIMARY KEY,n INTEGER,x REAL,y REAL,z REAL,semantic_weight REAL);CREATE TABLE IF NOT EXISTS edges(id TEXT PRIMARY KEY,src TEXT,dst TEXT,proof TEXT UNIQUE);CREATE TABLE IF NOT EXISTS feedback(id TEXT PRIMARY KEY,job TEXT,label TEXT,digest TEXT);CREATE TABLE IF NOT EXISTS route_exact(key TEXT PRIMARY KEY,steps TEXT);''');meta.setup(self.db);row=self.db.execute('select pin from config where id=?',(REV,)).fetchone();assert row is None or row[0]==PIN;self.db.execute('insert or ignore into config values(?,?)',(REV,PIN));self.db.commit();self.rule_motor=rules.MotorRegras();self.rule=rules.Regra('synthetic-observation-only',((('source_synthetic',True),('valid_payload',True),('scope_statistics',True),('oracle_ok',True)),),'permitir:observation',1,'validado');self.rule_motor.autorizar(self.rule)
 def gate(self,facts):return self.rule_motor.decidir([self.rule],[rules.Observacao(k,v,'typed-adapter') for k,v in facts.items()],'observation')
 def checked(self,p):
  return type(p) is dict and set(p)=={'id','source','phase','op','goal','rows'} and p['source']=='synthetic' and p['phase'] in ('dev','holdout') and isinstance(p['id'],str) and re.fullmatch(r'[a-z0-9-]{1,64}',p['id']) is not None and p['op'] in ('summarize','roundtrip_summarize') and p['goal'] in GOALS and type(p['rows']) is list and len(p['rows'])<=128 and all(valid_row(r) for r in p['rows'])
 def pulse(self,j,s):self.db.execute('insert into pulses values(?,?,?)',(j,self.db.execute('select count(*) from pulses where job=?',(j,)).fetchone()[0],s))
 def execute(self,p):
  if not self.checked(p):return {'approved':False,'reason':'typed_scope_or_payload_rejected','native_calls':0}
  pd=digest(p);old=self.db.execute('select digest,receipt from jobs where id=?',(p['id'],)).fetchone()
  if old:
   if old[0]!=pd:return {'approved':False,'reason':'id_conflict','native_calls':0}
   return {**json.loads(old[1]),'replay':True,'native_calls':0}
  route=['summarize'] if p['op']=='summarize' else ['serialize','parseImport','summarize'];context={k:v for k,v in p.items() if k!='id'};key=digest([PIN,context,route]);cache=self.db.execute('select receipt from preflight where key=?',(key,)).fetchone();expected,formula_inputs=oracle(p);formula_expected=[x['score'] for x in expected];pre=None
  if cache:pre=json.loads(cache[0]);assert pre['key']==key
  else:
   m=meta.choose_recipe(limited=True);steps=m['escolhida']['passos'];assert meta.validate(steps)[0];facts={'source_synthetic':True,'valid_payload':True,'scope_statistics':True,'oracle_ok':True};assert self.gate(facts)=='permitido';v=formula.compile_expr('(c+f+r)/(3*n)',['c','f','r','n']);active=[z for z in formula_inputs if z[3]>0];scores=[z for z in formula_expected if z is not None];assert not active or formula.metrics(v(active),scores)['acerto']==1.;g=rec32.grafo_receita({'nos':route,'arestas':[[route[i],route[i+1]] for i in range(len(route)-1)]});assert g['ordem']==route;pre={'key':key,'revision':REV,'stages':['metacognition_plan','rule_gate','formula_evaluate_or_skip','recipe_graph'],'perStep':{'formula':'aggregate score=(c+f+r)/(3*n), skip empty method','formula_active':len(active),'meta_steps':steps,'typed_route':route},'order':route,'steps':route,'formula_expected':formula_expected,'factory_pin':PIN};self.db.execute('insert into preflight values(?,?)',(key,enc(pre)));self.db.commit()
  with self.db:
   j=p['id'];self.pulse(j,'observacao_sintetica_recebida');self.pulse(j,'preflight_reutilizado' if cache else 'preflight_quatro_fabricas');self.db.execute('insert or ignore into route_exact values(?,?)',(digest([REV,PIN,p['op']]),enc(route)));self.pulse(j,'rota_nativa');native=self.native.run(p);r=native.get('result',{});trace=native.get('trace',[]);actual=r.get('stats',[]);ok=(actual==expected and [x['score'] for x in actual]==pre['formula_expected'])
   conf=rec31.conformidade({'observado':trace,'variantes':[route]});approved=ok and conf['conforme'] and self.gate({'source_synthetic':True,'valid_payload':True,'scope_statistics':True,'oracle_ok':ok})=='permitido' and meta.validate(pre['perStep']['meta_steps'])[0]
   result_sha=digest(r);proof=digest([PIN,j,pd,result_sha,trace]);final={'revision':REV,'preflightKey':key,'approved':approved,'resultDigest':result_sha,'stages':['recipe_conformity_or_skip','rule_gate','metacognition_validate/assertion_or_reflect'],'trace':trace,'proof':proof,'native_calls':1,'replay':False,'cache_hit':bool(cache),'result':r,'holdout':p['phase']=='holdout'}
   self.pulse(j,'validacao_final' if approved else 'abstencao');
   if approved and p['phase']=='dev':
    meta.assertion(self.db,j,'estatistica-sintetica-validada',True,0,None,proof);coords=tuple(sum(z[i] for z in formula_inputs)/max(1,sum(z[3] for z in formula_inputs))/5 for i in range(3));node='route:'+p['op'];oldn=self.db.execute('select n,x,y,z,semantic_weight from nodes where id=?',(node,)).fetchone();n=oldn[0] if oldn else 0;avg=[(oldn[i+1]*n+coords[i])/(n+1) if oldn else coords[i] for i in range(3)];self.db.execute('insert or replace into nodes values(?,?,?,?,?,?)',(node,n+1,*avg,(n+2)/(n+3)));self.db.execute('insert into edges values(?,?,?,?)',(proof,node,'verified-observation',proof));self.pulse(j,'grafo_evidencia_dev')
   elif not approved:meta.reflect(self.db,'grafo',j,{'proof':proof,'approved':False})
   else:self.pulse(j,'holdout_sem_aprendizado')
   self.db.execute('insert into jobs values(?,?,?)',(j,pd,enc(final)))
  return final
 def feedback(self,id,job,label):
  assert label in ('positive','negative','holdout');r=self.db.execute('select receipt from jobs where id=?',(job,)).fetchone();assert r;payload=digest([id,job,label]);old=self.db.execute('select digest from feedback where id=?',(id,)).fetchone();
  if old:assert old[0]==payload;return False
  with self.db:self.db.execute('insert into feedback values(?,?,?,?)',(id,job,label,payload))
  return True
 def rank(self,xyz):
  rows=self.db.execute('select id,x,y,z,semantic_weight from nodes').fetchall();return sorted([(sum((a-b)**2 for a,b in zip(xyz,x[1:4]))/(x[4] or 1),x[0]) for x in rows])
 def close(self):self.native.close();self.db.close()

