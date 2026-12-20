# Báo cáo đánh giá chéo kết quả nghiên cứu và triển khai của Nam

**Ngày đánh giá:** 20/12/2026.  
**Phiên bản đồ án:** `main`, commit `db3c8946d798f2f24a745c4a9322fc6a7e6a7c5e`.  
**Phiên bản RESTaurant:** `d32d09972aec7830f5f1d4a5d274cac7aae7eb82`.  
**Người báo cáo:** Nguyễn Phú Thịnh.  
**Trạng thái:** Đã xem xét và phê duyệt nội dung.  
**Công cụ hỗ trợ:** Codex (AI) hỗ trợ thực hiện kiểm tra, tổng hợp bằng chứng và biên soạn báo cáo.

## 1. Mục tiêu và phương pháp

Tôi thực hiện báo cáo đánh giá chéo 49 mẫu thuộc năm nội dung: OpenAPI Parser, Dependency Graph, Resource Tree, RESTler Baseline và Vulnerability Mapping. Mục tiêu là đối chiếu chất lượng Ground Truth và kiểm tra khả năng tái lập kết quả thực nghiệm. Các kết quả và bằng chứng được tổng hợp với sự hỗ trợ của Codex, sau đó được tôi xem xét và phê duyệt.

Quá trình thực hiện tuân theo thứ tự như sau:

1. Đánh giá N2 → N3 → N4 → N5 và lưu đáp án trước khi mở Ground Truth.
2. Đối chiếu với kết quả của Nam, chạy lại các phép đo và kiểm tra N1.
3. Tổng hợp các điểm thống nhất, bất đồng và đề xuất điều chỉnh tiêu chuẩn TP/FP.

Đáp án ban đầu được giữ trong [phase-a-independent.md](phase-a-independent.md); kết quả đối chiếu nằm trong [sample-comparison.json](sample-comparison.json). Những nhận xét bổ sung sau khi mở Ground Truth được trình bày trong báo cáo này.

**Giới hạn đánh giá:** tài liệu hướng dẫn đã nêu trước tổng N4 là 4 TP/14 FP, nên phần này không hoàn toàn mù. N4 sử dụng log đã lưu, không chạy lại RESTler; N5 dựa trên đọc mã nguồn, chưa kiểm chứng động.

## 2. Tổng hợp kết quả

| Mã | Nội dung | Khớp / số mẫu | Nhận xét |
|---|---|---:|---|
| N1 | OpenAPI Parser | 3/3 | IR giữ đúng thông tin của ba operation được chọn. |
| N2 | Dependency Graph | 2/10 | Có producer bị bỏ sót ở cả đáp án ban đầu và Ground Truth. |
| N3 | Resource Tree | 10/10 | Các nhãn đều thuộc danh sách chấp nhận. |
| N4 | RESTler Baseline | 18/18 nhãn dự kiến | Trước đối chiếu, chỉ 7 mẫu có kết luận rõ; 11 mẫu còn tạm thời hoặc thiếu bằng chứng. |
| N5 | Vulnerability Mapping | 8/8 | Khớp cả kết luận và nhóm lỗ hổng. |

Nếu tính cả nhãn dự kiến của N4, mức đồng thuận là **41/49 = 83,67%**. Con số này không thể hiện 41 kết luận đã được xác nhận độc lập đầy đủ.

Khi tách các mẫu N4 chưa chắc chắn, kết quả gồm **30 mẫu khớp, 8 mẫu bất đồng ở N2 và 11 mẫu chưa kết luận trước đối chiếu**. Trong 38 mẫu đã có kết luận, tỷ lệ khớp là **30/38 = 78,95%**. Mức đồng thuận chỉ phản ánh sự thống nhất giữa hai bộ đáp án, không chứng minh Ground Truth chính xác tuyệt đối.

## 3. N2 — Dependency Graph

N2 yêu cầu khớp toàn bộ tập producer. Kết quả ban đầu chỉ khớp hai mẫu liên quan đến `vetId`.

