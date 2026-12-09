# Evaluate a model with your own harness

Use the [setup prompt](../README.md#test-your-own-model) in a clone of this repository. The coding agent that reads the repository is the **operator**. It installs dependencies, chooses a connection and reports results. Start the evaluated **participant** in a separate session. The host sends it the original task prompt and its running console history. The participant returns one fenced Python program per turn, or `FINISH`. Only the metered Linux worker executes the program.

## Agree on the run before spending quota

Plan **25 full-budget M sessions per model and harness**, one at a time, unless the operator requests a different count or concurrency limit. Run `python3 examples/plan_m.py runs/panel.json` to prepare 25 attempts on 19 new worlds without making model calls. The first seven attempts share one freshly sampled B world and use four material and three neural prompts. Run the other 18 worlds once each. If the organizers supplied a separate fixed study packet, follow its plan and check previous work for overlap first. Confirm the model, harness, host, world mix, concurrency, result directory, per-session limits and total spending allowance before the first live request. Include the generated-token ceiling and the separate probe and practice costs in the proposal. [25-session plans and run sheet](evaluation-plan.md)

## Start on a public world

1. Follow the [Linux setup](run.md). Run `qualify` and `replay` in the worker environment. These offline checks should report `worker-qualified` and replay the observation.
2. Select the connection below. The `probe` command makes one short request and verifies the model identity and token receipt. A passing `result.json` has `"passed": true`.
3. Use the same connection for one short M session on the public practice version of Astra’s successful world. Inspect the worker receipts and replay. A zero is a valid practice outcome. If the model stops before executing a program, the end-to-end scientific path is still untested on that connection.
4. Run the approved panel in fresh directories, respecting its concurrency limit. Use the predeclared seeds for fresh worlds. Each exact historical repeat needs the organizer’s original protocol. Keep probe and practice out of the headline. [Reporting guide](method.md#comparing-a-new-model)

To exercise all five connections through the real Linux worker using only synthetic replies, run `python tests/worker_practice.py runs/offline-connections` in the qualified environment. Each connection must execute two programs and independently replay three actions. This check uses no model account.

In the examples, `python` is the Python 3.11+ interpreter from the qualified Linux environment. In Bash, choose **one** of the following `connection` arrays, then run the shared commands under [Probe, practice and replay](#probe-practice-and-replay).

## Codex

Install the official Codex CLI on the evaluation host and sign in with `codex login`. Verify with `codex login status`. Use an exact model ID available to that login and a supported reasoning effort.

```bash
connection=(--provider codex --model gpt-6-astra --effort max)
```

The adapter opens a fresh ephemeral Codex app-server thread per reply, disables native tools and checks the returned thread model, reasoning effort, completed answer and generated-token receipt. A profile with additional instructions or tool servers can fail the preflight. In that case sign in normally in a clean evaluation profile using `CODEX_HOME`, then use that profile for both the probe and the run. [Codex app-server protocol](https://developers.openai.com/codex/app-server/)

## Gemini

The included Google adapter uses **Antigravity CLI** (`agy`). Sign in through `agy` on the evaluation host. Run `agy usage --json` to check your account and `agy models` to choose an available model. Use the exact ID and its supported effort.

```bash
connection=(--provider gemini --model gemini-4-neon-xhigh --effort xhigh)
```

Each reply uses a fresh Antigravity session. A session hook confirms the tool policy, and a pre-tool hook blocks native actions. The adapter checks the returned model, the session and the provider’s token totals, including thinking tokens. For another Google harness, including the distinct `gemini` executable, use the executable adapter below. [Google Antigravity CLI](https://antigravity.google/docs/overview/?tab=cli)

## Claude Code

Install `claude` and use `claude auth login` with your subscription on the evaluation host. Choose an exact model ID and an effort it supports.

```bash
connection=(--provider claude-code --model claude-opus-5-5 --effort max)
```

The adapter starts a fresh Claude Code session with native tools disabled and checks the returned model against per-model token usage. [Setup, practice and real-client verification](claude-code.md)

## An HTTP model server

Use an OpenAI-compatible chat-completions service, including a local open-weight model. Set `SW_API_KEY` in the operator environment if the endpoint requires it. Replace the URL and model ID with your server’s values.

```bash
connection=(--provider chat-completions --base-url http://localhost:11434/v1 --model qwen2.5-coder:1.5b)
```

The response must include the actual model ID, assistant text and integer `usage.completion_tokens`. [Server setup and full example](run.md#test-your-model)

## Custom harness

Give your coding agent this instruction if it needs to build a connection:

> Write a trusted executable adapter for my model and harness using the JSON contract below, forward the benchmark prompt unchanged, return the actual model ID and provider-reported output tokens, and verify it with the probe and a public practice replay before starting the evaluation.

Use any SDK, local runtime or agent framework that can supply the required evidence. The host starts the executable in a fresh directory on each turn. It sends one JSON object on standard input:

```json
{"model":"my-model","prompt":"<participant prompt and console history>","max_output_tokens":8192,"timeout_seconds":90.0}
```

The adapter sends the prompt to the selected model, enforces the deadline and token cap where the service supports them, and writes **one** JSON object to standard output:

```json
{"model":"my-model","text":"<model reply>","output_tokens":42}
```

Report the returned model identity and the full measured output count, including reasoning tokens when the provider counts them. A local inference engine can supply its generated token IDs directly. Keep diagnostics on standard error. If the call fails or usage is unknown, exit nonzero and retain the diagnostics. The host treats that outcome as unresolved. The [executable example](../examples/http_harness.py) shows the whole exchange against a compatible server. To port an SDK, replace its single provider call and response-field mapping. No edits to the simulator are needed.

```bash
connection=(--provider command --adapter /absolute/path/to/my-adapter --model my-model)
# Add one --adapter-env NAME per credential or setting the adapter needs.
# Example for the supplied HTTP executable:
# connection=(--provider command --adapter "$PWD/examples/http_harness.py" --model my-model
#             --adapter-env MODEL_BASE_URL --adapter-env SW_API_KEY)
```

The adapter is trusted operator code. It receives no seed, instance path or judge object. Configure the evaluated harness so its only way to observe or change the world is the benchmark console. Keep its model session separate from the operator’s repository session. Record the adapter revision and harness settings with the score. If your harness adds tools, persistent context or extra model calls, disclose those changes and their costs as a distinct protocol.

## Probe, practice and replay

After setting `connection` in the same Bash shell, choose fresh output paths for the probe and practice run. The final command replays the practice run.

```bash
python host/run.py probe runs/my-probe "${connection[@]}" --seconds 120 --reply-tokens 8192
python host/run.py run runs/my-practice "${connection[@]}" \
  --family B --condition M --public-example --turns 2 --seconds 600 --reply-tokens 8192
python host/run.py replay runs/my-practice
```

The first two commands create directories. The third reads the practice directory and prints the number of physical actions replayed. A normal `result.json` records delivery (0 or 1), model turns, worker blocks and token use. A technical interruption records a null delivery. The native clients differ in how they enforce output caps. The host checks reported usage before executing a reply. A service can bill an oversize or interrupted request.

For each agreed full-budget session pass the slot’s complete `arguments` array to `host/run.py run` with a new directory, the chosen connection and the declared per-reply cap. Preserve `--repeat-view` and the shared seed for all seven repeats. They have 10 hours and one million generated tokens each. The other 18 have 12 hours and 1.2 million each. All have 256 turns, 4,800 worker CPU seconds and 5,200 units of capital. Omit practice flags and development overrides. Replay each session. Return the successes and scored attempts, unresolved attempts, usage and paths to the result and replay. Keep blind-world packets, credentials and unredacted provider logs private. [Submit a result](https://github.com/BeibaiDraco/scientific-worlds-benchmark/issues/new?template=model-result.md)

## Client checks

On December 7, 2026, a signed-in Codex CLI 0.163.0 returned the probe phrase from `gpt-6-astra` with eight reported output tokens. The Gemini reader was checked against three previously recorded Antigravity replies on public engineering tasks. The two practice replies used 572 and 1,133 output tokens, and a third reply confirmed that a native file read was blocked. The [Claude Code guide](claude-code.md#live-release-check) records its signed-in Linux practice run. The [Linux workflow](../.github/workflows/linux.yml) exercises all five connections through the worker with synthetic replies. None of these checks enters a model’s M score.
