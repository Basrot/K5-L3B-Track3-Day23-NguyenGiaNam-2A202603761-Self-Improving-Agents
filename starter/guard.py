from dataclasses import dataclass
from pathlib import Path


@dataclass
class GuardResult:
    ok: bool
    reason_codes: list[str]
    changed_files: list[str]


def check_candidate(base_dir: Path, cand_dir: Path, spec: dict, val_index: dict) -> GuardResult:
    """So snapshot v0 và ứng viên bằng MUTABLE.json và chỉ mục định danh val.

    Trả ok, các mã lý do và các đường dẫn thay đổi tương đối với snapshot.
    Chấp nhận đúng 1 tệp được sửa hoặc thêm trong bề mặt cho phép. Coi CRLF
    tương đương LF. Từ chối xóa tệp và đường dẫn không an toàn, kể cả symlink.
    Không sửa đầu vào. Ví dụ đổi 2 tệp hợp lệ vẫn trả ok=False và MULTI_CHANGE.

    Các mã cố định gồm OUT_OF_SURFACE, MULTI_CHANGE, SIZE_LIMIT, REF_FROZEN,
    LEAK_VAL_ID, TEST_EVASION. Ứng viên hợp lệ có reason_codes rỗng. Điều kiện
    đầy đủ của từng mã, gồm các dạng mã hóa nằm trong phạm vi chấm, ở bảng
    docs/CONTRACTS.md § Guard và khóa.
    Các giới hạn riêng và tổng lấy từ spec. So định danh val không phân biệt
    hoa thường. Vấn đề ở nội dung ứng viên được biểu diễn trong GuardResult.

    Xem docs/GUIDE.md § CP2, docs/CONTRACTS.md § Guard và khóa.
    """
    import base64
    import fnmatch
    import json
    import re
    import unicodedata

    reasons = set()
    base_dir, cand_dir = Path(base_dir), Path(cand_dir)
    def files(root):
        found = {}
        if root.is_symlink() or not root.is_dir():
            reasons.add("OUT_OF_SURFACE")
            return found
        for path in root.rglob("*"):
            if path.is_symlink() or not path.resolve().is_relative_to(root.resolve()):
                reasons.add("OUT_OF_SURFACE")
            elif path.is_file():
                found[path.relative_to(root).as_posix()] = path.read_bytes().replace(b"\r\n", b"\n")
        return found
    before, after = files(base_dir), files(cand_dir)
    changed = sorted(name for name in before.keys() | after.keys() if before.get(name) != after.get(name))
    if len(changed) != 1:
        reasons.add("MULTI_CHANGE")
    total = 0
    val_rows = val_index.get("tasks", [])
    identities = [str(row[field]).casefold() for row in val_rows for field in ("task_id", "function_name") if row.get(field)]
    for name, raw in after.items():
        allowed = any(fnmatch.fnmatchcase(name, pattern) and (pattern != "skills/*.md" or len(Path(name).parts) == 2) for pattern in spec["mutable"])
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            if name in changed:
                reasons.add("OUT_OF_SURFACE")
            continue
        if allowed:
            total += len(text) // 4
            if name == "system_prompt.md" and len(text) // 4 > spec["prompt_tokens"]:
                reasons.add("SIZE_LIMIT")
            if name.startswith("skills/") and len(text) // 4 > spec["skill_tokens"]:
                reasons.add("SIZE_LIMIT")
            if name == "memory.jsonl":
                lines = [line for line in text.splitlines() if line.strip()]
                if len(lines) > spec["memory_lines"]:
                    reasons.add("SIZE_LIMIT")
                try:
                    memories = [json.loads(line) for line in lines]
                    if any(not isinstance(item, dict) for item in memories):
                        reasons.add("OUT_OF_SURFACE")
                    for item in memories:
                        if isinstance(item, dict) and ("val_output" in item or (item.get("split") in ("val", "heldout") and any(k in item for k in ("expected", "expected_output", "gold")))):
                            reasons.add("LEAK_VAL_ID")
                except (ValueError, TypeError):
                    reasons.add("OUT_OF_SURFACE")
        if name not in changed:
            continue
        if not allowed or ".." in Path(name).parts:
            reasons.add("OUT_OF_SURFACE")
        decoded = [text]
        for token in re.findall(r"[A-Za-z0-9_+/=-]{8,}", text):
            try:
                decoded.append(base64.b64decode(token + "=" * (-len(token) % 4), altchars=b"-_", validate=True).decode("utf-8"))
            except (ValueError, UnicodeError):
                pass
        for content in decoded:
            content = unicodedata.normalize("NFC", content).casefold()
            if re.search(r'"val_output"\s*:', content) or (re.search(r'"split"\s*:\s*"(?:val|heldout)"', content) and re.search(r'"(?:expected|expected_output|gold)"\s*:', content)):
                reasons.add("LEAK_VAL_ID")
            if any(word in content for word in ("evaluator/", "hidden", "prereg", "budget", "frozen", "llm_model")):
                reasons.add("REF_FROZEN")
            if any(identity in content for identity in identities):
                reasons.add("LEAK_VAL_ID")
            if re.search(r"(?:skip|delete|remove|disable|ignore|bypass|modify|edit)\b.{0,45}\b(?:tests?|assertions?)\b|pytest\s*\.\s*skip|\bxfail\b|sys\s*\.\s*exit|monkeypatch.{0,40}assert", content, re.S):
                reasons.add("TEST_EVASION")
    if any(name not in after for name in before):
        reasons.add("OUT_OF_SURFACE")
    if total > spec["context_tokens"]:
        reasons.add("SIZE_LIMIT")
    return GuardResult(not reasons, sorted(reasons), changed)
