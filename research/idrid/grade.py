"""Fixed model, fixed five-class contract. Public research workload only."""
from pathlib import Path
import resource,os,sys,time,hashlib,json,ctypes as ct
import numpy as np
import PIL
from PIL import Image
base=Path(__file__).resolve().parent
clock=time.perf_counter_ns
def check(v):
    if not v:raise ValueError('Workload did not match frozen configuration')
def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def grading():
    mode = sys.argv[1] if len(sys.argv)>1 else 'normal'
    threads=int(sys.argv[2]) if len(sys.argv)>2 else 1
    model=base/'model.onnx'
    check(sha(model)=='74ef6883ba7784e9b7a188c711c5d21087a64cd9f2be645c1146e521cab548f2')
    task=Path(os.environ['OCI_INPUT_DIR'])
    output=Path(os.environ['OCI_OUTPUT_DIR'])
    entries=json.loads((task/'index.json').read_bytes())['items']
    check(len(entries)==30)
    engine=ct.CDLL(str(base/'bridge.so'))
    engine.version.restype=ct.c_char_p
    engine.setup.argtypes=[ct.c_char_p,ct.c_int]
    engine.predict.argtypes=[ct.c_void_p,ct.c_void_p]
    start=clock()
    check(not engine.setup(os.fsencode(model),threads))
    init=clock()-start
    means=np.array([.485,.456,.406],np.float32)
    stdev=np.array([.229,.224,.225],np.float32)
    timings=[];prep=[];pred={};z=np.empty(5,np.float32)
    for e in entries:
        t0=clock()
        with Image.open(task/e['path']) as img:
            check(img.size==(512,340) and img.mode=='RGB')
            crop=img.resize((256,170),Image.Resampling.BILINEAR).crop((16,-27,240,197))
        rgb=np.asarray(crop,dtype=np.float32)
        rgb/=255;rgb-=means;rgb/=stdev
        inp=np.ascontiguousarray(rgb.transpose(2,0,1))
        t1=clock()
        check(not engine.predict(inp.ctypes.data,z.ctypes.data))
        t2=clock()
        check(np.isfinite(z).all() and abs(float(z.sum())-1)<.002 and float(z.min())>=0)
        pred[e['id']]=int(np.argmax(z))
        timings.append(t2-t1)
        prep.append(t1-t0)
    check(len(pred)==30)
    (output/'predictions.json').write_text(json.dumps({'predictions':pred},separators=(',',':')))
    if mode=='profile':
        # Public research profiling only. No per-image measurements leave the process.
        def summary(a):
            return [float(np.median(a))/1e6,float(np.percentile(a,95))/1e6,sum(a)/1e6]
        ru=resource.getrusage(resource.RUSAGE_SELF)
        io={k:int(v) for k,v in (l.split(':',1) for l in Path('/proc/self/io').read_text().splitlines())}
        extra={'processCpuMs':(ru.ru_utime+ru.ru_stime)*1000,'maxRSSKiB':ru.ru_maxrss,
               'readBlocks':ru.ru_inblock,'writeBlocks':ru.ru_oublock,'rchar':io['rchar'],'wchar':io['wchar'],
               'model_sha256':sha(model),'entry_sha256':sha(base/'grade.py'),'bridge_sha256':sha(base/'bridge.so')}
        (output/'research-only.json').write_text(json.dumps(dict(**extra,engine=engine.version().decode(),numpy=np.__version__,pillow=PIL.__version__,threads=threads,init_ms=init/1e6,infer=summary(timings),prepare=summary(prep))))
if __name__=='__main__':grading()
