class HTMLMotionError(RuntimeError):
    """Base error for user-facing failures."""


class ToolNotFound(HTMLMotionError):
    pass


class ProjectError(HTMLMotionError):
    pass


class ExportError(HTMLMotionError):
    pass
