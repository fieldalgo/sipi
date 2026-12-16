"""Per-job mesh policy for interactive cross-section calculations."""
from contextlib import contextmanager
from contextvars import ContextVar

# Outside an interactive job the mesher uses its normal point budget.
_job = ContextVar('sipi_mesh_job', default=None)
_evaluation = ContextVar('sipi_mesh_evaluation', default=('analysis', None))


@contextmanager
def interactive_mesh(report, max_points=None):
    """Report mesh progress of this job; ``max_points`` is its point limit (None: no limit)."""
    token = _job.set((report, max_points))
    try:
        yield
    finally:
        _job.reset(token)


@contextmanager
def mesh_evaluation(stage, parameter):
    token = _evaluation.set((stage, parameter))
    try:
        yield
    finally:
        _evaluation.reset(token)


def notify(stage, points, iteration=None):
    job = _job.get()
    if job is not None:
        report = job[0]
        evaluation, parameter = _evaluation.get()
        report(dict(stage=stage, points=points, iteration=iteration,
                    evaluation=evaluation, parameter=parameter))


def mesh_options():
    job = _job.get()
    if job is None:
        return {}
    return dict(max_points=job[1], on_progress=lambda iteration, points: notify('meshing', points, iteration))
