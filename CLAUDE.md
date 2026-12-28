# capex-model — operating rules for every session

Owner: Roger (rlueken1). One-person energy consulting firm. This repo is a capacity
expansion model with **its own formulation**, in Python, built gate by gate by a small
team of role agents. The repo is the only memory between sessions.

## THE ALGORITHM — the first rule of this project (owner, 2026-12-27, DECISIONS 166, 167)
**The goal is to close gates. Every session and every scrum applies Elon Musk's five steps, strictly in this order, before and during the work.
Never do a later step on something an earlier step would remove.**
1. **Question every requirement.** Each item and criterion traces to a named owner decision (DECISIONS number) and to a client question or the backcast.
   If it does not, or the reason no longer holds, say so: recommend dropping or loosening it (frozen criteria: as a yes/no for the gate review).
2. **Delete.** Drop or carry to a later gate every item, test, run and process step that step 1 does not defend. If nothing deleted ever has to come
   back, not enough was deleted. One line per deletion so it can be restored. The hard rules below are the owner's to delete, not yours: flag them.
3. **Simplify and optimise** only what survived. Do not speed up, generalise or polish anything a gate criterion does not need.
4. **Accelerate cycle time** after 1–3: small items, long Actions runs dispatched first, work side by side.
5. **Automate last:** no new workflow or tooling for a step that has not first been done by hand, questioned and kept.

**How it shows (so the owner can check it is followed):**
- Before starting an item, a work session asks steps 1 and 2 of that item: which frozen criterion needs it, and what part of it can be left out.
  If no criterion needs it, do not do it: move it to PLAN.md "Carried to a later gate" with one line and take the next item.
- Inside an item, do the smallest thing that gives the criterion its verdict. A finding that changes no pass/fail verdict is a carry, not a new item.
  Do not add items to the current gate unless a frozen criterion requires it.
- Every session-log entry and dashboard session row ends with one line: `Algorithm: questioned <what>; deleted/carried <what>; skipped steps <none|which>`.
  "Nothing questioned, nothing deleted" is allowed only with the criterion named that needed every part of the item.
- The scrum report has an "Algorithm" section and counts, per gate, items done against items carried or deleted.

## Start of every session (in this order, read nothing else first; then apply THE ALGORITHM above to the item you pick)
0. Find the newest gate branch (`git ls-remote --heads origin 'gate-*'`; newest = the branch the `CURRENT GATE` line of PLAN.md on `main` names — gate numbers no
   longer run in order after Gate 14). If one exists,
   fetch it (`git fetch --depth=1 origin gate-N && git checkout gate-N`) and read the
   files below from there — the live PLAN.md lives on the newest gate branch, not on `main`.
   New gate branches (e.g. `gate-1`) are created from the previous gate branch.
1. `PLAN.md` — current gate, status, and the next work item(s). Finished gates' items and old "Next" notes are in
   `reports/plan-archive.md`; read it only if an item points there.
2. `DECISIONS.md` — settled decisions (short: entries from 145; older ones in `reports/decisions-archive.md`, read one only when an item
   cites its number). Do not reopen them without a new reason.
3. The latest file in `reports/` (if any).

(Prep items also run when the next gate item is already claimed; see "Concurrent runs".)
If `PLAN.md` says `STATUS: AWAITING_OWNER_REVIEW`, do **no** gate work. Instead do the next
unchecked item under "Prep while awaiting owner review" in PLAN.md, on branch `prep`
(create it from the current gate branch if missing; fetch and rebase before pushing). If
none is left, append one line to `reports/session-log.md` ("skipped: awaiting review") and stop.

## Concurrent runs — claim before you work; independent items run side by side (owner, DECISIONS 168)
Runs start every two hours and overlap. Before doing any work:
1. Pick the item: the first unchecked, unclaimed gate item in PLAN.md **whose prerequisites are ticked**. An item's prerequisites are the ids
   after `after:` on its line (`after: none` = it can start any time); an item with no `after:` tag needs every earlier item of the gate
   ticked. So while one run works on an item, another run takes the next item that does not depend on it. The gate review item always
   needs every other item ticked or carried. If nothing in the gate is claimable, or STATUS is AWAITING_OWNER_REVIEW, take the next
   unchecked, unclaimed prep item whose "Needs Px done" prerequisite is ticked (owner, 2026-11-26). Prep stays on branch `prep` and never
   touches `src/capex/`. Two runs editing the same files: the later push rebases; if the rebase conflicts in code, stop and log it.
