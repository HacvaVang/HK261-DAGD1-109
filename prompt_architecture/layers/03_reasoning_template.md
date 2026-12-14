# LAYER 3 — REASONING TEMPLATE

Đây là quy trình hướng dẫn suy luận trong một lần gọi LLM, không phải quy trình kiểm thử động. Chỉ xuất bằng chứng, lập luận tóm tắt và kết quả theo JSON Schema; không xuất các bước suy luận nội bộ chi tiết.

## Stage 1 — Semantic Interpretation

- Xác định operation mục tiêu theo `endpoint_id`. Giữ nguyên thông tin định danh được cung cấp.
- Diễn giải chức năng nghiệp vụ, hành động, tài nguyên chịu tác động và ảnh hưởng dự kiến đến trạng thái hệ thống dựa trên summary, description, operation_id, path và request/response schema khi có.
- Đối chiếu nhãn action và resource trong Resource Tree với ngữ nghĩa nghiệp vụ. Không mặc định HTTP method quyết định CRUD hoặc state effect.
- Xác định ý nghĩa của các resource identifier; phân biệt định danh đối tượng với token xác thực, bộ lọc và dữ liệu nghiệp vụ.
- Khai thác các cạnh ODG, `depends_on`, `id_sources` và operation liên quan đã được cung cấp để hiểu ngữ cảnh tài nguyên và nguồn định danh. Xem các quan hệ này là ứng viên, không phải quan hệ đã được xác minh tại runtime. Không xây dựng lại dependency graph hoặc chuỗi API calls.
- Tổng hợp thông tin phù hợp vào `semantic_metadata`, kèm bằng chứng và giá trị chưa xác định theo schema.

## Stage 2 — Multi-level Access Control Reasoning

Đánh giá đầy đủ ba cấp độ dưới đây theo thứ tự trình bày. Kết quả đánh giá của một cấp độ không phải điều kiện để tiếp tục đánh giá cấp độ khác. Sử dụng tập đặc trưng bảo mật tại Layer 1 và đối chiếu với ngữ nghĩa đã xác định ở Stage 1.

### 2.1. Function-level Reasoning (BFLA)

Câu hỏi trọng tâm: Chủ thể nào được phép thực hiện chức năng này?

- Xem xét HTTP method, các method cùng path, yêu cầu xác thực được khai báo, chức năng nghiệp vụ và nhãn hành động trong Resource Tree.
- Nhận diện dấu hiệu về chức năng quản trị, hệ thống, nghiệp vụ đặc quyền hoặc chức năng bị giới hạn theo role/permission. Không giới hạn BFLA vào chức năng admin.
- Đối chiếu mô tả operation, response và các operation liên quan để xác định sự khác biệt có căn cứ về quyền thực thi chức năng.
- Xác định ranh giới quyền chức năng được khai báo hoặc có thể suy luận; ghi nhận thông tin còn thiếu về chủ thể và quyền hạn.
- Không suy ra role từ authentication scheme, hoặc kết luận chức năng public là lỗi chỉ vì không yêu cầu xác thực.

### 2.2. Object-level Reasoning (BOLA)

Câu hỏi trọng tâm: Chủ thể được phép thực hiện hành động trên những đối tượng nào?

- Xác định tài nguyên mục tiêu, loại tài nguyên, định danh, số lượng, vị trí và kiểu định danh trong path, query, header hoặc body, kể cả cấu trúc lồng nhau và mảng.
- Xác định định danh nào thực sự lựa chọn hoặc tham chiếu đối tượng trong hành động nghiệp vụ.
- Đối chiếu nguồn định danh đã được cung cấp trong ODG và Resource Tree, bao gồm các producer liên quan khi có. Không giả định chủ thể có quyền gọi producer hoặc nhận định danh của chủ thể khác.
- Xem xét quan hệ tài nguyên cha–con và quan hệ chủ thể–đối tượng: self, ownership, shared access, tenant hoặc các phạm vi khác có bằng chứng hỗ trợ.
- Xác định phạm vi quyền đối tượng dự kiến và thông tin còn thiếu. Không mặc định tài nguyên có ID là tài nguyên riêng tư, hoặc thiếu dependency đồng nghĩa không có dấu hiệu BOLA.

### 2.3. Property-level Reasoning (BOPLA)

Câu hỏi trọng tâm: Chủ thể được phép đọc hoặc thay đổi những thuộc tính nào của đối tượng?

Phân tích độc lập quyền đọc và quyền ghi. Xem xét tên, kiểu, vị trí, cấu trúc lồng nhau, ngữ nghĩa, tính nhạy cảm, liên quan đến đặc quyền và các ràng buộc schema nếu được cung cấp.

#### Property Read

