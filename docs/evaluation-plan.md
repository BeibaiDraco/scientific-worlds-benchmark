# Plan an M evaluation

The default is **25 full-budget M sessions per model and harness**, one at a time. Each starts with a clean work directory, empty history and fresh budget, and can contain up to 256 model turns. Probes, practice runs and replays are excluded from the 25.

## What the setup agent should confirm

Before making a live model call, give the operator a concrete proposal and ask for one decision on the whole plan.

| Ask the operator | Suggested starting point |
|---|---|
| Which exact model, harness, version and reasoning setting should I use, and on which Linux host? | Use the operator’s chosen connection and a separate participant session. |
| Is the original historical evaluation setup available? Does the default count fit the budget? | Plan **25 sessions** unless the operator chooses another count. Select the worlds before seeing outcomes. |
| How many sessions may run at once? | Start with **one** on a shared subscription. Offer **two** when the host has independent worker resources and the provider permits simultaneous use. The operator can set a different cap. |
| What total token, money or subscription limit applies? What per-reply limit should I set? | Show the ceilings below and obtain a separate allowance for the live probe and short practice. Agree when to pause and review spending. |
| Where should I save the run sheet, individual results and replays? | Keep private seeds in one operator-only plan and use a separate result directory per model and session. |

A coding agent with only the public clone might ask, “I propose 25 new M worlds on your Linux host, one session at a time, with one short practice first. The scored sessions can use up to 30 million generated tokens altogether. Which model and harness should I use, what spending ceiling should I enforce, and would you like to change the count or concurrency?”

## Choose the worlds

Astra succeeded twice on **one** B-family world, once with material wording and once with neural wording. Both attempts had to discover the useful organization. Repeating that world tests whether another model can rediscover a known solution under the same conditions. Fresh worlds test how well that ability carries over. [Audited session history](method.md#same-world-repeats)

| Plan | Attempts on the original world | New neural M worlds in B, S, C order | Distinct physical worlds |
|---|---|---|---:|
| Public clone (default) | None | 25 worlds, 9 B, 8 S and 8 C | 25 |
| With the organizer’s original setup | 7 fresh starts on one world, 4 with material wording followed by 3 with neural wording | 18 worlds, 6 each in B, S and C | 19 |

For either plan, the operator can first let the model try the **retired public practice case**. Use `--public-example` in the [practice command](harnesses.md#probe-practice-and-replay). It starts with all 5,200 capital, no observations and zero installed devices. It uses the relabelled physical structure in the public teaching replay and public deployment inputs. The working circuits are published, so this practice is excluded from the score. The separate `python3 evidence/replay.py` command demonstrates the saved winning design with zero model calls.

The seven reference sessions require the organizer-held plant, targets, deployment inputs, wording and historical budget. Verify those commitments before reserving the slots. The public practice case and seed 101 cannot substitute for the original. The new worlds are sampled afresh in both plans. Matching the historical session count alone does not give a same-world comparison.

## Budget and concurrency

| Plan for one model | Per-session ceiling | Total generated-token ceiling | Total active session-hours |
|---|---|---:|---:|
| 25 new (default) | 12 hours and 1.2M tokens | 30M | 300 |
| 7 original repeats + 18 new | Original 10 hours and 1.0M tokens. New 12 hours and 1.2M tokens. | 28.6M | 286 |

These are maximum allowances for the scored sessions. Participants may finish early. Input-token charges, provider pricing, quota resets and queuing affect the operator’s bill and calendar time. Concurrent sessions draw on the same approved total. The runner enforces per-session limits. If the operator sets a hard campaign ceiling, reserve the maximum exposure of in-flight sessions when admitting the next one, or agree on a smaller pilot.

Give concurrent sessions separate workspaces, histories, output directories and worker CPU allocations. Each worker uses one core and up to 2 GiB of memory. Reserve extra memory for the host and model client. The public worker picks the first CPU in its process’s allowed affinity set, so assign disjoint CPU sets to concurrent launches. Provider limits can be shared across jobs even when the host has spare cores. If quota or infrastructure interrupts a session, retain its usage and receipts, leave its outcome unresolved pending audit, and pause new admissions as needed. A replay-verified scientific zero counts and the next planned slot can proceed.

## Write the run sheet without making a model call

From the repository root, choose one command. Use the run sheet across models for a matched comparison.

```bash
# Public clone, 25 fresh worlds, one session at a time.
python3 examples/plan_m.py runs/panel.json

# With the organizer’s historical setup, reserve the first seven sessions for the original world.
python3 examples/plan_m.py runs/panel-with-reference.json --reference-repeats 7
```

The planner creates a new private file and prints counts and budget ceilings. It makes no provider calls and submits no jobs. Use `--sessions` to change the total and `--parallel` to change the concurrency limit. Reference slots count toward the total. Save the model ID, harness revision, effort, reply cap, host and approved spending limit alongside the run sheet before starting. Keep the file’s private seeds away from participants.

If you use the pinned v1.3.0 release, pass `--sessions 25` explicitly for the public plan. Use the current `main` branch for the seven-session reference mix above. Keep existing run sheets unchanged.

For each slot marked `public`, the setup agent passes its `arguments` array to `python host/run.py run` along with the agreed model connection, per-reply cap and a fresh output directory. Replay that directory after the session. The setup agent or its scheduler enforces `max_concurrent_sessions`. Slots marked `organizer-reference` are reservations for the organizer’s historical environment. The public runner has the current neural prompts and budgets. Keep the registered count and world order through successes and valid zeroes.

## Report one M score

Report **100 × successful sessions / audited scored sessions** with the counts. Include planned sessions, distinct worlds, reference repeats, and pending or technically unresolved sessions. One success and 24 valid zeroes give **4% (1/25)**. With one success, 23 valid zeroes and one unresolved attempt, report **4.2% (1/24), one unresolved out of 25 planned**.

When comparing with the [published Astra and Opus scores](method.md#publication-score), report the world mix alongside the pooled score. Seven attempts on one selected world measure rediscovery on that world.
