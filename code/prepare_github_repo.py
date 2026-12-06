from pathlib import Path
import shutil, hashlib, os, json
src=Path(r'C:\EpiPrev'); dst=Path(r'C:\Users\TS\Desktop\EpiCENSUS_repo')

def copy_file(p, rel):
    q=dst/rel; q.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(p,q)

def eligible(p):
    if p.stat().st_size>50*1024*1024: return False
    if p.suffix.lower() in {'.pt','.pth','.h5','.hdf5','.npz','.npy','.bin','.safetensors','.ckpt','.zip','.tar','.bz2','.gz','.pdf','.tex'}: return False
    return True
# analysis code
for p in (src/'code').rglob('*'):
    if p.is_file() and eligible(p): copy_file(p, Path('code')/p.relative_to(src/'code'))
# environment/specification and handoffs, excluding manuscript source
for p in src.iterdir():
    if p.is_file() and p.suffix.lower() in {'.md','.json','.txt','.yml','.yaml','.toml'}:
        copy_file(p,p.name)
# text/source portions of baseline repository, excluding weights, archives, caches
for p in (src/'baselines_repo').rglob('*'):
    if p.is_file() and eligible(p): copy_file(p, Path('baselines_repo')/p.relative_to(src/'baselines_repo'))
# textual results and small tabular summaries only
for p in (src/'results').rglob('*'):
    if p.is_file() and eligible(p) and p.suffix.lower() in {'.json','.csv','.tsv','.txt','.md','.yaml','.yml'}:
        copy_file(p, Path('results')/p.relative_to(src/'results'))
# data metadata only; no raw cohort files or embeddings
for p in (src/'data').rglob('*'):
    if p.is_file() and eligible(p) and p.suffix.lower() in {'.json','.csv','.tsv','.txt','.md','.yaml','.yml'} and p.stat().st_size<20*1024*1024:
        copy_file(p, Path('data_metadata')/p.relative_to(src/'data'))
# record excluded large files with sha256 and reason
manifest=[]
for p in src.rglob('*'):
    if not p.is_file(): continue
    rel=p.relative_to(src).as_posix()
    if rel.startswith('manuscript/') or rel.startswith('.task/'): reason='excluded: manuscript/internal task material'
    elif p.stat().st_size>50*1024*1024: reason='excluded: GitHub size limit / large derived artifact'
    elif p.suffix.lower() in {'.pt','.pth','.h5','.hdf5','.npz','.npy','.bin','.safetensors','.ckpt','.zip','.tar','.bz2','.gz'}: reason='excluded: binary model/data/third-party archive'
    else: continue
    h=hashlib.sha256()
    try:
        with p.open('rb') as f:
            for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
        digest=h.hexdigest()
    except Exception: digest='unreadable'
    manifest.append({'path':rel,'bytes':p.stat().st_size,'sha256':digest,'reason':reason})
(dst/'data_manifest').mkdir(exist_ok=True)
(dst/'data_manifest'/'EXCLUDED_FILES_SHA256.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
print('prepared files',sum(1 for p in dst.rglob('*') if p.is_file()),'excluded',len(manifest))
