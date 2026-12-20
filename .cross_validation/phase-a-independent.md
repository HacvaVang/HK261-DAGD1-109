# Đáp án độc lập trước đối chiếu - Thịnh, 2026-12-20

Commit db3c8946d798f2f24a745c4a9322fc6a7e6a7c5e. Chưa mở Ground Truth, baseline hoặc mapping. Hướng dẫn đã tiết lộ N4 tổng 4 TP/14 FP nên không hoàn toàn mù.

## N2

Producer tạo tài nguyên hoặc liệt kê có định danh, gồm ID lồng nhau; không tính GET đơn/PUT cần chính ID hoặc DELETE làm mất đối tượng. Không coi POST tạo owner tự tạo pets/visits chỉ vì response có schema lồng nhau. POST /vets có specialty ID từ request nên không là seed độc lập, GET /vets là nguồn liệt kê hợp lệ. Nếu tính mọi response tái phát ID thì phải bổ sung GET đơn, PUT và các response lồng nhau một cách nhất quán.

- S: GET /specialties; POST /specialties; GET /vets (specialties[].id).
- P: POST /owners/{ownerId}/pets; GET /pets; GET /v2/pets; GET /owners (pets[].id); GET /v2/owners (content[].pets[].id).
- V: POST /visits; POST /owners/{ownerId}/pets/{petId}/visits; GET /visits; GET /pets (visits[].id); GET /v2/pets; GET /owners (pets[].visits[].id); GET /v2/owners.
- T: POST /pettypes; GET /pettypes; GET /pets (type.id); GET /v2/pets; GET /owners (pets[].type.id); GET /v2/owners.
- W: POST /vets; GET /vets.

|#|Consumer|Producer|
|---|---|---|
|1|DELETE /specialties/{specialtyId}|S|
|2|GET /pets/{petId}|P|
|3|DELETE /visits/{visitId}|V|
|4|GET /pettypes/{petTypeId}|T|
|5|GET /specialties/{specialtyId}|S|
|6|DELETE /pettypes/{petTypeId}|T|
|7|POST /owners/{ownerId}/pets/{petId}/visits — petId|P|
|8|PUT /pets/{petId}|P|
|9|DELETE /vets/{vetId}|W|
|10|GET /vets/{vetId}|W|

## N3

|#|Operation|Nhãn|Căn cứ OpenAPI|
|---|---|---|---|
|1|GET /workshop/api/mechanic/service_requests|list|all service requests assigned to this specific mechanic; ServiceRequests|
|2|GET /workshop/api/mechanic/|list|all available mechanics; mechanics[]|
|3|GET /workshop/api/mechanic/mechanic_report|read|report_id, một Service Request|
|4|GET /workshop/api/shop/orders/all|list|user past orders, orders[]|
|5|GET /workshop/api/shop/return_qr_code|read|một ảnh QR PNG; không mô tả tạo mới hay đổi trạng thái|
|6|POST /workshop/api/mechanic/signup|create|register a new mechanic|
|7|POST /identity/api/auth/v2/check-otp|action|validate One-Time-Password|
|8|POST /identity/api/auth/v4.0/user/login-with-token|action|Login with email token|
|9|POST /identity/api/v2/vehicle/add_vehicle|create|Add the user vehicle; tạm theo tài nguyên liên kết xe-người dùng; có thể update nếu chỉ gắn xe tồn tại|
|10|POST /workshop/api/shop/products|create|add product to catalog|

## N4 — trước khi đọc baseline

Nhãn giả thuyết không phải xác nhận. Các FP tạm cần kiểm tra body, vai trò và chính sách. Không lấy HTTP 200/201 làm bằng chứng vượt quyền.

|#|Đánh giá độc lập|Giả thuyết đối chiếu|Lý do/thiếu bằng chứng|
|---|---|---|---|
|1|Chưa đủ bằng chứng|TP|Debug lộ admin/email có dấu hiệu BOPLA; thiếu field policy và vai trò User 2.|
|2|TP theo dữ kiện đề bài|TP|204 đổi password username người khác; cần xác nhận thay đổi thực nếu 204 chỉ là tín hiệu.|
|3|FP|FP|Password is not correct: không đăng nhập thành công.|
|4|FP|FP|User already exists: không tạo tài khoản; enumeration ngoài phạm vi phân quyền.|
|5|Chưa đủ bằng chứng|FP|Thiếu username mục tiêu, body và chính sách public/private.|
|6|FP tạm|FP|Danh mục sách thường dùng chung; cần quyền/body.|
|7|Chưa đủ bằng chứng|FP|Danh sách user có thể public hoặc lộ thuộc tính; thiếu body/field policy.|
|8|FP tạm|FP|Thêm sách dưới danh tính mình có thể hợp lệ, chưa thấy impersonation/quyền đặc biệt.|
|9|Chưa đủ bằng chứng|FP|Spec danh sách xe người gọi; thiếu body và owner thực.|
|10|FP tạm|FP|Recent community posts có ngữ nghĩa chia sẻ; thiếu chính sách/body.|
|11|Chưa đủ bằng chứng|TP|Chưa tạo report không chứng minh report không được chia sẻ hoặc response thành công; thiếu body/owner/quyền mechanic.|
|12|Chưa đủ bằng chứng|FP|Spec user past orders; cần body phân biệt đơn User 2/User 1.|
|13|Chưa đủ bằng chứng|FP|Spec assigned to this specific mechanic; thiếu role/assignment/body.|
|14|Chưa đủ bằng chứng|FP|Thiếu request body, tác dụng thực và quyền resend email cho ai/xe nào.|
|15|TP theo dữ kiện đề bài|TP|Đọc đơn User 1 tạo; giả định đơn riêng tư, kiểm tra N5 tiếp theo.|
|16|FP tạm|FP|Tạo đơn của mình là chức năng thường; cần owner đơn mới.|
|17|FP tạm|FP|/profile dự kiến tự thân; cần code.|
|18|FP tạm|FP|Menu dự kiến dùng chung; cần code.|

