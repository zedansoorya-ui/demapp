#!/usr/bin/env -S python3 -I
# ripgrep preprocessor: emit every text member of a (nested) zip, prefixed with its name
import sys,zipfile,io,gzip,shutil
S=('.png','.jpg','.jpeg','.npy','.npz','.pkl','.h5','.fits','.mp4','.gif','.pdf','.parquet')
def w(b,d=0):
    for i in zipfile.ZipFile(b).infolist():
        l=i.filename.lower()
        if l.endswith(S) or i.file_size>4e8: continue
        try: x=zipfile.ZipFile(b).read(i) if False else Z(b).read(i)
        except Exception: sys.stdout.buffer.write(b'\nUNREADABLE '+i.filename.encode()+b'\n');continue
        if l.endswith('.zip') and d<3:
            try: w(io.BytesIO(x),d+1)
            except Exception: pass
        else:
            if l.endswith('.gz'):
                try: x=gzip.decompress(x)
                except Exception: pass
            sys.stdout.buffer.write(b'\n@@'+i.filename.encode()+b'\n'+x)
C={}
def Z(b):
    if id(b) not in C: C[id(b)]=zipfile.ZipFile(b)
    return C[id(b)]
try: w(open(sys.argv[1],'rb'))
except BrokenPipeError: pass
