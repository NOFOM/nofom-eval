# SPDX-FileCopyrightText: 2026 Flapmax (FLAPMX LLC)
# SPDX-License-Identifier: BSD-3-Clause
"""CLI wiring tests with a fake runner; these do not prove Docker isolation."""
import json
import os
from types import SimpleNamespace
import pytest
import docker
from nofom_eval import cli
from nofom_eval.contract import SealedRunResult, failure_result, SealedRunFailureCode
from tests.conftest import make_message

@pytest.fixture
def setup(tmp_path, monkeypatch):
    for key in list(os.environ):
        if key.startswith('OCI_'):
            monkeypatch.delenv(key)
    client = SimpleNamespace(api=SimpleNamespace(base_url='http+docker://localhost'),
        ping=lambda: True, info=lambda: dict(OSType='linux', MemoryLimit=True,
        SwapLimit=True, CpuCfsQuota=True, PidsLimit=True), close=lambda: None)
    monkeypatch.setattr(docker, 'from_env', lambda **kw: client)
    monkeypatch.setattr(cli, 'validate_output_root', lambda path: None)
    inputs = tmp_path/'inputs'
    task = inputs/'idrid-grading'
    task.mkdir(parents=True)
    index = task/'index.json'
    index.write_text(json.dumps({'items':['IDRiD_001'], 'numClasses':5}))
    output = tmp_path/'output'
    output.mkdir(mode=0o700)
    dispatch = tmp_path/'dispatch.json'
    dispatch.write_text(make_message(routeVersion=cli.VERSION).model_dump_json())
    result = tmp_path/'result.json'
    labels = tmp_path/'labels.json'
    labels.write_text(json.dumps({'predictions': {'IDRiD_001': 2}}))
    calls=[]
    outcome=SealedRunResult(durationMs=10, predictions={'IDRiD_001':2})
    def run(message):
        calls.append(message)
        return outcome
    monkeypatch.setattr(cli, 'SealedRunner', lambda *a, **kw: SimpleNamespace(run=run))
    args=[str(dispatch),'--input-root',str(inputs),'--output-root',str(output),'--result',str(result),'--labels',str(labels)]
    return SimpleNamespace(args=args, client=client, result=result, index=index, calls=calls)

def test_cli_writes_private_result_without_stdout_predictions(setup, capsys):
    assert cli.main(setup.args)==0
    assert json.loads(setup.result.read_text())['accuracy'] == 1.0
    assert 'IDRiD_001' not in setup.result.read_text()
    assert setup.result.stat().st_mode & 0o777 == 0o600
    assert 'IDRiD_001' not in capsys.readouterr().out
    assert len(setup.calls)==1

def test_cli_never_overwrites_report(setup):
    setup.result.write_text('keep')
    assert cli.main(setup.args)==2
    assert setup.result.read_text()=='keep'
    assert not setup.calls

def test_cli_refuses_unknown_label_domain(setup):
    setup.index.write_text('{"items":["IDRiD_001"]}')
    assert cli.main(setup.args)==2
    assert not setup.calls

def test_cli_refuses_remote_daemon(setup):
    setup.client.api.base_url='https://remote.example'
    assert cli.main(setup.args)==2
    assert not setup.calls

def test_cli_returns_nonzero_for_model_failure(setup, monkeypatch):
    monkeypatch.setattr(cli,'SealedRunner',lambda *a, **kw: SimpleNamespace(run=lambda m:
        failure_result(SealedRunFailureCode.TIMEOUT,60000)))
    assert cli.main(setup.args)==1
    assert json.loads(setup.result.read_text())['failure']['code']=='TIMEOUT'

def test_cli_refuses_missing_runtime_controls(setup):
    setup.client.info=lambda: {'OSType':'linux'}
    assert cli.main(setup.args)==2
    assert not setup.calls