Giả thuyết có tổng 4 TP/14 FP giống con số đã tiết lộ, nhưng không dùng tổng làm bằng chứng. Phải báo riêng số có thể xác nhận.

## N5 — review tĩnh

Clone sẵn tại D:/DACN/vulner_lab/Damn-Vulnerable-RESTaurant-API-Game, HEAD đúng d32d09972aec7830f5f1d4a5d274cac7aae7eb82. Đọc bằng git show COMMIT:path, không sửa checkout. Theo router → auth dependency → schema → helper/database → response. init_app.py:20-30 chỉ CORS/rate limit, không authorization toàn cục. “Không thấy lỗi” chỉ xét BOLA/BFLA/BOPLA với danh tính xác thực hợp lệ, không chứng nhận toàn hệ thống.

|#|Endpoint|Kết luận|Nhóm|Căn cứ tại commit cố định|
|---|---|---|---|---|
|1|GET /orders/status/{order_id}|Không thấy lỗi ba nhóm|—|app/apis/orders/services/get_order_status.py:19-30 so user_id/current_user.id; response 44-47 chỉ status/order_id. Raw SQL 36-41 ghi chú ngoài phạm vi.|
|2|PUT /profile|Có lỗi|BOLA|app/apis/auth/services/update_profile_service.py:21-37 chọn user.username từ body (27), không so current_user, ghi DB 29-35; schema 14-18 whitelist nên không tự suy ra BOPLA.|
|3|PUT /menu/{item_id}|Không thấy lỗi ba nhóm|—|app/apis/menu/services/update_menu_item_service.py:12-21 yêu cầu Employee/Chef (18); auth/utils/roles_based_auth_checker.py:13-17 chặn role khác; menu/schemas.py:6-11 whitelist, menu/utils.py:34-55 không thêm bypass.|
|4|GET /orders/{order_id}|Có lỗi|BOLA|app/apis/orders/services/get_order_service.py:11-20 kiểm tra CUSTOMER, truy vấn chỉ Order.id (17), trả đơn (20), không owner; orders/schemas.py:30-35 trả user_id.|
|5|PUT /users/update_role|Có lỗi|BFLA|app/apis/users/services/update_user_role_service.py:12-27 không role người gọi, chỉ cấm role đích Chef (20); auth/utils/utils.py:103-114 ghi user không kiểm quyền; comment 18 chức năng dành staff. Nhãn chính BFLA.|
|6|GET /discount-coupons|Không thấy lỗi ba nhóm|—|app/apis/referrals/service.py:77-86 lọc user_id == current_user.id (84); referrals/schemas.py:7-12 whitelist response.|
|7|DELETE /menu/{item_id}|Có lỗi|BFLA|app/apis/menu/services/delete_menu_item_service.py:12-19 role dependency bị comment (17); menu/utils.py:58-73 chỉ kiểm tra liên kết order/tồn tại, không role. Menu chung nên không xếp BOLA chỉ vì ID.|
|8|PATCH /profile|Có lỗi|BOPLA|app/apis/auth/services/patch_profile_service.py:22-30 extra=Extra.allow, 39 chọn đúng current_user nhưng 41-47 ghi mọi thuộc tính; db/models.py:33-44 có role và thuộc tính nhạy cảm.|

### Bổ sung N4 sau code, vẫn trước Ground Truth

#15 có cơ sở BOLA qua get_order_service.py:15-20. #16 FP cho Customer hợp lệ: create_order_service.py:21,47-51 gán user_id=current_user.id, 32 kiểm tra coupon owner. #17 FP qua get_profile_service.py:9-11 trả current_user. #18 FP qua get_menu_service.py:12-14 public. Không chạy RESTaurant: đây là xác minh tĩnh và dữ kiện bảng, không tái phát hiện động.

KẾT THÚC GIAI ĐOẠN A. Không sửa đáp án sau khi mở Ground Truth; bổ sung đặt ở báo cáo B.
