"""The scoring stack, driven from the host.

Scoring has no Inspect sandbox. The scorer is a host process — Playwright
drives the app, the database and the traces are read back — so the app's
stack is a plain `docker compose` project it starts and removes itself.
Nothing here runs inside a container, which is why the bench can itself run
anywhere a `docker` CLI reaches a daemon.

One stack per case: the goldens were captured on a pristine database.

A stack has one of two shapes (`TOPOLOGIES`). `single` is the sample's
compose as it is: one app process, which serves the pages and anything
they call. `split` layers `split.yaml` over it: the same image runs twice,
as `front` (published, what the browser drives) and `back` (published
nowhere, reached only from `front` at the address the bench sets). Two
processes share the database and nothing else, so a page side that
needs its own memory or session on the other side of the call fails.

Stacks of the same sample can run side by side. Each is its own compose
project and publishes on a free host port it picks itself, so the URL a
case is played against belongs to the stack (`Stack.base_url`), not to the
process. The goldens do not care which port it was: parity replaces the
base URL with a token and the span condenser erases hosts.
"""

import asyncio
import fcntl
import json
import os
import re
import socket
import subprocess
import sys
import time
import uuid
from collections import deque
from contextlib import asynccontextmanager
from pathlib import Path
from threading import Timer
from typing import IO
from urllib.parse import urlsplit, urlunsplit

import settings

from .compose import sample_env, scoring_compose, split_compose
from .seeds import sample

# What `docker compose up` prints when the host port went to someone else
# between the pick and the bind.
PORT_TAKEN = re.compile(r"port is already allocated|address already in use")
STREAM_TAIL_LINES = 40
# How many of the host's stack slots each shape holds: one per app JVM, so
# `STACK_MAX_LIVE` stays a count of JVMs, the thing that overloads a host.
TOPOLOGIES = {"single": 1, "split": 2}


def _say(line: str) -> None:
    print(f"[stack] {line.rstrip()}", file=sys.stderr, flush=True)


class BuildError(RuntimeError):
    """The tree under test did not build: its own failure, not the bench's.

    A build cut off by its timeout is not one: that is the host's.
    """


class StackTimeoutError(RuntimeError):
    """A compose step outlived its timeout and was killed."""


class PortTakenError(RuntimeError):
    """`up` lost the port it picked: pick another, it is not a broken app."""


def _free_port() -> int:
    """A host port nothing listens on right now, chosen by the kernel.

    Bound on every interface, as compose publishes, so a port that is only
    free on loopback is not mistaken for a free one.
    """
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind(("", 0))
        return probe.getsockname()[1]


def _at_port(url: str, port: int) -> str:
    """The sample's `target_url`, context path and all, on ``port``."""
    parts = urlsplit(url)
    return urlunsplit(parts._replace(netloc=f"{parts.hostname}:{port}"))


def _layers(slug: str, topology: str) -> tuple[Path, ...]:
    """The compose files a shape layers over the sample's own."""
    if topology not in TOPOLOGIES:
        raise ValueError(
            f"unknown stack topology {topology!r}; one of {list(TOPOLOGIES)}"
        )
    return (split_compose(slug),) if topology == "split" else ()