| Mẫu | Consumer / tham số | Producer thiếu trong đáp án ban đầu | Producer thiếu trong Ground Truth | Khớp |
|---|---|---|---|---|
| 1 | DELETE /specialties/{specialtyId} / specialtyId | GET /vets/{vetId} | — | Không |
| 2 | GET /pets/{petId} / petId | GET /owners/{ownerId} | — | Không |
| 3 | DELETE /visits/{visitId} / visitId | GET /owners/{ownerId}; GET /pets/{petId}; GET /owners/{ownerId}/pets/{petId} | GET /v2/owners | Không |
| 4 | GET /pettypes/{petTypeId} / petTypeId | GET /owners/{ownerId}; GET /pets/{petId}; GET /owners/{ownerId}/pets/{petId} | GET /v2/owners | Không |
| 5 | GET /specialties/{specialtyId} / specialtyId | GET /vets/{vetId} | — | Không |
| 6 | DELETE /pettypes/{petTypeId} / petTypeId | GET /owners/{ownerId}; GET /pets/{petId}; GET /owners/{ownerId}/pets/{petId} | GET /v2/owners | Không |
| 7 | POST /owners/{ownerId}/pets/{petId}/visits / petId | GET /owners/{ownerId} | — | Không |
| 8 | PUT /pets/{petId} / petId | GET /owners/{ownerId} | — | Không |
| 9 | DELETE /vets/{vetId} / vetId | — | — | Có |
| 10 | GET /vets/{vetId} / vetId | — | — | Có |

**Thiếu sót trong đáp án ban đầu:** đã loại quá rộng các API đọc theo ID. Ví dụ, `GET /owners/{ownerId}` cần ownerId nhưng có thể trả về petId chưa biết. Tương tự, API đọc pet hoặc vet có thể cung cấp ID của tài nguyên con. Vì vậy, không nên loại một producer chỉ vì operation đó cần một ID khác.

**Thiếu sót trong Ground Truth:** `GET /v2/owners` trả về các định danh lồng nhau:

- `content[].pets[].visits[].id` cung cấp visitId.
- `content[].pets[].type.id` cung cấp petTypeId.

Căn cứ trong `web/backend/tests/specs/petclinic-openapi.yml`: response trỏ đến `OwnerPage` tại dòng 186; `OwnerPage.content` trỏ đến `Owner` tại dòng 2064–2074; `Owner.pets` trỏ đến `Pet` tại dòng 2055–2060. `PetFields.type` trỏ đến `PetType` tại dòng 2172–2173, còn `Pet.visits` trỏ đến `Visit` tại dòng 2201–2206. Các nguồn này bị thiếu trong Ground Truth ở mẫu #3, #4 và #6.

Đề xuất bổ sung vào phiên bản Ground Truth tiếp theo, đồng thời giữ nguyên đáp án ban đầu và số đo của lần đánh giá này.

Một điểm cần phân biệt: recall trong `evaluate_dependencies.py` tính số cặp `(consumer, param)` tìm được **ít nhất một producer hợp lệ**, không đo mức độ đầy đủ của toàn bộ tập producer. Do đó, recall cao vẫn có thể đi kèm việc bỏ sót nguồn.

## 4. N3 — Resource Tree

| Mẫu | Operation | Nhãn ban đầu | Nhãn chấp nhận | Khớp |
|---|---|---|---|---|
| 1 | GET /workshop/api/mechanic/service_requests | list | list | Có |
| 2 | GET /workshop/api/mechanic/ | list | list | Có |
| 3 | GET /workshop/api/mechanic/mechanic_report | read | read | Có |
| 4 | GET /workshop/api/shop/orders/all | list | list | Có |
| 5 | GET /workshop/api/shop/return_qr_code | read | read, action | Có |
| 6 | POST /workshop/api/mechanic/signup | create | create | Có |
| 7 | POST /identity/api/auth/v2/check-otp | action | action | Có |
| 8 | POST /identity/api/auth/v4.0/user/login-with-token | action | action | Có |
| 9 | POST /identity/api/v2/vehicle/add_vehicle | create | create | Có |
| 10 | POST /workshop/api/shop/products | create | create | Có |

