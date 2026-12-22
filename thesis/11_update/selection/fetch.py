from pathlib import Path
import hashlib,subprocess
def digest(f):
 with open(f,'rb') as fd:return hashlib.file_digest(fd,'sha256').hexdigest()
for line in open('manifest.tsv'):
 file,sha,url=line.strip().split('\t')
 if not Path(file).exists():
  subprocess.run(['curl','-fsSL','--retry','2',url,'-o',file],check=True)
 assert digest(file)==sha,file
