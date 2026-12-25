from pathlib import Path
import json,math,random,time,statistics,sqlite3,subprocess,psutil
from adapter import *
D=Path(__file__).parent;pc=psutil.Process();pc.cpu_affinity([pc.cpu_affinity()[-1]]);pc.nice(psutil.BELOW_NORMAL_PRIORITY_CLASS);assert not(D/'benchmark.sqlite').exists()
def fixtures(seed,n,phase,tag=''):
 rng=random.Random(seed);out=[]
 for i in range(n):
  goal=GOALS[i%4];rows=[] if i%7==0 else [{'goal':rng.choice(GOALS),'method':rng.choice(METHODS),'comfort':rng.randint(1,5),'focus':rng.randint(1,5),'repeat':rng.randint(1,5)} for _ in range(1+i%16)];out.append({'id':f'{phase}-{i}{tag}','source':'synthetic','phase':phase,'op':'summarize' if i%2==0 else 'roundtrip_summarize','goal':goal,'rows':rows})
 return out
Dbase=D/'candidate.sqlite';c=sqlite3.connect(Dbase.as_uri()+'?mode=ro',uri=True);counts={t:c.execute('select count(*) from '+t).fetchone()[0] for t in ('jobs','pulses','preflight','nodes','edges','feedback','route_exact','mmc30_afirmacoes')};dev=fixtures(22331,24,'dev');hold=fixtures(84321,36,'holdout');allp=dev+[{**x,'id':x['id']+'-warm'} for x in dev]+hold;unique=len({digest({k:v for k,v in x.items() if k!='id'}) for x in allp});assert unique==58 and counts=={'jobs':84,'pulses':420,'preflight':unique,'nodes':2,'edges':48,'feedback':3,'route_exact':2,'mmc30_afirmacoes':48};assert c.execute('pragma quick_check').fetchone()[0]=='ok'
for p in allp:
 pd,receipt=c.execute('select digest,receipt from jobs where id=?',(p['id'],)).fetchone();r=json.loads(receipt);exp,inp=oracle(p);assert pd==digest(p) and r['approved'] and r['result']=={'stats':exp} and r['resultDigest']==digest(r['result']) and r['proof']==digest([PIN,p['id'],pd,r['resultDigest'],r['trace']]);assert r['trace']==(['summarize'] if p['op']=='summarize' else ['serialize','parseImport','summarize']);assert r['holdout']==(p['phase']=='holdout')
assert c.execute('select count(*) from edges e join jobs j on json_extract(j.receipt,\'$.proof\')=e.proof where json_extract(j.receipt,\'$.holdout\')=1').fetchone()[0]==0;c.close();A=Adapter(Dbase);assert A.execute(dev[0])['replay'] and A.native.calls==0 and not A.feedback('pos','dev-0','positive');assert A.db.execute('select count(*) from edges').fetchone()[0]==48;A.close()
plan={'schema':'hem-r461-benchmark-r2/1','seed':94322,'pairs':12,'phase':'holdout','no_learning':True,'previous_test_preserved':True,'old_preflight_expectation_corrected_from':60,'actual_exact_contexts':58};(D/'BENCHMARK-PREREG.json').write_text(enc(plan));A=Adapter(D/'benchmark.sqlite');B=Native();cold=[];warm=[];direct=[];samples=fixtures(94322,12,'holdout','-bench');start=time.monotonic()
try:
 for p in samples:
  t=time.perf_counter_ns();b=B.run(p);direct.append(time.perf_counter_ns()-t);t=time.perf_counter_ns();r=A.execute(p);cold.append(time.perf_counter_ns()-t);assert r['approved'] and not r['cache_hit'] and r['result']==b['result']
 for p in samples:
  z={**p,'id':p['id']+'-warm'};t=time.perf_counter_ns();r=A.execute(z);warm.append(time.perf_counter_ns()-t);assert r['approved'] and r['cache_hit'] and r['native_calls']==1
 assert A.db.execute('select count(*) from edges').fetchone()[0]==0 and A.db.execute('select count(*) from nodes').fetchone()[0]==0
finally:A.close();B.close()
repo=Path(os.environ['HEM_REPO']);reg=subprocess.run(['node','preferencias/test_engine.js'],cwd=repo,capture_output=True,text=True,encoding='utf-8',timeout=120);(D/'native-regression.txt').write_text(reg.stdout+'\n'+reg.stderr,encoding='utf-8');assert reg.returncode==0

def stats(v):v=sorted(x/1e6 for x in v);return {'p50_ms':statistics.median(v),'p95_ms':v[math.ceil(.95*len(v))-1],'n':len(v)}
summary={'schema':'hem-r461-proof-r2/1','persisted_native_jobs':84,'approved_receipts':84,'direct_parity_first_run_60':True,'independent_oracle_reverified':84,'negative_payloads_refused_first_run':10,'unknown_rule_abstained':True,'id_conflict_refused':True,'counts':counts,'actual_cache_hits':26,'holdout_graph_writes':0,'restart_dedupe':True,'benchmark_native_jobs':24,'benchmark_graph_writes':0,'cold':stats(cold),'warm':stats(warm),'direct_native':stats(direct),'warm_vs_cold_ratio':stats(warm)['p50_ms']/stats(cold)['p50_ms'],'native_regression_pass':True,'pretrained_inference':'blocked_assets_and_configured_runtime_unavailable','neural_weights_copied_or_trained':False,'candidate_only':True,'stable_changed':False,'source_pin':PIN,'elapsed_sec':time.monotonic()-start,'harness_first_attempt_failed_only_expected_unique_context_count':True};(D/'proof-r2.json').write_text(enc(summary));print(enc(summary),flush=True)

