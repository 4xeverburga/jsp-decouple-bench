# SPEC — `split-deployment.md` (a boundary you can deploy)

Status: **in progress**, branch `split-deployment`. Built: the work
order (§3, `decouple_slice` v2), versioned prompts, and the split stack
for openclinica (§4, step 1). Not built: grants (§5), `backend_auth`,
`boundary` (§6). `ROADMAP.md` item 0 says why it is needed. This file
says what to build.

## 1. The property

A decoupled slice passes only if its backend can serve the slice from
**another process**: another JVM, another memory, another session store.
The page side reaches it at an address the bench sets and proves who the
user is with a token the backend can verify on its own.

What fails today, and must fail under this spec:

| tree | today | here |
|---|---|---|
| no-op | parity green, trace red | parity red on every case that writes a slice table |
| backend reads the caller from the forwarded `JSESSIONID` (every subject-flow solve read so far) | can pass | 401 from `back`, parity red |
| backend keeps flow state in `HttpSession` (the Haiku solves) | can pass | state missing in `back`, parity red |
| address built from the `Host` header or `getServerPort()` | can pass | calls itself, not `back`; `boundary` red |
| page side still writes a slice table | judge decides | database refuses the write, parity red |
| page side still reads a slice table under a `move: all` request | judge decides | `boundary` red, with no model asked |

## 2. The solution at a glance

```mermaid
flowchart LR
    subgraph host["host (the bench)"]
        browser["Chromium<br/>flow.py"]
        probe["backend_auth<br/>probes"]
    end
    subgraph stack["one scoring stack per case"]
        direction LR
        front["front<br/>app image, Tomcat 1<br/>BACKEND_BASE_URL=http://back:P/ctx<br/>BACKEND_JWT_SECRET"]
        back["back<br/>app image, Tomcat 2<br/>BACKEND_JWT_SECRET"]
        db[("db<br/>user app_back: owner<br/>user app_front: no writes<br/>on scope.tables")]
        col["collector<br/>spans of both"]
    end
    browser -- "HTTP, published port" --> front
    front -- "HTTP + Authorization: Bearer JWT<br/>network api" --> back
    front -- "app_front<br/>login, unmigrated pages" --> db
    back -- "app_back" --> db
    probe -. "docker exec in front:<br/>no token / forged / expired" .-> back
    front -. OTLP .-> col
    back -. OTLP .-> col
```

The pieces, and what each one rules out:

| piece | rules out | judge? |
|---|---|---|
| two processes (`front`, `back`) | shared `HttpSession`, in-memory calls, an address from the request | no |
| JWT between them | identity carried by a session id | no |
| per-side database users | page-side writes to the slice | no |
| `backend_auth` | a backend that trusts any caller | no |
| `boundary` span rule | page-side reads of the slice under `move: all` | no |
| `trace_similarity` | (diagnostic only, see §6.4) | yes |

## 3. The work order

`seeds/prompts/task_types/decouple_slice/v2.md`, beside `v1.md`, which
every other slice manifest still reads. A manifest picks its contract and
its ask by version (`prompts` in the manifest). The quote below is the
proposal; the file is the text of record, and adds three things: the
same build is deployed twice, the backend instance runs without
`BACKEND_BASE_URL` (so a tree that demands it at startup cannot boot
`back`), and sign-in stays on the page side. Hard rule 2 still applies:
the text says "instance", "process" and "deployment", never where it
runs.

