from pathlib import Path
import runpy,tempfile,subprocess,sys
from workshop import checkpoint,STAGES
for name in STAGES:
    compile(checkpoint(name),name,'exec')
with tempfile.TemporaryDirectory() as folder:
    file=Path(folder)/'chain.py';file.write_text(checkpoint('complete'))
    subprocess.run([sys.executable,'scripts/workshop.py','compare','--dest',str(file)],check=True)
    # The first working checkpoint includes the dataclass decorator and stride semantics.
    file.write_text(checkpoint('frame'))
    Frame=runpy.run_path(str(file))['Frame']
    assert Frame(bytes([1,2,3]),1,1,3,0,0).rgb(0,0)==(1,2,3)
print('all seven checkpoint files compile; frame and complete behavior verified')
