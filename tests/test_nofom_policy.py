# SPDX-FileCopyrightText: 2026 Flapmax (FLAPMX LLC)
# SPDX-License-Identifier: BSD-3-Clause
from dataclasses import replace
import pytest
from tests.conftest import make_settings, make_message
from nofom_eval.cli import validate_policy

def test_accept_declared_policy():
    validate_policy(make_settings(), make_message(routeVersion='nofom-eval-0.1.0'))

def test_refuse_weakened_network():
    s=make_settings()
    with pytest.raises(ValueError):
        validate_policy(replace(s,sandbox=replace(s.sandbox,network_mode='bridge')),make_message(routeVersion='nofom-eval-0.1.0'))

def test_refuse_undeclared_version():
    with pytest.raises(ValueError):
        validate_policy(make_settings(),make_message())

def test_refuse_changed_caps():
    with pytest.raises(ValueError):
        validate_policy(make_settings(max_run_seconds=3600),make_message(routeVersion='nofom-eval-0.1.0'))
