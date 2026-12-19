"""Run concurrent Selenium sessions against an already running ArtScope server.

Usage: python stress_mood.py [--users 1 5 10]
Set ARTSCOPE_URL to target a server other than http://localhost:8501.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import os
import time

from selenium import webdriver
from selenium.common.exceptions import WebDriverException
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


APP_URL = os.environ.get("ARTSCOPE_URL", "http://localhost:8501").rstrip("/")
RESULT_TIMEOUT = 30
P95_THRESHOLD = 10


def one_user(_session_id: int) -> tuple[float | None, bool, str | None]:
    """Open Mood Discovery, choose Calm, discover, and report elapsed time."""
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--window-size=1920,1080")
    options.add_argument("--disable-dev-shm-usage")
    driver = None
    start = time.perf_counter()
    step = "starting Chrome"
    try:
        driver = webdriver.Chrome(options=options)
        driver.get(f"{APP_URL}/mood")
        wait = WebDriverWait(driver, RESULT_TIMEOUT)

        step = "waiting for the Calm card"
        calm_button_locator = (
            "//h3[normalize-space()='Calm']/ancestor::div[.//button[normalize-space()='Choose']]"
            "[1]//button[normalize-space()='Choose']"
        )
        step = "choosing Calm"
        wait.until(EC.element_to_be_clickable(("xpath", calm_button_locator))).click()
        step = "waiting for Discover button"
        wait.until(EC.element_to_be_clickable(
            ("xpath", "//button[normalize-space()='Discover My Artworks']")
        )).click()

        step = "waiting for discovery results"
        wait.until(EC.visibility_of_element_located(
            ("xpath", "//*[self::h1 or self::h2 or self::h3][normalize-space()='Your Art Discovery']")
        ))
        elapsed = time.perf_counter() - start
        if driver.find_elements("css selector", '[data-testid="stAlert"]'):
            return elapsed, False, "error alert appeared"
        return elapsed, True, None
    except Exception as exc:  # report a failed browser session, then continue the load run
        elapsed = time.perf_counter() - start
        reason = f"{step}: {type(exc).__name__}"
        return elapsed, False, reason
    finally:
        if driver is not None:
            driver.quit()


def percentile_95(values: list[float]) -> float | None:
    """Nearest-rank p95, matching the pass threshold's percentile definition."""
    if not values:
        return None
    ordered = sorted(values)
    rank = max(1, int(0.95 * len(ordered) + 0.999999))
    return ordered[rank - 1]


def run(users: int) -> bool:
    with cf.ThreadPoolExecutor(max_workers=users) as executor:
        results = list(executor.map(one_user, range(users)))

    successful = [elapsed for elapsed, ok, _ in results if ok and elapsed is not None]
    failed = users - len(successful)
    p95 = percentile_95(successful)
    passed = failed == 0 and p95 is not None and p95 <= P95_THRESHOLD
    p95_text = f"{p95:.2f}s" if p95 is not None else "N/A"
    print(f"{users:>2} users | {len(successful):>2} OK | {failed:>2} failed | "
          f"p95 {p95_text:>6} | {'PASS' if passed else 'FAIL'}")
    for index, (elapsed, ok, reason) in enumerate(results, start=1):
        if not ok:
            duration = f" after {elapsed:.2f}s" if elapsed is not None else ""
            print(f"   session {index}{duration}: {reason or 'no result'}")
    return passed


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--users", nargs="+", type=int, default=[1, 5, 10],
                        help="concurrent sessions per run (default: 1 5 10)")
    args = parser.parse_args()
    if any(users < 1 for users in args.users):
        parser.error("user counts must be positive")

    print(f"ArtScope: {APP_URL}")
    print("Users | OK | Failed | p95 time | Pass?")
    print("------|----|--------|----------|------")
    all_passed = all(run(users) for users in args.users)
    return 0 if all_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