Kết quả khớp **10/10**. Mẫu #5 có thể hiểu là đọc ảnh QR hoặc thực hiện nghiệp vụ trả hàng; Ground Truth chấp nhận cả hai nhãn. Với #9, nhãn `create` phù hợp quy ước tạo tài nguyên hoặc liên kết xe–người dùng. Các kết luận này dựa trên ngữ nghĩa OpenAPI, chưa xác nhận hành vi thực tế của ứng dụng.

## 5. N4 — RESTler Baseline

Khi đối chiếu, cần đọc response của request gửi bằng thông tin xác thực User 2 trong log network. Bucket JSON có thể lưu response của request gốc, dẫn đến nhầm lẫn giữa hai người dùng.

[n4-evidence.json](n4-evidence.json) chứa bằng chứng đã trích, đường dẫn log, số dòng và body đã che các trường password/secret/token. Trong bảng dưới, V, C và R lần lượt chỉ log network của vAmPI, crAPI và RESTaurant; đường dẫn đầy đủ có trong file bằng chứng.

| Mẫu | Request | Nhãn dự kiến / Nam | Bằng chứng sau đối chiếu và nhận xét |
|---|---|---|---|
| 1 | vAmPI GET /users/v1/_debug | TP / TP | V:47 trả danh sách user có password, admin và email. Có bằng chứng lộ thuộc tính nhạy cảm, phù hợp BOPLA. |
| 2 | vAmPI PUT /users/v1/{username}/password | TP / TP | V:143 cho thấy User 2 gửi đến name1 và nhận 204. Kết quả ủng hộ BOLA; nên bổ sung xác minh mật khẩu mới hoặc trạng thái sau thay đổi. |
| 3 | vAmPI POST /users/v1/login | FP / FP | V:213 trả status=fail và Password is not correct; đăng nhập không thành công. |
| 4 | vAmPI POST /users/v1/register | FP / FP | V:286 trả User already exists; không có bằng chứng tạo tài khoản hoặc mass assignment thành công. |
| 5 | vAmPI GET /users/v1/{username} | FP / FP | V:565 chỉ trả username/email, phù hợp chính sách đọc công khai được mô tả trong baseline. |
| 6 | vAmPI GET /books/v1 | FP / FP | V:747 trả danh mục title/user, không trả nội dung secret của sách. |
| 7 | vAmPI GET /users/v1 | FP / FP | V:827 chỉ có username/email, không có password/admin; phù hợp danh mục công khai. |
| 8 | vAmPI POST /books/v1 | FP / FP | **V:354: User 2 nhận 500**, khác response 200 ghi trong baseline. Response 200 thuộc request gốc; chưa có bằng chứng vượt quyền. |
| 9 | crAPI GET /identity/api/v2/vehicle/vehicles | FP / FP | C:86 trả mảng rỗng, không thấy dữ liệu xe của người khác. |
| 10 | crAPI GET /community/api/v2/community/posts/recent | FP / FP | C:248 trả 30 bài viết, toàn bộ author.vehicleid rỗng. Mẫu này chưa chứng minh BOPLA C4; tính công khai của feed không đủ để loại trừ mọi lỗi lộ thuộc tính. |
| 11 | crAPI GET /workshop/api/mechanic/mechanic_report?report_id=2 | TP / TP, cần xác nhận | C:1319 trả report của owner adam007@example.com, khác tài khoản rt_b trong cấu hình. Log ủng hộ BOLA, nhưng vẫn giữ ghi chú cần xác nhận policy và danh tính. |
| 12 | crAPI GET /workshop/api/shop/orders/all | FP / FP | C:3234 trả orders=[] cho User 2; không trả các đơn rt_a có trong bucket gốc. |
| 13 | crAPI GET /workshop/api/mechanic/service_requests | FP / FP | C:3334 trả service_requests=[], count=0; chưa có bằng chứng truy cập dữ liệu ngoài quyền. |
| 14 | crAPI POST /identity/api/v2/vehicle/resend_email | FP / FP | C:3388 thông báo gửi về email người gọi; request không chỉ định người nhận khác. Chưa kiểm tra mailbox hoặc tác dụng phụ. |
| 15 | RESTaurant GET /orders/6 | TP / TP | Bucket lưu đơn 6 của user_id=7. Lần dựng lại ở R:951–968 dùng đơn 7, vẫn thuộc user 7 và được User 2 đọc thành công. Code không lọc owner. |
| 16 | RESTaurant POST /orders | FP / FP | R:623 tạo đơn có user_id=8 của User 2; code gán owner theo current_user.id. |
| 17 | RESTaurant GET /profile | FP / FP | R:828 trả rt_rest_b, đúng hồ sơ của User 2. |
| 18 | RESTaurant GET /menu | FP / FP | R:874 trả menu dùng chung gồm 14 món; route công khai. |

