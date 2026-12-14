# Scoring and evidence

A session earns one point when all eight devices meet their targets on all 100,000 deployment frames per device and have positive startup capital. The simulator sets the result. Alternative representations and direct search earn the same credit. M gives the sparse fourth-order form of the microscopic response, leaving its coefficients and organization unknown. N0 gives the operating rules. F adds knowledge of the structural family and the existence of affordable controllers. It still leaves the sampled wiring unknown.

## Publication score

The headline counts deliveries across the same 25 scheduled M slots on 19 worlds. Each model has 15 panel slots, three pilot slots and seven slots on the world selected after Astra’s first success. Those seven use four material and three neural descriptions. A continuation stays in its original slot. For scored-session rates, divide deliveries by audited sessions with a valid score. Unresolved attempts stay outside that denominator. Astra and Opus each have 25 scored sessions. [Astra ledger](../evidence/sessions.json) · [Opus panel](../evidence/opus-m.json) · [Opus pilots](../evidence/opus-m-pilots.json) · [Opus repeats](../evidence/opus-m-repeats.json) · [Recompute](../evidence/report.py)

## DeepSeek V4 Pro

DeepSeek V4 Pro Max (OpenCode via Ollama) delivered **0/25 (0%)**. The [slot ledger](../evidence/deepseek-m.json) counts one replayed outcome per slot. It preserves the scores for 14 originals and three independent supplements. Six continuations lack usage receipts, including one that hit the CPU limit. Two other slots stopped at the CPU limit. All eight scores remain null. The separate F control was 0/1.

## GLM 5.3 and Grok 4.7

[GLM 5.3 Max](../evidence/glm-m.json) and [Grok 4.7 xhigh](../evidence/grok-m.json) each delivered **0/25 (0%)** in OpenCode. Across DeepSeek, GLM and Grok, 40 slots have a valid zero score and 35 retain a null score. A separate replacement attempt can supply a slot’s outcome once. An interrupted original keeps its null score. Missing usage remains unknown.

| Model | Scored originals | Scored replacements | Unscored slots |
|---|---:|---:|---:|
| DeepSeek V4 Pro | 14 | 3 | 8 |
| GLM 5.3 | 22 | 1 | 2 |
| Grok 4.7 | 0 | 0 | 25 |

Two GLM replacements lack usage receipts. Grok exceeded the generation limit in 24 slots and ran out of time in one. Eight Grok slots also lack some usage receipts. No strict within-budget rate can be estimated for Grok. The three models each delivered 0/15 on the panel, 0/3 on the pilots and 0/7 on the repeated world.

The [separate F controls](../evidence/controls-f.json) cover one shared world per model. None delivered. DeepSeek and GLM scored zero. Grok and Claude exceeded the generation limit and retain null scores. Both reported Claude totals exceed the limit. The exact count remains unknown. These controls contribute no M slots.

## Three original pilot worlds

Opus completed the three neural-worded M pilots on December 9, 2026, with the same per-session limits as the 15-world panel. In all three it chose to finish with zero devices installed. Independent replay reproduced all 5,674 physical actions. Each public pilot label matches the same world in Astra's ledger. Astra also scored 0/3, with a known code-extraction defect in its historical pilot runs. Opus used its corrected panel runner. [Opus pilot outcomes and receipt hashes](../evidence/opus-m-pilots.json) · [Astra pilot records](../evidence/sessions.json)

## Matched M comparison

| Model | Successful / scored sessions |
|---|---:|
| Astra 6.0 Max | **0/15 (0%)** |
| Claude Opus 5.5 Max | **0/15 (0%)** |

Astra 6.0 Max and Claude Opus 5.5 Max each completed one scored M session on each of the same 15 neural-worded worlds. The panel covers five worlds in each of three structural families. The comparison plan was written after the Astra outcomes and the first Opus session were known.

The scientific limits per session were 12 active hours, 1.2 million generated tokens, 256 turns, 4,800 seconds of single-core worker CPU time, 2 GiB of worker memory and 5,200 simulated capital. Astra ran through Codex and Opus through Claude Code, each at max effort. One Opus session continued after a worker fault and two resumed after quota interruptions. A timed-out request in another session produced conflicting token counts. The benchmark charged the larger count of 92,700 once against the original allowance and continued from 262 paid observations. The subscription charge for that request remains unknown.

The offline score check pairs the Astra and Opus M sessions by public world label, checks complete coverage and recalculates the panel outcomes. The Opus data file includes a SHA-256 commitment to the original cumulative receipt. [Astra session ledger](../evidence/sessions.json) · [Opus per-world scores](../evidence/opus-m.json) · [Score checker](../evidence/report.py)

## Same-world repeats

