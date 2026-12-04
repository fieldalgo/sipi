"""Per-job mesh policy for interactive cross-section calculations."""
from contextlib import contextmanager
from contextvars import ContextVar

# Outside an interactive job the mesher uses its normal point budget.
_job = ContextVar('sipi_mesh_job', default=None)
_evaluation = ContextVar('sipi_mesh_evaluation', default=('analysis', None))


@contextmanager
def interactive_mesh(report):
    token = _job.set(report)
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
    report = _job.get()
    if report is not None:
        evaluation, parameter = _evaluation.get()
        report(dict(stage=stage, points=points, iteration=iteration,
                    evaluation=evaluation, parameter=parameter))


def mesh_options():
    if _job.get() is None:
        return {}
    return dict(max_points=None, on_progress=lambda iteration, points: notify('meshing', points, iteration))
