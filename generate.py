# LAB 19 - Buoc 2: sinh dataset bang model chay Ollama, cham bang env.step.
#
# Moi paper trong data/papers.jsonl duoc gui cho model K lan (temperature cao
# de cac lan khac nhau). Moi cau tra loi duoc verifier cham:
#   PASS -> data/dataset.jsonl
#   FAIL -> data/rejected.jsonl (kem ly do cua verifier)
# Goi y cho nguoi kiem tra lai: cau lenh chay va hai lenh dem o cuoi file.
#
# Chay:  python3 generate.py                     # 100 paper, 1 lan/paper
#        python3 generate.py --k 3               # 3 lan moi paper
#        python3 generate.py --limit 30 --k 2    # chay nhanh thu nghiem
#        python3 generate.py --model llama3.2    # doi model khac
#
# Dem lai so lieu:
#   wc -l data/dataset.jsonl data/rejected.jsonl

import argparse
import json
import re
import time
import urllib.error
import urllib.request

import env

OLLAMA = "http://localhost:11434"
OUT_DATASET = "data/dataset.jsonl"
OUT_REJECTED = "data/rejected.jsonl"


def check_server():
    """Bao loi de hieu neu Ollama chua bat hoac thieu model."""
    try:
        with urllib.request.urlopen(f"{OLLAMA}/api/tags", timeout=5) as r:
            models = [m["name"] for m in json.loads(r.read()).get("models", [])]
    except (urllib.error.URLError, TimeoutError):
        raise SystemExit(
            "Khong ket noi duoc Ollama tai " + OLLAMA
            + ". Chay 'ollama serve' (hoac mo app Ollama) roi thu lai."
        )
    return models


def ask_model(model, prompt, temperature):
    """Gui prompt cho Ollama, tra ve chuoi tra loi."""
    body = json.dumps(
        {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "stream": False,
            "options": {"temperature": temperature},
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        f"{OLLAMA}/api/chat",
        data=body,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.loads(r.read())["message"]["content"]


def extract_json(text):
    """Tach phan JSON khoi cau tra loi cua model (bo ``` va giai thich du)."""
    text = re.sub("<think.*?" + "</think>", "", text, flags=re.S)
    text = re.sub(r"```(?:json)?|```", "", text).strip()
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1 or end <= start:
        return text
    return text[start : end + 1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="qwen2.5:7b")
    parser.add_argument("--limit", type=int, default=100, help="so paper toi da")
    parser.add_argument("--k", type=int, default=1, help="so lan chay moi paper")
    parser.add_argument("--temperature", type=float, default=0.7)
    parser.add_argument("--skip", type=int, default=0, help="bo qua N paper dau")
    args = parser.parse_args()

    models = check_server()
    if not any(m == args.model or m.split(":")[0] == args.model for m in models):
        raise SystemExit(
            f"Model '{args.model}' chua co tren may. Model dang co: {models}. "
            f"Tai bang: ollama pull {args.model}"
        )

    with open("data/papers.jsonl", encoding="utf-8") as f:
        papers = [json.loads(l) for l in f][args.skip : args.skip + args.limit]

    n_run = n_pass = n_fail = n_error = 0
    fail_reasons = {}
    t0 = time.time()
    with open(OUT_DATASET, "w", encoding="utf-8") as f_ds, open(
        OUT_REJECTED, "w", encoding="utf-8"
    ) as f_rj:
        for i, paper in enumerate(papers, 1):
            prompt = env.reset(paper)
            for run in range(1, args.k + 1):
                n_run += 1
                try:
                    raw = ask_model(args.model, prompt, args.temperature)
                except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
                    n_error += 1
                    print(f"[{i}/{len(papers)}] loi ket noi Ollama: {e}")
                    continue
                answer_text = extract_json(raw)
                passed, why = env.step(paper, answer_text)
                record = {
                    "openalex_id": paper["openalex_id"],
                    "run": run,
                    "model": args.model,
                    "answer": answer_text,
                    "title": paper["title"],
                    "gold_label": paper["gold_label"],
                    "violated": paper["violated"],
                    "verifier_reason": why,
                }
                if passed:
                    n_pass += 1
                    f_ds.write(json.dumps(record, ensure_ascii=False) + "\n")
                else:
                    n_fail += 1
                    key = why.split(":")[0][:40]
                    fail_reasons[key] = fail_reasons.get(key, 0) + 1
                    f_rj.write(json.dumps(record, ensure_ascii=False) + "\n")
            if i % 10 == 0 or i == len(papers):
                rate = n_pass / max(n_run - n_error, 1) * 100
                print(
                    f"[{i}/{len(papers)}] run={n_run} pass={n_pass} "
                    f"fail={n_fail} error={n_error} ({rate:.0f}% pass, "
                    f"{time.time() - t0:.0f}s)"
                )

    print(f"\nXong trong {time.time() - t0:.0f}s")
    print(f"Tong luot chay: {n_run} | PASS: {n_pass} | FAIL: {n_fail} | Loi: {n_error}")
    print(f"Ti le pass: {n_pass / max(n_run - n_error, 1) * 100:.1f}%")
    print("Ly do FAIL (nhom):", json.dumps(fail_reasons, ensure_ascii=False))


if __name__ == "__main__":
    main()
