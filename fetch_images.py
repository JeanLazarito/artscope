"""Step 2: fetch image URLs from the Met API for candidate objects (resumable, polite)."""
import json, time
import pandas as pd
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed
from tqdm import tqdm
from config import *

WORKERS, DELAY = 6, 0.15        # about 40 requests/s max, under the documented 80/s limit


def fetch(session, oid):
    for attempt in range(5):
        try:
            r = session.get(API_URL.format(oid), timeout=20)
            if r.status_code == 200:
                j = r.json()
                return {"object_id": oid, "image": j.get("primaryImageSmall", ""),
                        "image_large": j.get("primaryImage", "")}
            if r.status_code == 404:
                return {"object_id": oid, "image": "", "image_large": ""}
        except (requests.RequestException, ValueError):
            pass
        time.sleep(2 ** attempt)          # back off on 403/429/5xx/network errors
    return None                            # retried automatically on the next run


def worker(session, oid):
    out = fetch(session, oid)
    time.sleep(DELAY)
    return out


if __name__ == "__main__":
    ids = pd.read_csv(CANDIDATES, usecols=["object_id"])["object_id"].tolist()
    done = set()
    if IMAGES.exists():
        with open(IMAGES) as f:
            done = {json.loads(line)["object_id"] for line in f if line.strip()}
    todo = [i for i in ids if i not in done]
    print(f"{len(done):,} cached, {len(todo):,} to fetch")
    session = requests.Session()
    session.headers["User-Agent"] = "ArtScope-class-project"
    with open(IMAGES, "a") as out, ThreadPoolExecutor(WORKERS) as ex:
        futures = [ex.submit(worker, session, i) for i in todo]
        for fut in tqdm(as_completed(futures), total=len(futures)):
            res = fut.result()
            if res:
                out.write(json.dumps(res) + "\n")
                out.flush()
    print("Done. Re-run if any requests failed; cached items are skipped.")
