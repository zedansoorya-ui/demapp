import numpy as np,ctypes,os
L=ctypes.CDLL(os.path.join(os.path.dirname(os.path.abspath(__file__)),'libcore.so'))
F=np.ctypeslib.ndpointer
L.bls.argtypes=[F('f4'),F('f4'),F('f4'),ctypes.c_int,F('f8'),ctypes.c_int,ctypes.c_float,F('i4'),ctypes.c_int,F('f4'),F('f4'),F('i1')]
def bls(t,d,w,P,bw=1/24,wd=(2,3,5,8)):
    wd=np.array(wd,'i4');n=len(P);s=np.empty(n,'f4');t0=np.empty(n,'f4');iw=np.empty(n,'i1')
    L.bls(np.ascontiguousarray(t,'f4'),np.ascontiguousarray(d*w,'f4'),np.ascontiguousarray(w,'f4'),len(t),P,n,bw,wd,len(wd),s,t0,iw)
    return s,t0,iw
