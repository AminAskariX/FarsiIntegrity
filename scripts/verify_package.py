"""Independently verify a host archive against exact local build inputs."""
import argparse
import hashlib
from pathlib import Path, PurePosixPath
import re
import zipfile
from package import DOCS

MAX_MEMBER=128*1024*1024
MAX_TOTAL=256*1024*1024

def digest(stream,limit):
    h=hashlib.sha256()
    total=0
    while chunk:=stream.read(65536):
        total+=len(chunk)
        if total>limit:raise ValueError('package size limit exceeded')
        h.update(chunk)
    return h.hexdigest()

def verify(root,archive,windows,desktop):
    root,archive=Path(root),Path(archive)
    if archive.stat().st_size>MAX_TOTAL:raise ValueError('archive too large')
    sidecar=archive.with_suffix('.zip.sha256')
    if sidecar.stat().st_size>1024:raise ValueError('invalid checksum sidecar')
    checksum=sidecar.read_text(encoding='ascii').split()
    with archive.open('rb') as stream:
        actual=digest(stream,MAX_TOTAL)
    if checksum!=[actual,archive.name]:raise ValueError('archive checksum mismatch')
    name='farsiintegrity.exe' if windows else 'farsiintegrity'
    expected={name:root/'target'/'release'/name}
    expected.update({p:root/p for p in DOCS})
    if desktop:
        expected['scripts/desktop.py']=root/'scripts'/'desktop.py'
        expected['studio/dist/index.html']=root/'studio'/'dist'/'index.html'
        assets=root/'studio'/'dist'/'assets'
        if assets.is_symlink() or not assets.is_dir():raise ValueError('invalid build assets')
        for p in assets.iterdir():
            if not re.fullmatch(r'[A-Za-z0-9_.-]+',p.name) or p.suffix not in {'.js','.css','.svg','.png','.woff2'}:
                raise ValueError('unexpected build asset')
            expected['studio/dist/assets/'+p.name]=p
    with zipfile.ZipFile(archive) as z:
        infos=z.infolist()
        names=[i.filename for i in infos]
        if len(names)!=len(set(names)) or set(names)!=set(expected):
            raise ValueError('unexpected package inventory')
        if sum(i.file_size for i in infos)>MAX_TOTAL:raise ValueError('package payload too large')
        for i in infos:
            p=PurePosixPath(i.filename)
            if p.is_absolute() or '..' in p.parts or '\\' in i.filename or i.flag_bits&1 or i.is_dir():
                raise ValueError('invalid archive member')
            mode=i.external_attr>>16
            if mode!=(0o100755 if i.filename==name else 0o100644):
                raise ValueError('unexpected member permissions')
            src=expected[i.filename]
            if not src.is_file() or src.is_symlink() or src.stat().st_size!=i.file_size or not 0<i.file_size<=MAX_MEMBER:
                raise ValueError('member source mismatch')
            with z.open(i) as packed,src.open('rb') as original:
                if digest(packed,MAX_MEMBER)!=digest(original,MAX_MEMBER):
                    raise ValueError('member content mismatch')
    return actual

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('archive',type=Path)
    p.add_argument('--windows',action='store_true')
    p.add_argument('--desktop',action='store_true')
    a=p.parse_args()
    print('Verified exact build inputs and archive SHA-256:',verify(Path.cwd(),a.archive,a.windows,a.desktop))
