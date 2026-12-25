import os,subprocess,tempfile,sys,time,socket
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
for port in (39092, 39093):
    with socket.socket() as probe:
        probe.bind(('127.0.0.1', port))
java=[str(Path(os.environ['JAVA_HOME'])/'bin/java'),'-cp',Path('cp.txt').read_text().strip()]
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
    cfg=Path(tmp)/'server.properties'
    cfg.write_text(Path('server.properties').read_text()+'\nlog.dirs='+Path(tmp).as_posix()+'/data\n')
    tool=java+['kafka.tools.StorageTool']
    cid=subprocess.check_output(tool+['random-uuid'],text=True).strip().splitlines()[-1]
    subprocess.run(tool+['format','-t',cid,'-c',str(cfg)],check=True)
    with open('broker.log','w') as log:
        proc=subprocess.Popen(java+['kafka.Kafka',str(cfg)],stdout=log,stderr=log)
        try:
            for _ in range(80):
                if proc.poll() is not None: raise RuntimeError('broker stopped')
                try:
                    socket.create_connection(('127.0.0.1',39092),timeout=1).close()
                    break
                except OSError: time.sleep(.2)
            else: raise TimeoutError
            subprocess.run([sys.executable,'demo.py'],check=True,timeout=65)
        finally:
            if proc.poll() is None: proc.terminate()
            proc.wait()