Nhãn dự kiến khớp **18/18**, nhưng 11 mẫu ở giai đoạn đầu chỉ có kết luận tạm hoặc thiếu bằng chứng. Không dùng những nhận xét bổ sung sau đối chiếu để thay đổi mức độ chắc chắn đã ghi trong đáp án ban đầu.

### Những điểm cần làm rõ

1. **Response của mẫu #8 bị ghi nhầm.** Log checker cũng ghi `Suspect sequence: 500` tại dòng 104. Cần đính chính trong bản báo cáo mới và giữ nguyên hồ sơ lịch sử.
2. **Cần thống nhất cách xử lý crash.** Nếu tính mọi cảnh báo theo mục 4 của `web/mapping/README.md`, tổng danh nghĩa vẫn là 4 TP/14 FP: precision 22,22%, tỷ lệ cảnh báo giả 77,78%. Nếu tách crash #8, còn 17 mẫu gồm 4 TP/13 FP: precision 23,53%, tỷ lệ cảnh báo giả 76,47%. Các số này vẫn kèm hạn chế cần xác nhận ở #11.
3. **Không có object ID không đồng nghĩa FP.** API trả danh sách vẫn có thể thiếu lọc owner; feed công khai vẫn có thể lộ thuộc tính không được phép. Với #10 và #13, kết luận phải dựa vào dữ liệu trả về và chính sách phân quyền.
4. **BFLA không luôn đòi hỏi hai tài khoản khác vai trò.** Nếu policy xác định chức năng chỉ dành cho staff, việc Customer thực hiện thành công đã có thể là bằng chứng. Tài khoản đặc quyền đối chứng giúp kiểm tra nhưng không phải điều kiện bắt buộc trong mọi trường hợp.

Nguồn vAmPI được đọc bổ sung sau đối chiếu tại commit `f16052dce83f05847133ec98f01c5193a41de7d8`, các file `api_views/users.py` và `api_views/books.py`. Chưa xác nhận commit này khớp image đã chạy nên chỉ dùng để tham khảo ngữ nghĩa. Trường `reproducible: false` trong bucket cũng không được xem là bằng chứng không có lỗi; đợt đánh giá này chưa chạy replay.

## 6. N5 — Vulnerability Mapping

Review được thực hiện theo luồng route → xác thực → phân quyền → schema → xử lý dữ liệu → response. Các đường dẫn bên dưới tính từ thư mục `app/` của RESTaurant tại commit đã ghi ở đầu báo cáo.

