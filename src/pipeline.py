import logging
import sys
import time

import pytest

import build_marts
import build_staging
import load_raw

log = logging.getLogger("pipeline")

STEPS = [
    ("load raw", load_raw.main),
    ("build staging", build_staging.main),
    ("build marts", build_marts.main),
]


def run_tests():
    """Run the data tests; raise if any fails."""
    exit_code = pytest.main(["-q", "tests"])
    if exit_code != 0:
        raise RuntimeError(f"data tests failed (pytest exit code {exit_code})")


def main():
    start = time.perf_counter()
    for name, step in STEPS + [("data tests", run_tests)]:
        log.info("=== %s ===", name)
        step()
    log.info("Pipeline succeeded in %.1fs", time.perf_counter() - start)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        log.exception("Pipeline failed")
        sys.exit(1)