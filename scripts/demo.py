# SPDX-FileCopyrightText: 2026 Flapmax (FLAPMX LLC)
# SPDX-License-Identifier: BSD-3-Clause
"""Real Docker smoke test. Synthetic numeric fixtures, NOT retinal data or a trained model."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import uuid
from datetime import datetime, timedelta, timezone

import docker
import requests

ROOT = Path(__file__).resolve().parents[1]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output-root', required=True, type=Path)
    p.add_argument('--report', required=True, type=Path)
    args = p.parse_args()
    if args.report.exists():
        raise SystemExit('Report exists; choose a new filename')
    preflight = subprocess.run([sys.executable, '-m', 'nofom_eval.cli', '--preflight',
                               '--output-root', str(args.output_root)], cwd=ROOT)
    if preflight.returncode:
        raise SystemExit(preflight.returncode)
    client = docker.from_env(timeout=60)
    registry = None
    image = None
    try:
        # Trusted demo infrastructure only. The evaluated model uses network=none.
        client.images.pull('registry:3')
        registry = client.containers.run('registry:3', detach=True,
                                       ports={'5000/tcp': ('127.0.0.1', None)})
        registry.reload()
        port = registry.ports['5000/tcp'][0]['HostPort']
        endpoint = f'127.0.0.1:{port}'
        for _ in range(60):
            try:
                if requests.get(f'http://{endpoint}/v2/', timeout=1).status_code == 200:
                    break
            except requests.RequestException:
                pass
            time.sleep(0.5)
        else:
            raise RuntimeError('Demo registry did not become ready')
        repo = f'{endpoint}/nofom-demo-{uuid.uuid4().hex}'
        with tempfile.TemporaryDirectory(prefix='nofom-public-demo-') as td:
            base = Path(td)
            base.chmod(0o755)
            context = base/'build'
            context.mkdir()
            (context/'Dockerfile').write_text('FROM python:3.14-alpine\nCOPY model.py /model.py\nENTRYPOINT ["python", "-B", "/model.py"]\n')
            (context/'model.py').write_text('''import json, os
from pathlib import Path
index=json.loads((Path(os.environ['OCI_INPUT_DIR'])/'index.json').read_text())
result={item['id']:int(item['syntheticValue'])%5 for item in index['items']}
(Path(os.environ['OCI_OUTPUT_DIR'])/'predictions.json').write_text(json.dumps({'predictions':result}))
''')
            image, _ = client.images.build(path=str(context), tag=repo+':demo', rm=True)
            digest = None
            for line in client.images.push(repo, tag='demo', stream=True, decode=True):
                if line.get('error'):
                    raise RuntimeError('Demo registry push failed')
                digest = line.get('aux', {}).get('Digest', digest)
            if not digest:
                for ref in client.images.get(repo+':demo').attrs.get('RepoDigests', []):
                    if ref.startswith(repo+'@'):
                        digest = ref.split('@', 1)[1]
                        break
            if not digest:
                raise RuntimeError('No registry digest returned')
            inputs = base/'inputs'
            task = inputs/'synthetic-grading'
            task.mkdir(parents=True)
            expected = {f'SYNTH_{i}': i % 5 for i in range(10)}
            task.chmod(0o755)
            (task/'index.json').write_text(json.dumps({'numClasses':5,'items':[
                {'id':f'SYNTH_{i}', 'syntheticValue':i} for i in range(10)]}))
            (task/'index.json').chmod(0o644)
            dispatch = {
                'submissionId':str(uuid.uuid4()), 'taskSlug':'synthetic-grading',
                'routeVersion':'nofom-eval-0.1.0', 'imageRef':repo+'@'+digest,
                'imageDigest':digest, 'timeoutSec':60,
                'callbackUrl':'https://example.invalid/operator-only-no-callback',
                'deadline':(datetime.now(timezone.utc)+timedelta(minutes=10)).isoformat(),
            }
            dispatch_path = base/'dispatch.json'
            dispatch_path.write_text(json.dumps(dispatch))
            operator_result = base/'operator-result.json'
            labels = base/'labels.json'
            labels.write_text(json.dumps({'predictions': expected}))
            run = subprocess.run([sys.executable, '-m', 'nofom_eval.cli', str(dispatch_path),
                                  '--input-root', str(inputs), '--output-root', str(args.output_root),
                                  '--result', str(operator_result), '--labels', str(labels)], cwd=ROOT)
            if run.returncode:
                raise RuntimeError('NOFOM CLI run failed; inspect operator diagnostics')
            result = json.loads(operator_result.read_text())
            if result.get('correct') != len(expected) or result.get('coverage') != 1.0:
                raise RuntimeError('Synthetic predictions or route version mismatch')
            report = {'status':'PASSED', 'test':'real-docker-synthetic-cli-smoke',
                      'modelDigest':digest, 'items':10, 'agreementWithSyntheticBaseline':1.0,
                      'durationMs':result.get('durationMs'), 'retinalBenchmark':'NOT_RUN',
                      'clinicalValidation':'NOT_PERFORMED'}
            with args.report.open('x') as f:
                json.dump(report, f, indent=2)
            print(json.dumps(report))
    finally:
        if registry is not None:
            registry.remove(force=True, v=True)
        if image is not None:
            try:
                client.images.remove(image.id, force=True)
            except docker.errors.ImageNotFound:
                pass
        client.close()


if __name__ == '__main__':
    main()