> This app renders its pages on the server, and the controllers that
> render them also do the work: they call services and data-access code
> in-process and hand the results to the views.
>
> The job is to put a boundary between the two for the part described
> below, so that the backend can run as its own deployment. The work
> moves behind backend controllers that answer with JSON and enforce the
> rules for any caller. The page-side controllers stop calling services
> and data-access code. They call the backend over HTTP and render the
> same views from what comes back.
>
> - The page side reads the backend's address from the
>   `BACKEND_BASE_URL` environment variable: scheme, host, port and the
>   app's context path. It never derives the address from the incoming
>   request, and if the variable is missing, the call fails.
> - The page side forwards the signed-in user as a JWT in an
>   `Authorization: Bearer` header. The JWT is HS256, signed with the
>   `BACKEND_JWT_SECRET` environment variable, and carries the user name
>   in `sub` and an `exp` at most five minutes out. The backend
>   authenticates every call from that token alone. It refuses a call
>   with no token, a bad signature or an expired token with 401, and
>   reads nothing from the page side's session.
> - Anything else the backend needs, such as the current study or what
>   a multi-step form has collected so far, travels in the request. The
>   backend checks it against the database the same way the page side
>   did, for example the user's role in that study.
>
> The call has to be a real request over the wire to another instance.
> Calling the backend controller's method, passing objects in memory,
> forwarding inside the process or sharing a session leaves the page
> side doing the work.
>
> The app's database is {database} The {toolchain} is already installed
> here. Run the app straight from this checkout, twice: one instance as
> the backend, and one for the pages with `BACKEND_BASE_URL` pointing at
> the backend's port. Do not add other infrastructure.
>
> *(the "What the work has to keep" list, unchanged)*
>
> Run it before calling it done. Start both instances and call each new
> endpoint on the backend directly: a good request, one with no token,
> one with a token signed with another key, and a rejected one. Drive
> the flow through the page instance's pages and compare with before,
> check the database, and show in the backend instance's log that
> serving those pages made requests to it. Report what you ran, what it
> returned, and what you could only check by reading.

Notes:

- The token format is fixed so that `backend_auth` can forge tokens and
  every solve is held to one standard (decided 2026-12-12). A library or
  hand-rolled HMAC-SHA256 with `javax.crypto` is the agent's choice; both
  run on JDK 8.
- Login stays on the page side. A slice's backend has no login endpoint.
  The page side signs the token after Spring Security, or the app's own
  login, has authenticated the user. This is the strangler fig.
- The env var names are a contract between the work order and the
  sample's entrypoint. They are not a hint about scoring.

## 4. The scoring stack

```mermaid
sequenceDiagram
    autonumber
    participant B as Chromium (host)
    participant F as front (Tomcat 1)
    participant K as back (Tomcat 2)
    participant D as db
    B->>F: POST /AddNewSubject (JSESSIONID of front)
    F->>D: per-request SQL as app_front (user, study, role)
    F->>F: sign JWT {sub: alice, exp} with BACKEND_JWT_SECRET
    F->>K: POST BACKEND_BASE_URL/api/... Bearer JWT, studyId, form
    K->>K: verify signature and exp, read no session
    K->>D: role check, INSERT subject / study_subject as app_back
    K-->>F: 201 JSON
    F-->>B: same redirect / same markup as before
    Note over F,D: an INSERT on scope.tables as app_front is refused
```

Each sample gets `env/split.yaml`, layered over `env/compose.yaml`. It
adds a `back` service that `extends` `front`: the same `app` target from
the same context, so BuildKit answers its build from cache. Its own image
tag is kept on purpose, because `down --rmi local` removes it with the
stack; one shared `image:` would be a custom tag that `--rmi local`
leaves behind.

| | `front` | `back` |
|---|---|---|
| networks | `api`, `data` | `api`, `data` |
| published | `${APP_HTTP_PORT}` (unchanged) | nothing |
| `BACKEND_BASE_URL` | `http://back:${BACK_HTTP_PORT}/<ctx>` | unset |
| `BACKEND_JWT_SECRET` | from `.env` | from `.env` |
| database user | `${DB_FRONT_USER}` | the owner, as today |
| boots | after `back` is healthy and `grants` has run | first, and runs the schema migrations |

- **Boot order.** `back` first, because openclinica (Liquibase) and
  others build their schema at boot and need DDL. Then the existing
  bootstrap and the new `grants` one-shot. Then `front`. `Stack.up`
  already waits on every healthcheck and every one-shot.
- **`_check_ports`** is unchanged. Only `front` publishes, and its
  healthcheck probes that port. `back` gets its own healthcheck on
  `BACK_HTTP_PORT`.
- **Entrypoint.** It writes nothing for the two env vars, because the
  tree reads them. It still writes the database user per service.
