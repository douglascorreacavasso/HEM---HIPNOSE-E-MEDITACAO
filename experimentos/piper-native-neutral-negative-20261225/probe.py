import pathlib,sys,os,tempfile,hashlib,json,math,struct,wave,time,subprocess,unicodedata,re,importlib.metadata
D=pathlib.Path(__file__).resolve().parent
MODEL=pathlib.Path(r'E:\PROJETOS\ORFEU\programa\vozes')
PIN={'pt_BR-faber-medium.onnx':'858555e3a064209c57088fe6bd70c4c3dc54d03eaa00c45d5ecaf43a33f95aa7','pt_BR-faber-medium.onnx.json':'7e694de195ae3fc36dd732c445eb04fb49b649854893cb5506b978f0d50a1d6f'}
def sha(p):
 with pathlib.Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def blob(p):
 b=p.read_bytes();return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
assert blob(D/'tts_voz.py')=='53f606d9700f2142b2cb417890ad429d8464fb28' and blob(D/'piper_worker.py')=='58a00ead22619c84ef41d9361b055d84571b8ce7'
assert all(sha(MODEL/k)==v for k,v in PIN.items())
os.environ.update(AUTOHIPNOSE_PIPER_PY=sys.executable,AUTOHIPNOSE_PIPER_VOZES=str(MODEL),AUTOHIPNOSE_XTTS_PY='',AUTOHIPNOSE_XTTS_MODELO='',HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',CUDA_VISIBLE_DEVICES='-1',OMP_NUM_THREADS='2',MKL_NUM_THREADS='2',PYTHONDONTWRITEBYTECODE='1')
import tts_voz as native
assert native.TEM_PIPER and native.PERFIS['neural_faber']['motor']=='piper' and pathlib.Path(native.PERFIS['neural_faber']['modelo']).resolve()==(MODEL/'pt_BR-faber-medium.onnx').resolve()
assert not native.TEM_XTTS
tempfile.tempdir=str(D/'temp')
os.environ['PYTHONPATH']=str(D/'offline_guard')
events=[];blocked=[];expected_cmd=None
def audit(event,args):
 if event.startswith('socket.') or event=='os.system':blocked.append(event);raise PermissionError('offline QA '+event)
 if event=='subprocess.Popen':
  exe,argv,_,_=args
  if expected_cmd is None or argv!=expected_cmd or pathlib.Path(exe).resolve()!=pathlib.Path(sys.executable).resolve():blocked.append(event);raise PermissionError('non-pinned worker')
sys.addaudithook(audit)
real=subprocess.run
def observed(argv,*a,**k):
 global expected_cmd
 assert len(argv)==3 and pathlib.Path(argv[0]).resolve()==pathlib.Path(sys.executable).resolve() and pathlib.Path(argv[1]).resolve()==D/'piper_worker.py' and pathlib.Path(argv[2]).resolve().is_relative_to(D/'temp')
 manifest=json.loads(pathlib.Path(argv[2]).read_text())
 assert pathlib.Path(manifest['modelo']).resolve()==(MODEL/'pt_BR-faber-medium.onnx').resolve()
 expected_cmd=subprocess.list2cmdline(argv)
 try:r=real(argv,*a,executable=sys.executable,**k)
 finally:expected_cmd=None
 events.append({'returncode':r.returncode,'guard':'QA_OFFLINE_WORKER_ACTIVE' in r.stdout,'worker_ok':'OK|1' in r.stdout,'manifest_items':len(manifest['itens'])})
 return r
subprocess.run=observed
text='O caderno verde está sobre a mesa.'
out=D/'neutral-probe.wav'
t=time.perf_counter();result=native._lote_piper([(text,str(out))],'neural_faber',180)[0];elapsed=time.perf_counter()-t
assert result and out.exists()
with wave.open(str(out),'rb') as f:
 rate=f.getframerate();frames=f.getnframes();channels=f.getnchannels();width=f.getsampwidth();data=f.readframes(frames)
 samples=struct.unpack('<'+'h'*(len(data)//2),data);rms=math.sqrt(sum(v*v for v in samples)/len(samples))
# independent secondary ASR, not ground-truth labeling of synthesis.
from faster_whisper import WhisperModel
M=pathlib.Path.home()/'.cache/huggingface/hub/models--Systran--faster-whisper-base/snapshots/ebe41f70d5b6dfa9166e2c581c45c9c0cfc57b66'
assert sha(M/'model.bin')=='d01c3014881c9c6f3133c182f3d2887eb6ca1c789a7538c5c007196857a0a6a9'
w=WhisperModel(str(M),device='cpu',compute_type='int8',cpu_threads=2,local_files_only=True);segs,_=w.transcribe(str(out),language='pt',beam_size=5);actual=' '.join(s.text.strip() for s in segs)
def words(s):return re.findall(r'\w+',''.join(c for c in unicodedata.normalize('NFKD',s.lower()) if not unicodedata.combining(c)))
def dist(a,b):
 row=list(range(len(b)+1))
 for i,x in enumerate(a,1):
  nxt=[i]
  for j,y in enumerate(b,1):nxt.append(min(nxt[-1]+1,row[j]+1,row[j-1]+int(x!=y)))
  row=nxt
 return row[-1]
wer=dist(words(text),words(actual))/len(words(text))
gates={'native_worker':len(events)==1 and events[0]['guard'] and events[0]['worker_ok'] and events[0]['returncode']==0 and events[0]['manifest_items']==1,'format':rate==22050 and width==2 and channels==1,'duration':1<frames/rate<15,'non_silent':rms>20,'secondary_asr':wer<=.25,'offline':not blocked,'model_unchanged':all(sha(MODEL/k)==v for k,v in PIN.items()),'source_unchanged':blob(D/'tts_voz.py')=='53f606d9700f2142b2cb417890ad429d8464fb28' and blob(D/'piper_worker.py')=='58a00ead22619c84ef41d9361b055d84571b8ce7'}
proof={'gates':gates,'passed':all(gates.values()),'model':'rhasspy/piper-voices@4ddc3e5fe132918785d98c0c8c7d6ca295c0034c/pt_BR-faber-medium','model_files':PIN,'piper':importlib.metadata.version('piper-tts'),'onnxruntime':importlib.metadata.version('onnxruntime'),'elapsed_s':elapsed,'worker':events,'duration_s':frames/rate,'rate':rate,'frames':frames,'channels':channels,'sample_bytes':width,'rms':rms,'expected':text,'secondary_asr':actual,'wer':wer,'fixture_sha':sha(out),'offline_attempts':blocked,'stable_changed':False,'training':False,'audio_exported':False}
p=D/'PROBE.json';p.write_text(json.dumps(proof,ensure_ascii=True,indent=2),encoding='utf-8');print(json.dumps(proof,ensure_ascii=True));print('proof SHA',sha(p));assert proof['passed']
