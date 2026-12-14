"""Manual main-only workflows that build another repository stay safe (HQ decision 2026-12-12).

The workflows in WORKFLOWS check out fieldalgo/openphysics at the pin in dependencies.json and
build and run it, which CodeQL reports as possible cache poisoning. Such an alert is closed only
while the workflow keeps all five conditions below, and this test checks them on every pull
request. A new workflow of this kind is added to WORKFLOWS in the same pull request; never
switch the CodeQL rule off instead.

1. The only trigger is workflow_dispatch.
2. Every job has ``if: github.ref == 'refs/heads/main'``.
3. permissions is exactly ``contents: read``; a job sets none or the same.
4. No reference to the secrets context (``secrets.NAME``, ``secrets['NAME']`` or ``secrets``
   itself inside an expression), no actions/cache step, no ``cache`` input to a setup-* action.
5. A checkout of another repository has ``persist-credentials: false`` and its ref is the output
   of an earlier step of the same job that reads dependencies.json.
"""

import re
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = ['browser-search-timing.yml', 'browser-drivers.yml', 'platform-fingerprint.yml']
MAIN_ONLY = "github.ref == 'refs/heads/main'"
READ_ONLY = {'contents': 'read'}


def strings(value):
    if isinstance(value, dict):
        for key, item in value.items():
            yield from strings(key)
            yield from strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from strings(item)
    elif isinstance(value, str):
        yield value


def expression(value):
    text = str(value).strip()
    match = re.fullmatch(r'\$\{\{\s*(.*?)\s*\}\}', text)
    return match.group(1) if match else text


def uses_secrets(text):
    """Whether a workflow string reads the secrets context: ``secrets.NAME`` anywhere, or the
    identifier ``secrets`` inside a ``${{ }}`` expression (``secrets['NAME']``, ``toJSON(secrets)``)."""
    return 'secrets.' in text or any(re.search(r'(?<![\w.-])secrets(?![\w-])', inner)
                                     for inner in re.findall(r'\$\{\{(.*?)\}\}', text, re.DOTALL))


def violations(workflow):
    """The conditions a parsed workflow breaks, as short messages (empty when it keeps all)."""
    found = []
    # PyYAML (YAML 1.1) reads the key `on` as True.
    triggers = workflow.get('on', workflow.get(True))
    names = [triggers] if isinstance(triggers, str) else list(triggers or [])
    if names != ['workflow_dispatch']:
        found.append(f'1: triggers {names}, not only workflow_dispatch')
    if workflow.get('permissions') != READ_ONLY:
        found.append(f"3: permissions {workflow.get('permissions')!r}")
    if any(uses_secrets(text) for text in strings(workflow)):
        found.append('4: a secrets reference')
    jobs = workflow.get('jobs') or {}
    if not jobs:
        found.append('2: no jobs')
    for name, job in jobs.items():
        if expression(job.get('if', '')) != MAIN_ONLY:
            found.append(f"2: job {name} has if {job.get('if')!r}")
        if 'permissions' in job and job['permissions'] != READ_ONLY:
            found.append(f"3: job {name} permissions {job['permissions']!r}")
        pins = set()
        for step in job.get('steps') or []:
            uses = str(step.get('uses', ''))
            given = step.get('with') or {}
            if uses.startswith('actions/cache'):
                found.append(f'4: job {name} uses {uses}')
            if uses.startswith('actions/setup-') and 'cache' in given:
                found.append(f'4: job {name} passes cache to {uses}')
            if 'dependencies.json' in str(step.get('run', '')) and step.get('id'):
                pins.add(step['id'])
            if uses.startswith('actions/checkout') and 'repository' in given:
                if given.get('persist-credentials') is not False:
                    found.append(f"5: job {name} checks out {given['repository']} with credentials")
                ref = re.fullmatch(r'steps\.([\w-]+)\.outputs\.[\w-]+', expression(given.get('ref', '')))
                if not ref or ref.group(1) not in pins:
                    found.append(f"5: job {name} checks out {given['repository']} at {given.get('ref')!r}, "
                                 'not an earlier step output read from dependencies.json')
    return found


