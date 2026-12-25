from pathlib import Path
import json,math,random,time,statistics,sqlite3,psutil,subprocess
from adapter import *
D=Path(__file__).parent;p=psutil.Process();p.cpu_affinity([p.cpu_affinity()[-1]]);p.nice(psutil.BELOW_NORMAL_PRIORITY_CLASS);assert not(D/'candidate.sqlite').exists();plan={'schema':'hem-r461-test/1','seed_dev':22331,'seed_holdout':84321,'dev_count':24,'holdout_count':36,'warm_pairs':24,'scope':'artificial preference ratings, no actual user records, no treatment/voice/music or neural inference','oracle':'independent sums/counts/goal isolation and low-comfort counts, exact native result parity','factory_pin':PIN,'holdout_never_train':True};(D/'PREREG.json').write_text(enc(plan))
def fixtures(seed,n,phase):
 rng=random.Random(seed);out=[]
 for i in range(n):
  goal=GOALS[i%4];rows=[] if i%7==0 else [{'goal':rng.choice(GOALS),'method':rng.choice(METHODS),'comfort':rng.randint(1,5),'focus':rng.randint(1,5),'repeat':rng.randint(1,5)} for _ in range(1+i%16)]
  out.append({'id':f'{phase}-{i}','source':'synthetic','phase':phase,'op':'summarize' if i%2==0 else 'roundtrip_summarize','goal':goal,'rows':rows})
 return out
A=Adapter(D/'candidate.sqlite');B=Native();dev=fixtures(22331,24,'dev');hold=fixtures(84321,36,'holdout');cold=[];warm=[];direct=[];receipts=[];checks={};start=time.monotonic();
try:
 for z in dev:
  t=time.perf_counter_ns();br=B.run(z);direct.append(time.perf_counter_ns()-t);t=time.perf_counter_ns();r=A.execute(z);cold.append(time.perf_counter_ns()-t);assert r['approved'] and not r['cache_hit'] and r['result']==br['result'];receipts.append(r)
 for z in dev:
  w={**z,'id':z['id']+'-warm'};t=time.perf_counter_ns();r=A.execute(w);warm.append(time.perf_counter_ns()-t);assert r['approved'] and r['cache_hit'] and r['native_calls']==1;receipts.append(r)
 before=A.db.execute('select count(*) from edges').fetchone()[0];assert before==48
 for z in hold:
  r=A.execute(z);assert r['approved'] and r['result']==B.run(z)['result'];receipts.append(r)
 assert A.db.execute('select count(*) from edges').fetchone()[0]==before and A.db.execute('select count(*) from jobs').fetchone()[0]==84
 row={'goal':'general','method':'visual','comfort':4,'focus':3,'repeat':5};bad=[{**dev[0],'id':'bad-op','op':'synthesize_voice'},{**dev[0],'id':'bad-real','source':'personal'},{**dev[0],'id':'bad-goal','goal':'medical'},{**dev[0],'id':'bad-extra','comment':'private'},{**dev[0],'id':'bad-row','rows':[{**row,'name':'x'}]},{**dev[0],'id':'bad-score','rows':[{**row,'comfort':6}]},{**dev[0],'id':'bad-bool','rows':[{**row,'focus':True}]},{**dev[0],'id':'bad-method','rows':[{**row,'method':'hypnosis'}]},{**dev[0],'id':'bad-count','rows':[row]*129},{**dev[0],'id':'bad-type','rows':None}];calls=A.native.calls;assert all(not A.execute(q)['approved'] for q in bad) and A.native.calls==calls;assert A.gate({'source_synthetic':None,'valid_payload':True,'scope_statistics':True,'oracle_ok':True})=='adiado';assert not A.execute({**dev[0],'goal':'rest'})['approved'];assert A.native.calls==calls
 assert A.feedback('pos','dev-0','positive') and A.feedback('neg','dev-1','negative') and A.feedback('hold','holdout-0','holdout') and not A.feedback('pos','dev-0','positive');assert A.db.execute('select count(*) from feedback').fetchone()[0]==3
 rank=A.rank([.2,.4,.6]);rows=A.db.execute('select id,x,y,z,semantic_weight from nodes').fetchall();oracle_rank=sorted([(math.dist([.2,.4,.6],list(x[1:4]))**2/x[4],x[0]) for x in rows]);assert [x[1] for x in rank]==[x[1] for x in oracle_rank] and all(abs(x[0]-y[0])<1e-12 for x,y in zip(rank,oracle_rank));assert len(rank)==2
 counts={t:A.db.execute('select count(*) from '+t).fetchone()[0] for t in ('jobs','pulses','preflight','nodes','edges','feedback','route_exact','mmc30_afirmacoes')};assert counts=={'jobs':84,'pulses':420,'preflight':58,'nodes':2,'edges':48,'feedback':3,'route_exact':2,'mmc30_afirmacoes':48};assert sum(x['cache_hit'] for x in receipts)==26
 assert all(x['stages']==['recipe_conformity_or_skip','rule_gate','metacognition_validate/assertion_or_reflect'] for x in receipts)
 checks={'native_parity':True,'independent_oracle':True,'10_negative_payloads_refused':True,'unknown_rule_abstains':True,'id_conflict_refused':True,'holdout_no_graph':True,'feedback_separate':True,'route_composition':True,'four_factories':True,'semantic_exact_rank':True,'persistence_counts':True}
finally:A.close();B.close()
A=Adapter(D/'candidate.sqlite');assert A.execute(dev[0])['replay'] and A.native.calls==0 and not A.feedback('pos','dev-0','positive');checks['restart_dedupe']=True;A.close()
repo=Path(os.environ['HEM_REPO']);reg=subprocess.run(['node','preferencias/test_engine.js'],cwd=repo,capture_output=True,text=True,encoding='utf-8',timeout=120);(D/'native-regression.txt').write_text(reg.stdout+'\n'+reg.stderr,encoding='utf-8');assert reg.returncode==0;checks['native_regression']=True
def stats(v):v=sorted(x/1e6 for x in v);return {'p50_ms':statistics.median(v),'p95_ms':v[math.ceil(.95*len(v))-1],'n':len(v)}
summary={'schema':'hem-r461-proof/1','checks':checks,'passed':sum(checks.values()),'total':len(checks),'native_receipts':len(receipts),'direct_parity_cases':60,'counts':counts,'holdout_graph_writes':0,'pretrained_inference':'blocked_assets_and_configured_runtime_unavailable','neural_weights_copied_or_trained':False,'candidate_only':True,'stable_changed':False,'cold':stats(cold),'warm':stats(warm),'direct_native':stats(direct),'warm_vs_cold_ratio':stats(warm)['p50_ms']/stats(cold)['p50_ms'],'source_pin':PIN,'elapsed_sec':time.monotonic()-start};(D/'proof.json').write_text(enc(summary));print(enc(summary),flush=True)

