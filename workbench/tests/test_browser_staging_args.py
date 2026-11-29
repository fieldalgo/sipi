"""Staging refuses an engine checkout other than engine-ref.txt unless a development
commit is named explicitly (`--allow-engine-ref`); no download or build happens here."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / 'workbench/packaging/browser.py'


def stage(tmp_path, *extra):
    engine = tmp_path / 'engine'
    subprocess.run(['git', 'init', '-q', str(engine)], check=True)
    (engine / 'f').write_text('x')
    subprocess.run(['git', '-C', str(engine), '-c', 'user.name=t', '-c', 'user.email=t@example.invalid', 'add', 'f'], check=True)
    subprocess.run(['git', '-C', str(engine), '-c', 'user.name=t', '-c', 'user.email=t@example.invalid', 'commit', '-qm', 'x'], check=True)
    head = subprocess.check_output(['git', '-C', str(engine), 'rev-parse', 'HEAD'], text=True).strip()
    args = [a.replace('HEAD_SHA', head) for a in extra]
    run = subprocess.run([sys.executable, str(SCRIPT), '--engine', str(engine), '--shared', str(engine), '--output', str(tmp_path / 'out'), *args],
                         capture_output=True, text=True, cwd=SCRIPT.parent)
    return run, head, engine


def test_a_commit_other_than_engine_ref_is_refused_by_default(tmp_path):
    run, _, _ = stage(tmp_path)
    assert run.returncode != 0 and 'exact engine-ref.txt commit.' in run.stderr


def test_the_override_needs_a_full_hash_and_the_same_clean_commit(tmp_path):
    run, _, _ = stage(tmp_path, '--allow-engine-ref', 'abc123')
    assert run.returncode != 0 and 'full 40-character' in run.stderr
    run, _, _ = stage(tmp_path / 'b', '--allow-engine-ref', 'f' * 40)
    assert run.returncode != 0 and '--allow-engine-ref commit' in run.stderr


def test_the_named_commit_passes_the_engine_check(tmp_path):
    # It then stops at a later check (setuptools version or the shared checkout),
    # which shows that the engine commit itself was accepted.
    run, _, _ = stage(tmp_path, '--allow-engine-ref', 'HEAD_SHA')
    assert 'engine-ref.txt' not in run.stderr
