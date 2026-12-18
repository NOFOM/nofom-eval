"""Audited public assets only, on a dedicated ephemeral Linux Docker host.
No upload of results, no held-out labels. Never substitute untrusted images.
"""
from pathlib import Path
import hashlib, json, tempfile, time, datetime as dt, uuid, subprocess, sys, os, shutil, platform
import threading, statistics, fcntl, argparse, urllib.request, concurrent.futures as cf
HERE=Path(__file__).resolve().parent
def ensure(ok,msg='check failed'):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_text())
def source(dst,url,hash_value,local):
    if local.is_file():
        b=local.read_bytes()
    else:
        with urllib.request.urlopen(url,timeout=90) as response:
            b=response.read(6*1024*1024)
    ensure(sha(b)==hash_value,'asset digest mismatch')
    dst.write_bytes(b)
    dst.chmod(0o644)

def prepare(work):
    t=load(HERE/'retina.json')
    task=work/'inputs'/t['slug']
    imgs=task/'images'; imgs.mkdir(parents=True)
    app=work/'app';app.mkdir()
    for p in [task,imgs,task.parent]:p.chmod(0o755)
    for f in ['grade.py','bridge.c','Dockerfile','MODEL-LICENSE','ONNX-LICENSE']:
        shutil.copyfile(HERE/f,app/f)
        (app/f).chmod(0o644)
    assets=load(HERE/'assets.json')
    jobs=[]
    for f,e in assets.items():
        jobs.append((app/f,e['url'],e['sha256'],HERE.parent/'app'/f))
    base='https://raw.githubusercontent.com/FG-AI4H/oci-platform/'+t['sourcePin']+'/packages/database/seed/fixtures/idrid-grading-demo/'
    for i in t['itemIds']:
        f=i+'.jpg'
        jobs.append((imgs/f,base+f,t['sha256'][i],HERE.parent/'public'/t['slug']/'images'/f))
    with cf.ThreadPoolExecutor(max_workers=4) as pool:
        for future in [pool.submit(source,*job) for job in jobs]:future.result()
    idx={'numClasses':5,'items':[{'id':i,'path':'images/'+i+'.jpg'} for i in t['itemIds']]}
    index=task/'index.json';index.write_text(json.dumps(idx,indent=2)+'\n');index.chmod(0o644)
    fingerprint=sha(index.read_bytes()+b''.join(bytes.fromhex(t['sha256'][i]) for i in t['itemIds']))
    ensure(fingerprint=='c336b931de13e2b8a015ad246f692dcedb2e7d67d48cdb413c622c48fdff7183')
    return task,app,fingerprint

def load_modules():
    import nofom_eval
    folder=Path(nofom_eval.__file__).resolve().parent
    for f,v in load(HERE/'runner_hashes.json').items():ensure(sha((folder/f).read_bytes())==v,'runner pin mismatch')
    from nofom_eval import cli
    return cli

def local_rx():
    f=Path('/sys/class/net/lo/statistics/rx_bytes')
    return int(f.read_text()) if f.is_file() else None
def local_diff(before):
    after=local_rx()
    return after-before if after is not None and before is not None else None
def elapsed(t):return round((time.perf_counter()-t)*1000,4)
def timestamp(iso):return dt.datetime.fromisoformat(iso.replace('Z','+00:00')).timestamp()
def inspect_policy(attr):
    h=attr['HostConfig'];m=attr['Mounts']
    return dict(network=h['NetworkMode']=='none',nonroot=attr['Config']['User']=='65534:65534',
      cap='ALL' in (h.get('CapDrop') or []) and not h.get('CapAdd') and not h.get('Privileged'),
      privilege=any(x in ('no-new-privileges','no-new-privileges:true','no-new-privileges=true') for x in (h.get('SecurityOpt') or [])),
      mounts=len(m)==2 and {e['Destination']:e['RW'] for e in m}=={'/input':False,'/output':True},
      readonly=h['ReadonlyRootfs'],logging=h['LogConfig']['Type']=='none',memory=h['Memory']==2**32,
      swap=h['MemorySwap']==2**32,cpu=h['NanoCpus']==2000000000,pids=h['PidsLimit']==512)