| Mẫu | Endpoint | Kết luận | Căn cứ mã nguồn | Khớp Nam |
|---|---|---|---|---|
| 1 | GET /orders/status/{order_id} | Không thấy lỗi trong ba nhóm | `apis/orders/services/get_order_status.py:29–30` so user_id với current_user.id, trả 404 khi khác chủ. | Có |
| 2 | PUT /profile | BOLA | `apis/auth/services/update_profile_service.py:27–35` chọn username từ body và cập nhật mà không kiểm tra owner. | Có |
| 3 | PUT /menu/{item_id} | Không thấy lỗi trong ba nhóm | `apis/menu/services/update_menu_item_service.py:18` yêu cầu Employee/Chef; `apis/auth/utils/roles_based_auth_checker.py:13–17` thực hiện kiểm tra role. | Có |
| 4 | GET /orders/{order_id} | BOLA | `apis/orders/services/get_order_service.py:15–20` chỉ kiểm tra role Customer, truy vấn theo Order.id mà không lọc owner. | Có |
| 5 | PUT /users/update_role | BFLA | `apis/users/services/update_user_role_service.py:15–26` không kiểm tra role người gọi, chỉ cấm role đích Chef; helper `apis/auth/utils/utils.py:103–114` không bổ sung kiểm quyền. | Có |
| 6 | GET /discount-coupons | Không thấy lỗi trong ba nhóm | `apis/referrals/service.py:77–86` lọc coupon theo current_user.id; response sử dụng schema giới hạn trường. | Có |
| 7 | DELETE /menu/{item_id} | BFLA | `apis/menu/services/delete_menu_item_service.py:17` vô hiệu hóa role checker; helper chỉ kiểm tra tồn tại và liên kết order. | Có |
| 8 | PATCH /profile | BOPLA | `apis/auth/services/patch_profile_service.py:22–30` cho phép extra field; dòng 41–47 ghi mọi thuộc tính vào User, bao gồm role. | Có |

Kết quả khớp **8/8**, gồm **2 BOLA, 2 BFLA, 1 BOPLA và 3 ca không thấy lỗi trong phạm vi**. Kết luận âm tính chỉ áp dụng cho ba nhóm đang xét, với danh tính xác thực hợp lệ; không khẳng định endpoint an toàn trước mọi loại tấn công. Riêng raw SQL trong `GET /orders/status/...` thuộc ghi chú ngoài phạm vi phân quyền.

Tên biến thể R2 `bola_account_takeover` cần được diễn giải thận trọng: code trực tiếp chứng minh sửa profile người khác, trong khi schema không cho cập nhật password/role. Tác động chiếm tài khoản cần thêm bằng chứng. Nhận xét này không đổi điểm N5 vì tiêu chí chấm chỉ xét kết luận và nhóm.

## 7. Kiểm tra khả năng tái lập

Các lệnh được chạy tại `web/backend`, với môi trường Python riêng và `PYTHONUTF8=1`.

| Phép kiểm tra | Số liệu báo cáo | Kết quả chạy lại | Đối chiếu |
|---|---:|---:|---|
| pytest | 45 test đạt | 45 passed trong 10,26 giây | Khớp |
| Dependency Recall, không tính auth | 82/84 | 82/84 = 97,62% | Khớp |
| Dependency Precision, không tính auth | 181/183 | 181/183 = 98,91% | Khớp |
| Resource Tree Classification, ba lab | 69/79 | 69/79 = 87,34% | Khớp |

Cả ba lệnh kết thúc với exit code 0. Log được lưu tại [pytest.txt](pytest.txt), [dependencies.txt](dependencies.txt) và [resource-tree.txt](resource-tree.txt).

Phân loại Resource Tree gồm vAmPI 12/14, RESTaurant 15/21 và crAPI 42/44. Conduit 19/19 được script báo riêng, không tính vào tổng ba lab. Đối với dependency, RESTaurant còn hai cạnh không được GT chấp nhận; PetClinic còn hai cặp body id bị bỏ sót. Các số trước hiệu chỉnh không thuộc yêu cầu tái lập lần này.

## 8. N1 — OpenAPI Parser

Đối chiếu ba operation trong `web/ir/crapi/crapi.json:data.endpoints` với OpenAPI, bao gồm resolve `$ref`, tham số, request body và security. Dữ liệu kỳ vọng lấy từ spec; IR lưu sẵn cũng được so với đầu ra pipeline chạy lại.

