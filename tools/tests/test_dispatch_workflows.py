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
   itself inside an expression), no actions/cache step, no ``cache*`` input to a setup-* action,
   ``package-manager-cache: false`` on every actions/setup-node step (v5 and later cache on their
   own once package.json names a package manager), and no local action or reusable workflow,
   whose steps this test does not read.
5. A checkout of another repository has ``persist-credentials: false`` and its ref is
   ``steps.<id>.outputs.ref`` of an earlier step of the same job whose script is exactly PIN_SCRIPT.

Action names are compared without regard to case, as GitHub resolves them. Every workflow whose
only trigger is workflow_dispatch is in WORKFLOWS or, with the reason, in EXEMPT; an exempt
workflow checks out no other repository.
"""

import re
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = ['browser-search-timing.yml', 'browser-drivers.yml', 'platform-fingerprint.yml']
EXEMPT = {'release.yml': "builds and checks this repository's own release tag; checks out no other repository"}
MAIN_ONLY = "github.ref == 'refs/heads/main'"
READ_ONLY = {'contents': 'read'}
# The step that reads the pin, word for word (shell: python), so that a step that only mentions
# dependencies.json cannot pass for it.
PIN_SCRIPT = """import json, os
pin = json.load(open('dependencies.json'))['development_source']['commit']
with open(os.environ['GITHUB_OUTPUT'], 'a') as f:
    f.write('ref=' + pin + '\\n')
"""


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


def triggers(workflow):
    # PyYAML (YAML 1.1) reads the key `on` as True.
    value = workflow.get('on', workflow.get(True))
    return [value] if isinstance(value, str) else list(value or [])


def other_checkouts(workflow):
    """The repositories that the workflow's checkout steps name."""
    return [(step.get('with') or {})['repository'] for job in (workflow.get('jobs') or {}).values()
            for step in job.get('steps') or []
            if str(step.get('uses', '')).strip().lower().startswith('actions/checkout')
            and 'repository' in (step.get('with') or {})]


def unlisted(directory):
    """Workflow files in a directory whose only trigger is workflow_dispatch but that are in
    neither WORKFLOWS nor EXEMPT."""
    return sorted(path.name for path in Path(directory).iterdir() if path.suffix in ('.yml', '.yaml')
                  and path.name not in WORKFLOWS and path.name not in EXEMPT
                  and triggers(yaml.safe_load(path.read_text(encoding='utf-8'))) == ['workflow_dispatch'])


