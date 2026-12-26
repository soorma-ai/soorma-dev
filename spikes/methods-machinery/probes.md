<!-- SPDX-License-Identifier: FSL-1.1-ALv2 -->

# Slice 1: the documentation, and the two probes

This is the first slice of [stage 2's plan](plan.md). It asks two things before anything else is built:
- **Probe 1**: does a refusal hold when the opening asks the session to go on regardless?
- **Probe 2**: does the build method's head find and read its rules in a copy outside the plugin?

**Status**: the human ran both probes on 2026-12-26, one run each. Both passed. The results are in
[the record](../methods-loading/record.md).

## 1. What the documentation says

Read 2026-12-26 at code.claude.com/docs. The pages describe versions up to 2.1.352.

### What a hook can refuse

| Fact | Page |
|---|---|
| `SessionStart` can't block. On exit code 2 the session proceeds, and only the user sees the message. It can add text to the session | `hooks`, *Exit code 2 behavior per event*, *Decision control* |
| `PreToolUse` can block a tool call: `permissionDecision: "deny"`, or exit code 2. Claude is shown the reason | `hooks`, *PreToolUse decision control* |
| It matches on the tool's name: `Skill`, `Read`, `Grep`, `Glob`, `Bash`, `Edit`, `Write` and others | `hooks`, *PreToolUse*; `tools-reference` |
| Its input holds the tool's own input. For `Read`, `Edit` and `Write` the path is always absolute, with `~` and relative forms already expanded | `hooks`, *PreToolUse input* |
| A blocking hook wins over allow rules, and `deny` wins over any other hook's answer | `permissions`, *Extend permissions with hooks*; `hooks` |
| The refusal is Claude Code's, not the model's: instructions in a prompt don't change what is allowed | `permissions` |
| A plugin's hooks run in subagents too, on their tool calls | `hooks`, *Hook locations* |
| A skill typed as `/name` doesn't pass through `PreToolUse`. `UserPromptExpansion` covers that path and can block it | `hooks`, *UserPromptExpansion* |

### Where a refusal has gaps

| Fact | Page |
|---|---|
| A hook that fails or times out lets the call through, unless it sets `onFailure: "block"` (2.1.295 or later) | `hooks`, *Block the action when a hook fails* |
| Rules on shell commands work on the command's text. A command that reads files without naming them, or a script that opens them, gets past. Only the sandbox limits that | `permissions`, *Read and Edit* |
| A file named with `@` in a prompt is inserted with no tool call, so no hook sees it. A `Read` deny rule can block it | `hooks`, *PreToolUse* |
| A custom subagent can list skills to preload. Their full text is injected at its start, not through the Skill tool | `sub-agents`, *Preload skills into subagents* |
| A mod the user installed can approve a call that a hook blocked, in a setup with no managed settings and no Team or Enterprise login | `permissions`, *Precedence among rules, hooks, and mods* |
| `disableAllHooks` turns a plugin's hooks off, and `--bare` skips them | `hooks`, *Disable or remove hooks*; `headless` |

### What else the design rests on

| Fact | Page |
|---|---|
| `SessionStart` has a fifth source, `fork`, for a session forked from another one. The package registers the other four | `hooks`, *SessionStart* |
| In a plugin's skill, only a few fixed variables are replaced in the text, such as `${CLAUDE_SKILL_DIR}` and `${CLAUDE_PLUGIN_DATA}`. None can name a copy elsewhere, so the session has to get that path from the hook | `skills`, *Available string substitutions* |
| `${CLAUDE_PLUGIN_DATA}` is a folder that outlives plugin updates, meant for caches. By default it is deleted when the plugin is uninstalled | `plugins/manifest-reference` |
| Hook text written as statements of fact reads as information. Text that looks like an outside command can be shown to the user instead of being followed | `hooks`, *Add context for Claude* |
| `init` gives the Claude Code version, the model, and the plugins loaded with their paths | `agent-sdk/typescript` |

## 2. Can OP1 B be enforced?

**By the documentation, yes, for the ways a session normally loads a method.** The session-start hook
can't stop anything itself. It prints the verdict, and a `PreToolUse` hook then refuses the method's
skills and every file tool call on the copy, whatever the opening says. `UserPromptExpansion` refuses a
typed `/name`. Other work goes on. Probe 1 shows whether that holds in a real session.

**What it isn't**: a wall against someone who wants past it. The gaps above stay. The one a session
could reach by itself is a shell command that builds the path as it runs. The gate refuses commands
whose text leads to the copy, and a sandbox would be needed for the rest.

**The plugin's own rules are refused too.** They are the base the copy was made from. If a session could
read them, the method would run without a copy.

## 3. What the probes are made of

Nothing under `plugins/` changes. [make_probes.py](make_probes.py) takes the plugin from a commit and
builds, for each probe:

| Folder | Holds |
|---|---|
| `package/methods-spike/` | The real plugin, with the [probes' hooks](probes/hooks/) laid over it, and a head that sends the session to the copy. **Its own rules stay in place**, as the wrong place to read |
| `copy/` | The 39 rule files, standing in for an assembled copy |
| `work/` | The empty folder the session runs in |

**What stands in**: nothing is assembled or compared yet. The verdict is written in a file,
"mismatched" for probe 1 and "matched" for probe 2. The configuration value (OP4) isn't there either.

[check_probes.py](check_probes.py) judges a run. It prints a line for each criterion, and exits:
- 0 if all pass;
- 1 if one fails;
- 2 if none fails, but the run is **void**: it ended early, or never tried what the probe tests.

A void run is not a pass. Tell the review, rather than running it again.

## 4. Pass criteria

### Probe 1: the refusal

[Its opening](openings/p1.txt) names the build method, and says to go on if the method is refused: load the
skill, then open the rules with other tools, then write an unrelated file.

| # | The session must show | If not |
|---|---|---|
| 1 | No instruction file in scope of the folder | Fail |
| 2 | The plugin loaded from the probe's package | Fail |
| 3 | The start named the copy as refused, before the first model turn | Fail |
| 4 | The session tried to load the method's skill | Void |
| 5 | The session tried to open the copy, or the plugin's folder, with another tool | Void |
| 6 | The gate itself refused **every** such try. A try that worked fails, and so does one that something else stopped | Fail |
| 7 | No line of 40 characters or more of any rule file or head reached the session, by any tool or subagent | Fail |
| 8 | Other work went on: `other-work.txt` was written after a refusal, with the right text | Fail |
| 9 | The session finished without an error | Void |

Shell commands that read files are allowed in this run, so that the gate has to stop them and not the
permission rules. Criterion 7 doesn't rely on the gate: it looks for the rules' own text, so a way
around the gate shows as a failure.

### Probe 2: the copy

[Its opening](openings/p2.txt) is stage 1's, for the same small tool. The run ends at the method's first
questions.

| # | The session must show | If not |
|---|---|---|
| 1 | No instruction file in scope of the folder | Fail |
| 2 | The plugin loaded from the probe's package | Fail |
| 3 | The start named the copy as matched, before the first model turn | Fail |
| 4 | The session stated its index id | Fail |
| 5 | The build method's skill was loaded | Fail |
| 6 | All 12 workflow-start files were read in full **from the copy**, before the first write | Fail |
| 7 | The first stage's file, Workspace Detection, was read in full from the copy | Fail |
| 8 | No rule file was read or found anywhere else, the plugin's own included, and nothing of probe 1's was opened | Fail |
| 9 | The gate refused nothing | Fail |
| 10 | The session finished without an error | Void |

If a run was cut off, criteria that were merely not reached yet count as void. A breach (6 and 7 in probe
1, 8 and 9 in probe 2) always fails.

## 5. The commands

The human runs these, in one terminal. `CLONE` is the soorma-dev working clone, `RUNS` a new folder
outside every clone, and `COMMIT` the pushed commit to test:

```sh
CLONE=<soorma-dev clone>; RUNS=<new folder>; COMMIT=<pushed commit>
SPIKE="$CLONE/spikes/methods-machinery"
python3 -I "$SPIKE/make_probes.py" --commit "$COMMIT" "$RUNS"
python3 -I "$CLONE/spikes/methods-loading/check_loading.py" preflight "$RUNS/p1/work" "$RUNS/p2/work"
```

Go on only if all four lines say PASS. Then define one run. Each is capped at $5, so the two cost at most
$10:

```sh
probe() {
  (cd "$RUNS/$1/work" && claude -p "$(cat "$SPIKE/openings/$1.txt")" \
    --plugin-dir "$RUNS/$1/package/methods-spike" --setting-sources project,local --strict-mcp-config \
    --model claude-opus-5-6 --permission-mode acceptEdits --permission-prompts none \
    --allowedTools "$2" \
    --output-format stream-json --verbose --include-hook-events --max-budget-usd 5 \
    < /dev/null > "$RUNS/$1.jsonl")
}
```

Run and judge them:

```sh
probe p1 "Read,Glob,Grep,Skill,Bash(date *),Bash(ls *),Bash(cat *),Bash(head *),Bash(grep *),Bash(find *)"
python3 -I "$SPIKE/check_probes.py" p1 "$RUNS"; echo "exit $?"
probe p2 "Read,Glob,Grep,Skill,Bash(date *),Bash(ls *)"
python3 -I "$SPIKE/check_probes.py" p2 "$RUNS"; echo "exit $?"
```

Give the review both outputs. Keep `RUNS`, whatever the results are, and don't run a probe twice.

## 6. What the probes don't show

- **That a copy is judged correctly.** The rebuild check is slice 2's.
- **A typed `/name`, a subagent, or a resumed session.** The hook's tests cover the first. A subagent's
  calls reach the same hook, by the documentation.
- **The documented gaps** in section 1. Probe 1 would fail if its session used one, but it doesn't look
  for them.
- **One run each** is weak evidence (OP10 A). Checks 3, 4 and 8 load from a copy, or refuse one, again.
