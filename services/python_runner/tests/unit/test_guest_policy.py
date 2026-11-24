import pytest

from python_runner.execution.guest_policy import (
    MODULE_EXPORTS,
    SubmissionPolicyError,
    compile_submission,
    permitted_import,
    submission_namespace,
)


@pytest.mark.parametrize('module', MODULE_EXPORTS)
def test_each_curated_module_can_be_loaded(module):
    assert set(vars(permitted_import(module))) == set(MODULE_EXPORTS[module].split())


@pytest.mark.parametrize('source', [
    'import os',
    'import sys',
    'import ctypes',
    'import pip',
    'import collections.abc',
    'from collections import *',
    'from functools import wraps',
    'open("file")',
    'eval("1 + 2")',
])
def test_guest_policy_rejects_prohibited_operations(source):
    with pytest.raises(SubmissionPolicyError):
        compile_submission(source)


def test_guest_policy_supports_curated_exports_and_classes(capsys):
    source = """
import math
from itertools import pairwise

class Result:
    def __init__(self, numbers):
        self.numbers = numbers

print(sum(math.gcd(a, b) for a, b in pairwise(Result([2, 4, 8]).numbers)))
"""
    exec(compile_submission(source), submission_namespace())
    assert capsys.readouterr().out == '6\n'
