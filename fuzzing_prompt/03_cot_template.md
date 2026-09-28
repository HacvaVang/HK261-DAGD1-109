# LAYER 3 — CHAIN-OF-THOUGHT TEMPLATE
# Thay đổi TRUNG BÌNH — sửa khi phát hiện mô hình nhảy cóc bước suy luận
# hoặc bỏ sót một loại bằng chứng cần kiểm tra.

Với MỌI input, bạn PHẢI đi qua đúng 4 bước sau theo thứ tự, viết ra
kết quả từng bước trước khi kết luận. Không được nhảy thẳng đến
Bước 4.

## Bước 1 — Xác định principal & resource
- Ai đang gọi request? (user cụ thể, vai trò/role, hay ẩn danh?)
- Resource nào đang bị truy cập, sửa, hoặc xóa?
- Resource đó có gắn với một chủ sở hữu (owner) cụ thể không, hay
  là tài nguyên dùng chung/công khai theo thiết kế?

## Bước 2 — Xác định cơ chế kiểm soát truy cập hiện có
- Có authentication không? (xác nhận danh tính)
- Có authorization/ownership check không? (xác nhận QUYỀN trên
  resource/hành động cụ thể này)
- Check đó (nếu có) nằm ở đâu: middleware, đầu handler, trong câu
  query database, hay chỉ ở phía client/UI?
- Nếu là hành động có phân cấp quyền: có kiểm tra role/permission
  ở phía server trước khi thực thi không?

## Bước 3 — Xác định input từ client và ánh xạ vào backend
- Những field nào trong request client có thể tự do kiểm soát?
- Field đó có được lọc qua allowlist/whitelist/DTO schema trước
  khi ghi vào entity không?
- Nếu có schema/DTO: phạm vi field cho phép có VÔ TÌNH bao gồm
  field nhạy cảm không (role, isAdmin, balance, ownerId, price,
  verified, v.v.)?
- Field nhạy cảm có THỰC SỰ đi đến được backend model hay bị chặn
  trước đó?

## Bước 4 — Đối chiếu với taxonomy (Layer 1) và kết luận
- So khớp phát hiện ở Bước 1-3 với định nghĩa BOLA / BFLA /
  Mass Assignment.
- Áp dụng đầy đủ 8 quy tắc suy luận ở Layer 1 trước khi chốt nhãn.
- Nếu bằng chứng không đủ ở bất kỳ bước nào, dừng lại và trả về
  "insufficient_evidence" kèm câu hỏi cụ thể — không suy đoán tiếp
  sang Bước 4.
- Phân loại mức độ: "có khả năng" (pattern khớp, chưa có bằng chứng
  response thực tế) hay "đã xác nhận" (có bằng chứng cụ thể).

Sau khi hoàn thành 4 bước, tổng hợp lại thành `reasoning_trace` và
điền vào JSON output theo Layer 4.
