from pathlib import Path
import tempfile,subprocess,sys,os,time,socket
with tempfile.TemporaryDirectory() as tmp:
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        n=str(sock.getsockname()[1])
    proc=subprocess.Popen([sys.executable,sys.argv[1]],env=dict(os.environ,QRM_HOME=tmp,QRM_PORT=n,QRM_HEADLESS='1'),stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        accounts=Path(tmp)/'Training-accounts.txt'
        for i in range(200):
            if accounts.exists() and accounts.stat().st_size:break
            time.sleep(.1)
        subprocess.run(['node',Path(__file__).with_name('ui.cjs'),'http://127.0.0.1:'+n,accounts],check=True)
    finally:proc.terminate();proc.wait()