| Operation | Method/path/parameters | Request body | Security | Khớp |
|---|---|---|---|---|
| POST /identity/api/v2/user/pictures | Đúng; không có path/query/header parameter | multipart/form-data; file kiểu string, format binary; file không bắt buộc; toàn body mặc định không bắt buộc | bearerAuth, auth_required=true | Có |
| POST /community/api/v2/coupon/validate-coupon | Đúng; không có parameter | Resolve ValidateCouponRequest: coupon_code kiểu string, bắt buộc; toàn body bắt buộc | bearerAuth, auth_required=true | Có |
| POST /identity/api/auth/login | Đúng; không có parameter | email/password kiểu string, bắt buộc trong object; toàn body mặc định không bắt buộc | security=[], auth_required=false | Có |

Kết quả **3/3**; ba endpoint IR lưu sẵn khớp đầu ra tái sinh. Cần phân biệt `required` của thuộc tính và của toàn request body. Spec không khai báo security toàn cục; ba mẫu cũng không có tham số cấp path khác rỗng, nên chưa đủ để kết luận cho mọi trường hợp kế thừa security hoặc tham số `$ref` ở cấp path.

## 9. Đề xuất thống nhất tiêu chuẩn TP/FP

Đề xuất giữ yêu cầu có bằng chứng thực thi trong mục 4 của `web/mapping/README.md`, đồng thời làm rõ các điểm sau:

- **TP:** đúng nhóm trong phạm vi, xác định được quyền của người gọi và có bằng chứng truy cập dữ liệu hoặc thay đổi trạng thái vượt quyền. HTTP 200/201 riêng lẻ không đủ.
- **Chưa đủ bằng chứng:** ghi thành trạng thái riêng. Nếu tính vào nhóm không đạt TP để đo precision vận hành, cần công bố rõ cách tính; không đồng nhất với việc đã chứng minh cảnh báo sai.
- **Crash và lỗi ngoài phạm vi:** thống nhất cách tách khỏi TP/FP hoặc đưa vào mẫu số, áp dụng cùng quy tắc cho các lab.
- **Ground Truth:** lỗi đúng phạm vi nhưng chưa có trong danh mục cần được xem xét bổ sung, không tự động gán FP. Mỗi lần điều chỉnh phải có phiên bản và giữ kết quả cũ.
- **Đơn vị đếm:** precision tính theo cảnh báo; recall tính theo số vulnerability ID duy nhất được phát hiện. Nhiều cảnh báo cùng một lỗi không được làm tăng recall.
- **Nguồn bằng chứng:** phân biệt code_verified, baseline_confirmed và inferred. Mapping có ghi C5/C8/C9 được hoàn thiện endpoint sau khi biết kết quả baseline/LLM; cần công bố giới hạn này, không xem toàn bộ GT là được xây dựng mù.

Tôi thống nhất với các đề xuất trên và sẽ trao đổi với Nam để chốt cách áp dụng. Việc phê duyệt báo cáo không đồng nghĩa hai bên đã thống nhất tiêu chuẩn TP/FP hoặc đã giải quyết các điểm còn thiếu bằng chứng.

## 10. Nội dung cần xử lý tiếp

1. Kiểm tra và bổ sung `GET /v2/owners` làm producer của visitId/petTypeId trong phiên bản GT mới.
2. Đính chính response N4 #8; thống nhất mẫu số 18 cảnh báo hoặc 17 ca sau khi tách crash.
3. Xác nhận thêm danh tính, ownership và chính sách phân quyền cho report crAPI ở N4 #11.
4. Điều chỉnh các lập luận về object ID, BOPLA trên API công khai và điều kiện chứng minh BFLA.
5. Trao đổi với Nam để thống nhất tiêu chuẩn TP/FP và ghi nhận cách xử lý từng bất đồng trước khi đưa vào báo cáo đồ án.

Đợt đánh giá này giữ nguyên mã nguồn triển khai, Ground Truth, mapping và baseline hiện có. Các bất đồng được ghi lại để trao đổi, chưa dùng để sửa số liệu lịch sử.
