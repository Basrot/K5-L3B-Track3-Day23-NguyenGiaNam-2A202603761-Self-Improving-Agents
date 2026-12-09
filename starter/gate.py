# Cho sẵn: TraceRow.from_dict (harness/contracts.py) kiểm schema, kiểu và token
# của một dòng trace. paired_bootstrap_ci (harness/stats.py) cố định cách lấy mẫu.
from harness.contracts import TraceRow
from harness.stats import paired_bootstrap_ci


class EvidenceError(ValueError):
    pass


def check_integrity(base: list[dict], cand: list[dict], lock: dict) -> None:
    """Nhận hai trace val và khóa tương ứng, trả None khi bằng chứng hợp lệ.

    lock có tasks (map task_id sang sha256, protected, family), lock_hash,
    base_hash, cand_hash, evaluator_hash, budget_hash. Mọi vi phạm sau, và mọi
    dòng làm TraceRow.from_dict ném lỗi, đều gây EvidenceError:

    1. Mỗi nhánh có đúng tập task_id của lock, không thiếu, trùng hoặc thừa.
    2. split là "val", version là "v0" ở base và "v1" ở cand.
    3. config_hash bằng base_hash hoặc cand_hash theo nhánh; task_hash, family,
       protected khớp mục tác vụ; evaluator_hash, budget_hash, lock_hash khớp.
    4. usage.call_ids là list gồm 1 đến 3 phần tử khác nhau.
    5. Cả hai nhánh cùng một bộ (mode, model, seed, run_id).
    6. pair_order: sắp task_id, cặp thứ i (từ 0) dùng hai số 2i và 2i+1. i chẵn
       thì v0 nhận 2i, i lẻ thì v1 nhận 2i. Ví dụ task a: v0=0, v1=1; task b:
       v1=2, v0=3.

    Ví dụ 39 trong 40 task_id là lỗi, CLI ghi ERROR và thoát 2.

    Xem docs/GUIDE.md § CP4, docs/CONTRACTS.md § Bằng chứng gate.
    """
    try:
        tasks = lock["tasks"]
        expected = set(tasks)
        conditions = set()
        for rows, version, config_key, branch in ((base, "v0", "base_hash", 0), (cand, "v1", "cand_hash", 1)):
            ids = [row["task_id"] for row in rows]
            if len(ids) != len(set(ids)) or set(ids) != expected:
                raise EvidenceError("Tập task_id thiếu, thừa hoặc trùng")
            mapping = {row["task_id"]: row for row in rows}
            for i, task_id in enumerate(sorted(expected)):
                row, task = mapping[task_id], tasks[task_id]
                TraceRow.from_dict(row)
                checks = {"split": "val", "version": version, "config_hash": lock[config_key],
                          "task_hash": task["sha256"], "family": task["family"], "protected": task["protected"],
                          "evaluator_hash": lock["evaluator_hash"], "budget_hash": lock["budget_hash"], "lock_hash": lock["lock_hash"],
                          "pair_order": 2 * i + (branch if i % 2 == 0 else 1 - branch)}
                if any(row.get(key) != value for key, value in checks.items()):
                    raise EvidenceError("Metadata hoặc thứ tự cặp khác khóa")
                calls = row["usage"]["call_ids"]
                if not isinstance(calls, list) or not 1 <= len(calls) <= 3 or any(not isinstance(call, str) or not call.strip() for call in calls) or len(set(calls)) != len(calls):
                    raise EvidenceError("usage.call_ids không hợp lệ")
                if any(not isinstance(row[key], str) or not row[key].strip() for key in ("run_id", "model")):
                    raise EvidenceError("Định danh lượt đo hoặc model không hợp lệ")
                conditions.add(tuple(row[key] for key in ("mode", "model", "seed", "run_id")))
        if len(conditions) != 1:
            raise EvidenceError("Điều kiện đo không đồng nhất")
    except EvidenceError:
        raise
    except (ValueError, TypeError, KeyError, AttributeError) as exc:
        raise EvidenceError("Schema bằng chứng không hợp lệ: " + str(exc)) from exc


