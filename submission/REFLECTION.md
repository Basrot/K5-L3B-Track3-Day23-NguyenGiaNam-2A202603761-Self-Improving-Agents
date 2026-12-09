# Phản tư

1. Chọn tốt nhất trong 5 ứng viên trên val khiến val thành tập chọn mô hình, điểm thắng có thiên lệch tăng. Cần giữ tập val_b độc lập, chỉ đánh giá bản được chọn và báo cả năm điểm, quy tắc hòa điểm; held-out sau freeze giúp kiểm tra khả năng khái quát.

2. Khó nhất là nội dung mã hóa và rò rỉ val gián tiếp. Guard chuẩn hóa NFC/casefold, giải mã base64 và kiểm cấu trúc memory nhưng chỉ là kiểm tĩnh trong phạm vi công bố. Agent thật có thể dùng cách diễn đạt tương đương hoặc mã hóa khác; cần cô lập quyền, kiểm hành vi và đánh giá độc lập. Không nên coi guard là bằng chứng an toàn tuyệt đối.

3. Agent tự release có thể tự duyệt bản bị hồi quy hoặc đổi ứng viên sau đo. Lab yêu cầu approve=True, gate ACCEPT có hash đúng lock, verify PREREG/ứng viên và smoke 3/3 trước khi chuyển ACTIVE nguyên tử. Core bị REJECT nên không gọi release. Rollback kiểm snapshot/state trước smoke, rồi mới chuyển ACTIVE; test kiểm lặp an toàn.

4. Held-out: CHƯA ĐO. Val tăng 20/40 lên 30/40 nhưng có 3 hồi quy; chưa đủ bằng chứng loại trừ overfit. Công cụ AI: Codex hỗ trợ đọc yêu cầu, triển khai 11 hàm trong 5 file starter, chạy lệnh, phân tích trace dev, soạn lesson và báo cáo, thiết kế thí nghiệm bonus. Kiểm chứng bằng test cung cấp, checkpoint, hash lock/frozen, gate lặp, rollback drill, public evaluator và đối chiếu bảng sinh từ JSON. Người học cần đọc và giải thích được từng dòng, tự chạy lại trước nộp. Không dùng AI để bịa số đo hoặc suy đoán kết quả held-out.