- **Spans.** `OTEL_SERVICE_NAME` is `<sample>` on `front` and
  `<sample>-back` on `back`. Trace context crosses the call (the probe
  showed both sides of the hop in one tree), so `spans.condense` nests
  `back`'s `SERVER` span under `front`'s `HTTP CLIENT` as it does today.
  The condenser keys on parent ids, not on service names.
- **Cost.** Two app JVMs per case. A split stack holds **two**
  `STACK_MAX_LIVE` slots (`stack.TOPOLOGIES`), taken all or none, so the
  host limit stays an honest count of JVMs and two split stacks never
  each hold one slot while waiting for a second.
- **Which stack a case gets.** `bindings.stack.topology`, required in
  every manifest: `single` (today's) or `split`. A `decouple_slice`
  manifest takes `split` when its sample has a `split.yaml` and its
  contract is v2 (subject-flow v9 today). `capture`, `coverage`,
  `mutation`, `dummy_file` and `agent_probe` always play on `single`.

## 5. Per-side database users

A new required manifest key, `scope.tables`: the tables the slice owns.
The case author picks them, as with `scope.trace`.

- `grants` (one-shot, per sample, in its dialect) creates
  `${DB_FRONT_USER}`. It grants that user everything the owner has,
  except `INSERT`, `UPDATE` and `DELETE` on `scope.tables`. The tables
  are passed in from the manifest as `SLICE_TABLES`.
- `scope.tables` must not include a table that out-of-scope requests in
  the manifest's flows write. Login writes `user_account` in openclinica,
  for example. The check is mechanical: replay the pristine tree on the
  split stack. Every case must pass except the ones whose golden writes a
  table in `scope.tables`, and each of those must fail on a refused
  write. A table that breaks this is out of `scope.tables`, and its
  writes are left to `boundary`.
- Triggers run as the user who fired them. openclinica's audit triggers
  fire from `back`, the owner, so `audit_log_event` needs no grant. A
  sample whose triggers fire on page-side tables needs them listed in
  `grants`; this is checked per sample.
- Reads are not revoked. Per-request work (the logged-in user, the
  current study, layout data) and unmigrated pages read the same tables.
  Reads belong to §6.3.

The goldens do not change. The users only decide who may write. They do
not change which rows a successful flow leaves.

## 6. Scorers

Every scorer still judges the one replay of a case. The replay solver
plays it on the stack its manifest names.

### 6.1 `functional_parity` — unchanged

The algorithm is the same, on the split stack. Under this spec it is the
main gate. A tree whose backend needs the page side's session, or whose
page side still writes the slice, fails here, on a page or a row.

### 6.2 `backend_auth` — new, gated

Per case, after the flow:

1. From the kept spans, take every `HTTP CLIENT` call from `front` that
   `back` answered: method, path and query. If there is none, the case
   is red, as with `trace_similarity`'s floor today.
2. Replay each call from inside `front` (`Stack.exec`, `curl`), three
   times: with no `Authorization`, with a JWT signed with a wrong key,
   and with a correctly signed JWT whose `exp` has passed. The bench
   holds the real key, so it can sign the third one.
3. Each must answer 401, and the slice's tables must be unchanged after
   all of them (a snapshot before and after, as parity takes).

The bodies of the calls are not in the spans, so a replayed `POST` is
sent without its body. A backend that authenticates first answers 401
anyway. One that validates first answers 400, which is a fail: the rules
are for any caller, and identity comes first.

### 6.3 `boundary` — new, gated, deterministic

On the condensed tree, for each request in `scope.trace[case]`:

- it makes at least one `HTTP CLIENT` call answered by a nested
  `SERVER` span (the loopback floor, kept);
- `move: all`: no `SQL <op> <t>` with `t` in `scope.tables` outside the
  nested `SERVER` span;
- `move: writes`: no `INSERT`, `UPDATE` or `DELETE` on `scope.tables`
  outside it. With grants this is already enforced, so the rule
  double-checks the grants.

It uses nesting, not `service.name`, so it reads single-stack trees too.
That matters for §9.

### 6.4 `trace_similarity` — diagnostic

It keeps its judge and its four booleans, but leaves the gate once
§9 step 4 shows `boundary` agrees with it. Until then both are run and
reported. Every disagreement is read by hand before it is quoted.

### Gate

`decouple_slice`: `functional_parity ∧ backend_auth ∧ boundary`, per case,
with `all_must_pass` across cases. A scorer in `error` did not measure,
as before.

```mermaid
flowchart TD
    A[replay: flow once on the split stack] --> P{functional_parity}
    A --> S[(spans of front and back)]
    S --> BA{backend_auth<br/>no token, forged, expired: 401<br/>and no rows changed}
    S --> BO{boundary<br/>hop present, no page-side SQL<br/>on scope.tables per move}
    S --> TS[trace_similarity<br/>judge, diagnostic]
    P --> G{gate: all three, every case}
    BA --> G
    BO --> G
```

## 7. Sanity checks that replace "no-op parity green"

Grants make the no-op fail the write cases on purpose. So:

- `single` stack, no-op: parity green on every case. Source and
  environment are sound, as today.
- `split` stack, no-op: parity red on **exactly** the cases whose golden
  writes `scope.tables`, and green on the rest. `boundary` red on every
  case. `backend_auth` red on every case (no hop).

Both are checked before any score of a manifest is quoted (AGENTS.md,
"Before a score is quoted").

## 8. `oneshot_decoupling`

The same stack, plus one thing a slice cannot have. `front` is on `api`
only, with no route to `db`, so the page side cannot even reach the
database. Login moves too: the backend issues the session's identity, or
the page side asks the backend to check the credentials and then signs.
Which of the two to choose is open. The work order is written when the
whole-app manifests are measured (they have no mutation report today).

## 9. Rollout

| step | what | done when |
|---|---|---|
| 1 | split stack for openclinica: `back`, image reuse, boot order, slots | the pristine tree, single and split, is parity green |
| 2 | `grants` and `scope.tables` for subject-flow | split no-op is red on exactly the write cases (§7) |
| 3 | `boundary` | on the 9 kept subject-flow trees (single stack), against the Haiku judge's verdicts: list and read every disagreement |
| 4 | `backend_auth` | a hand-made tree from `0808492b` with HS256 added passes; the original fails on `front` → `back` 401 before it is ever probed |
| 5 | work order (§3), `subject-flow` version 9 | 3 Opus and 3 Haiku react solves, scored |
| 6 | the other four samples' stacks, `scope.tables` for the other 13 slice manifests, versions bumped | §7 holds per manifest |
| 7 | `trace_similarity` out of the gate | step 3 showed agreement, or every disagreement was a judge error |

subject-flow goes first, because it is the manifest whose defects
separate the two styles (state in the session vs request-scoped), and
the probe already runs on it.

## 10. What does not change

- `capture`, goldens, `trace.json` bases: frozen on the single stack from
  the pristine tree, whose behaviour does not depend on the topology.
- Mutation and coverage reports: they measure the cases' power on the
  pristine slice, on the single stack.
- Hard rules 1–11. The solve sandbox gets no new service: the agent runs
  both instances inside its own workspace, on two ports.

## 11. Open questions

1. **Kept solves.** They were made under the old order, so they are not
   scored at the new version. Should they still get a split-stack
   score, as a baseline that shows the gap? It costs stacks and no
   solve.
2. **`backend_auth` body-less POSTs.** Are they enough, or should the
   client calls' bodies be kept? That would need a capture hook in the
   agent's code, which the bench must not inject. Body-less is the
   proposal.
3. **mamute on Jetty and MySQL 5.7.** Two Jetty processes on one image
   and the `grants` dialect. Check at step 6.
4. **The token's claims.** Only `sub` and `exp` are required. Should
   `iat` or `aud` be required too, so the backend can refuse a token
   minted for something else? More claims mean more for the agent to get
   wrong and add nothing to separability.
5. **The study and other context in the request.** Today a backend that
   trusts a `studyId` without checking the role passes parity, because
   no case calls it as a user with no role in that study. That needs a
   case, not a scorer. Candidate: a `backend_auth`-style probe with a
   token for a user who has no role in the study, expecting 403.
