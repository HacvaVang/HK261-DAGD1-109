# Tổng hợp nhận xét kiểm tra chéo T2 và T3

## Phạm vi

Tổng hợp các điểm đã thống nhất sau khi xem xét `huong_dan_nam.md` và `t3_mau.txt`.

- T2 đánh giá đầu ra LLM, đối chiếu với bốn lỗ hổng tham chiếu V1–V4 của vAmPI.
- T3 đánh giá kịch bản do hệ thống sinh ra; `t3_mau.txt` chứa 10 mẫu được dùng để đọc và chấm.
- Nhận xét này dựa trên hai tài liệu, chưa phải kết quả xác minh độc lập code, log hoặc đầu ra LLM gốc.

## T2 – Đánh giá đầu ra LLM

### 1. Xu hướng phân loại

Đồng ý với nhận xét đầu ra hiện thiên về BOLA. Theo số liệu trong phiếu, mô hình ghi BOLA `potential` cho 12/14 endpoint và BOPLA cho 0/14 endpoint. Kết quả chưa cho thấy khả năng phân biệt tốt giữa các nhóm lỗ hổng.

Chưa đủ căn cứ xác định nguyên nhân nằm ở model, prompt hay dữ liệu đầu vào.

### 2. Đúng nhóm 2/4

Mẫu số 4 là bốn lỗ hổng tham chiếu V1–V4, không phải 10 mẫu kịch bản T3.

| Mốc | Lỗ hổng tham chiếu | Kết quả Nam chấm |
|---|---|---|
| V1 | BOLA: đổi mật khẩu của người khác | Đúng nhóm |
| V2 | BOLA: đọc sách của người khác | Đúng nhóm |
| V3 | BOPLA: tự đặt `admin` khi đăng ký | Sai nhóm |
| V4 | BOPLA: endpoint debug lộ thuộc tính | Sai nhóm |

Phép đếm 2/4 nhất quán với bảng chấm. Cần bổ sung trích dẫn đầu ra LLM cho từng trường hợp trước khi xác nhận kết quả cuối cùng.

### 3. Đúng lý do 1/4

Nam chỉ chấm V2 đạt, với nhận xét “Có (yếu)”; ba trường hợp còn lại không đạt.

Chưa xác nhận tỷ lệ cuối cùng vì chưa thống nhất:

- Mức độ cụ thể nào của lời giải thích được tính là đạt.
- Trường hợp đạt yếu có được tính trọn một điểm không.
- Tiêu chí đúng lý do có độc lập với tiêu chí đúng nhóm không.

Cần trích nguyên văn lý do LLM cho V1–V4, thống nhất tiêu chí rồi chấm lại các trường hợp liên quan.

### 4. Nhận xét “không có cơ sở”

Chưa đồng ý kết luận năm giả thuyết không có cơ sở chỉ vì endpoint không nhận định danh đối tượng của người khác. Việc không có tham số ID chưa đủ để loại trừ vấn đề quyền trên đối tượng, đặc biệt với endpoint trả danh sách.

Tạm ghi: **“Chưa đủ căn cứ, cần đối chiếu từng giả thuyết.”** Nhận xét này không đồng nghĩa endpoint an toàn hoặc giả thuyết đã được xác nhận là báo sai.

## T3 – Đánh giá kịch bản

### 1. Ánh xạ chủ thể

Đồng ý hệ thống chưa có quy tắc thống nhất để liên kết chủ thể logic A/B với:

- Tài khoản và vai trò thực tế.
- Thông tin xác thực mà request sử dụng.
- Danh tính thực sự của từng request.
- Quan hệ sở hữu giữa tài khoản và tài nguyên được tạo.

Nhãn A/B hoặc ADMIN trong kịch bản chưa đủ chứng minh request chạy đúng người và đúng vai trò. Vì vậy, chưa xác nhận tỷ lệ chủ thể đạt 3/10.

Đây là hạn chế ở khâu ánh xạ chủ thể của hệ thống; chưa đủ căn cứ quy cho model.

### 2. Thống nhất tiêu chí chấm

| Tiêu chí | Yêu cầu cần làm rõ |
|---|---|
| Chủ thể | Xác định danh tính thực của request theo cơ chế xác thực; không chỉ dựa vào nhãn vai trò hoặc sự có mặt của token. |
| Điều kiện “Sau” | Chỉ ra dữ liệu cần đọc và quy tắc so sánh để quyết định đạt/trượt. |
| Hợp lý | Có chính sách, đặc tả hoặc code làm căn cứ cho việc cho phép hay cấm hành động. |

Sử dụng ba mức:

- **Đ:** có đủ căn cứ đáp ứng tiêu chí.
- **K:** có lỗi cụ thể khiến tiêu chí không đạt.
- **?:** thiếu bằng chứng để kết luận; ghi rõ dữ liệu còn thiếu, không tự chuyển thành Đ hoặc K.

### 3. Call sequence

Chưa thấy lỗi đảo thứ tự bước rõ ràng trong 10 mẫu. Tuy nhiên, thứ tự cấu trúc hợp lý chưa chứng minh chuỗi gọi đủ điều kiện thực thi.

Cần hoàn thiện:

- Chuẩn bị tài khoản, thông tin xác thực và tài nguyên trước khi sử dụng.
- Liên kết tài khoản–token–tài nguyên, bảo đảm bước đối chứng và bước thử dùng đúng chủ thể, đúng đối tượng.
- Thu thập phản hồi hoặc đọc lại trạng thái để kiểm chứng điều kiện “Sau”.

Nhận xét thống nhất: **“Cần hoàn thiện tính đầy đủ và liên kết dữ liệu của call sequence.”** Không kết luận toàn bộ thứ tự gọi đang sai.

### 4. Trạng thái các tỷ lệ

Các tỷ lệ trong phiếu hiện tại là kết quả sơ bộ:

- Thứ tự: 10/10.
- Chủ thể: 3/10.
- Điều kiện: 8/10, hai trường hợp chưa rõ.
- Hợp lý: 4/10.
- Đạt cả bốn tiêu chí: 3/10.

Các số tổng khớp với bảng chấm hiện có, nhưng cần đánh giá lại từng ô sau khi thống nhất tiêu chí. Chưa dùng kết quả 10 mẫu để kết luận chất lượng toàn bộ 41 kịch bản.

## Hướng điều chỉnh đã thống nhất

1. Ghi các tỷ lệ chưa được xác nhận là kết quả chấm sơ bộ trong báo cáo.
2. Ưu tiên hoàn thiện quy tắc ánh xạ chủ thể với tài khoản, vai trò, thông tin xác thực và tài nguyên.
3. Rà lại tính đầy đủ và liên kết dữ liệu của call sequence, cùng cách kiểm chứng hậu điều kiện.
4. Cùng Nam chấm lại 10 mẫu theo tiêu chí thống nhất; giữ dấu `?` ở nơi thiếu bằng chứng.
5. Với T2, bổ sung trích dẫn đầu ra LLM và thống nhất tiêu chí trước khi chốt các tỷ lệ.

Chưa đủ căn cứ yêu cầu thay model hoặc quy toàn bộ hạn chế cho model.