class Stack:
    def __init__(
        self, slug: str, topology: str, overrides: tuple[Path, ...]
    ) -> None:
        prefix = settings.STACK_PROJECT_PREFIX
        self.project = f"{prefix}{slug}-{uuid.uuid4().hex[:8]}"
        self._compose = scoring_compose(slug)
        # Compose files layered over the sample's own, in order: the
        # shape's first, then the caller's. Scoring and capture pass no
        # overrides; only out-of-band measurements add one.
        self._overrides = (*_layers(slug, topology), *overrides)
        self._target = sample(slug)["target_url"]
        self._env = {
            **os.environ,
            "BENCH_CHECKOUT": settings.checkout(),
            "BENCH_SAMPLE_ENV": str(sample_env(slug)),
        }
        self.base_url = ""

    def _publish(self, port: int) -> None:
        """Bind the app to ``port``: compose and the flows both follow it.

        `APP_HTTP_PORT` is what the sample's compose publishes and what its
        public-URL variable defaults to, so the app's own links and the
        address the flows drive cannot disagree.
        """
        self._env["APP_HTTP_PORT"] = str(port)
        self.base_url = _at_port(self._target, port)

    def _check_ports(self, port: int) -> None:
        """Refuse a stack whose app would not answer its own address.

        With a free port outside and another inside, a self-call built
        from the Host header or getServerPort() lands on a dead port, and
        only an agent's tree notices: a pristine one never calls itself,
        so a no-op score is green either way. The healthcheck probing the
        published port is what proves the app really listens there.
        """
        out = subprocess.run(
            self._argv("config", "--format", "json"),
            env=self._env,
            capture_output=True,
            text=True,
            check=True,
        )
        services = json.loads(out.stdout)["services"]
        for name, service in services.items():
            published = [
                (int(p["published"]), int(p["target"]))
                for p in service.get("ports", [])
            ]
            if not any(outside == port for outside, _ in published):
                continue
            for outside, inside in published:
                if outside != inside:
                    raise RuntimeError(
                        f"{self.project}: {name} publishes {outside} on "
                        f"{inside}; map APP_HTTP_PORT one to one"
                    )
            probe = " ".join(service.get("healthcheck", {}).get("test", []))
            if f":{port}/" not in probe:
                raise RuntimeError(
                    f"{self.project}: {name}'s healthcheck does not probe "
                    f"port {port}: {probe!r}"
                )
            return
        raise RuntimeError(f"{self.project}: no service publishes {port}")

    def _argv(self, *args: str) -> list[str]:
        return [
            "docker",
            "compose",
            "--ansi",
            "never",
            "-p",
            self.project,
            "-f",
            str(self._compose),
            *(arg for extra in self._overrides for arg in ("-f", str(extra))),
            *args,
        ]

    def _stream(self, args: tuple[str, ...], timeout: int) -> None:
        """Run, echoing every line as it arrives: a build is minutes long."""
        process = subprocess.Popen(
            self._argv(*args),
            env=self._env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        timer = Timer(timeout, process.kill)
        timer.start()
        taken = False
        tail: deque[str] = deque(maxlen=STREAM_TAIL_LINES)
        try:
            assert process.stdout is not None
            for line in process.stdout:
                _say(line)
                tail.append(line.rstrip())
                taken = taken or PORT_TAKEN.search(line) is not None
            if process.wait() != 0:
                if taken:
                    raise PortTakenError(f"compose {args[0]}: port taken")
                if timer.finished.is_set():
                    raise StackTimeoutError(
                        f"docker compose {args[0]} outlived {timeout} s"
                    )
                raise RuntimeError(
                    f"docker compose {args[0]} failed:\n" + "\n".join(tail)
                )
        finally:
            timer.cancel()
            process.kill()

    def up(self) -> None:
        """Build and start on a free port; on a lost port, start again.

        A retry removes what the failed `up` created, volumes included, so
        the stack that finally answers still has a pristine database. The
        built image is kept: only the first attempt pays for the build.

        Only building and creating the containers holds the host's build
        lock: two stacks of one sample build from one context and cache,
        and concurrent builds race, one failing while the other holds
        the build. Starting waits for the database to be healthy before
        the app is created; under the lock, that wait serialized every
        stack on the host (the lock was held 93% of a measured minute of
        mutation grading). A created container is
        bound to its image's id, and `--no-recreate` keeps the start
        from swapping it for a later build.
        """
        for _ in range(settings.STACK_PORT_ATTEMPTS):
            port = _free_port()
            self._publish(port)
            self._check_ports(port)
            build = _await_build()
            try:
                self._stream(
                    ("up", "--no-start", "--build"),
                    settings.STACK_BUILD_TIMEOUT_S,
                )
            except (PortTakenError, StackTimeoutError):
                raise
            except RuntimeError as error:
                raise BuildError(str(error)) from error
            finally:
                build.close()
            try:
                self._stream(
                    ("up", "-d", "--no-build", "--no-recreate"),
                    settings.STACK_BUILD_TIMEOUT_S,
                )
            except PortTakenError:
                _say(f"port of {self.base_url} was taken; picking another")
                self._remove(("down", "-v", "--remove-orphans"))
                continue
            _say(f"{self.project} publishes {self.base_url}")
            self._await_ready()
            return
        raise RuntimeError(
            f"{self.project}: no free port after "
            f"{settings.STACK_PORT_ATTEMPTS} attempts"
        )

    def build(self) -> None:
        """Build the stack's images only, under the build lock."""
        self._publish(_free_port())
        lock = _await_build()
        try:
            self._stream(("build",), settings.STACK_BUILD_TIMEOUT_S)
        except StackTimeoutError:
            raise
        except RuntimeError as error:
            raise BuildError(str(error)) from error
        finally:
            lock.close()

    def _states(self) -> list[dict]:
        out = subprocess.run(
            self._argv("ps", "-a", "--format", "json"),
            env=self._env,
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
        if out.startswith("["):
            return json.loads(out)
        return [json.loads(line) for line in out.splitlines()]

    def _await_ready(self) -> None:
        """Wait until every service is healthy or a one-shot exited 0.

        `up --wait` is no use here: it fails when a one-shot service exits,
        even successfully, and the stacks have one.
        """
        deadline = time.monotonic() + settings.STACK_HEALTHY_TIMEOUT_S
        last = 0.0
        while time.monotonic() < deadline:
            waiting = []
            for svc in self._states():
                name, state = svc["Service"], svc["State"]
                if state == "exited":
                    if svc["ExitCode"] != 0:
                        raise RuntimeError(f"{name} exited {svc['ExitCode']}")
                elif state != "running" or svc["Health"] not in (
                    "",
                    "healthy",
                ):
                    waiting.append(f"{name}={svc['Health'] or state}")
            if not waiting:
                return
            if time.monotonic() - last > settings.STACK_REPORT_INTERVAL_S:
                _say(f"waiting for {', '.join(waiting)}")
                last = time.monotonic()
            time.sleep(settings.STACK_POLL_INTERVAL_S)
        raise RuntimeError(
            f"stack not ready after {settings.STACK_HEALTHY_TIMEOUT_S}s"
        )

    def _remove(self, args: tuple[str, ...]) -> None:
        subprocess.run(
            self._argv(*args),
            env=self._env,
            capture_output=True,
        )

    def down(self) -> None:
        self._remove(("down", "-v", "--remove-orphans", "--rmi", "local"))

    def logs(self, service: str) -> str:
        """What a service printed so far, stdout and stderr together."""
        return subprocess.run(
            self._argv("logs", "--no-color", service),
            env=self._env,
            capture_output=True,
            text=True,
        ).stdout

    def copy_out(self, service: str, source: str, target: Path) -> bool:
        """Take a file out of a running service; False if it is not there.

        Best effort on purpose: a case is graded on its behaviour, so a
        missing file must not turn a measurement into an error.
        """
        result = subprocess.run(
            self._argv("cp", f"{service}:{source}", str(target)),
            env=self._env,
            capture_output=True,
            text=True,
        )
        return result.returncode == 0

    async def exec(
        self, service: str, argv: list[str], stdin: str
    ) -> subprocess.CompletedProcess:
        return await asyncio.to_thread(
            subprocess.run,
            self._argv("exec", "-T", service, *argv),
            env=self._env,
            input=stdin,
            capture_output=True,
            text=True,
        )


def _try_slots(count: int) -> list[IO] | None:
    """``count`` of the host's stack slots, held until closed; or None.

    A slot is an exclusive `flock` on its own file, so it is shared by
    every bench process on the host and freed by the kernel when the
    process that held it dies, whatever killed it. All or none: a split
    stack that kept one slot while it waited for a second could wait
    forever on another that did the same.
    """
    settings.LOCKS.mkdir(parents=True, exist_ok=True)
    held: list[IO] = []
    for index in range(settings.STACK_MAX_LIVE):
        handle = open(settings.LOCKS / f"stack-{index}.lock", "w")
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            handle.close()
            continue
        held.append(handle)
        if len(held) == count:
            return held
    for handle in held:
        handle.close()
    return None


async def _slots(count: int) -> list[IO]:
    """Wait for free stack slots, polling, so a time limit can cancel it."""
    if count > settings.STACK_MAX_LIVE:
        raise RuntimeError(
            f"a stack needs {count} slots and STACK_MAX_LIVE is "
            f"{settings.STACK_MAX_LIVE}"
        )
    reported = False
    while True:
        held = _try_slots(count)
        if held is not None:
            return held
        if not reported:
            _say(
                f"fewer than {count} of {settings.STACK_MAX_LIVE} stack "
                f"slots are free; waiting"
            )
            reported = True
        await asyncio.sleep(settings.STACK_POLL_INTERVAL_S)


def _try_build() -> IO | None:
    """The host's build slot, held until closed; None if someone builds.

    One exclusive `flock` on one file, shared by every bench process on
    the host and freed by the kernel when the process that held it dies,
    whatever killed it — the same shape as a stack slot, but for builds:
    a slot caps how many stacks are UP, this caps how many are BUILDING,
    because two builds of one image tag cannot run side by side.
    """
    settings.LOCKS.mkdir(parents=True, exist_ok=True)
    handle = open(settings.LOCKS / "build.lock", "w")
    try:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        handle.close()
        return None
    return handle


def _await_build() -> IO:
    """Wait for the build slot, polling, so a time limit can cancel it."""
    reported = False
    while True:
        handle = _try_build()
        if handle is not None:
            return handle
        if not reported:
            _say("another stack is building; waiting for the build lock")
            reported = True
        time.sleep(settings.STACK_POLL_INTERVAL_S)


@asynccontextmanager
async def running(slug: str, topology: str, overrides: tuple[Path, ...]):
    """The case's stack, built from the tree under test, removed after."""
    stack = Stack(slug, topology, overrides)
    held = await _slots(TOPOLOGIES[topology])
    try:
        try:
            await asyncio.to_thread(stack.up)
            yield stack
        finally:
            stack.down()
    finally:
        for slot in held:
            slot.close()
