# Báo cáo quyết định

## Điều kiện đo

| Mục | Ghi nhận |
|---|---|
| Mode và model thực dùng | mock, qwen/qwen3-coder-30b-a3b-instruct; Linux Docker Python 3.11.18. Không có lời gọi model qua mạng. |
| Lý do chọn ngưỡng trước val | Chọn trước val: tăng ròng ít nhất 4/40 (+10 pp), tối đa 2 bài hỏng, không hồi quy protected/critical, token tăng tối đa 20%. Báo p và CI nhưng không dùng significance làm điều kiện vì mẫu nhỏ; giữ alpha 0,10 để diễn giải. |
| Có dùng ứng viên mẫu hoặc sửa tay không | Không dùng mẫu, không sửa snapshot sau proposer/lock. Lesson tự viết từ issue dev. |

## Bảng từ bằng chứng

Chạy `python run.py report-tables` để sinh bảng sau. Không sửa tay.

<!-- tables:auto -->
| Chỉ số | Kết quả |
|---|---|
| Ứng viên | v1 |
| Tệp thay đổi | system_prompt.md |
| SHA-256 cấu hình v0 | 964ede15b100d6215f1234a16d2165c93deacaf6119de153417ed8f2e63e973c |
| SHA-256 cấu hình ứng viên | 92bd7d2e8877e24a00115f230a2f9b8713db9e827d54f8b948c25e38a046c2b5 |
| Cụm dev | chunk:edge_empty (3), dedupe:edge_order (3), moving_average:edge_window (3) |
| Dự đoán Δpass | 15 pp |
| Dự đoán Δtoken | 12 % |
| Cùng đạt / cải thiện b / hồi quy c / cùng trượt | 17 / 13 / 3 / 7 |
| Hồi quy protected | 0 |
| Δpass | 25,00 pp |
| McNemar exact p | 0,0213 |
| Khoảng tin cậy 90 % | 10,00 đến 40,00 pp |
| Δtoken | 19,40 % |
| Quyết định | REJECT |
| Rollback | v0, smoke 3/3 |
<!-- /tables:auto -->

## Lập luận

| Mục | Phân tích |
|---|---|
| Mỗi câu thêm vào dựa trên bằng chứng dev nào (task_id, bạn thấy gì) | Câu 1: dev-chunk-50ce085b3a và dev-chunk-5a0b7d48d0, issue yêu cầu reject empty/nonpositive và giữ partial batch. Câu 2: dev-moving-average-67f4d2b7bd và dev-moving-average-e03ee8f35c, issue yêu cầu window dương và không dài hơn input kể cả rỗng. Câu 3: dev-dedupe-0ca8583033 và dev-dedupe-8b4a15e2ea, issue yêu cầu giữ encounter order, nhận list, reverse và bỏ sentinel. Ba nhóm đều có lỗi lặp trong trace dev; không lấy lesson từ val hay mock implementation. |
| Quyết định là gì, mỗi lý do ứng với ngưỡng nào | REJECT: c=3 vượt max_broken=2. Các điều kiện khác đạt: b-c=10 ≥4; protected=0; critical=0; token +19,3977% ≤20%. p=0,02127075, CI90% [10,40] pp; significance đã tắt từ CP2 nên p không đổi quyết định. Không release. |
| Δpass và Δtoken: dự đoán so với đo thật | Dự đoán Δpass +15 pp, đo +25 pp (cao hơn dự đoán 10 pp); dự đoán token +12%, đo +19,3977% (cao hơn 7,3977 pp). Bổ sung chỉ dẫn có lợi nhưng dự đoán chi phí chưa đủ bảo thủ. |
| Bài nào đổi đạt/trượt, thuộc nhóm lỗi nào. Nêu ít nhất một bài bị làm hỏng (c), nếu không có ghi c = 0 | b=13 gồm chunk 5, dedupe 4, merge_config 1, paginate 1, parse_ts 1, round_money 1. c=3 gồm merge_config 1 và paginate 2. Ví dụ c: val-merge-config-42f448b180 và val-paginate-5fb5a41903: v0 đạt nhưng v1 trượt, không protected. Đây là quan sát từ trace sau khóa; không dùng để sửa ứng viên. Chỉ dẫn nhiều nhóm có tác động ngoài nhóm mục tiêu; mock là mô phỏng nên không suy ra cơ chế model thật. |
| Val còn hạn chế gì (ít mẫu, thiên lệch khi chọn ứng viên) | Val chỉ có 40 tác vụ, cùng nguồn dữ liệu tổng hợp và mock tất định; CI vẫn rộng. Chọn ứng viên tốt nhất sau nhiều thử trên val làm điểm lạc quan và phá tính độc lập. Core chỉ đo một ứng viên đã khóa; S2 đo thiên lệch trong workspace khác. Không thể suy rộng thành cải thiện agent thực tế. |
| Held-out so với val, chưa có thì ghi CHƯA ĐO | CHƯA ĐO. Giảng viên đo held-out của cả v0 và ứng viên đã khóa sau freeze, dù ACTIVE=v0. Chưa thể kết luận có hay không overfit. |
| Bước tiếp theo và cách kiểm chứng | Giữ v0 do REJECT. Thử thu hẹp một nhóm lỗi trong thí nghiệm mới, đăng ký ngưỡng và khóa trước val mới, đánh giá trên tập độc lập/val_b và held-out. Không sửa PREREG hoặc ứng viên core hiện tại. Rollback đã khôi phục state, memory checksum, smoke 3/3 và chặn schema không tương thích. |
