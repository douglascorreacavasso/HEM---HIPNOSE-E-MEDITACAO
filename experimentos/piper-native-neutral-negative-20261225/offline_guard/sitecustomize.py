import sys
def _offline(event,args):
    if event.startswith('socket.') or event in ('subprocess.Popen','os.system'):
        raise PermissionError('Piper worker offline guard')
sys.addaudithook(_offline)
print('QA_OFFLINE_WORKER_ACTIVE',flush=True)
