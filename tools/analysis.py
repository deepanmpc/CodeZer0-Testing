#!/usr/bin/env python3
"""Compute every number in docs/ANALYSIS.md from workbook + scorer CSVs.

Inputs : out/QA_Workbook.xlsx, out/answer_scores.{oracle,smolagents}.csv,
         out/consistency_report.{oracle,smolagents}.csv, answers/ file counts.
Outputs: docs/charts/accuracy_by_category.png, docs/charts/consistency_per_case.png,
         and a JSON dump of all computed figures (stdout or --json PATH).
No number in ANALYSIS.md may be typed by hand; regenerate with this script.

Category mapping (workbook Area -> email category):
  REPO->repo overview, FILE->file/function, XFILE->cross-file,
  DEP->dependency, FUP->follow-up/consistency.
Accuracy = scorer PASS runs / scored runs (strict). Meaning accuracy is NOT
computed here: it requires author judgement per case and lives in the workbook.
"""
import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AREA_CATEGORY = {
    "REPO": "repo overview",
    "FILE": "file / function",
    "XFILE": "cross-file",
    "DEP": "dependency",
    "FUP": "follow-up / consistency",
}


def read_csv(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def hallucinated(text):
    return [h.strip() for h in (text or "").split(";") if h.strip()]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--json", default="", help="write computed figures to this JSON path")
    ap.add_argument("--charts", action="store_true", help="also render docs/charts/*.png")
    args = ap.parse_args()

    from openpyxl import load_workbook

    wb = load_workbook(ROOT / "out/QA_Workbook.xlsx", data_only=True)
    ws = wb["Test Cases"]
    rows = list(ws.iter_rows(values_only=True))
    hdr = rows[0]
    idx = {h: i for i, h in enumerate(hdr) if h}
    cases = [r for r in rows[1:] if r[idx["Test Case ID"]]]

    def g(r, k):
        return r[idx[k]]

    status = Counter(str(g(r, "Status")) for r in cases)
    by_area_status = defaultdict(Counter)
    for r in cases:
        by_area_status[str(g(r, "Area"))][str(g(r, "Status"))] += 1

    bugs_ws = wb["Bugs"]
    bug_rows = [r for r in list(bugs_ws.iter_rows(values_only=True))[1:] if r[0]]
    bug_sev = Counter()
    bug_class = Counter()
    if bug_rows:
        bh = {h: i for i, h in enumerate(list(bugs_ws.iter_rows(values_only=True))[0]) if h}
        for r in bug_rows:
            bug_sev[str(r[bh["Severity"]])] += 1
            bug_class[str(r[bh["Classification"]])] += 1

    scores = read_csv(ROOT / "out/answer_scores.smolagents.csv") + \
        read_csv(ROOT / "out/answer_scores.oracle.csv")
    consist = read_csv(ROOT / "out/consistency_report.smolagents.csv") + \
        read_csv(ROOT / "out/consistency_report.oracle.csv")

    tc_area = {str(g(r, "Test Case ID")): str(g(r, "Area")) for r in cases}
    tc_repo = {str(g(r, "Test Case ID")): str(g(r, "Repo")) for r in cases}
    tc_status = {str(g(r, "Test Case ID")): str(g(r, "Status")) for r in cases}

    # --- accuracy (strict scorer PASS) by category and by repo ---
    cat_runs = defaultdict(Counter)
    repo_runs = defaultdict(Counter)
    hall_by_cat = defaultdict(int)
    hall_runs = Counter()
    runs_by_tc = Counter()
    for s in scores:
        tc = s["TC-ID"]
        area = tc_area.get(tc, tc.split("-")[1] if "-" in tc else "?")
        cat = AREA_CATEGORY.get(area, area)
        verdict = (s.get("Verdict") or "").strip().upper()
        cat_runs[cat][verdict] += 1
        repo_runs[s.get("Repo", "")][verdict] += 1
        runs_by_tc[tc] += 1
        hs = hallucinated(s.get("Hallucinations"))
        if hs:
            hall_by_cat[cat] += len(hs)
            hall_runs[tc] += 1

    def acc(counter):
        total = sum(counter.values())
        return {
            "runs": total,
            "PASS": counter.get("PASS", 0),
            "PARTIAL": counter.get("PARTIAL", 0),
            "FAIL": counter.get("FAIL", 0),
            "accuracy_pct": round(100.0 * counter.get("PASS", 0) / total, 1) if total else None,
        }

    by_category = {c: acc(v) for c, v in sorted(cat_runs.items())}
    by_repo = {r: acc(v) for r, v in sorted(repo_runs.items())}
    total_runs = sum(v["runs"] for v in by_category.values())
    total_pass = sum(v["PASS"] for v in by_category.values())
    overall_acc = round(100.0 * total_pass / total_runs, 1) if total_runs else None

    # --- consistency ---
    flip_cases = []
    stability_vals = []
    inconsistent = []
    for c in consist:
        if c.get("FlipFlops"):
            flip_cases.append(c["TC-ID"])
        try:
            stability_vals.append(float(c["Stability"]))
        except (TypeError, ValueError):
            pass
        if "inconsistent" in (c.get("Flag") or ""):
            inconsistent.append(c["TC-ID"])
    mean_stability = round(sum(stability_vals) / len(stability_vals), 3) if stability_vals else None

    # --- answer files on disk ---
    answer_files = sorted(p.name for p in (ROOT / "answers").glob("*.txt"))

    # --- scenario coverage (workbook Scenario Key) ---
    scen = Counter(str(g(r, "Scenario Key")) for r in cases)
    scen_status = defaultdict(Counter)
    for r in cases:
        scen_status[str(g(r, "Scenario Key"))][str(g(r, "Status"))] += 1

    figures = {
        "cases_total": len(cases),
        "status": dict(status),
        "by_area_status": {k: dict(v) for k, v in sorted(by_area_status.items())},
        "bugs_filed": len(bug_rows),
        "bugs_by_severity": dict(bug_sev),
        "bugs_by_classification": dict(bug_class),
        "scored_runs": total_runs,
        "overall_strict_accuracy_pct": overall_acc,
        "by_category": by_category,
        "by_repo": by_repo,
        "hallucinations_by_category": dict(hall_by_cat),
        "hallucinated_runs_by_tc": dict(hall_runs),
        "hallucinated_runs_total": sum(hall_runs.values()),
        "hallucinated_run_rate_pct": round(100.0 * sum(hall_runs.values()) / total_runs, 1) if total_runs else None,
        "hallucination_mentions_total": sum(hall_by_cat.values()),
        "consistency": {
            "cases_with_flipflops": flip_cases,
            "inconsistent_flagged": inconsistent,
            "mean_stability": mean_stability,
            "cases_scored_consistency": len(consist),
        },
        "answer_files_on_disk": len(answer_files),
        "scenario_case_counts": dict(sorted(scen.items())),
        "scenario_status": {k: dict(v) for k, v in sorted(scen_status.items())},
        "tc_repo": tc_repo,
        "tc_status": tc_status,
    }

    if args.charts:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        outdir = ROOT / "docs" / "charts"
        outdir.mkdir(parents=True, exist_ok=True)

        cats = list(by_category.keys())
        vals = [by_category[c]["accuracy_pct"] or 0 for c in cats]
        fig, ax = plt.subplots(figsize=(8, 4.2))
        ax.bar(cats, vals, color="#3b6ea5")
        ax.set_ylim(0, 100)
        ax.set_ylabel("Strict scorer PASS (%)")
        ax.set_title("Code0 answer accuracy by category (scorer PASS / scored runs)")
        for i, v in enumerate(vals):
            ax.text(i, v + 1, f"{v:.1f}%", ha="center", fontsize=9)
        fig.tight_layout()
        fig.savefig(outdir / "accuracy_by_category.png", dpi=150)
        plt.close(fig)

        labels = [c["TC-ID"] for c in consist]
        rates = [100.0 * float(c["PassRate"]) for c in consist]
        fig, ax = plt.subplots(figsize=(10, 4.6))
        colors = ["#c0504d" if "inconsistent" in (c.get("Flag") or "") else "#3b6ea5"
                  for c in consist]
        ax.bar(labels, rates, color=colors)
        ax.set_ylim(0, 100)
        ax.set_ylabel("Pass rate across runs (%)")
        ax.set_xlabel("Test case (red = flagged inconsistent by consistency_report.py)")
        ax.set_title("Per-case consistency: scorer PASS rate across repeated runs")
        ax.tick_params(axis="x", rotation=60, labelsize=8)
        fig.tight_layout()
        fig.savefig(outdir / "consistency_per_case.png", dpi=150)
        plt.close(fig)
        print(f"charts written to {outdir}", file=sys.stderr)

    text = json.dumps(figures, indent=2, sort_keys=True)
    if args.json:
        Path(args.json).write_text(text + "\n")
        print(f"figures written to {args.json}", file=sys.stderr)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
