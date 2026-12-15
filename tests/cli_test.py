from pathlib import Path
import tempfile,subprocess,sys,os,time,socket
with tempfile.TemporaryDirectory() as tmp:
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        n=str(sock.getsockname()[1])
    env=dict(os.environ,QRM_HOME=tmp,QRM_PORT=n,QRM_HEADLESS='1',PYTHONUTF8='1')
    binary=Path(sys.argv[1]).resolve()
    proc=subprocess.Popen([sys.executable,binary],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        accounts=Path(tmp)/'Training-accounts.txt'
        for i in range(200):
            if accounts.exists() and accounts.stat().st_size:break
            time.sleep(.1)
        pw=accounts.read_text().splitlines()[2].split()[2]
        def run(*args,answer=''):
            r=subprocess.run([sys.executable,binary.with_name('pqims_client.py'),*args],input=pw+'\n'+answer,env=env,capture_output=True,text=True,cwd=tmp)
            if r.returncode:raise RuntimeError('client command failed '+args[0])
            print('PASS CLI '+args[0])
            return r.stdout
        run('import',binary.with_name('example-intake.json'),answer='reviewer\n'+pw+'\n')
        if 'QRA-00001' not in run('list'):raise RuntimeError('case missing')
        run('search','QRA-00001',answer='manual\n\n')
        run('export','QRA-00001')
        run('replay')
    finally:proc.terminate();proc.wait()
