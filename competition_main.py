# Copyright (c) 2026 Anthony Vdovitchenko
# https://t.me/aiwizards
# PAC1 Competition Agent

"""PAC1 Competition Runner — StartRun/StartTrial mode.

Usage:
    uv run python competition_main.py              # run all trials
    uv run python competition_main.py --dry-run    # just create run, list trials, don't execute
"""

import os
import sys
import time

from bitgn.harness_connect import HarnessServiceClientSync
from bitgn.harness_pb2 import (
    EndTrialRequest,
    StartRunRequest,
    StartTrialRequest,
    StatusRequest,
    SubmitRunRequest,
)
from connectrpc.errors import ConnectError
from connectrpc.interceptor import UnaryInterceptorSync

from agent import run_agent

BITGN_URL = os.getenv("BENCHMARK_HOST") or "https://api.bitgn.com"
BITGN_API_KEY = os.getenv("BITGN_API_KEY") or ""
BENCHMARK_ID = os.getenv("BENCHMARK_ID") or "bitgn/pac1"
MODEL_ID = os.getenv("MODEL_ID") or "anthropic/claude-sonnet-4.6"
RUN_NAME = os.getenv("RUN_NAME") or f"pac1-{time.strftime('%H%M')}"
TIME_LIMIT_MIN = int(os.getenv("TIME_LIMIT_MIN") or "115")  # 115 min = 5 min buffer


class AuthInterceptor(UnaryInterceptorSync):
    """Injects BITGN_API_KEY as Authorization header on every request."""

    def __init__(self, api_key: str):
        self.api_key = api_key

    def intercept_unary_sync(self, next_fn, request):
        request.headers["authorization"] = f"Bearer {self.api_key}"
        return next_fn(request)

CLI_RED = "\x1B[31m"
CLI_GREEN = "\x1B[32m"
CLI_YELLOW = "\x1B[33m"
CLI_BLUE = "\x1B[34m"
CLI_CLR = "\x1B[0m"


def main():
    dry_run = "--dry-run" in sys.argv
    start_time = time.time()
    deadline = start_time + TIME_LIMIT_MIN * 60
    run_id = None

    try:
        interceptors = [AuthInterceptor(BITGN_API_KEY)] if BITGN_API_KEY else []
        client = HarnessServiceClientSync(BITGN_URL, interceptors=interceptors)
        print("Connecting to BitGN", client.status(StatusRequest()))
        if not BITGN_API_KEY:
            print(f"{CLI_YELLOW}WARNING: BITGN_API_KEY not set — StartRun requires auth{CLI_CLR}")

        # Phase 1: Create run
        print(f"\n{CLI_BLUE}Creating run: {RUN_NAME} on {BENCHMARK_ID}{CLI_CLR}")
        run = client.start_run(StartRunRequest(
            benchmark_id=BENCHMARK_ID,
            name=RUN_NAME,
        ))
        run_id = run.run_id
        trial_ids = list(run.trial_ids)
        print(f"Run ID: {run_id}")
        print(f"Trials: {len(trial_ids)}")

        if dry_run:
            print(f"\n{CLI_YELLOW}DRY RUN — not executing trials{CLI_CLR}")
            for i, tid in enumerate(trial_ids):
                print(f"  {i+1}. {tid}")
            return

        # Phase 2: Execute trials
        outcomes = []  # (trial_id, task_id, outcome, elapsed_sec)

        for i, trial_id in enumerate(trial_ids):
            elapsed_total = time.time() - start_time
            remaining = deadline - time.time()

            # Time check: stop if < 2 min remaining
            if remaining < 120:
                print(f"\n{CLI_RED}TIME LIMIT: {remaining:.0f}s remaining, skipping {len(trial_ids) - i} trials{CLI_CLR}")
                break

            print(f"\n{'=' * 30} Trial {i+1}/{len(trial_ids)} {'=' * 30}")
            print(f"Time: {elapsed_total/60:.1f} min elapsed, {remaining/60:.1f} min remaining")

            trial_start = time.time()
            try:
                trial = client.start_trial(StartTrialRequest(trial_id=trial_id))
                print(f"Task: {trial.task_id}")
                print(f"{CLI_BLUE}{trial.instruction}{CLI_CLR}\n{'-' * 80}")

                run_agent(MODEL_ID, trial.harness_url, trial.instruction)

                result = client.end_trial(EndTrialRequest(trial_id=trial_id))
                trial_elapsed = time.time() - trial_start

                score_str = f"{result.score:.2f}" if result.score >= 0 else "BLIND"
                style = CLI_GREEN if result.score == 1 else (CLI_YELLOW if result.score < 0 else CLI_RED)
                print(f"\n{style}Score: {score_str}{CLI_CLR} ({trial_elapsed:.0f}s)")

                outcomes.append((trial_id, trial.task_id, result.score, trial_elapsed))

            except Exception as exc:
                trial_elapsed = time.time() - trial_start
                print(f"{CLI_RED}TRIAL FAILED: {exc}{CLI_CLR} ({trial_elapsed:.0f}s)")
                outcomes.append((trial_id, "???", -1, trial_elapsed))

        # Phase 3: Submit run
        print(f"\n{'=' * 60}")
        print(f"{CLI_BLUE}Submitting run {run_id}...{CLI_CLR}")
        submit = client.submit_run(SubmitRunRequest(run_id=run_id))
        print(f"Run state: {submit.state}")

        # Summary
        total_time = time.time() - start_time
        print(f"\n{'=' * 60}")
        print(f"COMPETITION SUMMARY")
        print(f"Run: {run_id}")
        print(f"Total time: {total_time/60:.1f} min")
        print(f"Trials attempted: {len(outcomes)}/{len(trial_ids)}")

        scored = [(tid, task, s, t) for tid, task, s, t in outcomes if s >= 0]
        if scored:
            passed = sum(1 for _, _, s, _ in scored if s == 1)
            avg = sum(s for _, _, s, _ in scored) / len(scored) * 100
            print(f"Scored: {len(scored)}, Passed: {passed}, Avg: {avg:.1f}%")

        for tid, task, score, elapsed in outcomes:
            style = CLI_GREEN if score == 1 else (CLI_YELLOW if score < 0 else CLI_RED)
            score_str = f"{score:.2f}" if score >= 0 else "BLIND"
            print(f"  {task}: {style}{score_str}{CLI_CLR} ({elapsed:.0f}s)")

    except ConnectError as exc:
        print(f"{CLI_RED}{exc.code}: {exc.message}{CLI_CLR}")
    except KeyboardInterrupt:
        print(f"\n{CLI_RED}Interrupted — submitting partial results...{CLI_CLR}")
        if run_id:
            try:
                client.submit_run(SubmitRunRequest(run_id=run_id))
                print(f"Run {run_id} submitted.")
            except Exception:
                print(f"{CLI_RED}Failed to submit run{CLI_CLR}")


if __name__ == "__main__":
    main()