class Meter:
    """Pass through the runner's Docker calls. Capture host timing with no payloads."""
    def __init__(self,client):
        self.client=client;self.images=self;self.containers=self;self.report={}
    def pull(self,ref):
        before=local_rx()
        t=time.perf_counter();image=self.client.images.pull(ref);self.report['pullMs']=elapsed(t)
        self.report['hostLoopbackRxChangeDuringPull']=local_diff(before)
        self.image_id=image.id
        return image
    def run(self,*args,**kw):
        t=time.perf_counter()
        self.c=self.client.containers.run(*args,**kw)
        self.report['createStartMs']=elapsed(t)
        return self
    def reload(self):
        self.c.reload()
        self.attrs=self.c.attrs
        self.report['policy']=inspect_policy(self.attrs)
        state=self.attrs['State']
        if state['Status']=='exited':
            end=timestamp(state['FinishedAt'])
            self.report['containerMs']=round(1000*(end-timestamp(state['StartedAt'])),4)
            self.report['pollLagMs']=round(1000*(time.time()-end),4)
    def remove(self,*a,**kw):
        if a:
            t=time.perf_counter()
            try:return self.client.images.remove(*a,**kw)
            finally:self.report['pruneMs']=elapsed(t)
        t=time.perf_counter();self.c.remove(**kw);self.report['containerRemoveMs']=elapsed(t)
    def kill(self):return self.c.kill()

def plain(client,ref,task,profile,limit_settings=None):
    start=time.perf_counter()
    before=local_rx()
    image=client.images.pull(ref)
    change=local_diff(before)
    try:
        pred,stats=plain_run(client,ref,task,profile,limit_settings,start,image)
    finally:
        client.images.remove(image.id,force=True)
    stats["elapsedMs"]=elapsed(start)
    stats["hostLoopbackRxChangeDuringPull"]=change
    return pred,stats

def plain_run(client,ref,task,profile,limit_settings,start,image):
    from nofom_eval.predictions import read_predictions
    from nofom_eval.inputs import load_index
    from nofom_eval.sandbox import build_container_kwargs
    from docker.types import LogConfig
    ensure(ref in (image.attrs.get('RepoDigests') or []))
    pull=elapsed(start)
    ensure(not image.attrs.get('Config',{}).get('Volumes'))
    parent=limit_settings.output_root if limit_settings else Path('/dev/shm')
    with tempfile.TemporaryDirectory(dir=parent) as td:
        d=Path(td);d.chmod(0o777)
        if limit_settings:
            kw=build_container_kwargs(limit_settings.sandbox,task,d)
        else:
            # Model-only plaintext control. No NOFOM resource policy. Still block egress.
            kw=dict(detach=True,network_mode='none',user='65534:65534',
                volumes={str(task):{'bind':'/input','mode':'ro'},str(d):{'bind':'/output','mode':'rw'}},
                environment={'OCI_INPUT_DIR':'/input','OCI_OUTPUT_DIR':'/output'})
        kw['log_config']=LogConfig(type=LogConfig.types.NONE)
        timer=time.perf_counter()
        container=client.containers.run(ref,command=['profile','1'] if profile else None,**kw)
        try:
            create=elapsed(timer)
            ensure(container.wait(timeout=120)['StatusCode']==0,'model failed')
            container.reload()
            s=container.attrs['State']
            if limit_settings:ensure(all(inspect_policy(container.attrs).values()),'profiling controls differ')
            ensure({x.name for x in d.iterdir()}==({'predictions.json','research-only.json'} if profile else {'predictions.json'}))
            pred=read_predictions(d,load_index(task),64*1024**2)
            diag=load(d/'research-only.json') if profile else None
            if profile:
                ensure(diag['model_sha256']==load(HERE/'assets.json')['model.onnx']['sha256'] and
                       diag['entry_sha256']==sha((HERE/'grade.py').read_bytes()) and diag['engine']=='1.21.0' and diag['threads']==1)
            stats=dict(pullMs=pull,createStartMs=create,containerMs=round((timestamp(s['FinishedAt'])-timestamp(s['StartedAt']))*1000,4),instrumented=diag)
        finally:container.remove(force=True,v=True)
    stats['elapsedPrePruneMs']=elapsed(start)
    return pred,stats

def run_experimental_wakeup(runner,msg,meter):
    # Optional research arm. All Docker calls are real. Pass the built-in sleep
    # callback a bounded Event.wait, changing only the notification mechanism.
    # The production module is never patched on disk. Run serially on a dedicated worker.
    from nofom_eval import runner as module
    original=module.execute
    notified=threading.Event()
    observer=None
    def listen():
        try:
            answer=meter.c.wait(timeout=msg.timeoutSec+5)
            if type(answer.get('StatusCode')) is int:notified.set()
        except Exception:
            pass  # A missed notification leaves the ordinary polling interval in force.
    def sleep(seconds):
        nonlocal observer
        if observer is None:
            observer=threading.Thread(target=listen,daemon=True)
            observer.start()
        if notified.is_set():
            # If Docker could not refresh state after exit, never busy-loop.
            time.sleep(seconds)
        else:
            notified.wait(timeout=seconds)
    def hook(*args,**kwargs):
        return original(*args,**kwargs,sleep=sleep)
    module.execute=hook
    try:
        return runner.run(msg)
    finally:
        module.execute=original
        if observer is not None:observer.join(timeout=1)
        meter.report['eventObserved']=notified.is_set()

