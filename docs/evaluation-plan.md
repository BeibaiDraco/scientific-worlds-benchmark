# Plan an M evaluation

The unit is one **complete session** for one model and harness. It starts with a clean work directory, empty history and fresh budget, and can contain up to 256 model turns. Twenty sessions means twenty fresh starts. A probe, a practice run and replaying a saved result each add zero sessions to the score.

## What the setup agent should confirm

Before making a live model call, give the operator a concrete proposal and ask for one decision on the whole plan.

| Ask the operator | Suggested starting point |
|---|---|
| Which exact model, harness, version and reasoning setting should I use, and on which Linux host? | Use the operator’s chosen connection and a separate participant session. |
| How many full M sessions per model? Is the original historical evaluation setup available? | Offer **20 planned sessions**. Select one of the two plans below before seeing outcomes. A smaller pilot is fine if the budget calls for it. |
| How many sessions may run at once? | Start with **one** on a shared subscription. Offer **two** when the host has independent worker resources and the provider permits simultaneous use. The operator can set a different cap. |
| What total token, money or subscription limit applies? What per-reply limit should I set? | Show the ceilings below and obtain a separate allowance for the live probe and short practice. Agree when to pause and review spending. |
| Where should I save the run sheet, individual results and replays? | Keep private seeds in one operator-only plan and use a separate result directory per model and session. |

A coding agent with only the public clone might ask, “I propose 20 new M worlds on your Linux host, one session at a time, with one short practice first. The scored sessions can use up to 24 million generated tokens altogether. Which model and harness should I use, what spending ceiling should I enforce, and would you like to change the count or run two at once?”

## Choose the worlds

Astra succeeded twice on **one** B-family world, once with material wording and once with neural wording. Both attempts had to discover the useful organization. Repeating that world tests whether another model can rediscover a known solution under the same conditions. Fresh worlds test how well that ability carries over. [Audited session history](method.md#same-world-repeats)

| Access | First scored sessions | Remaining scored sessions | Distinct physical worlds |
|---|---|---|---:|
| Original world and historical evaluation setup | 5 cold M attempts on the same original world, alternating neural and material wording, starting with neural (3 neural, 2 material) | 15 new neural M worlds, 5 each in B, S and C | 16 |
| Public clone | Start on a newly sampled B world, the family in which Astra succeeded | Cycle B, S, C across all 20 new neural M worlds, giving 7 B, 7 S and 6 C in total | 20 |

For either plan, the operator can first let the model try the **retired public practice case**. Use `--public-example` in the [practice command](harnesses.md#probe-practice-and-replay). It starts with all 5,200 capital, no observations and zero installed devices. It uses the relabelled physical structure in the public teaching replay and public deployment inputs. The working circuits are published, so this practice is excluded from the score. The separate `python3 evidence/replay.py` command demonstrates the saved winning design with zero model calls.

The original reference requires the organizer-held plant, targets, deployment inputs, wording and historical budget. Collaborators who want this comparison can ask the benchmark organizer for the original evaluation setup and verify its commitments before reserving the five slots. `--family B`, seed 101 and `--public-example` each select something different from that private original. Any collaborator can run the 20-new-world plan from this repository.

## Budget and concurrency

| Plan for one model | Per-session ceiling | Total generated-token ceiling | Total active session-hours |
|---|---|---:|---:|
| 5 original repeats + 15 new | Original 10 hours and 1.0M tokens. New 12 hours and 1.2M tokens. | 23M | 230 |
| 20 new | 12 hours and 1.2M tokens | 24M | 240 |

These are maximum allowances for the scored sessions. Participants may finish early. Input-token charges, provider pricing, quota resets and queuing affect the operator’s bill and calendar time. Concurrent sessions draw on the same approved total. The runner enforces per-session limits. If the operator sets a hard campaign ceiling, reserve the maximum exposure of in-flight sessions when admitting the next one, or agree on a smaller pilot.

Give concurrent sessions separate workspaces, histories, output directories and worker CPU allocations. Each worker uses one core and up to 2 GiB of memory. Reserve extra memory for the host and model client. The public worker picks the first CPU in its process’s allowed affinity set, so assign disjoint CPU sets to concurrent launches. Provider limits can be shared across jobs even when the host has spare cores. If quota or infrastructure interrupts a session, retain its usage and receipts, leave its outcome unresolved pending audit, and pause new admissions as needed. A replay-verified scientific zero counts and the next planned slot can proceed.

## Write the run sheet without making a model call

From the repository root, choose one command. Use the run sheet across models for a matched comparison.

```bash
# Public clone, 20 fresh worlds, serial by default.
python3 examples/plan_m.py runs/panel.json --sessions 20 --parallel 1

# With the organizer’s historical setup, reserve the first five original-world repeats.
python3 examples/plan_m.py runs/panel-with-reference.json --sessions 20 --parallel 2 --reference-repeats 5
```

The planner creates a new private file and prints counts and budget ceilings. It makes no provider calls and submits no jobs. Save the model ID, harness revision, effort, reply cap, host and approved spending limit alongside the run sheet before starting. Keep the file’s private seeds away from participants.

For each slot marked `public`, the setup agent passes its `arguments` array to `python host/run.py run` along with the agreed model connection, per-reply cap and a fresh output directory. Replay that directory after the session. The setup agent or its scheduler enforces `max_concurrent_sessions`. Slots marked `organizer-reference` are reservations for the organizer’s historical environment. The public runner has the current neural prompts and budgets. Keep the registered count and world order through successes and valid zeroes.

## Report one M score

Report **100 × successful sessions / audited scored sessions** with the counts. Include planned sessions, distinct worlds, reference repeats, and pending or technically unresolved sessions. For example, one successful reference repeat, four valid reference zeroes and 15 valid new-world zeroes give **5% (1/20)** on 16 distinct worlds. If one new-world session is technically unresolved, the same win gives **5.3% (1/19), one unresolved out of 20 planned**. A table of counts by world type gives readers the context behind that single score.

With 20 scored sessions each success moves the score by five percentage points. This is a practical starting size for a comparison. Five repeats on the selected world give five chances at rediscovery on that one physical world. Report the mix when comparing with the [published Astra and Opus scores](method.md#publication-score).
