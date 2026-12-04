# The Measure of Worlds · Virtual Brain

**Can an AI decide what is worth measuring?** Virtual Brain is the first world in a benchmark for that question. An agent can stimulate any of 720 binary input neurons, set 20 auxiliary controls and record the activity at 20 readouts. Its job is to build a control circuit for each of eight brains and hold its assigned activity pattern through 100,000 random inputs. Research and construction share a budget. The agent chooses which questions to spend it on. In one successful run, Astra found a module of 32 neurons whose combined effect it could cancel with eight connections.

[Explore the virtual lab](https://dracoxu.com/writing/scientific-worlds/) · [Run your model](docs/run.md) · [Scoring and evidence](docs/method.md) · [Cite this benchmark](#citation)

Finding a law between known variables is one scientific problem. Deciding which quantities deserve to become variables in the first place is another. In the headline M condition the agent learns how four neurons can interact. It must choose which larger groups to study and can construct any quantity that helps it act. Our premise is that the ultimate test of an idea is what it lets us change. The simulator awards one point when all eight controllers work under budget. That outcome could also serve as a reward for training agents by reinforcement learning, including agents that find a solution the benchmark authors never anticipated.

![A 32-neuron module. Six connections make two neurons share a state and two put partners in opposite states.](evidence/component.svg)

## Matched M results

Each model received one session on each of the same 15 worlds, five per family. M supplies the microscopic response law. The agent still has to decide what to measure and turn its findings into eight working controllers.

| Model | S | B | C | All M worlds |
|---|---:|---:|---:|---:|
| Astra 6.0 Max | 0/5 | 0/5 | 0/5 | **0/15 (0%)** |
| Claude Opus 5.5 Max | 0/5 | 0/5 | 0/5 | **0/15 (0%)** |

All 30 outcomes were scored. Each session had up to 12 active hours. The Opus comparison used the existing bank after Astra's results and the first Opus result were known. [Per-world Opus scores](evidence/opus-m.json) · [Method and accounting](docs/method.md#matched-m-comparison)

## Historical Astra results

| Model and session budget | **M · microscopic law** | N0 · operating rules | F · structural family |
|---|---:|---:|---:|
| Astra 6.0 Max · 10–12 active hours | **8% (2/25)** | 0% (0/11) | 100% (11/11) |

The unit is a scored session. The row pools development, registered evaluation and same-world replication. Both M successes occurred on the same physical world. The original material session succeeded. Six fresh repeats on that world delivered 0/3 with material wording and 1/3 with neural wording. Opus has no scored session on this historical world. Three early M and three early N0 sessions had a code-extraction defect. [Full counts and historical protocol](docs/method.md) · [47 session records](evidence/sessions.json) · [Scorecard JSON](evidence/scorecard.json).

## Start here

Python 3.11+ and its standard library are sufficient for these free checks.

```sh
git clone https://github.com/BeibaiDraco/scientific-worlds-benchmark.git
cd scientific-worlds-benchmark
git checkout v1.0.1
python3 benchmark/runner/cli.py self-test
python3 evidence/report.py --check
python3 evidence/replay.py
```

The first Python command checks the frozen engine, all nine prompt templates and the reference devices on three public worlds. The second verifies both the historical row and the matched panel against the session records. The third replays the historical winning design on a relabelled teaching specimen with new public deployment streams. Expected result: eight working devices, eight verified wiring relations per device, two capital remaining at startup. All three use zero model calls.

## Run an independent evaluation

After cloning, you can give your coding agent this instruction:

> Follow `docs/run.md`, verify the public runner and replay on my host, ask me which model and budget to use, then save the agreed run, score and replay records in a fresh run directory.

On an unprivileged Linux host, install the worker dependencies and follow the short [Linux quickstart](docs/run.md). The included adapter talks to local or hosted chat-completions servers. Choose a condition, family and budget, and retain the run directory to replay the result. The participant gets its condition prompt, public worker files and paid observations. The judge, receipt log and model credentials live on the operator side.

```sh
/tmp/sw-python/bin/python host/run.py run runs/my-session \
  --family B --condition M --model qwen2.5-coder:1.5b \
  --base-url http://localhost:11434/v1 --seed 101 --turns 2 --seconds 600 --reply-tokens 512
/tmp/sw-python/bin/python host/run.py replay runs/my-session
```

This is a short public development session. For blind comparisons, precommit the same fresh tasks, prompts and budgets for each model. [How to report or submit a result](docs/method.md#comparing-a-new-model) · [Linux test workflow](.github/workflows/linux.yml) · [MIT license](LICENSE).

## Citation

Xu, Y. (2026). *The Measure of Worlds: Virtual Brain* (Version 1.0.1) [Benchmark software]. [Versioned source](https://github.com/BeibaiDraco/scientific-worlds-benchmark/tree/v1.0.1).

[BibTeX](CITATION.bib) · [Citation File Format](CITATION.cff)
