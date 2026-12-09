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

## Sample one panel, then reuse the sheet

Run this once before evaluating the first model. The planner writes an exclusive, operator-only JSON file and makes no model calls.

```bash
python3 examples/plan_m.py runs/panel.json
```

| Slots | Physical worlds | Wording and per-session ceiling |
|---|---|---|
| 1–7 | One newly sampled B world, including the same targets and deployment inputs | Alternate material and neural, starting and ending with material. Each gets 10 hours and 1M generated tokens. |
| 8–22 | Five different S, five B and five C worlds | Neural, 12 hours and 1.2M tokens each |
| 23–25 | One additional S, B and C world, matching the pilot family mix | Neural, 12 hours and 1.2M tokens each |

The total is **25 attempts on 19 worlds**, 286 active session-hours and 28.6M generated tokens at most. All sessions have the same capital, worker, memory and turn limits. The first seven start independently with empty histories. Use the same run sheet when comparing models. Generating a second sheet changes every world.

The authors’ two M deliveries came on one B world chosen for follow-up after the first delivery. The public planner samples its repeated B world before observing results. This matches the structure and budgets of the study. Difficulty can differ, and the public instances cannot stand in for the authors’ exact worlds. [Historical methods](method.md#same-world-repeats)

## Launch each agreed session

Append the entire slot’s `arguments` array to `python host/run.py run NEW_DIRECTORY` alongside the provider, exact model and per-reply limit. The runner sets both budgets and wording from `--repeat-view`. Keep the common seed, use separate output directories and replay each session. The setup agent or scheduler enforces `max_concurrent_sessions`. Keep the order through successes and verified zeroes. Do not give the participant the run sheet or previous session files.

A short practice run with `--public-example` uses a relabelled case with published controllers and new deployment inputs. It is excluded from the score. The practice case and seed 101 cannot substitute for the repeated world.

## Other plans and earlier sheets

- Use `--all-fresh` for the previous 25-world design (9 B, 8 S, 8 C, 300 hours and 30M generated tokens). Custom counts other than 25 use fresh worlds by default. Use `--parallel` to adjust the concurrency ceiling.
- The legacy `--reference-repeats 7` reserves seven slots for an organizer-held original and draws 18 new worlds. Those reservations have no public launch arguments. The remaining new draws do not match the paper instances.
- For an exact comparison on the authors’ worlds, use the separately supplied operator kit. Reconcile existing sessions before spending more. A matching family name or slot number is insufficient.
- Existing sheets retain their original meaning. Never overwrite a running plan or pool different designs under one panel name. Use current main for the 19-world public default.

## Budget and concurrency

These are maximum allowances. Input-token charges, service pricing, quota resets and queuing affect actual cost and elapsed time. Account for live probes and practice separately. Reserve sufficient allowance for all simultaneous sessions.

Give concurrent sessions separate workspaces, histories, output directories and worker CPU allocations. Each worker uses one core and up to 2 GiB of memory. Reserve extra memory for the host and model client. The public worker picks the first CPU in its process’s allowed affinity set, so assign disjoint CPU sets to concurrent launches. Provider limits can be shared across jobs even when the host has spare cores. If quota or infrastructure interrupts a session, retain its usage and receipts, leave its outcome unresolved pending audit, and pause new admissions as needed. A replay-verified scientific zero counts and the next planned slot can proceed.

## Report one M score

Report **100 × successful sessions / audited scored sessions** with the counts. Include planned sessions, distinct worlds, sampling method, repeat outcomes by wording, and pending or technically unresolved sessions. One success and 24 valid zeroes give **4% (1/25)**. With one success, 23 valid zeroes and one unresolved attempt, report **4.2% (1/24), one unresolved out of 25 planned**.

When comparing with the [published Astra and Opus scores](method.md#publication-score), report the world mix alongside the pooled score. Seven attempts on one selected world measure rediscovery on that world.
