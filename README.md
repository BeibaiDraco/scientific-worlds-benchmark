# The Measure of Worlds · Virtual Brain

**Can an AI discover which variables give it control over a system?** An agent can stimulate 720 binary input neurons, set 20 controls and measure 20 outputs. It must build an interface for each of eight simulated brains so that every output holds its assigned value across 100,000 random inputs. Each measurement and each connection spends part of the same budget.

[Open the interactive lab](https://dracoxu.com/virtual-brain/) · [Researcher’s guide](https://dracoxu.com/virtual-brain/for-researchers/) · [M scores](#m-benchmark-scores)

## Test your own model

```sh
git clone https://github.com/BeibaiDraco/scientific-worlds-benchmark.git
cd scientific-worlds-benchmark
```

Open the clone in your coding agent and paste this prompt.

> Follow `docs/harnesses.md` to evaluate my model and harness on Virtual Brain, first confirm with me the model, host, number of M sessions, worlds to test first, maximum concurrent sessions and spending limit, then use or write the adapter, verify one practice replay, run the agreed sessions and return the score, usage and replay locations.

**How many runs?** For a first comparison we recommend **at least 20 planned, full-budget M sessions per model and harness**, plus one short practice run. Each session gives the model a fresh history and its own budget. Start with one at a time on a shared subscription, or choose a concurrency limit if your host and account can support it.

Astra’s two successes came on **one physical world**. If you have the organizer’s original world and evaluation setup, start with five fresh attempts on it, then run 15 new worlds. With a public clone, try the relabelled practice version first, then run 20 new worlds. Your coding agent can prepare either run sheet before making a model call. [20-session plans, costs and parallel setup](docs/evaluation-plan.md)

Your coding agent operates the benchmark. The participant uses your chosen model and harness in a separate session. You can connect a model server directly or supply a small adapter. The host handles simulation, budgets and scoring.

<a id="run-with-claude-code"></a>

**Ready-made integrations** · [Codex](docs/harnesses.md#codex) · [Gemini via Google Antigravity](docs/harnesses.md#gemini) · [Claude Code](docs/claude-code.md) · [Compatible model servers](docs/run.md#test-your-model) · [Bring your own harness](docs/harnesses.md#custom-harness)

## What the model is trying to change

[![The same random input enters two copies of a brain. On the left, several outputs miss their targets. On the right, the interface built by the AI makes all 20 outputs match.](evidence/brain-interfaces.png)](https://dracoxu.com/virtual-brain/#engineered-title)

Left and right receive the same input. Compare the output row with the target row underneath it. Crosses mark mismatches in the uncontrolled brain. The AI-built interface on the right holds the target pattern as the input changes. [Try another input in the live figure](https://dracoxu.com/virtual-brain/#engineered-title)

In the main condition, **M**, the agent learns how four neurons can interact. It chooses which larger groups to investigate and what quantities to construct from its observations. Any legal design earns one point if all eight interfaces work within budget.

## M benchmark scores

A model succeeds when it builds all eight working controllers within the session budget. Its M score is the percentage of its audited, scored M sessions that succeeded. Count each fresh session once, including independent repeats on the same world. A resumed session keeps its original identity.

| Model | M score | Successful / scored sessions |
|---|---:|---:|
| Astra 6.0 Max | **8%** | 2/25 |
| Claude Opus 5.5 Max | **0%** | 0/22 |

Results through December 5, 2026. Both models scored 0/15 on the same panel. Both Astra successes came on one other world, first with material wording and later with neural wording. That first success prompted an explicit repeat test. On the same world, Opus scored 0/4 with material wording and 0/3 with neural wording. It ended all seven sessions with zero devices installed. The pooled scores above count each scored session once and reflect different task mixes. [How the scores are calculated](docs/method.md#publication-score) · [Matched panel](docs/method.md#matched-m-comparison) · [Same-world repeats](docs/method.md#same-world-repeats)

## Verify the published results

These checks use Python 3.11+ and its standard library. They make zero model calls.

```sh
python3 benchmark/runner/cli.py self-test
python3 evidence/report.py --check --headline
python3 evidence/replay.py
```

The first command checks the simulation, the nine participant prompts and the reference devices on three public worlds. The score command reads the session ledgers and reproduces the table above. The replay tests the historical winning design on a relabelled teaching specimen with fresh deployment inputs. It should report eight working devices and two units of capital remaining at startup. [Linux test workflow](.github/workflows/linux.yml) · [MIT license](LICENSE)

## Citation

Xu, Y. (2026). *The Measure of Worlds: Virtual Brain* (Version 1.3.0) [Benchmark software]. [Versioned source](https://github.com/BeibaiDraco/scientific-worlds-benchmark/tree/v1.3.0).

[BibTeX](CITATION.bib) · [Citation File Format](CITATION.cff)
