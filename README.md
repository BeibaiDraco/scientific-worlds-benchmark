# The Measure of Worlds · Virtual Brain

**Can an AI decide what is worth measuring?** Virtual Brain is the first world in a benchmark for that question. An agent can stimulate any of 720 binary input neurons, set 20 auxiliary controls and record the activity at 20 readouts. Its job is to build a control circuit for each of eight brains and hold its assigned activity pattern through 100,000 random inputs. Research and construction share a budget. The agent chooses which questions to spend it on. In one successful run, Astra found a module of 32 neurons whose combined effect it could cancel with eight connections.

[Explore the virtual lab](https://dracoxu.com/writing/scientific-worlds/) · [Run with Claude Code](docs/claude-code.md) · [Other model servers](docs/run.md) · [Scoring and evidence](docs/method.md) · [Cite this benchmark](#citation)

Finding a law between known variables is one scientific problem. Deciding which quantities deserve to become variables in the first place is another. In the headline M condition the agent learns how four neurons can interact. It must choose which larger groups to study and can construct any quantity that helps it act. Our premise is that the ultimate test of an idea is what it lets us change. The simulator awards one point when all eight controllers work under budget. That outcome could also serve as a reward for training agents by reinforcement learning, including agents that find a solution the benchmark authors never anticipated.

![A 32-neuron module. Six connections make two neurons share a state and two put partners in opposite states.](evidence/component.svg)

## M benchmark scores

A model succeeds when it builds all eight working controllers within the session budget. Its M score is the percentage of its audited, scored M sessions that succeeded. Count each fresh session once, including independent repeats on the same world. A resumed session keeps its original identity.

| Model | M score | Successful / scored sessions |
|---|---:|---:|
| Astra 6.0 Max | **8%** | 2/25 |
| Claude Opus 5.5 Max | **0%** | 0/22 |

Results through December 5, 2026. Both models scored 0/15 on the same panel. Both Astra successes came on one other world, first with material wording and later with neural wording. That first success prompted an explicit repeat test. On the same world, Opus scored 0/4 with material wording and 0/3 with neural wording. It ended all seven sessions with zero devices installed. The pooled scores above count each scored session once and reflect different task mixes. [How the scores are calculated](docs/method.md#publication-score) · [Matched panel](docs/method.md#matched-m-comparison) · [Same-world repeats](docs/method.md#same-world-repeats)

## Run with Claude Code

After cloning this repository, paste this sentence into your coding agent.

> Follow `docs/claude-code.md` to verify this benchmark on my Linux host, ask me which Claude model and budget to use, then run the agreed M evaluation through my signed-in Claude Code account and save the score, usage and replay in a fresh run directory.

Your coding agent sets up the host. The benchmark starts a separate Claude Code participant and sends it the task prompt and the observations it pays for. The setup guide walks through a free offline check, an account check and a short practice run. Use a fresh world and a predeclared budget for a blind evaluation. [Claude Code setup and expected outputs](docs/claude-code.md) · [Other model servers](docs/run.md) · [How to submit a result](docs/method.md#comparing-a-new-model)

## Verify the published results

These checks use Python 3.11+ and its standard library. They make zero model calls.

```sh
git clone https://github.com/BeibaiDraco/scientific-worlds-benchmark.git
cd scientific-worlds-benchmark
python3 benchmark/runner/cli.py self-test
python3 evidence/report.py --check --headline
python3 evidence/replay.py
```

The first command after cloning and entering the directory checks the simulation, the nine participant prompts and the reference devices on three public worlds. The score command reads the session ledgers and reproduces the table above. The replay tests the historical winning design on a relabelled teaching specimen with fresh deployment inputs. It should report eight working devices and two units of capital remaining at startup. [Linux test workflow](.github/workflows/linux.yml) · [MIT license](LICENSE)

## Citation

Xu, Y. (2026). *The Measure of Worlds: Virtual Brain* (Version 1.1.0) [Benchmark software]. [Versioned source](https://github.com/BeibaiDraco/scientific-worlds-benchmark/tree/v1.1.0).

[BibTeX](CITATION.bib) · [Citation File Format](CITATION.cff)