SAFE = """
on:
  workflow_dispatch:
permissions:
  contents: read
jobs:
  run:
    if: github.ref == 'refs/heads/main'
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-python@v6
        with:
          python-version: '3.13'
      - id: shared
        shell: python
        run: |
          import json
          pin = json.load(open('dependencies.json'))['development_source']['commit']
      - uses: actions/checkout@v5
        with:
          repository: fieldalgo/openphysics
          ref: ${{ steps.shared.outputs.ref }}
          persist-credentials: false
"""


def test_the_safe_example_passes():
    assert violations(yaml.safe_load(SAFE)) == []


@pytest.mark.parametrize('condition, old, new', [
    ('1', 'on:\n  workflow_dispatch:\n', 'on:\n  workflow_dispatch:\n  push:\n'),
    ('1', 'on:\n  workflow_dispatch:\n', 'on:\n  pull_request_target:\n'),
    ('1', 'on:\n  workflow_dispatch:\n', 'on: [workflow_dispatch, workflow_run]\n'),
    ('1', 'on:\n  workflow_dispatch:\n', 'on:\n  workflow_dispatch:\n  schedule:\n    - cron: "0 0 * * *"\n'),
    ('2', "    if: github.ref == 'refs/heads/main'\n", ''),
    ('2', "    if: github.ref == 'refs/heads/main'\n", "    if: github.ref != ''\n"),
    ('3', 'permissions:\n  contents: read\n', 'permissions:\n  contents: write\n'),
    ('3', 'permissions:\n  contents: read\n', ''),
    ('3', '    runs-on: ubuntu-latest\n', '    runs-on: ubuntu-latest\n    permissions:\n      actions: write\n'),
    ('4', "          python-version: '3.13'\n", "          python-version: '3.13'\n          cache: pip\n"),
    ('4', '      - uses: actions/checkout@v5\n      - uses: actions/setup-python',
     '      - uses: actions/checkout@v5\n      - uses: actions/cache@v4\n        with:\n          path: x\n          key: y\n'
     '      - uses: actions/setup-python'),
    ('4', '          import json\n', '          import json  # ${{ secrets.TOKEN }}\n'),
    ('4', '          import json\n', "          import json  # ${{ secrets['TOKEN'] }}\n"),
    ('4', '          import json\n', '          import json  # ${{ toJSON(secrets) }}\n'),
    ('4', '    runs-on: ubuntu-latest\n', "    runs-on: ubuntu-latest\n    env:\n      T: ${{ secrets[format('{0}', 'TOKEN')] }}\n"),
    ('5', '          persist-credentials: false\n', ''),
    ('5', '          persist-credentials: false\n', '          persist-credentials: true\n'),
    ('5', '          ref: ${{ steps.shared.outputs.ref }}\n', '          ref: ${{ github.event.inputs.ref }}\n'),
    ('5', '          ref: ${{ steps.shared.outputs.ref }}\n', '          ref: main\n'),
    ('5', "          pin = json.load(open('dependencies.json'))['development_source']['commit']\n", "          pin = 'main'\n"),
])
def test_each_broken_condition_fails(condition, old, new):
    assert SAFE.count(old) == 1
    found = violations(yaml.safe_load(SAFE.replace(old, new)))
    assert found and all(message.startswith(condition + ':') for message in found), found


@pytest.mark.parametrize('name', WORKFLOWS)
def test_listed_workflow_keeps_the_conditions(name):
    path = ROOT / '.github' / 'workflows' / name
    assert path.is_file(), f'{name} is listed but missing'
    assert violations(yaml.safe_load(path.read_text(encoding='utf-8'))) == []


@pytest.mark.parametrize('text', ['# keeps no secrets', "${{ inputs.secrets_note }}", "${{ env.my-secrets }}",
                                  "${{ steps.secrets_check.outputs.ok }}"])
def test_the_word_secrets_outside_the_context_is_not_a_reference(text):
    assert not uses_secrets(text)
