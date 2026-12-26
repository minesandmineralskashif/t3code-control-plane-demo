#!/usr/bin/env python3
"""Automated 8-check verification suite for t3code-control-plane-demo."""
import json
import sys
from pathlib import Path
from t3code_engine import run_all, ROOT

def main():
    if "--setup" in sys.argv:
        print("Setup OK: stdlib Python environment ready.")
        return 0

    rep = run_all()
    checks = []

    def check(name: str, cond: bool, detail: str):
        checks.append((name, cond, detail))
        mark = "PASS" if cond else "FAIL"
        print(f"[{mark}] {name}: {detail}")

    # 1. t3.json schema & scripts
    t3_cfg = json.loads((ROOT / "t3.json").read_text(encoding="utf-8"))
    check(
        "1. t3.json schema & lifecycle scripts",
        t3_cfg.get("$schema") == "https://t3.codes/schema/t3.json"
        and t3_cfg.get("defaultThreadEnvMode") == "worktree"
        and len(t3_cfg.get("scripts", [])) == 4,
        f"mode={t3_cfg.get('defaultThreadEnvMode')}, scripts={len(t3_cfg.get('scripts', []))}",
    )

    # 2. 4-tier inheritance
    inh = rep["inheritance"]
    check(
        "2. 4-tier inheritance resolution",
        inh["resolved"]["permissionMode"] == "Supervised"
        and inh["sources"]["permissionMode"] == "project_override"
        and inh["sources"]["defaultThreadEnvMode"] == "t3.json",
        f"permissionMode={inh['resolved']['permissionMode']} ({inh['sources']['permissionMode']})",
    )

    # 3. Real Git worktree isolation
    wt = rep["worktrees"]
    check(
        "3. Real Git worktree isolation (Claude + Codex)",
        wt["status"] == "ISOLATED_OK" and wt["worktree_count"] == 3 and not wt["cross_contamination"],
        f"worktrees={wt['worktree_count']}, contamination={wt['cross_contamination']}, main_untouched={wt['main_untouched']}",
    )

    # 4. Trap 1: Permission mode audit
    t1 = rep["trap1_permissions"]
    check(
        "4. Trap 1 — Full access vs Supervised + pre-push hook",
        t1["before_default"]["unprompted_high_risk_runs"] == 2
        and t1["after_fix"]["unprompted_high_risk_runs"] == 0
        and t1["after_fix"]["git_pre_push_hook_prompted"] is True,
        f"unprompted high-risk: {t1['before_default']['unprompted_high_risk_runs']} -> {t1['after_fix']['unprompted_high_risk_runs']}, pre-push hook prompted=True",
    )

    # 5. Trap 2: Remote host availability & t3 connect --for
    t2 = rep["trap2_remote"]
    check(
        "5. Trap 2 — Background service & t3 connect --for guard",
        t2["desktop_window_closed_server_alive_before"] is False
        and t2["background_service_server_alive_after"] is True
        and t2["connect_code_match_approved"] is True
        and t2["connect_code_mismatch_rejected"] is True,
        "window_close_alive=False -> service_alive=True, mismatch_rejected=True",
    )

    # 6. Trap 3: Portable handoff token budget & constraint repeat
    t3 = rep["trap3_handoff"]
    check(
        "6. Trap 3 — Portable handoff budget (Claude -> Codex)",
        t3["transferred_tokens"] == 1950
        and t3["dropped_tokens"] == 4850
        and t3["requirement_coverage_before_pct"] == 60
        and t3["requirement_coverage_after_repeat_pct"] == 100,
        f"transferred={t3['transferred_tokens']}/{t3['total_context_tokens']} ({t3['transferred_pct']}%), coverage 60% -> 100%",
    )

    # 7. Secrets & 1Password op:// references
    sec = rep["secrets"]
    check(
        "7. 1Password op:// references & zero chat leaks",
        sec["op_references_valid"] is True and sec["chat_history_secret_leaks"] == 0,
        f"valid_refs={sec['reference_count']}, chat_leaks={sec['chat_history_secret_leaks']}",
    )

    # 8. Dashboard HTML & JSON artifact
    dash = ROOT / "dashboard" / "index.html"
    rep_file = ROOT / "results" / "control_plane_report.json"
    check(
        "8. Light-mode dashboard & report artifact",
        dash.exists() and dash.stat().st_size > 4000 and rep_file.exists(),
        f"dashboard={dash.stat().st_size if dash.exists() else 0} bytes, report={rep_file.stat().st_size if rep_file.exists() else 0} bytes",
    )

    passed = sum(1 for _, ok, _ in checks if ok)
    print(f"\nSUMMARY: {passed}/{len(checks)} checks PASSED")
    return 0 if passed == len(checks) else 1

if __name__ == "__main__":
    raise SystemExit(main())
