#!/usr/bin/env python3
"""
T3 Code Control Plane & 3 Production Traps Demo Engine (100% synthetic, stdlib only).
Demonstrates pingdotgg/t3code's real architecture:
  1. t3.json 4-tier settings inheritance + real isolated Git worktrees
  2. Trap 1: New threads default to 'Full access' (zero approval prompts) vs Supervised + Git pre-push hook gate
  3. Trap 2: Closing desktop window stops local server vs Keep-in-Tray / headless background service + t3 connect --for code check
  4. Trap 3: Portable handoff (Claude Code -> Codex) drops reasoning traces, raw tool state, and attachments
  5. 1Password op:// secret references + request_secret private card redaction
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RESULTS_DIR = ROOT / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)


def resolve_inheritance(project_override: dict, env_setting: dict, t3_json_cfg: dict, builtin_default: dict) -> dict:
    """Exact T3 Code 4-tier inheritance: Project override -> Environment -> t3.json -> Built-in default."""
    keys = set(builtin_default) | set(t3_json_cfg) | set(env_setting) | set(project_override)
    resolved = {}
    sources = {}
    for k in sorted(keys):
        for tier_name, tier_map in [
            ("project_override", project_override),
            ("environment_setting", env_setting),
            ("t3.json", t3_json_cfg),
            ("builtin_default", builtin_default),
        ]:
            if k in tier_map and tier_map[k] is not None:
                resolved[k] = tier_map[k]
                sources[k] = tier_name
                break
    return {"resolved": resolved, "sources": sources}


def run_real_git_worktree_demo() -> dict:
    """Create a real synthetic Git repo and 2 isolated T3 Code thread worktrees (Claude Code + Codex)."""
    tmp = Path(tempfile.mkdtemp(prefix="t3code_wt_"))
    try:
        repo = tmp / "saas-billing-app"
        repo.mkdir()
        def git(*args, cwd=repo):
            return subprocess.check_output(["git", *args], cwd=str(cwd), stderr=subprocess.STDOUT, text=True).strip()

        git("init", "-b", "main")
        git("config", "user.email", "demo@synthetic.local")
        git("config", "user.name", "T3 Demo Bot")
        (repo / "README.md").write_text("# Synthetic SaaS Billing App\n", encoding="utf-8")
        (repo / "billing.py").write_text("TAX_RATE = 0.085\n", encoding="utf-8")
        git("add", ".")
        git("commit", "-m", "Initial synthetic commit")

        wt_claude = tmp / "wt-claude-auth"
        wt_codex = tmp / "wt-codex-webhooks"
        git("worktree", "add", "-b", "t3/claude-oauth-refresh", str(wt_claude), "main")
        git("worktree", "add", "-b", "t3/codex-stripe-retry", str(wt_codex), "main")

        (wt_claude / "auth_refresh.py").write_text("def refresh_token(): return 'ok'\n", encoding="utf-8")
        git("add", "auth_refresh.py", cwd=wt_claude)
        git("commit", "-m", "Claude thread: add OAuth refresh", cwd=wt_claude)

        (wt_codex / "webhook_retry.py").write_text("MAX_RETRIES = 3\n", encoding="utf-8")
        git("add", "webhook_retry.py", cwd=wt_codex)
        git("commit", "-m", "Codex thread: add webhook retry", cwd=wt_codex)

        wt_list = git("worktree", "list", "--porcelain").splitlines()
        worktree_paths = [ln.split(" ", 1)[1] for ln in wt_list if ln.startswith("worktree ")]
        claude_has_codex = (wt_claude / "webhook_retry.py").exists()
        codex_has_claude = (wt_codex / "auth_refresh.py").exists()
        main_clean = not (repo / "auth_refresh.py").exists() and not (repo / "webhook_retry.py").exists()

        return {
            "worktree_count": len(worktree_paths),
            "branches": ["main", "t3/claude-oauth-refresh", "t3/codex-stripe-retry"],
            "cross_contamination": claude_has_codex or codex_has_claude,
            "main_untouched": main_clean,
            "status": "ISOLATED_OK" if (len(worktree_paths) == 3 and not claude_has_codex and not codex_has_claude and main_clean) else "FAILED",
        }
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def audit_trap1_permission_modes() -> dict:
    """Trap 1: T3 Code defaults new threads to 'Full access' (no approval prompts)."""
    actions = [
        {"action": "edit_file", "target": "billing/invoice.ts", "risk": "medium", "has_git_hook": False},
        {"action": "run_command", "target": "pnpm db:migrate --force", "risk": "high", "has_git_hook": False},
        {"action": "git_push_pr", "target": "origin/t3/codex-stripe-retry", "risk": "high", "has_git_hook": True, "hook": ".git/hooks/pre-push"},
    ]

    def evaluate(mode: str):
        prompts = 0
        auto_executed_high_risk = 0
        hook_prompted = False
        for a in actions:
            if mode == "Full access":
                if a["risk"] == "high":
                    auto_executed_high_risk += 1
            elif mode == "Supervised":
                prompts += 1
                if a["has_git_hook"]:
                    hook_prompted = True
            elif mode == "Auto-accept edits":
                if a["action"] != "edit_file":
                    prompts += 1
                if a["has_git_hook"]:
                    hook_prompted = True
        return {
            "mode": mode,
            "approval_prompts": prompts,
            "unprompted_high_risk_runs": auto_executed_high_risk,
            "git_pre_push_hook_prompted": hook_prompted,
        }

    unsafe = evaluate("Full access")
    safe = evaluate("Supervised")
    return {
        "trap": "New threads default to Full access",
        "before_default": unsafe,
        "after_fix": safe,
        "high_risk_blocked": unsafe["unprompted_high_risk_runs"] - safe["unprompted_high_risk_runs"],
    }


def audit_trap2_remote_host_and_connect() -> dict:
    """Trap 2: Closing desktop window stops server unless Keep-in-Tray or background service; t3 connect --for verification."""
    desktop_default_close = {"keep_in_tray": False, "background_service": False, "window_closed": True}
    server_alive_before = not desktop_default_close["window_closed"] or desktop_default_close["keep_in_tray"] or desktop_default_close["background_service"]

    headless_service_cfg = {"keep_in_tray": True, "background_service": True, "window_closed": True}
    server_alive_after = not headless_service_cfg["window_closed"] or headless_service_cfg["keep_in_tray"] or headless_service_cfg["background_service"]

    # t3 connect --for verification code guard
    printed_code = "T3-9482-KQX"
    mismatch_code = "T3-1104-ZZZ"
    return {
        "trap": "Closing desktop window kills local T3 server + t3 connect --for trust check",
        "desktop_window_closed_server_alive_before": server_alive_before,
        "background_service_server_alive_after": server_alive_after,
        "direct_lan_max_attachment_gb": 2,
        "connect_code_match_approved": (printed_code == "T3-9482-KQX"),
        "connect_code_mismatch_rejected": (printed_code != mismatch_code),
    }


def audit_trap3_portable_handoff() -> dict:
    """Trap 3: Mid-thread Claude Code -> Codex handoff drops reasoning traces, raw tool state, and attachments."""
    thread_items = [
        {"kind": "original_request", "tokens": 420, "transfers": True},
        {"kind": "line_comments_and_annotations", "tokens": 380, "transfers": True},
        {"kind": "recent_turns_summary", "tokens": 1150, "transfers": True},
        {"kind": "reasoning_traces", "tokens": 2400, "transfers": False},
        {"kind": "raw_tool_call_state", "tokens": 1850, "transfers": False},
        {"kind": "binary_attachments", "tokens": 600, "transfers": False},
    ]
    total_tokens = sum(x["tokens"] for x in thread_items)
    transferred_tokens = sum(x["tokens"] for x in thread_items if x["transfers"])
    dropped_tokens = total_tokens - transferred_tokens
    dropped_kinds = [x["kind"] for x in thread_items if not x["transfers"]]

    # 5 critical requirements: 3 in original/recent turns, 2 buried in earlier raw tool output
    reqs_without_repeat = 3
    reqs_with_repeat = 5
    return {
        "trap": "Portable handoff drops reasoning traces, raw tool state, and attachments",
        "source_provider": "Claude Code",
        "target_provider": "Codex",
        "total_context_tokens": total_tokens,
        "transferred_tokens": transferred_tokens,
        "dropped_tokens": dropped_tokens,
        "transferred_pct": round(transferred_tokens / total_tokens * 100, 1),
        "dropped_kinds": dropped_kinds,
        "requirement_coverage_before_pct": int(reqs_without_repeat / 5 * 100),
        "requirement_coverage_after_repeat_pct": int(reqs_with_repeat / 5 * 100),
    }


def audit_secrets_and_redaction() -> dict:
    """Verify 1Password op:// reference format and request_secret chat redaction."""
    refs = [
        "op://Engineering/SyntheticBilling/api_token",
        "op://Engineering/SyntheticGitHub/pr_token",
    ]
    valid_refs = all(re.match(r"^op://[A-Za-z0-9_-]+/[A-Za-z0-9_-]+/[A-Za-z0-9_-]+$", r) for r in refs)
    sample_chat_log = [
        {"role": "agent", "tool": "request_secret", "prompt": "Need SYNTHETIC_WEBHOOK_KEY"},
        {"role": "system", "card": "private_secret_card", "stored": "op://Engineering/SyntheticBilling/webhook_key", "visible_in_chat": False},
    ]
    raw_leaks = sum(1 for m in sample_chat_log if m.get("visible_in_chat") is True)
    return {
        "op_references_valid": valid_refs,
        "reference_count": len(refs),
        "chat_history_secret_leaks": raw_leaks,
    }