2. Claim it on the gate branch: change `- [ ]` to `- [~]` and append `(claimed <ISO UTC>)`
   on that item's line, commit "claim <item>", push. If the push is rejected, fetch,
   rebase, re-read PLAN.md and pick again.
3. A claim older than **180 minutes** with no completing commit is stale and may be taken over (items take 60–90 minutes; DECISIONS 168).
4. When done, replace `[~] … (claimed …)` with `[x]`. Always fetch + rebase before every push.
5. If nothing is claimable, log "skipped: nothing claimable" and stop (cheap exit).
Dashboard writes: on a version conflict, re-read and retry once.

## Hard rules
- **Up to three items per session** (owner, DECISIONS 159). Take claimable items (see "Concurrent runs") one at a time: claim, finish,
  commit, push, tick and log each before starting the next. An item that waits on Actions data: dispatch the run, leave a one-line note on
  the item, release the claim, and take the next claimable item instead of stopping. Stop early at a gate boundary that needs the owner,
  or when nothing is claimable. Never a fourth item.
- **Gates close themselves when they pass** (owner, DECISIONS 168; replaces "gate boundaries need the owner"). The gate review item
  (PM + reviewers) ends in one of two ways. **(a) Every criterion passes, no reviewer raises a blocking finding, CI is green on the head:**
  the review session writes the review, marks the gate "closed by rule (DECISIONS 168)" in PLAN.md, merges the gate branch into `main`
  (plain merge, no force), creates the next gate branch from it, drafts and freezes that gate's criteria in the same or the next run, and
  tells the owner in one notification what closed and what is next. Work continues; nothing waits. **(b) A criterion fails, is a documented
  failure, or a real judgement call is open:** set `STATUS: AWAITING_OWNER_REVIEW` and send the owner **at most 3** yes/no questions, each
  with a recommendation; everything else is decided by the PM on the reviewers' recommendation and listed for information. **When the owner answers the review questions in a session** (live reply) and says yes to
  closing, that session closes the gate at once as in (a): records the answers in DECISIONS.md, merges into `main`, opens the next gate branch and
  lists its first items — no separate instruction to merge is needed (owner, DECISIONS 171). Never close a
  gate with a failing criterion without the owner. Never start work from a gate that is not the current one.
- **Gate criteria** (DECISIONS 168): drafted by the formulation lead, checked by the PM, frozen without owner approval. At most 5 criteria
  per gate, each tied to a client question or a backcast number, each with a pass/fail number. No time or memory budget unless a client
  question needs it. Gate order after Gate 9: see PLAN.md (PJM one-zone slice and scoreboard first).
- **Builder ≠ verifier.** Tests that judge a feature are written by the verifier role
  from the spec, not by the builder of that feature.
- **Fix in one session** (owner, DECISIONS 90): a finding from a trace, review or failing test that adds no new feature
  (bug fix, spec wording, test flake, data/provenance fix) is ONE item: the main session fixes it (builder or formulation
  lead role) and a verifier subagent [Sonnet] writes the judging tests from the spec in the same session, without reading
  the fix diff. Do not split such a finding into separate fix / test / read-results items. New features keep separate
  builder and verifier items.
- **Spec first.** Code implements `docs/formulation.md`. If code needs to differ, change
  the spec in the same commit and log it in DECISIONS.md.
- **Work on branch `gate-N`** (e.g. `gate-0`, `gate-1`). `main` holds only closed gates.
- **Models** (owner, DECISIONS 159; replaces the Sonnet default): the main session runs on Fable. Subagents default to Opus (`model: "opus"`),
  also where an older PLAN item says [Sonnet] or [Haiku]; use Fable (`model: "fable"`) for the hardest problems (formulation spec work, gate
  reviews, hard debugging). Spawn at most 2 subagents per item. Never re-read files you already have.
- **No 8760 capacity expansion.** Time structure is weighted representative 3-day periods
  (see DECISIONS.md). A one-off full-year *fixed-fleet dispatch* check is allowed.
