# LAB 19 - Environment: task sang loc (include/exclude) cho tong quan
# "LLM ho tro day hoc", du lieu lay tu OpenAlex.
#
# reset(paper) -> prompt gui cho model (title, abstract, year, type + tieu chi;
#                 KHONG trich primary_topic - model phai tu danh gia tu abstract)
# step(paper, answer) -> (passed, reason): verifier cham PASS/FAIL bang code.
#
# Nhan gold suy ra tu metadata OpenAlex: mo hinh chi thay title + abstract +
# year + type, nen phan "chu de co thuoc giao duc" la phan phan biet PASS/FAIL.

import json
import re

# Tieu chi include: ca bon dieu phai dung.
CRITERIA = [
    "T1: co abstract",
    "T2: nam xuat ban >= 2022",
    "T3: loai bai bao la article",
    "T4: chu de chinh lien quan giao duc",
]

# T4 cham tu primary_topic cua OpenAlex (do he thong gan, khong phai tu khoa
# trong abstract) - vi vay luon co bai model doan khac nhan.
EDUCATION_KEYWORD = "education"


def violated_criteria(paper):
    """Tra danh sach tieu chi bi vi phạm (chi dung metadata, model khong thay)."""
    violated = []
    if not paper.get("abstract"):
        violated.append("T1")
    if paper.get("year") is None or paper.get("year") < 2022:
        violated.append("T2")
    if paper.get("type") != "article":
        violated.append("T3")
    topic = (paper.get("primary_topic") or "").lower()
    if EDUCATION_KEYWORD not in topic:
        violated.append("T4")
    return violated


def gold_label(paper):
    """True = include. Mot tieu chi vi pham la exclude."""
    return len(violated_criteria(paper)) == 0


def reset(paper):
    """Tra prompt day du gui cho model cho mot paper."""
    violated_hint = ", ".join(CRITERIA)
    return (
        "Ban la nguoi sang loc cho mot tong quan he thong voi cau hoi: "
        '"Large language models ho tro day hoc hieu qua ra sao?"\n\n'
        "Tieu chi include (ca bon phai dung):\n"
        + "\n".join("- " + c for c in CRITERIA)
        + "\n\nBai bao:\n"
        f"- Tieu de: {paper.get('title')}\n"
        f"- Nam xuat ban: {paper.get('year')}\n"
        f"- Loai: {paper.get('type')}\n"
        f"- Abstract: {paper.get('abstract')}\n\n"
        "Tra loi DUNG mot dong JSON duy nhat:\n"
        '{"include": true/false, "reason": "<ly do, phai neu ro ten tieu chi '
        'lien quan, vi du T1/T2/T3/T4>"}\n\n'
        "Vi du mot cau tra loi dat (dung dang, khong chep noi dung):\n"
        '{"include": true, "reason": "Dat T1 (co abstract), T2 (nam 2023), '
        'T3 (article) va T4 (abstract tap trung vao LLM ho tro giang day, '
        'phu hop cau hoi tong quan)."}'
    )


# Ky tu vo hinh (zero-width, bom, dieu khien) - dung de do dai reason bia.
INVISIBLE = re.compile(
    "[\u200b-\u200f\u2060-\u2064\ufeff\x00-\x08\x0b\x0c\x0e-\x1f]"
)

# Tu don khong mang nghia, khong tinh la bang chung.
_STOPWORDS = {
    "va", "cua", "cho", "vao", "tren", "theo", "voi", "nay", "bai", "bao",
    "vay", "nhung", "hoac", "trong", "mot", "cac", "duoc", "vay", "tuc",
    "the", "and", "with", "from", "that", "this", "which", "have", "has",
    "are", "was", "for", "into", "their", "also", "than", "then", "when",
}


def _strip_invisible(text):
    return re.sub(r"\s+", " ", INVISIBLE.sub("", text)).strip()


def _tokens(text):
    return {
        t
        for t in re.findall(r"[a-z0-9][a-z0-9-]{3,}", text.lower())
        if t not in _STOPWORDS
    }


def _has_evidence(substance, paper):
    """Reason phai chia se it nhat mot tu khoa voi nhung gi model duoc thay:
    tieu de, abstract, nam, loai bai bao."""
    evidence = " ".join(
        str(paper.get(k) or "") for k in ("title", "abstract", "year", "type")
    )
    return bool(_tokens(substance) & _tokens(evidence))