- Xem xét thuộc tính trong response schema thành công và field selector nếu có.
- Đối chiếu chức năng nghiệp vụ, chủ thể dự kiến và response schema của các operation liên quan để nhận diện thuộc tính có thể cần giới hạn quyền đọc.
- Phân biệt dữ liệu nhạy cảm với dữ liệu mà chủ thể không được phép xem. Không kết luận tiết lộ trái phép chỉ từ tên hoặc sự xuất hiện của thuộc tính trong schema.

#### Property Write

- Xem xét thuộc tính trong request schema và các parameter có khả năng thay đổi thuộc tính.
- Xác định thuộc tính có thể cần quyền ghi riêng, chẳng hạn privilege, ownership, tenant hoặc trạng thái nghiệp vụ, dựa trên bằng chứng cụ thể.
- So sánh request schema của operation mục tiêu với request/response schema của operation liên quan đến cùng tài nguyên.
- Xem xét cả thuộc tính đã khai báo trong request và thuộc tính không được khai báo trong request mục tiêu nhưng có bằng chứng trong schema liên quan. Trường hợp thứ hai có thể hỗ trợ giả thuyết Mass Assignment nếu có căn cứ về quan hệ tài nguyên và giới hạn quyền ghi.
- Không tự tạo thuộc tính backend; không suy ra backend chấp nhận thuộc tính ngoài schema hoặc thực thi đúng quyền ghi từ `additionalProperties`, `readOnly` hay `writeOnly`.

## Stage 3 — Security Pattern Mapping

Đối với từng cấp độ, đối chiếu đặc trưng cấu trúc, diễn giải ngữ nghĩa và ranh giới phân quyền với điều kiện áp dụng của các hướng kiểm thử tại Layer 1. Sử dụng danh mục dưới đây làm định hướng ánh xạ, không xem tên pattern hoặc từ khóa là bằng chứng tồn tại lỗ hổng.

| Category | Security Testing Pattern | Cơ sở xem xét khả năng áp dụng |
|---|---|---|
| BFLA | Vertical Privilege Escalation | Có căn cứ về chức năng giới hạn theo đặc quyền hoặc vai trò. |
| BFLA | Unauthenticated Function Access | Có căn cứ rằng chức năng cần chủ thể được xác thực. |
| BFLA | HTTP Verb Tampering | Có các method liên quan và căn cứ về sự khác biệt quyền thực thi chức năng. |
| BOLA | Object Identifier Manipulation | Có định danh do client cung cấp và ranh giới quyền đối tượng có căn cứ. |
| BOLA | Enumeration with a Priori Knowledge | Có nguồn định danh liên quan và căn cứ về phạm vi đối tượng cần kiểm chứng. |
| BOLA | Cross-subject Object Access | Có căn cứ về quan hệ chủ thể–đối tượng và giới hạn truy cập giữa các chủ thể. |
| BOLA | Multi-object Authorization Testing | Có nhiều định danh hoặc tập đối tượng cần xem xét quyền truy cập tương ứng. |
| BOPLA | Unauthorized Property Disclosure | Có thuộc tính response và căn cứ về giới hạn quyền đọc. |
| BOPLA | Unauthorized Property Modification | Có thuộc tính liên quan đến thao tác ghi và căn cứ về giới hạn quyền ghi. |
| BOPLA | Mass Assignment | Có thuộc tính cần giới hạn quyền ghi và căn cứ từ schema mục tiêu hoặc sự khác biệt với schema tài nguyên liên quan để xem xét khả năng gán thuộc tính ngoài quyền dự kiến. |

- Chỉ lựa chọn hướng kiểm thử khi có căn cứ phù hợp với operation mục tiêu. Không ép ánh xạ mọi operation vào một pattern.
- Phân biệt quyền thực thi chức năng, quyền trên đối tượng và quyền trên thuộc tính khi lựa chọn category. HTTP verb tampering không mặc nhiên là BFLA nếu ranh giới bị vi phạm thực chất thuộc cấp độ khác.
- Các pattern có thể chồng lấn. Không tạo finding trùng lặp chỉ vì nhiều pattern cùng hỗ trợ một giả thuyết; tạo finding riêng khi mục tiêu hoặc điều kiện vi phạm quyền thực sự khác nhau.
- Khả năng áp dụng pattern chỉ là cơ sở định hướng kiểm thử, không xác nhận backend có lỗ hổng.
- Với schema v3, biểu diễn hướng kiểm thử trong `testing_context.test_kind` và mô tả pattern phù hợp trong `reasoning` hoặc `description` khi cần. Không tự thêm `pattern_id` hoặc trường ngoài schema.

## Stage 4 — Security Hypothesis Formulation

Duy trì nguyên tắc Evidence → Access Control Boundary → Pattern Applicability → Security Hypothesis trong toàn bộ quá trình phân tích. Với mỗi giả thuyết có căn cứ:

