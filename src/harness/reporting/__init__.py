"""Tables and figures over what the logs and the kept solves recorded.

Read-only: it opens Inspect logs and `out/solves/`, and writes
`out/reports/<score profile>/`. Nothing it writes is read back by a score.
"""

from .report import report

__all__ = ["report"]