def controlled(cli,client,ref,task,settings,early=False):
    from docker.errors import NotFound
    uid=str(uuid.uuid4())
    msg=cli.SealedRunMessage.model_validate(dict(submissionId=uid,taskSlug=task.name,
        routeId='434ab150-b565-4094-b477-a9ce292709e8',routeVersion=cli.VERSION,
        imageRef=ref,imageDigest=ref.split('@')[1],timeoutSec=120,
        callbackUrl='https://example.invalid/no-callback',
        deadline=(dt.datetime.now(dt.timezone.utc)+dt.timedelta(minutes=5)).isoformat()))
    cli.validate_policy(settings,msg)
    meter=Meter(client)
    runner=cli.SealedRunner(settings,meter,cli.LocalMetrics(),collect_model_logs=False)
    t=time.perf_counter()
    res=run_experimental_wakeup(runner,msg,meter) if early else runner.run(msg)
    meter.report['elapsedMs']=elapsed(t)
    if res.failure:raise RuntimeError(res.failure.code.value)
    ensure(res.predictions and res.routeVersion==cli.VERSION)
    ensure(all(meter.report['policy'].values()),'required control missing')
    for func,k in [(client.containers.get,meter.c.id),(client.images.get,ref),(client.images.get,meter.image_id)]:
        try:func(k)
        except NotFound:continue
        raise RuntimeError('container or image still present')
    ensure(not os.path.lexists(settings.output_root/('run-'+uid)))
    meter.report.update(cleanup='container, image ID, digest ref and run path absent',runnerDurationMs=res.durationMs)
    return res.predictions,meter.report

def pair(a,b):
    ensure(len(a)==len(b)==30 and a.keys()==b.keys())
    n=sum(a[i]!=b[i] for i in a)
    return dict(items=len(a),distinctPlainGrades=len(set(a.values())),changed=n,agreement=(30-n)/30,coverage=1.0)

