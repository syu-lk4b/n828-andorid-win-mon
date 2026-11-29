"""Export public source using an allowlist, not a zip of the working folder."""
from pathlib import Path
import hashlib,json,re,zipfile
ROOT=Path(__file__).resolve().parents[1]
ROOT_FILES=['README.md','README.zh-CN.md','README.en.md','LICENSE','SECURITY.md','THIRD_PARTY_NOTICES.md','CONTRIBUTING.md','.gitignore','Setup.cmd','Start.cmd','Stop.cmd','Connect.cmd','Doctor.cmd','Enable-Autostart.cmd','Disable-Autostart.cmd','Export-Source.cmd']
TREES={'app':{'.py','.html'},'scripts':{'.ps1','.py'},'tests':{'.py'},'config':{'.json'},'docs':{'.md','.png'},'tools':{'.md'},'.github':{'.yml'}}
def public_files(root=ROOT):
 files=[root/name for name in ROOT_FILES]
 for directory,extensions in TREES.items():
  files.extend(f for f in (root/directory).rglob('*') if f.is_file() and f.suffix in extensions and '__pycache__' not in f.parts)
 for f in files:
  if not f.is_file():raise RuntimeError('Missing public file: '+f.name)
  if f.is_symlink():raise RuntimeError('Symlinks are not exported')
  rel=f.relative_to(root).as_posix()
  if f.suffix in {'.py','.ps1','.html','.md','.json','.cmd','.yml'}:
   text=f.read_text(encoding='utf-8-sig')
   patterns=[r'[A-Z]:[\\/]Users[\\/][^<>"\n]+',r'\b(?:192\.168\.\d+\.\d+|10\.\d+\.\d+\.\d+)\b',r'token=[A-Za-z0-9_-]{20,}']
   if any(re.search(pattern,text) for pattern in patterns):raise RuntimeError('Possible private data in '+rel)
 return sorted(set(files))
def export():
 files=public_files();out=ROOT/'releases';out.mkdir(exist_ok=True)
 dest=out/'android-win-mon-source.zip'
 manifest={f.relative_to(ROOT).as_posix():hashlib.sha256(f.read_bytes()).hexdigest() for f in files}
 with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED) as archive:
  for f in files:archive.write(f,'android-win-mon/'+f.relative_to(ROOT).as_posix())
  archive.writestr('android-win-mon/SOURCE-MANIFEST.json',json.dumps(manifest,indent=2)+'\n')
 digest=hashlib.sha256(dest.read_bytes()).hexdigest()
 (out/'android-win-mon-source.zip.sha256').write_text(digest+'  '+dest.name+'\n',encoding='ascii')
 print('Exported',len(files),'public files to releases/android-win-mon-source.zip')
 print('Excluded: .local/, logs, local configuration, device identifiers, backups, vendor/ADB binaries.')
if __name__=='__main__':export()