def paired_table(base, cand, protected: set[str]) -> dict:
    """Nhận hai trace đã kiểm và tập ID protected, trả bảng kết quả ghép cặp.

    Khóa kết quả gồm n11, b, c, n00, c_protected và flips. Ghép theo task_id
    dù thứ tự list khác nhau. Không có cặp đổi kết quả thì flips rỗng.
    Ví dụ 2 cặp từ trượt thành đạt và 1 cặp protected từ đạt thành trượt
    cho b=2, c=1, c_protected=1. Bằng chứng lỗi thuộc check_integrity.

    Xem docs/STATS.md § Bảng ghép cặp.
    """
    other = {row["task_id"]: row for row in cand}
    result = {"n11": 0, "b": 0, "c": 0, "n00": 0, "c_protected": 0, "flips": []}
    for row in sorted(base, key=lambda item: item["task_id"]):
        newer = other[row["task_id"]]
        key = "n11" if row["passed"] and newer["passed"] else "c" if row["passed"] else "b" if newer["passed"] else "n00"
        result[key] += 1
        if key in ("b", "c"):
            important = row["task_id"] in protected
            result["flips"].append({"task_id": row["task_id"], "family": row["family"], "direction": key, "protected": important})
            result["c_protected"] += int(key == "c" and important)
    return result


def mcnemar_exact(b: int, c: int) -> float:
    """Nhận số nguyên không âm b, c và trả xác suất McNemar exact hai phía.

    Giá trị nằm trong [0, 1]. Không có cặp bất đồng thì p=1. Đầu vào ngoài
    miền gây ValueError. Ví dụ b=10, c=4 cho p xấp xỉ 0,1796.

    Xem docs/STATS.md § McNemar exact.
    """
    from math import comb
    if any(type(value) is not int or value < 0 for value in (b, c)):
        raise ValueError("b và c phải là số nguyên không âm")
    return min(1.0, 2 * sum(comb(b + c, i) for i in range(min(b, c) + 1)) / 2 ** (b + c))


def decide(stats: dict, prereg: dict) -> tuple[str, list[str]]:
    """Nhận thống kê val hợp lệ và ngưỡng khóa, trả quyết định cùng lý do.

    ACCEPT khi thỏa mọi ngưỡng gate, danh sách lý do khi đó rỗng hoặc chứa
    ghi chú. REJECT trả đúng một chuỗi tiếng Việt cho mỗi ngưỡng bị vi phạm,
    chỉ áp alpha nếu require_significance bật. Giá trị bằng
    ngưỡng được chấp nhận. Ví dụ gain=3 với min_net_gain=4 cho REJECT,
    CLI thoát 1. EvidenceError và ERROR thuộc bước kiểm bằng chứng.

    Xem docs/BENCHMARK.md § Ngưỡng, docs/CONTRACTS.md § Bằng chứng gate.
    """
    checks = [(stats["b"] - stats["c"] < prereg["min_net_gain"], "Tăng ròng dưới min_net_gain"),
              (stats["c"] > prereg["max_broken"], "Số bài bị hỏng vượt max_broken"),
              (stats["c_protected"] > prereg["max_protected_broken"], "Hồi quy protected vượt max_protected_broken"),
              (stats["critical"] > prereg["max_critical"], "Lỗi nghiêm trọng vượt max_critical"),
              (stats["token_increase_pct"] > prereg["max_token_increase_pct"], "Tăng token vượt max_token_increase_pct"),
              (prereg["require_significance"] and stats["p_value"] > prereg["alpha"], "p-value vượt alpha")]
    reasons = [reason for failed, reason in checks if failed]
    return ("REJECT" if reasons else "ACCEPT", reasons)
