"""Where the score phase's replay leaves what it saw, for every scorer.

A leaf on purpose: the replay (`src/harness/replay.py`) writes it and the
scorers read it, and neither may import the other.
"""

from inspect_ai.scorer import INCORRECT, Score
from inspect_ai.solver import TaskState

STORE_KEY = "replay"


def observation(state: TaskState) -> dict:
    """What the replay saw, for a scorer. Absent is a wiring error."""
    seen = state.store.get(STORE_KEY)
    if seen is None:
        raise RuntimeError(
            "no replay in the sample's store: the score phase's solver must "
            "be replayed_case"
        )
    return seen


def unbuilt(case: str, reason: str) -> dict:
    """What the replay saw of a tree that does not build: nothing ran."""
    return {
        "case": case,
        "unbuilt": reason,
        "failure": None,
        "artifacts": None,
        "deltas": None,
        "trace": None,
    }


def unbuilt_score(seen: dict) -> Score | None:
    """The case fails when its tree did not build; `None`: it built."""
    reason = seen.get("unbuilt")
    if reason is None:
        return None
    return Score(
        value=INCORRECT,
        answer=seen["case"],
        explanation=f"{seen['case']}=unbuilt: {reason}",
        metadata={"case": seen["case"], "unbuilt": reason},
    )
