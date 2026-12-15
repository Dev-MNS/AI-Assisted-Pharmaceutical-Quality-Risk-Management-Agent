import zipfile,hashlib,shutil
from pathlib import Path
root=Path(__file__).resolve().parent
out=root/'runtime'
out.mkdir(exist_ok=True)
dest=out/'Engage.pyz'
with zipfile.ZipFile(dest,'w') as z:
    for path in sorted((root/'src').iterdir()):
        if path.suffix in {'.py','.html','.json'}:
            info=zipfile.ZipInfo(path.name,date_time=(2026,12,15,0,0,0))
            z.writestr(info,path.read_bytes())
print(hashlib.sha256(dest.read_bytes()).hexdigest(),dest.name)
