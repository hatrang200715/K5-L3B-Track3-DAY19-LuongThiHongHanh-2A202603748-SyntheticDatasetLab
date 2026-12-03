# LAB 19 - Buoc 1: lay du lieu that tu OpenAlex cho task sang loc trong env.py.
#
# Truy van: bai bao co "large language models" + "education" trong tieu de /
# abstract, tu 2022, loai article, co abstract. Du lieu mien phi, khong can
# API key - nguoi khac tai lap lai duoc bang dung lenh nay.
#
# Chay: python3 fetch_data.py            # lay 500 bai (mac dinh)
#       python3 fetch_data.py --max 1000
#
# Ket qua: data/papers.jsonl - moi dong mot paper:
#   openalex_id, title, abstract, year, type, primary_topic,
#   gold_label (True = include), violated (danh sach tieu chi vi pham)

import argparse
import http.client
import json
import time
import urllib.parse
import urllib.request

import env

API = "https://api.openalex.org/works"
FILTER = (
    'title_and_abstract.search:"large language models" education,'
    "type:article,from_publication_date:2022-01-01,has_abstract:true"
)


def deinvert(abstract_inverted_index):
    """Ghep abstract dang inverted index cua OpenAlex thanh chuoi thuong."""
    if not abstract_inverted_index:
        return ""
    positions = {}
    for word, idxs in abstract_inverted_index.items():
        for i in idxs:
            positions[i] = word
    return " ".join(positions[i] for i in sorted(positions))


def fetch_page(page, per_page):
    """Lay mot trang ket qua. Dung page= thay vi cursor= vi OpenAlex
    chi yeu cau API key khi phan trang bang cursor qua trang dau."""
    params = urllib.parse.urlencode(
        {
            "filter": FILTER,
            "per-page": per_page,
            "page": page,
            "mailto": "student@example.edu",
        }
    )
    url = f"{API}?{params}"
    # OpenAlex doi khi tra loi tram (429/5xx) - thu lai voi backoff.
    last_error = None
    for attempt in range(5):
        try:
            with urllib.request.urlopen(url, timeout=60) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except (urllib.error.HTTPError, urllib.error.URLError,
                json.JSONDecodeError, http.client.IncompleteRead,
                ConnectionError, TimeoutError) as e:
            last_error = e
            code = getattr(e, "code", None)
            if code is not None and code not in (429, 500, 502, 503):
                raise
            name = f"HTTP {code}" if code else type(e).__name__
            wait = 2**attempt
            print(f"{name}, thu lai sau {wait}s (lan {attempt + 1}/5)")
            time.sleep(wait)
    raise last_error


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--max", type=int, default=500, help="so bai toi da")
    parser.add_argument("--per-page", type=int, default=100)
    args = parser.parse_args()

    page = 1
    papers = []
    while len(papers) < args.max:
        data = fetch_page(page, args.per_page)
        results = data.get("results", [])
        if not results:
            break
        for w in results:
            abstract = deinvert(w.get("abstract_inverted_index"))
            topic = ((w.get("primary_topic") or {}).get("display_name")) or ""
            paper = {
                "openalex_id": w.get("id"),
                "title": w.get("title") or "",
                "abstract": abstract,
                "year": w.get("publication_year"),
                "type": w.get("type"),
                "primary_topic": topic,
            }
            violated = env.violated_criteria(paper)
            paper["violated"] = violated
            paper["gold_label"] = len(violated) == 0
            papers.append(paper)
        page += 1
        time.sleep(0.2)  # lich su voi OpenAlex (10 request/giay)

    papers = papers[: args.max]
    out_path = "data/papers.jsonl"
    with open(out_path, "w", encoding="utf-8") as f:
        for p in papers:
            f.write(json.dumps(p, ensure_ascii=False) + "\n")

    # Thong ke de kiem tra: co ca PASS lan FAIL khong, lech o tieu chi nao.
    n = len(papers)
    n_include = sum(1 for p in papers if p["gold_label"])
    by_criterion = {}
    for p in papers:
        for c in p["violated"]:
            by_criterion[c] = by_criterion.get(c, 0) + 1
    print(f"Da ghi {n} bai vao {out_path}")
    print(f"include: {n_include} | exclude: {n - n_include}")
    print("So bai vi pham tung tieu chi:", json.dumps(by_criterion, sort_keys=True))


if __name__ == "__main__":
    main()
