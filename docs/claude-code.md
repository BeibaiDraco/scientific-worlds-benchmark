# Run Scientific Worlds with Claude Code

The [default M evaluation](evaluation-plan.md) covers **25 full-budget sessions**, one at a time. Prepare the private run sheet with `python3 examples/plan_m.py runs/panel.json` and confirm the spending limit before contacting Claude. The probe and practice below are separate from the 25 sessions. Follow the [evaluation workflow](harnesses.md) to run and replay each planned session.

Use your own Claude subscription and the official `claude` executable on the evaluation host. Install a current version that supports `--restricted`, `--safe-mode` and `--no-session-persistence`. A provider probe can run on macOS or Linux. Running participant programs requires the [qualified Linux worker](run.md), its Python environment and the regular benchmark dependencies. [Claude Code setup](https://code.claude.com/docs/en/quickstart) · [CLI reference](https://code.claude.com/docs/en/cli-reference)

## Verify the host and Claude login

Follow the Linux setup and run `host/run.py qualify` before running an episode. Check the Claude Code login under the same user and configuration on that host. Use the normal Anthropic sign-in flow if the status check reports that you are signed out.

```bash
claude --version
claude auth status --text
claude auth login  # Only if you need to sign in
```

The runner uses the CLI's stored subscription login. The provider subprocess inherits only the host settings needed for executable, configuration and network discovery. Run it on a trusted host where managed Claude Code settings allow an empty tool inventory. The runner verifies that inventory on each turn and stops on a mismatch.

## Make one public transport request

Set `model` to the exact ID supplied by your subscription. The example uses the ID returned for Opus 5.5 during the release check. The probe makes one real request using your subscription. Select a new run directory for each invocation. `--effort` defaults to `low` for the probe and to `max` for an episode. Use a level supported by the model and record your choice.

```bash
model=claude-opus-5-5
python3 host/run.py claude-probe runs/claude-probe --model "$model" --effort low
```

Inspect `result.json` for `passed: true`, the CLI version and the reported generated-token count. The provider deadline defaults to 60 seconds and the requested reply limit to 2,048 output tokens, including provider-counted thinking. A timeout, mismatched model ID, unsuccessful response, subscription overage signal or inconsistent usage stops the probe and retains the available stream. A probe verifies transport and usage for this request.

## Run and replay a public practice episode

This example uses two turns on the public B/M installation fixture. Use it to check the reply, worker, action log and replay before committing a longer run. Each turn makes a real subscription request. Choose limits that fit your subscription and time allowance. Prompt text, action logs and provider stream may include private run information. Review artifacts before sharing them.

```bash
/tmp/sw-python/bin/python host/run.py run runs/claude-first \
  --provider claude-code --model "$model" --effort max \
  --family B --condition M --seed 101 --turns 2 --seconds 600 --reply-tokens 8192
/tmp/sw-python/bin/python host/run.py replay runs/claude-first
```

The runner starts Claude Code in a fresh empty directory on every turn. Built-in tools, MCP, browser integration, skills and session persistence are disabled. The model receives the benchmark prompt and its bounded turn context. The Linux worker executes one returned Python block and meters its physical actions. The host keeps native JSON events and stderr under `records/claude_*`, alongside the exact request, worker receipts, physical log and replayable result in the run directory.

Each accepted response must report the exact model and agree on the aggregate and per-model output-token totals. Claude Code's output-token totals are provider-reported generation, including the thinking the provider counts in that field. Subscription charges and provider accounting may use other measures. The runner counts an accepted response's reported usage before applying its remaining budget. An oversize or late reply cannot execute code. A provider error, unknown usage or tool exposure stops the episode as unresolved with the available evidence. The runner requests zero failed-request retries from the CLI and makes no additional attempt. [Claude Code environment variables](https://code.claude.com/docs/en/env-vars)

A public practice episode is ineligible for the benchmark score. The same `run` command can generate a self-hosted instance if you omit `--seed`. Omit the time and turn overrides for the full scientific envelope. Report the per-reply limit, selected effort and CLI version with your result. See the [reporting guide](method.md) for comparison protocols.

## Verify the wiring without a subscription request

The Linux workflow exercises the same subprocess and worker with a test executable that emits synthetic Claude Code events. Its first program buys an observation and writes the result to a file. Its second reads that file in a fresh worker, then transfers and commissions with zero devices. The expected replay has three physical actions and a failed commissioning.

```bash
test -x tests/fixtures/claude && \
  PATH="$PWD/tests/fixtures:$PATH" /tmp/sw-python/bin/python host/run.py run runs/claude-fixture \
    --provider claude-code --model fixture-claude --family B --condition M --seed 101 \
    --turns 2 --seconds 180 --reply-tokens 2048
/tmp/sw-python/bin/python host/run.py replay runs/claude-fixture
```

The fixture confirms the integration on the selected worker host and supplies no evidence about the live provider or a model's scientific performance.


## Live release check

On December 5, 2026, Claude Code 2.1.328 returned `claude-opus-5-5` through a signed-in subscription on x86-64 Linux. The short transport probe used 15 reported output tokens. In a separate one-turn B/M practice episode at low effort, Claude returned a program that made 2,842 observations. The replay reproduced all 2,849 physical actions and the terminal state. The practice episode used 2,767 output tokens and is excluded from the published score. Your model can choose different actions on the same public seed.