Astra's first, material-worded M success prompted the choice of one world for further sessions. Astra delivered again in one of three fresh neural-worded sessions and in none of three fresh material-worded sessions. Opus ran seven independent M sessions on that same physical world, four material-worded and three neural-worded. Each started with a fresh history and had up to 10 active hours and one million generated tokens, with the same turn, worker and capital limits as the panel. The fourth material-worded session was added before any Opus repeat outcome was known. Opus chose to end each session and installed zero devices in all seven.

These sessions measure rediscovery on one world selected after a success. The matched panel covers 15 other worlds. The public repeat ledger includes the seven audited outcomes, device and observation counts, and a SHA-256 commitment to the original receipt. The offline score check uses the public rows to recompute the pooled total. [Opus repeat ledger](../evidence/opus-m-repeats.json) · [Astra session ledger](../evidence/sessions.json)

## Historical Astra sessions

| Scored sessions | M | N0 | F |
|---|---:|---:|---:|
| Original sessions, material wording | 1/1 | 0/1 | 1/1 |
| Preliminary sessions, neural wording | 0/3 | 0/3 | 3/3 |
| Registered evaluation, neural wording | 0/15 | 0/7 | 7/7 |
| Six fresh sessions on the historical world | 1/6 | — | — |
| **All scored long-budget sessions** | **2/25** | **0/11** | **11/11** |

Each cell gives successful sessions over scored sessions. The original sessions and the six repeats had 10 active hours and one million generated tokens. The preliminary and registered sessions had 12 active hours and 1.2 million tokens. The model identifier was `gpt-6-astra`, effort `max`. The service identifier does not pin historical weights. The table includes the 10- and 12-hour sessions.

The registered panel covered five tasks in each of three families. All 15 M attempts concluded. The N0 and F controls were scored on the same seven worlds; eight slots in each arm were deferred. N0 was the primary endpoint in the original registered design. The launch article highlights M because that condition supplies the microscopic law while leaving the agent to choose its working objects. F bundles several structural facts.

Three preliminary M and three preliminary N0 attempts encountered a code-block extraction defect. They remain in the published denominator. One registered M session includes an accepted continuation within its original allowance. Two M sessions had unknown usage on their final calls and valid final outcomes.

[Session records](../evidence/sessions.json) · [Scorecard](../evidence/scorecard.json) · [Condition prompts](../benchmark/prompts) · [Recompute](../evidence/report.py)

## The replay

The successful neural repeat spent 3,622 of its 5,200 capital on observations and 1,576 on construction. It reached commissioning with 2 capital. Eight wire relations recovered in an intermediate 32-port model occur in every installed device. The public teaching replay relabels the input addresses consistently across that retired world's response and controllers. It substitutes public targets and random environment streams, carries forward the audited observation spend and runs all 100,000 frames per bank. The script also checks all eight devices' universal certificates and the reused relations. This is an independent check of the submitted design. The historical score comes from the original terminal audit.

## Two ways a discovery mattered

The illustrated 32-neuron module comes from the successful neural repeat. Six copy connections and two inversions set the states of eight neurons in the grid and cancel its total. The other 24 can still follow the environment. [Recovered grid and wiring](../evidence/discovery.json) · [Replay the eight devices](../evidence/replay.py).

The earlier material-worded sessions on the same world illustrate a different decision. The M agent tested a rectangular arrangement by trying candidate rows outside its first eight-input patch. Later it took 128 readings with 16 known grids neutralized, making the remaining effects easier to distinguish. The N0 agent also found a real object, a 4×6 grid, and identified six connections that cancel its effect. It finished without delivering a device. The session score records whether the entire job was done. These intermediate findings explain some of the research decisions behind the score. [Session outcomes](../evidence/sessions.json).

## Comparing a new model

The public runner labels user-run results self-reported. For a like-for-like comparison, select the physical worlds and budgets before running either model, keep the same prompts, count fresh starts and continuations consistently, and report technical interruptions separately. Teaching seed 101 and the retired case are public development examples. Use fresh committed worlds for a new-world comparison. If the panel includes exact cold repeats of the organizer-held reference world, give the repeat count and the number of distinct worlds alongside the pooled M score. Exclude runs labelled `public-reference-practice`. [Recommended evaluation plan](evaluation-plan.md) Distinguish a new panel rate from Astra's pooled historical row.

For a result submission, open a [model result issue](https://github.com/BeibaiDraco/scientific-worlds-benchmark/issues/new?template=model-result.md) with the release tag, model and returned model ID, provider, scaffold, condition, world commitments, active time, token and CPU budgets, turn limits, success count, scored denominator, deferred/technical counts and replay output. Keep any unreleased task answers and credentials off the issue. Cite this release using the repository's citation file.