def run(tmpfs):
    import docker,requests
    cli=load_modules()
    from nofom_eval.sandbox import verify_output_root
    cli.validate_output_root(tmpfs)
    ensure(os.environ.get('DOCKER_HOST','').startswith('unix://') or not os.environ.get('DOCKER_HOST'))
    client=docker.from_env(timeout=90)
    info=client.info()
    ensure(client.api.base_url.startswith('http+docker://') and info['OSType']=='linux')
    ensure(all(info.get(x) is True for x in ('MemoryLimit','SwapLimit','CpuCfsQuota','PidsLimit')))
    registry=None
    with tempfile.TemporaryDirectory() as td:
        task,app,fingerprint=prepare(Path(td))
        settings=cli.Settings.from_env({**cli.DEFAULTS,'OCI_EVAL_INPUT_ROOT':str(task.parent),'OCI_EVAL_OUTPUT_ROOT':str(tmpfs)})
        cli.validate_policy(settings)
        verify_output_root(settings)
        lock=os.open(tmpfs/'.nofom.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        try:
            client.images.pull('registry:3')
            registry=client.containers.run('registry:3',detach=True,ports={'5000/tcp':('127.0.0.1',None)})
            registry.reload()
            host='127.0.0.1:'+registry.ports['5000/tcp'][0]['HostPort']
            for _ in range(60):
                try:
                    if requests.get('http://'+host+'/v2/',timeout=1).status_code==200:break
                except requests.RequestException:pass
                time.sleep(.5)
            else:raise RuntimeError('loopback registry not ready')
            repo=host+'/nofom-reference-'+uuid.uuid4().hex
            # Resolve mutable upstream bases once, then build and execute by immutable digest.
            base=client.images.pull('debian:trixie-slim')
            debian=next(x for x in base.attrs['RepoDigests'] if x.split('@')[0].split('/')[-1]=='debian')
            recipe=app/'Dockerfile'
            recipe.write_text(recipe.read_text().replace('debian:trixie-slim',debian))
            print('Building the public benchmark image',flush=True)
            image,_=client.images.build(path=str(app),tag=repo+':research',rm=True,pull=False)
            image_size=image.attrs['Size']
            digest=None
            for update in client.images.push(repo,tag='research',stream=True,decode=True):
                ensure('error' not in update,'registry push failed')
                digest=update.get('aux',{}).get('Digest',digest)
            if not digest:
                digest=next(x.split('@')[1] for x in client.images.get(repo+':research').attrs['RepoDigests'] if x.startswith(repo+'@'))
            ref=repo+'@'+digest
            client.images.remove(image.id,force=True)
            rows=[];stable=True;checks=[]
            for i in range(9):
                print('Contract pair',i,flush=True)
                runs={}
                for name in (('plain','sealed') if i%2==0 else ('sealed','plain')):
                    runs[name]=plain(client,ref,task,False) if name=='plain' else controlled(cli,client,ref,task,settings)
                comp=pair(runs['plain'][0],runs['sealed'][0])
                if not i:anchor=runs['plain'][0]
                comp['differencesFromFirstPlain']={key:pair(value[0],anchor)['changed'] for key,value in runs.items()}
                stable &= not any(comp['differencesFromFirstPlain'].values())
                if i:rows.append(dict(order=list(runs),agreement=comp,plain=runs['plain'][1],sealed=runs['sealed'][1]))
                else:warmup=comp
            profiles=[]
            for i in range(6):
                print('Instrumentation pair',i,flush=True)
                if i%2:
                    b,sealed_profile=plain(client,ref,task,True,settings)
                    a,base=plain(client,ref,task,True)
                else:
                    a,base=plain(client,ref,task,True)
                    b,sealed_profile=plain(client,ref,task,True,settings)
                stable &= (a==b==anchor)
                checks.append(dict(plain=pair(anchor,a)['changed'],controlledMirror=pair(anchor,b)['changed']))
                for key in ['entry_sha256','bridge_sha256','model_sha256','engine','threads']:
                    ensure(base['instrumented'][key]==sealed_profile['instrumented'][key])
                cg=sealed_profile['instrumented']['cgroup']
                ensure(cg['memory.max']==2**32 and cg['cpuQuota']==2 and cg['pids.max']==512 and
                       cg['tmpfsCapacityBytes']==64*1024**2 and cg['uid']==65534 and cg['nonLoopbackInterfaces']==0 and
                       cg['readOnly/'] and cg['readOnly/input'] and not cg['readOnly/output'], 'in-container limits differ')
                profiles.append(dict(plaintext=base,isolatedMirror=sealed_profile))
            comparison=[]
            for i in range(9):
                print("Timing pair",i,flush=True)
                arms={}
                for early in ((False,True) if i%2==0 else (True,False)):
                    prediction,data=controlled(cli,client,ref,task,settings,early=early)
                    data['changesVsPlain']=pair(anchor,prediction)['changed']
                    arms['event' if early else 'poll']=data
                if i:comparison.append(dict(order=list(arms),**arms))
            timingStable=all(x[k]['changesVsPlain']==0 for x in comparison for k in ('event','poll'))
            report=dict(timingExperiment=comparison,timingStable=timingStable,scope='public provider engineering test only',platformApproval=None,hiddenLabelScores=None,
                routeSource='436806c3a06d3df19910317544a67eb597fe3964',baseDigest=debian,recordedUTC=dt.datetime.now(dt.timezone.utc).isoformat(),
                modelSHA256=load(HERE/'assets.json')['model.onnx']['sha256'],contractWarmup=warmup,profileChanges=checks,stable=stable,
                task=task.name,inputSHA256=fingerprint,version=cli.VERSION,imageDigest=digest,imageSizeBytes=image_size,
                host=dict(docker=info['ServerVersion'],api=client.version()['ApiVersion'],python=platform.python_version(),kernel=platform.release(),arch=platform.machine(),cpus=info['NCPU'],
                    cpu=next((x.split(':',1)[1].strip() for x in Path('/proc/cpuinfo').read_text().splitlines() if x.startswith('model name')),'unknown')),
                rows=rows,profiles=profiles)
        finally:
            if registry is not None:registry.remove(force=True,v=True)
            client.close()
            os.close(lock)
    return report

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('scratch',type=Path)
    ap.add_argument('result',type=Path)
    opt=ap.parse_args()
    ensure(not opt.result.exists() and not opt.result.is_symlink() and opt.scratch.is_absolute())
    report=run(opt.scratch)
    with opt.result.open('x') as f:json.dump(report,f,indent=2)
    print(json.dumps(dict(stable=report['stable'],digest=report['imageDigest'],pairs=len(report['rows']),medianMs={
        k:statistics.median(x[k]['elapsedMs'] for x in report['rows']) for k in ('plain','sealed')}),sort_keys=True))
    # Only this fixed, public workload and only aggregate, numeric diagnostic fields.
    data=json.dumps(report,separators=(',',':'),sort_keys=True)
    for n in range(0,len(data),2100):
        print('NOFOM_PUBLIC_AGGREGATES='+data[n:n+2100])
    ensure(report['stable'] and report['timingStable'],'ordinal mismatch, preserve the report')
