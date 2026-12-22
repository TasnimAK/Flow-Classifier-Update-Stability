"""Read the seven pinned files, with checksum verification before use."""
import subprocess,hashlib
from pathlib import Path
def digest(path):
 with open(path,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
for entry in Path('manifest.tsv').read_text().splitlines():
 name,sha,url=entry.split('\t')
 dest=Path(name)
 if dest.exists():
  if digest(dest)!=sha:raise ValueError('Unexpected existing file: '+name)
 else:
  tmp=dest.with_suffix('.part')
  for suffix in ('','?download=true'):
   c=subprocess.run(['curl','-fsSL','--retry','2','--speed-time','90','--speed-limit','100000','-o',str(tmp),url+suffix])
   if c.returncode==0:
    if digest(tmp)!=sha:raise ValueError('Unexpected download hash: '+name)
    tmp.replace(dest)
    break
  else:raise RuntimeError('Download failed: '+name)
 print('Verified',name,flush=True)