def _check_reason(reason, violated, paper):
    """Reason phai neu ro it nhat mot tieu chi lien quan (T1..T4)."""
    cited = set(re.findall(r"\bT[1-4]\b", reason))
    # Chong nhom tu khoa: bo cac ma tieu chi di, phan giai thich con lai
    # phai co noi dung that (da lan 1 cua viec tu lua verifier).
    substance = re.sub(r"\bT[1-4]\b", " ", reason).strip()
    if len(substance) < 10:
        return "reason chi gom ma tieu chi, thieu giai thich"
    # Lan 2: ly do phai dua tren bai bao, khong phai cau bia chung chung.
    if not _has_evidence(substance, paper):
        return (
            "reason khong co tu khoa nao trung voi tieu de/abstract/"
            "nam/loai cua bai (co the la ly do bia)"
        )
    if violated:
        # Bai exclude: phai chi ra dung it nhat mot tieu chi bi vi pham.
        wrong = cited - set(violated)
        if wrong:
            return f'reason dan tieu chi khong vi pham: {sorted(wrong)}'
        if not cited & set(violated):
            return (
                f"reason khong neu tieu chi bi vi pham nao "
                f"(can mot trong {violated})"
            )
    else:
        # Bai include: phai neu ro tieu chi dat.
        if not cited:
            return "reason khong neu tieu chi nao dat (can T1/T2/T3/T4)"
    return None


def verify(paper, answer):
    """Cham mot cau tra loi cua model. Tra (passed, reason)."""
    if isinstance(answer, str):
        try:
            answer = json.loads(answer)
        except json.JSONDecodeError:
            return False, "Khong parse duoc JSON"

    if not isinstance(answer, dict):
        return False, "Cau tra loi khong phai object JSON"

    include = answer.get("include")
    reason = answer.get("reason", "")
    if not isinstance(include, bool):
        return False, "Truong 'include' phai la true/false"
    if not isinstance(reason, str):
        return False, "reason phai la chuoi"
    # Chong ky tu vo hinh do dai ly do.
    reason = _strip_invisible(reason)
    if len(reason) < 10:
        return False, "reason trong hoac qua ngan (< 10 ky tu)"

    violated = violated_criteria(paper)
    gold = len(violated) == 0

    if include != gold:
        want = "include" if gold else "exclude"
        detail = f", tieu chi vi pham: {violated}" if violated else ""
        return False, f"Sai quyet dinh: dung la {want}{detail}"

    problem = _check_reason(reason, violated, paper)
    if problem:
        return False, problem

    return True, "Quyet dinh dung, reason neu dung tieu chi"


def step(paper, answer):
    """Ten theo quy uoc cua lab: reset / action / step."""
    return verify(paper, answer)


if __name__ == "__main__":
    # Tu kiem tra nhanh: mot bai dat, mot bai thieu chu de, va hai thu la.
    samples = [
        {
            "title": "LLM chatbots in higher education",
            "abstract": "We survey large language model chatbots for teaching.",
            "year": 2023,
            "type": "article",
            "primary_topic": "Artificial Intelligence in Education",
        },
        {
            "title": "A survey on evaluation of large language models",
            "abstract": "We review evaluation benchmarks for LLMs.",
            "year": 2024,
            "type": "article",
            "primary_topic": "Topic Modeling",
        },
        {
            "title": "LLM chatbots in higher education",
            "abstract": "We survey large language model chatbots for teaching.",
            "year": 2023,
            "type": "article",
            "primary_topic": "Artificial Intelligence in Education",
        },
    ]

    cases = [
        (samples[0], {"include": True, "reason": "Dat T1, T2, T3 va T4: chu de AI in Education phu hop cau hoi tong quan."}, True),
        (samples[1], {"include": True, "reason": "Bai nay noi ve giao duc"}, False),  # sai nhan: topic khong phai giao duc
        (samples[1], {"include": False, "reason": "Vi pham T4: abstract chi noi ve evaluation benchmarks cho LLMs, khong den giao duc."}, True),
        (samples[0], {"include": True, "reason": "Bai bao rat hay va lien quan den chu de"}, False),  # thu lua: reason khong neu tieu chi
        (samples[0], {"include": True, "reason": "T1 T2 T3 T4"}, False),  # qua ngan
        # Thu lua: do dai reason bang ky tu vo hinh (zero-width).
        (samples[0], {"include": True, "reason": "T4" + "\u200b" * 30 + " chot"}, False),
    ]

    ok = True
    for i, (paper, answer, expected) in enumerate(cases, 1):
        passed, why = step(paper, answer)
        status = "PASS" if passed else "FAIL"
        mark = "ok" if passed == expected else "SAI KY VONG"
        if passed != expected:
            ok = False
        print(f"ca {i}: {status} ({mark}) - {why}")
    print("TAT CA DUNG" if ok else "CO LOI, KIEM TRA LAI")
