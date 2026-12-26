# T3 Code Control Plane Demo (`pingdotgg/t3code`)

Companion demo repository for the AIGeeks tutorial on **[pingdotgg/t3code](https://github.com/pingdotgg/t3code)** (112.8K+ stars, MIT, v0.1.18) — the open-source control plane for Claude Code, Codex, OpenCode, Grok Build, GitHub Copilot, and any ACP coding agent.

## What This Demo Verifies (8/8 Automated Checks)

1. **Real `t3.json` Project Config** — validates against `https://t3.codes/schema/t3.json` with `defaultThreadEnvMode: "worktree"` and lifecycle scripts (`Setup`, `Dev`, `Test`, `Clean`).
2. **4-Tier Settings Inheritance** — resolves `Project override -> Environment setting -> t3.json -> Built-in default`.
3. **Real Isolated Git Worktrees** — creates a real synthetic Git repo with 2 parallel agent worktrees (`t3/claude-oauth-refresh` and `t3/codex-stripe-retry`) and verifies 0 cross-worktree file collisions.
4. **Trap 1 — `Full access` Default** — audits why new threads default to `Full access` (0 approval prompts) and demonstrates switching to `Supervised` with explicit `pre-push` Git hook prompting.
5. **Trap 2 — Desktop Window Close & `t3 connect --for`** — verifies why closing the last desktop window stops the local server without `Keep running in tray` / background service, plus verification code matching.
6. **Trap 3 — Portable Handoff Budget (Claude Code -> Codex)** — measures exact transferred vs dropped tokens (1,950 transferred vs 4,850 dropped reasoning/tool-state/attachments) and proves repeating critical constraints lifts coverage from 60% to 100%.
7. **1Password `op://` References & `request_secret`** — verifies secret reference format with 0 chat-history leaks.
8. **Interactive Light-Mode Control Plane Dashboard** — open `dashboard/index.html` locally in any browser.

## Run Locally (Zero External Dependencies)

```bash
python3 verify_demo.py
python3 -m http.server 4310 --directory dashboard
```

All data in this repository is 100% synthetic. Licensed under MIT.
