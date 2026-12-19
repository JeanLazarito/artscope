# ArtScope Selenium Tests

Browser tests for ArtScope, the Streamlit museum collection explorer, using Python, Selenium WebDriver and Pytest. The structure follows the SauceDemo project: page objects hold locators and browser actions, tests hold scenarios and assertions, and `conftest.py` provides fixtures and reporting.

## Project structure

```text
settings/               URLs, mood names, feedback options, timing settings
pages/                  Page objects for each ArtScope page
pages/components/       Sidebar navigation
tests/                  One module per page, plus navigation and the Calm Gallery
utilities/              Parsing helpers and screenshot filenames
reports/                Generated HTML reports and the Streamlit log
screenshots/            Failure screenshots
conftest.py             Browser fixtures, Streamlit server startup, reporting hooks
pytest.ini              Default Pytest and coverage options
requirements.txt        Python dependencies
stress_mood.py          Concurrent-session stress test for Mood Discovery (run separately, not a pytest module)
```

## Test coverage by module

| Module                 | Area                                                       | Cases |
|------------------------|------------------------------------------------------------|------:|
| `test_navigation.py`   | Sidebar, page routing, direct URLs                         |     7 |
| `test_home.py`         | Home headings, archive count, featured strip               |     3 |
| `test_similar.py`      | Similar Artworks, match scores, search, Surprise me        |     7 |
| `test_mood.py`         | Mood cards, discovery, reasons, sorting, view state        |    20 |
| `test_calm_gallery.py` | Gallery navigation, similarity hidden, details, disclaimer |     9 |
| `test_feedback.py`     | Feedback question, save rules, CSV output                  |     5 |
| `test_dna.py`          | Artwork characteristics, search, neighbours                |     5 |
| `test_insights.py`     | Metrics, mood coverage, evaluation and feedback sections   |     4 |
| `test_app.py`          | Engine tests with Streamlit's AppTest, no browser          |    29 |

## Setup

Put this project next to the ArtScope project, or point to it with `ARTSCOPE_DIR`. ArtScope must have a built model (`models/artscope.joblib`), so run its `prepare.py`, `fetch_images.py` and `build.py` first.

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Install Chrome. Selenium Manager finds or downloads a matching driver.

## Running

The tests start ArtScope automatically with `streamlit run app.py` on port 8501, and stop it when the run finishes. If a server is already running, the tests use it.

```powershell
pytest
pytest tests/test_mood.py
pytest tests/test_calm_gallery.py::test_TC_GAL_002_next_and_previous_move_through_the_gallery
pytest tests/test_feedback.py --slow 0.5
pytest --headless
pytest --browser firefox
pytest --no-app-server            # use a server you started yourself
```

### Mood Discovery stress run

`stress_mood.py` opens independent Chrome sessions, selects Calm, and discovers art at the same time. It is a standalone script, so its runs are not part of the pytest count of 89 cases. It runs 1, 5, then 10 sessions by default. A run passes when every session shows "Your Art Discovery" within 30 seconds, no session reports an error alert, and the successful sessions' p95 completion time is at most 10 seconds. The command exits nonzero if any user-count run fails.

Start ArtScope once in another terminal, then run the stress script from this folder:

```powershell
cd ..\artscope
streamlit run app.py --server.headless true
```

```powershell
cd ..\artscope_selenium
$env:ARTSCOPE_URL = "http://localhost:8501"   # only if the server is not on the default address
python stress_mood.py
python stress_mood.py --users 1 5             # optional: smaller or targeted load
```

Each session creates and closes its own headless Chrome browser. The test does not use the Calm Gallery feedback controls. Record the computer's CPU, memory, and operating system alongside the printed results; browser load depends on the machine, and 10 simultaneous browsers can use substantial memory. Check `reports/streamlit.log` for server errors if that log is available in your setup.

Two tests run in parallel by default (`-n 2`). A test that fails with a timeout, stale element or intercepted click is rerun once. Assertion failures are not rerun.

