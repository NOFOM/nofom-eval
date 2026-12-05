# SPDX-FileCopyrightText: 2026 Flapmax (FLAPMX LLC)
# SPDX-License-Identifier: BSD-3-Clause
import json
import os
import pytest
from nofom_eval.inputs import InputIndex
from nofom_eval.predictions import PredictionsError, parse_predictions, read_predictions

INDEX = InputIndex(frozenset({'a'}), 5)

@pytest.mark.parametrize('body', [
    '{"predictions":{"a":0,"a":1}}',
    '{"predictions":{"a":0},"secret":"not allowed"}',
    '{"predictions":{"a":true}}',
    '{"predictions":{"a":5}}',
])
def test_malformed_output(body):
    with pytest.raises(PredictionsError):
        parse_predictions(body, INDEX)

def test_refuse_symlink(tmp_path):
    secret = tmp_path / 'operator-file'
    secret.write_text('{"predictions":{"a":0}}')
    (tmp_path / 'predictions.json').symlink_to(secret)
    with pytest.raises(PredictionsError):
        read_predictions(tmp_path, INDEX, 1024)

def test_refuse_fifo_without_blocking(tmp_path):
    os.mkfifo(tmp_path / 'predictions.json')
    with pytest.raises(PredictionsError):
        read_predictions(tmp_path, INDEX, 1024)

def test_item_cap():
    body = json.dumps({'predictions':{str(i):0 for i in range(100001)}})
    with pytest.raises(PredictionsError):
        parse_predictions(body, INDEX)

def test_regular_file_works(tmp_path):
    (tmp_path/'predictions.json').write_text('{"predictions":{"a":0}}')
    assert read_predictions(tmp_path, INDEX, 1024) == {'a':0}