def violations(workflow):
    """The conditions a parsed workflow breaks, as short messages (empty when it keeps all)."""
    found = []
    names = triggers(workflow)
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
        if 'uses' in job:
            found.append(f"4: job {name} calls {job['uses']}, whose steps this test does not read")
        pins = set()
        for step in job.get('steps') or []:
            uses = str(step.get('uses', '')).strip()
            action = uses.lower()
            given = step.get('with') or {}
            if action.startswith('actions/cache'):
                found.append(f'4: job {name} uses {uses}')
            if action.startswith('actions/setup-') and any(str(key).startswith('cache') for key in given):
                found.append(f'4: job {name} passes cache to {uses}')
            if action.startswith('actions/setup-node') and given.get('package-manager-cache') is not False:
                found.append(f'4: job {name} runs {uses} without package-manager-cache: false')
            if action.startswith('./'):
                found.append(f'4: job {name} uses {uses}, whose steps this test does not read')
            if step.get('id') and step.get('shell') == 'python' and step.get('run') == PIN_SCRIPT:
                pins.add(step['id'])
            if action.startswith('actions/checkout') and 'repository' in given:
                if given.get('persist-credentials') is not False:
                    found.append(f"5: job {name} checks out {given['repository']} with credentials")
                ref = re.fullmatch(r'steps\.([\w-]+)\.outputs\.ref', expression(given.get('ref', '')))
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
      - uses: actions/setup-node@v6
        with:
          node-version: '22'
          package-manager-cache: false
      - id: shared
        shell: python
        run: |
          import json, os
          pin = json.load(open('dependencies.json'))['development_source']['commit']
          with open(os.environ['GITHUB_OUTPUT'], 'a') as f:
              f.write('ref=' + pin + '\\n')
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
    ('4', '    runs-on: ubuntu-latest\n', '    runs-on: ubuntu-latest\n    env:\n      T: ${{ secrets.TOKEN }}\n'),
    ('4', '    runs-on: ubuntu-latest\n', "    runs-on: ubuntu-latest\n    env:\n      T: ${{ secrets['TOKEN'] }}\n"),
    ('4', '    runs-on: ubuntu-latest\n', '    runs-on: ubuntu-latest\n    env:\n      T: ${{ toJSON(secrets) }}\n'),
    # GitHub resolves owner and name of an action without regard to case.
    ('4', '      - uses: actions/checkout@v5\n      - uses: actions/setup-python',
     '      - uses: actions/checkout@v5\n      - uses: Actions/Cache@v4\n        with:\n          path: x\n          key: y\n'
     '      - uses: actions/setup-python'),
    ('4', "          python-version: '3.13'\n", "          python-version: '3.13'\n          cache-dependency-path: x\n"),
    ('4', '          package-manager-cache: false\n', ''),
    ('4', '          package-manager-cache: false\n', '          package-manager-cache: true\n'),
    ('4', '      - uses: actions/checkout@v5\n      - uses: actions/setup-python',
     '      - uses: actions/checkout@v5\n      - uses: ./.github/actions/prepare\n      - uses: actions/setup-python'),
    ('4', '    runs-on: ubuntu-latest\n    steps:\n', '    uses: ./.github/workflows/other.yml\n    steps:\n'),
    ('4', '    runs-on: ubuntu-latest\n', "    runs-on: ubuntu-latest\n    env:\n      T: ${{ secrets[format('{0}', 'TOKEN')] }}\n"),
    ('5', '          persist-credentials: false\n', ''),
    ('5', '      - uses: actions/checkout@v5\n        with:\n          repository: fieldalgo/openphysics\n'
     '          ref: ${{ steps.shared.outputs.ref }}\n          persist-credentials: false\n',
     '      - uses: Actions/Checkout@v5\n        with:\n          repository: fieldalgo/openphysics\n          ref: main\n'),
    ('5', '          persist-credentials: false\n', '          persist-credentials: true\n'),
    ('5', '          ref: ${{ steps.shared.outputs.ref }}\n', '          ref: ${{ github.event.inputs.ref }}\n'),
    ('5', '          ref: ${{ steps.shared.outputs.ref }}\n', '          ref: main\n'),
    ('5', "          pin = json.load(open('dependencies.json'))['development_source']['commit']\n", "          pin = 'main'\n"),
    # Mentioning dependencies.json is not reading the pin from it.
    ('5', "          pin = json.load(open('dependencies.json'))['development_source']['commit']\n",
     "          pin = 'main'  # dependencies.json\n"),
    ('5', '        shell: python\n', ''),
    ('5', '          ref: ${{ steps.shared.outputs.ref }}\n', '          ref: ${{ steps.shared.outputs.other }}\n'),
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



def test_every_dispatch_only_workflow_is_listed_or_exempt():
    assert unlisted(ROOT / '.github' / 'workflows') == []


@pytest.mark.parametrize('name', EXEMPT)
def test_an_exempt_workflow_checks_out_no_other_repository(name):
    path = ROOT / '.github' / 'workflows' / name
    assert path.is_file(), f'{name} is exempt but missing'
    assert name not in WORKFLOWS
    assert other_checkouts(yaml.safe_load(path.read_text(encoding='utf-8'))) == []


def test_an_unlisted_dispatch_only_workflow_is_found(tmp_path):
    (tmp_path / 'new.yml').write_text(SAFE, encoding='utf-8')
    (tmp_path / 'pushed.yml').write_text(SAFE.replace('  workflow_dispatch:\n', '  workflow_dispatch:\n  push:\n'),
                                         encoding='utf-8')
    (tmp_path / WORKFLOWS[0]).write_text(SAFE, encoding='utf-8')
    (tmp_path / 'release.yml').write_text(SAFE, encoding='utf-8')
    assert unlisted(tmp_path) == ['new.yml']


def test_an_exempt_workflow_that_checks_out_another_repository_is_seen():
    assert other_checkouts(yaml.safe_load(SAFE)) == ['fieldalgo/openphysics']
    assert other_checkouts(yaml.safe_load(SAFE.replace('uses: actions/checkout@v5\n        with:',
                                                       'uses: ACTIONS/checkout@v5\n        with:'))) == ['fieldalgo/openphysics']