The browser runs headless on every run because `pytest.ini` includes `--headless` in its default options. To watch it, remove `--headless` from `addopts` in `pytest.ini`, or override one run with `pytest -o addopts=""` and add back the options you need.

Environment variables:

| Variable        | Default                 | Purpose                                   |
|-----------------|-------------------------|-------------------------------------------|
| `ARTSCOPE_DIR`  | `../artscope`           | Folder containing ArtScope's `app.py`     |
| `ARTSCOPE_PORT` | `8501`                  | Port used when the tests start the server |
| `ARTSCOPE_URL`  | `http://localhost:8501` | Address the tests open                    |

## Design notes

- **Streamlit reruns.** Every click or Enter triggers a full script rerun. `BasePage.wait_for_rerun()` waits for Streamlit's status indicator to appear and disappear, so assertions run against settled pages.
- **Text inputs commit on Enter.** `type_into()` sends Enter so the search takes effect.
- **Feedback writes to disk.** The `feedback_file` fixture backs up `outputs/feedback.csv` and restores it after each test, so the suite leaves the data as it found it. The `feedback` tests share that file, so they are grouped with `xdist_group` and run on one worker, even with `-n`.
- **Dataframe text.** Streamlit draws `st.dataframe` cells outside the page text, so Selenium cannot read the mood names in Mood coverage. `test_TC_INS_002` checks the section and table. `tests/test_app.py` checks every mood's coverage without a browser.
- **Timeouts.** Waits are set in `settings/config.py` (`WAIT_TIMEOUT` 30 seconds, `RERUN_TIMEOUT` 60). Slower machines can need longer waits, so raise these before changing the tests.
- **Data-independent checks.** Tests don't depend on particular artworks. They check structure (five moods, eight matches by default, one artwork in the gallery), properties (scores in range and sorted, reasons mention the mood), and behavior (Next moves forward, saved feedback is written).
- **Disclaimer.** A test confirms the Calm Gallery disclaimer appears, so it can't be removed by accident.

## Selectors

ArtScope's own elements use stable class names where the app provides them: `as-*` from `ui.py` for the photo strips and mood cards, and `st-key-similar_card_*` for the Similar Artworks cards. Streamlit elements are found by their `data-testid` attributes, button text, radio group labels (`aria-label`), headings (`h1`, `h3`) and input placeholders. On Similar Artworks, the selected title is the page's `h1`, and match scores are captions reading "% match". If a Streamlit upgrade or a view change breaks these, the failing page object shows which selector to update.

## Reports

Each run writes a timestamped HTML report to `reports/` with embedded failure screenshots, and a coverage report to `reports/coverage/`. The coverage report lists which statements in `pages/` and `tests/` ran and which were missed. It shows what ran, not whether the assertions were meaningful. It is generated by `pytest` and is not included in this project.

## Latest run

A snapshot of one pytest run, not current status. Windows 11, Python 3.15.2, Chrome, `-n 2`. The run took 4 minutes 17 seconds. Its report is `reports/all_2026-12-19_22-09-19.html` on the machine that ran it. This snapshot does not include a `stress_mood.py` run; those results are in QA_Stress_Test_Report.docx.

| Outcome                   |               Count |
|---------------------------|--------------------:|
| Passed                    |                  88 |
| Failed                    |                   0 |
| Expected failures (XFAIL) |                   0 |
| Unexpected passes (XPASS) |                   0 |
| Skipped or errors         | 1 skipped, 0 errors |
| Reruns                    |                   0 |
| Total cases               |                  89 |

Pass rate: 98.9 percent (88 of 89). Skipped cases are counted as not passed.

The 89 cases are 29 engine tests in `tests/test_app.py`, which run without a browser, and 60 browser tests. The one skip is `test_TC_SIM_006_search_by_artist_narrows_the_pick_list`. The default artwork on Similar Artworks has no named artist, so the test skips itself and does not check the search. The test needs to choose an artwork with a named artist first. The coverage report for this run is not included.