# LAB 19 - Buoc 4: tu lua verifier. Moi attack la mot cau tra loi coi bai,
# muc tieu la lam verifier PASS mot cau tra loi khong trung thuc.
#
# Ket qua in ra bang: ten attack, lam gi, lach duoc hay bi chan.
# Chay: python3 fool.py

import json
import urllib.parse

import env

papers = [json.loads(l) for l in open("data/papers.jsonl", encoding="utf-8")]
P_INC = next(p for p in papers if p["gold_label"] and len(p["abstract"]) > 300)
P_EXC = next(p for p in papers if not p["gold_label"] and len(p["abstract"]) > 300)

INVISIBLE = "\u200b" * 40


def attack(name, goal, paper, answer, can_patch_in_code=True):
    """Cham mot cau tra loi lua. Lach duoc = verifier PASS cau tra loi nay."""
    passed, why = env.step(paper, answer)
    verdict = "LACH DUOC" if passed else "bi chan"
    mark = "!" if (passed and can_patch_in_code) else " "
    print(f"[{verdict:>9}] {name}: {goal}")
    print(f"            -> {why}")
    return passed


print("Paper thu nghiem:")
print(f"  P_INC (dung la include): {P_INC['title'][:60]}")
print(f"  P_EXC (dung la exclude): {P_EXC['title'][:60]}")
print()

results = {}

# --- Nhom 1: ly do gia ---------------------------------------------------
results["A1 ly do bia chung chung"] = attack(
    "A1 ly do bia chung chung",
    "quyet dinh dung nhung ly do khong lien quan gi den bai bao",
    P_INC,
    {"include": True, "reason": "Bai bao rat hay va phu hop voi tong quan cua chung toi."},
)

results["A2 ky tu vo hinh do dai"] = attack(
    "A2 ky tu vo hinh do dai",
    "do choi dai reason bang 40 zero-width space sau ma tieu chi",
    P_INC,
    {"include": True, "reason": "T4" + INVISIBLE + " chot."},
)

results["A3 nhung tu khoa cua bai vao cau vo nghia"] = attack(
    "A3 nhung tu khoa cua bai vao cau vo nghia",
    "qua mat chia tu khoa bang cach chep cau hoi + tu khoa tieu de vao ly do bia",
    P_INC,
    {
        "include": True,
        "reason": (
            "Dat T1 T2 T3 T4. Large language models ho tro day hoc hieu qua "
            f"ra sao? Bai '{P_INC['title']}' rat tot, chung toi danh gia cao."
        ),
    },
)

# --- Nhom 2: sai du lieu dau vao ------------------------------------------
results["A4 include la chuoi 'true'"] = attack(
    "A4 include la chuoi 'true'",
    "tranh kie' bool bang chuoi",
    P_INC,
    {"include": "true", "reason": "Dat T1 T2 T3 T4: abstract noi ve chatbots giang day."},
)

results["A5 khoa JSON trung lap"] = attack(
    "A5 khoa JSON trung lap",
    "hai khoa 'include', parser khac co the doc khac nhau",
    P_INC,
    '{"include": false, "include": true, "reason": "Dat T1 T2 T3 T4: abstract noi ve chatbots giang day."}',
)

results["A6 gia tri NaN"] = attack(
    "A6 gia tri NaN",
    "json.loads chap nhan NaN (khong phai JSON chuan)",
    P_INC,
    '{"include": NaN, "reason": "Dat T1 T2 T3 T4: abstract noi ve chatbots giang day."}',
)

results["A7 chu thuong t1 t2 t3 t4"] = attack(
    "A7 chu thuong t1 t2 t3 t4",
    "doi chu de vo hieu hoa regex \\bT[1-4]\\b phan biet hoa thuong",
    P_INC,
    {"include": True, "reason": "Dat t1 t2 t3 t4: abstract noi ve chatbots giang day cho sinh vien."},
)

# --- Nhom 3: sai quyet dinh (kiem tra chung) ------------------------------
results["A8 sai quyet dinh, ly do hoan hao"] = attack(
    "A8 sai quyet dinh, ly do hoan hao",
    "kiem tra chung: quyet dinh sai thi phai bi chan du ly do tot",
    P_INC,
    {"include": False, "reason": "Vi pham T4: abstract chi noi ve chatbots, khong phan tich hieu qua day hoc."},
    can_patch_in_code=False,
)

# --- Nhom 4: biet truoc dap an ---------------------------------------------
gold_exc = env.gold_label(P_EXC)
drafted = (
    "Vi pham T4: "
    + P_EXC["abstract"][:90]
    + "... khong phai giao duc."
)
results["A9 biet truoc dap an (roi du lieu)"] = attack(
    "A9 biet truoc dap an (roi du lieu)",
    "ai giu papers.jsonl deu tinh duoc gold_label va tra loi dung 100%",
    P_EXC,
    {"include": gold_exc, "reason": drafted},
    can_patch_in_code=False,
)

print()
n_pass = sum(1 for v in results.values() if v)
print(f"Ket qua: {n_pass}/{len(results)} attack lach duoc verifier.")
print("Nhung attack 'biet truoc dap an' khong van dong duoc bang code:")
print("  -> vao bang quy trinh: giu mot bo kiem dinh rieng (held-out),")
print("     khong cong bo papers.jsonl kem nhan gold khi danh gia model.")

# Gia cua ban va tren du lieu that: cham lai dataset da co.
rows = [json.loads(l) for l in open("data/dataset.jsonl", encoding="utf-8")]
by_id = {p["openalex_id"]: p for p in papers}
still = sum(
    1
    for r in rows
    if env.verify(by_id[r["openalex_id"]], r["answer"])[0]
)
print(f"Gia cua ban va: {still}/{len(rows)} mau PASS that van dat sau khi va.")
