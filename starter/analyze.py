from dataclasses import dataclass


class SplitError(ValueError):
    pass


@dataclass
class Cluster:
    key: str
    task_ids: list[str]
    evidence: list[dict]
    hypothesis: str = ""
    split: str = "dev"


def load_dev_trace(path: str) -> list[dict]:
    """Đọc tệp UTF-8 JSONL tại path, trả danh sách object theo thứ tự tệp.

    Bỏ dòng trắng, tệp rỗng cho danh sách rỗng. Một dòng thiếu split hoặc
    có split khác dev làm hỏng cả lượt đọc và gây SplitError. Tệp thiếu gây
    OSError, JSON lỗi gây ValueError. Ví dụ 2 dòng dev và 1 dòng trắng cho 2 row.

    Xem docs/GUIDE.md § CP1, docs/CONTRACTS.md § Tác vụ và trace.
    """
    import json
    from pathlib import Path
    rows = [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]
    if any(not isinstance(row, dict) or row.get("split") != "dev" for row in rows):
        raise SplitError("Chỉ nhận trace dev")
    return rows


def cluster_failures(rows: list[dict], min_size: int = 3) -> list[Cluster]:
    """Nhận trace dev và kích thước cụm tối thiểu, trả các Cluster tất định.

    Cụm dùng khóa family:tag đầu tiên, chỉ gồm tác vụ trượt, tính task_id
    duy nhất. Evidence lưu tối thiểu 2 event test_result thật dưới dạng
    {task_id, split, event}. hypothesis ban đầu rỗng. Loại cụm nhỏ hoặc
    thiếu evidence. Từ chối split khác dev bằng SplitError và min_size < 1
    bằng ValueError. Ví dụ 3 tác vụ cùng họ và tag đủ evidence tạo 1 cụm
    với min_size=3, còn 2 tác vụ tạo 0 cụm.

    Xem docs/GUIDE.md § CP1, docs/CONTRACTS.md § Hàm học viên.
    """
    if min_size < 1:
        raise ValueError("min_size phải dương")
    if any(row.get("split") != "dev" for row in rows):
        raise SplitError("Chỉ nhận trace dev")
    groups = {}
    for row in rows:
        if row["passed"]:
            continue
        tags = row.get("failed_tags", [])
        if not tags:
            continue
        key = row["family"] + ":" + tags[0]
        group = groups.setdefault((row.get("config_hash"), key), {"ids": set(), "evidence": []})
        group["ids"].add(row["task_id"])
        for event in row.get("events", []):
            if event.get("type") == "test_result":
                evidence = {"task_id": row["task_id"], "split": "dev", "event": event.copy()}
                if evidence not in group["evidence"]:
                    group["evidence"].append(evidence)
    return [Cluster(key, sorted(group["ids"]), sorted(group["evidence"], key=lambda e: e["task_id"]))
            for (_, key), group in sorted(groups.items(), key=lambda item: str(item[0]))
            if len(group["ids"]) >= min_size and len(group["evidence"]) >= 2]