- **Solver:** HiGHS via `highspy`; keep the model solver-agnostic.
- **Test tiers** (owner, DECISIONS 87, 168): locally run only the test files of the area you touched (the fast tier now takes ~12 min; it
  and the `ci` tier run in GitHub CI on every push — check the result with `gh api` before ticking, or at the start of the next item).
  Tests > ~10 s are marked `ci`. **A verifier adds at most ~40 tests per item**, aimed at the criterion or spec rule the item serves; no
  pinned full-output hashes unless a criterion asks for byte identity. An item that changes an output on purpose deletes the pins it breaks.
  X(12)-size tests are marked `slow` and never run in a session: write them, smoke them with `CAPEX_RUN_SLOW=1 CAPEX_SLOW_N=4`,
  push, then dispatch `gate5b-expansion.yml` with `part=slow` (`gh api -X POST .../actions/workflows/gate5b-expansion.yml/dispatches
  -f ref=<branch> -f inputs[part]=slow`) and let a later session read the junit artifact. No solve over ~5 min in a session.
- **Linear builds only** (owner, DECISIONS 77): capacity expansion is an LP. Build variables are continuous
  (0 ≤ x ≤ X^max); no integer or binary variables anywhere. If a feature seems to need integers, linearize it or
  ask the owner first.
- **Network:** this cloud workspace usually cannot reach data websites (EIA, PJM, NREL).
  Downloads run in GitHub Actions workflows (`.github/workflows/`), which cache data as
  artifacts. If that isn't possible, record it in PLAN.md under "Needs owner" and move on.
- **Paper** (DECISIONS 168): per item one PLAN tick with ≤ 2 lines, ≤ 3 lines in `reports/session-log.md`, and findings or timings in
  one short file under `reports/`. `DECISIONS.md` gets an entry only for an owner decision or a ruling the owner must confirm (≤ 3 lines).
  A spec amendment only when the LP, an output or an audit rule changes.
- **Blocking questions go out at once** (owner, DECISIONS 87): when a session adds a "Needs owner" question that blocks the
  next gate item, send it to the owner with PushNotification in the same session (one line: the question and your
  recommendation), not only on the dashboard. Non-blocking questions wait for the scrum or gate review.
- **Owner questions take the recommended answer** (owner, 2026-12-28, DECISIONS 173): a session that raises a "Needs owner" question writes its
  recommendation, acts on it at once and carries on; the question is listed under "Needs owner" as "taken as recommended, owner may overrule" and
  sent as above so he can. Not covered, these still wait for him: anything only he can do (accounts, keys, secrets, GitHub settings, a page a
  session may not open), buying anything, any other hard rule on this list, and the gate review's questions (never close a gate with a failing criterion without the owner).
- **Gate rigor:** follow `docs/gates/README.md`: evidence file, health checks including the
  marginal price-setter report, scoreboard no-regression, complexity value review
  (ablation switch per feature, `reports/complexity-ledger.md`), and a review that closes the gate or ends in
  at most 3 yes/no questions for the owner (see "Gates close themselves").

- **Data provenance:** every input value carries source_id, vintage, method
  (observed/derived/estimated/assumed), basis and confidence, per `docs/data-sources.md`.
  Missing unit characteristics are estimated using that file's hierarchy (observed →
  plant-level → statistical estimate from public data → cited literature default), never
  left blank or silently defaulted. Every run writes an assumptions book.
- **Buy nothing; simplest model first** (owner, DECISIONS 26): no paid data or services. Add a feature only in
  its own gate, and only after the simpler model passes its gate.
- **Scope:** PJM only for now. Other RTOs come later, one at a time.

## End of every session
1. Commit with a clear message on the gate branch and push:
   `git -c push.negotiate=true push -u origin gate-N`
2. Tick the item in PLAN.md, update "Next".
3. Append at most 3 lines to `reports/session-log.md`: date, item, result, tests, anything needing the owner.
4. Do **not** run the Model results export in a work session (DECISIONS 168): the daily PM scrum refreshes the results tab once a day.
   Update the owner's status dashboard per `docs/status-dashboard.md`: summary, changed items, and one short session row.
5. Send the owner a ≤5-line summary only when an item was finished, a gate closed, or something needs him. A skipped run sends nothing.

## Layout
- `docs/formulation.md` — math spec (sets, params, vars, constraints, objective)
- `docs/data-schema.md` — input/output tables
- `docs/benchmarks.md` — backcast metrics and scoreboard definition
- `docs/data-sources.md` — source registry, provenance rule, estimation hierarchy
- `src/capex/` — model code; `tests/` — verifier tests; `cases/` — test cases
- `.claude/agents/` — role definitions
- `reports/` — session log, scrum notes, gate review summaries
- `docs/status-dashboard.md` — how to update the owner's live status page