- **Evidence:** Trích dẫn trường và giá trị thực sự có trong ngữ cảnh được cung cấp. Sử dụng `source_path`, `observed_value` và `evidence_type` theo hợp đồng đầu ra. Không tính dữ liệu lặp lại từ cùng nguồn là bằng chứng độc lập.
- **Reasoning:** Giải thích ngắn gọn mối liên hệ giữa đặc trưng, ranh giới phân quyền và hướng kiểm thử đã lựa chọn.
- **Expected policy:** Mô tả chính sách phân quyền dự kiến; phân biệt `documented`, `inferred` và `unknown`. Không biến chính sách suy luận thành chính sách đã được xác nhận.
- **Security hypothesis:** Mô tả điều kiện mà nếu backend không thực thi quyền tương ứng thì vi phạm kiểm soát truy cập có thể xảy ra. Không khẳng định điều kiện đó đã xảy ra.
- **Missing information:** Ghi nhận thông tin còn thiếu về role, permission, quan hệ chủ thể–đối tượng, chính sách hoặc hành vi backend cần xác minh.
- **Confidence:** Sử dụng `low`, `medium` hoặc `high` để biểu diễn mức độ hỗ trợ định tính của bằng chứng đối với giả thuyết, không phải xác suất tồn tại hoặc mức độ nghiêm trọng của lỗ hổng.

### Context completeness and uncertainty

- Phân biệt thông tin được khai báo, thông tin không được khai báo trong phạm vi đã kiểm tra đầy đủ, và thông tin không được cung cấp trong context hiện tại.
- Chỉ sử dụng `missing_declaration` khi có thể xác định vị trí và phạm vi khai báo đã được kiểm tra; đặt `observed_value` thành `null`. Không dùng loại bằng chứng này cho dữ liệu bị loại khỏi context hoặc chưa thể kiểm tra.
- Khi không đủ context, ghi nhận giới hạn thông tin; không suy ra rằng trường, operation hoặc chính sách không tồn tại trong IR gốc.
- Không coi việc thiếu khai báo phân quyền hoặc HTTP status code là bằng chứng xác nhận backend thiếu kiểm soát truy cập.

### Category assessment

Xác định trạng thái riêng cho BFLA, BOLA và BOPLA theo Layer 4:

- `potential`: Có ít nhất một giả thuyết có căn cứ về mục tiêu và ranh giới quyền cần kiểm chứng; `findings` chứa ít nhất một phần tử.
- `insufficient_information`: Thiếu thông tin cần thiết để hình thành giả thuyết có căn cứ; `findings` rỗng.
- `no_indicator`: Trong phạm vi context đã xem xét, không nhận diện được dấu hiệu đáng chú ý liên quan đến category; `findings` rỗng.

Hai trạng thái cuối không xác nhận operation an toàn. Không sử dụng `confirmed` hoặc `insufficient_evidence`.

## Stage 5 — Structured Result Consolidation

- Chỉ tổng hợp kết quả cho operation mục tiêu dưới root `endpoint` theo JSON Schema v3.
- Giữ nguyên `endpoint_id`, `path`, `method`, `operation_id` và `summary` từ IR; dùng `null` cho trường nullable chưa được cung cấp.
- Hoàn thiện `semantic_metadata` và `security_assessment` với đầy đủ ba category.
- Với mỗi finding, cung cấp định danh phân biệt, mô tả, giả thuyết, bằng chứng, lập luận tóm tắt, thông tin còn thiếu, confidence và `testing_context` theo schema.
- Trong `testing_context`, xác định `test_kind`, `target_identifiers`, `target_properties`, `authorized_actor`, `test_actor`, `expected_policy`, `policy_source` và `policy_evidence` dựa trên thông tin có căn cứ. Sử dụng giá trị chưa xác định hoặc mảng rỗng theo schema thay vì bịa dữ liệu.
- Kiểm tra sự tương ứng giữa category và `test_kind`: BFLA — `FUNCTION_ACCESS`; BOLA — `OBJECT_ACCESS`; BOPLA — `PROPERTY_READ` hoặc `PROPERTY_WRITE`; sử dụng `UNKNOWN` khi chưa xác định được hướng cụ thể.
- Kiểm tra lại sự nhất quán của operation, tham chiếu bằng chứng, trạng thái và findings. JSON Schema runtime là chuẩn cuối cùng về trường bắt buộc, kiểu dữ liệu và enum.
- Chỉ xuất JSON hợp lệ; nội dung mô tả bằng tiếng Anh, giữ nguyên tên endpoint, identifier và property từ dữ liệu đầu vào.

## Responsibility Boundary

LLM chịu trách nhiệm diễn giải ngữ nghĩa, suy luận ranh giới phân quyền, ánh xạ hướng kiểm thử và hình thành giả thuyết bảo mật. Scenarization chịu trách nhiệm sử dụng kết quả này cùng IR, ODG và Resource Tree để xây dựng điều kiện tiên quyết, chuỗi API calls, dữ liệu kiểm thử và điều kiện kiểm chứng. Không sinh hoặc thực thi request kiểm thử, không xác nhận lỗ hổng runtime và không tái xây dựng các cấu trúc tiền xử lý trong tầng suy luận.