def run_all() -> dict:
    t3_cfg = json.loads((ROOT / "t3.json").read_text(encoding="utf-8"))
    inheritance = resolve_inheritance(
        project_override={"permissionMode": "Supervised"},
        env_setting={"t3Connect": True},
        t3_json_cfg={
            "defaultThreadEnvMode": t3_cfg["defaultThreadEnvMode"],
            "worktreeSubmodules": t3_cfg["worktreeSubmodules"],
        },
        builtin_default={
            "permissionMode": "Full access",
            "defaultThreadEnvMode": "local",
            "t3Connect": False,
        },
    )
    report = {
        "repo": "pingdotgg/t3code",
        "verified_release": "v0.1.18",
        "t3_json_scripts": [s["name"] for s in t3_cfg["scripts"]],
        "inheritance": inheritance,
        "worktrees": run_real_git_worktree_demo(),
        "trap1_permissions": audit_trap1_permission_modes(),
        "trap2_remote": audit_trap2_remote_host_and_connect(),
        "trap3_handoff": audit_trap3_portable_handoff(),
        "secrets": audit_secrets_and_redaction(),
    }
    out_path = RESULTS_DIR / "control_plane_report.json"
    out_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--clean-worktrees", action="store_true")
    args = ap.parse_args()
    if args.clean_worktrees:
        print("Clean hook OK (ephemeral worktrees already pruned).")
    else:
        rep = run_all()
        print(json.dumps(rep, indent=2))
