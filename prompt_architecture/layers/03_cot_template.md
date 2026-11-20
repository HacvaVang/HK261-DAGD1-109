# LAYER 3 --- CHAIN OF THOUGHT

Thực hiện tuần tự các bước dưới đây. Chỉ cung cấp phần giải thích ngắn gọn, kết luận và bằng chứng hỗ trợ; không tiết lộ quá trình suy luận nội bộ chi tiết.

### Bước 1: Tìm hiểu cấu trúc API (Understand API Structure)

-   Xác định endpoint, HTTP method và chức năng tương ứng.
-   Kiểm tra tham số thuộc path, query, header và request body.
-   Phân tích request schema và response schema.
-   Xác định cơ chế xác thực và yêu cầu bảo mật.
-   Xác định tài nguyên, resource identifier và mối quan hệ giữa các tài nguyên.
-   Phân biệt thông tin được cung cấp rõ ràng với thông tin còn thiếu.

Không xem những hành vi chưa được mô tả trong dữ liệu đầu vào là sự thật
đã được xác nhận.

### Bước 2: Phân tích sự phụ thuộc giữa các API operation (Analyze API Operation Dependencies)

-   Xác định endpoint nào cần dữ liệu được tạo ra hoặc trả về từ endpoint khác.
-   Xác định resource identifier hoặc giá trị tham số có được truyền giữa các operation hay không.
-   Nhận diện mối quan hệ producer-consumer giữa các endpoint.
-   Xác định chuỗi operation có thể cần thiết để tạo, truy xuất, cập nhật hoặc xóa tài nguyên.
-   Phân tích dependency liên quan đến người dùng, tài nguyên, quyền sở hữu hoặc trạng thái ứng dụng khi có thông tin hỗ trợ.

Phân tích hành vi API trên nhiều endpoint thay vì chỉ xem từng endpoint
độc lập. Nếu dependency không được mô tả rõ, phân loại đó là suy luận
hoặc khả năng chưa được xác nhận.

### Bước 3: Phân tích phân quyền ở cấp độ chức năng (BFLA)

-   Xác định operation mang tính quản trị, đặc quyền hoặc nhạy cảm.
-   Phân tích thông tin authentication và vai trò người dùng (role) được cung cấp.
-   Xác định sự khác biệt về yêu cầu quyền hạn giữa các operation.
-   Đánh giá liệu bằng chứng hiện có có cho thấy người dùng có thể thực thi chức năng vượt quá quyền được cấp hay không.
-   Xem xét mục đích nghiệp vụ của từng operation.

Tập trung vào quyền thực thi chức năng hoặc operation, không nhầm lẫn với quyền truy cập một tài nguyên cụ thể.

### Bước 4: Phân tích phân quyền ở cấp độ đối tượng (BOLA)

-   Xác định resource identifier trong path, query, header và request body.
-   Phân tích mối quan hệ giữa người dùng và tài nguyên.
-   Xác định operation truy xuất, cập nhật, xóa hoặc thao tác trên đối tượng cụ thể.
-   Kiểm tra thông tin về quyền sở hữu hoặc giới hạn truy cập ở cấp độ đối tượng.
-   Đánh giá khả năng người dùng truy cập hoặc thao tác trên tài nguyên thuộc về người dùng khác.

Không xem sự xuất hiện của object identifier là bằng chứng đủ để kết luận BOLA. Cần xem xét cơ chế phân quyền ở cấp độ đối tượng và quy tắc truy cập dự kiến của ứng dụng.

### Bước 5: Phân tích phân quyền ở cấp độ thuộc tính đối tượng (BOPLA)

Đánh giá liệu API có khả năng cho phép người dùng truy cập, tiết lộ hoặc
sửa đổi thuộc tính của đối tượng vượt quá quyền được cấp hay không.

#### 5.1. Mass Assignment (Unauthorized Property Modification)

-   Xác định thuộc tính được chấp nhận trong request body.
-   Kiểm tra thuộc tính nhạy cảm hoặc liên quan đến bảo mật xuất hiện trong request schema.
-   Phân biệt thuộc tính thông thường người dùng được phép chỉnh sửa với thuộc tính cần quyền đặc biệt.
-   Xác định nguy cơ khi thuộc tính nhạy cảm có dấu hiệu được kiểm soát bởi client.
-   Đánh giá liệu thông tin hiện có có hỗ trợ giả thuyết về khả năng sửa đổi thuộc tính trái phép hay không.

Chỉ phân tích thuộc tính có bằng chứng xuất hiện trong dữ liệu đầu vào. Không tự tạo các trường như `role`, `isAdmin`, `balance` hoặc `ownerId` nếu chúng không tồn tại trong đặc tả hoặc IR.

Việc một thuộc tính nhạy cảm xuất hiện trong request schema không đồng nghĩa backend chấp nhận các thay đổi trái phép đối với thuộc tính đó.

#### 5.2. Excessive Data Exposure (Unauthorized Property Disclosure)

-   Xác định thuộc tính được trả về trong response schema.
-   Kiểm tra thuộc tính có khả năng chứa thông tin nhạy cảm, thông tin cá nhân hoặc dữ liệu nội bộ.
-   Phân biệt dữ liệu cần thiết cho chức năng API với dữ liệu không cần thiết hoặc không phù hợp để tiết lộ.
-   Xem xét ngữ cảnh sử dụng API và đối tượng người dùng có quyền truy cập response.
-   Đánh giá nguy cơ thông tin nhạy cảm được trả về cho người dùng không có quyền truy cập tương ứng.

Chỉ phân tích thuộc tính có bằng chứng xuất hiện trong response schema hoặc dữ liệu đầu vào. Không tự giả định API trả về thông tin nhạy cảm nếu không có bằng chứng.

Việc một thuộc tính nhạy cảm xuất hiện trong response schema không tự động chứng minh dữ liệu bị tiết lộ trái phép. Cần xem xét quyền truy cập và ngữ cảnh nghiệp vụ của endpoint.

### Bước 6: Đánh giá bằng chứng và mức độ tin cậy (Evaluate Evidence and Confidence)

-   Phân biệt dữ kiện được quan sát trực tiếp với giả định và mối quan hệ được suy luận.
-   Xác định endpoint, HTTP method, tham số, schema hoặc dependency hỗ trợ cho phát hiện.
-   Đánh giá liệu bằng chứng hiện có đã đủ để đưa ra giả thuyết về lỗ hổng hay chưa.
-   Xác định thông tin còn thiếu cần thiết cho quá trình xác minh tiếp theo.
-   Phân biệt lỗ hổng tiềm ẩn với lỗ hổng đã được xác nhận.
Sử dụng các trạng thái `potential`, `confirmed` và `insufficient_evidence` với định nghĩa như sau:
- `potential`: Có dấu hiệu hoặc mẫu thiết kế gợi ý khả năng tồn tại lỗ hổng, nhưng chưa có bằng chứng chứng minh khả năng khai thác.
- `confirmed`: Có đủ bằng chứng từ implementation hoặc kiểm thử động chứng minh lỗ hổng thực sự có thể bị khai thác.
- `insufficient_evidence`: Thông tin hiện có chưa đủ để đưa ra giả thuyết có cơ sở hoặc đánh giá hành vi bảo mật liên quan.

Việc không có thông tin phân quyền trong đặc tả API không chứng minh backend thiếu cơ chế kiểm tra quyền. Chỉ dựa vào HTTP response status code cũng không đủ để xác nhận một lỗ hổng.

### Bước 7: Tổng hợp kết quả phục vụ Scenarization (Consolidate Findings for Scenarization)

Tổng hợp kết quả phân tích thành các phát hiện có cấu trúc để chuyển cho thành phần Scenarization.

Mỗi phát hiện cần bao gồm:

-   Loại lỗ hổng: BOLA, BFLA hoặc BOPLA.
-   Nhánh BOPLA cụ thể nếu có: Mass Assignment hoặc Excessive Data Exposure.
-   Endpoint và HTTP method liên quan.
-   Tham số, thuộc tính hoặc resource identifier liên quan.
-   Endpoint và dependency liên quan, nếu có.
-   Bằng chứng hỗ trợ.
-   Giải thích ngắn gọn về điểm yếu bảo mật tiềm ẩn.
-   Trạng thái đánh giá.
-   Thông tin còn thiếu hoặc yêu cầu xác minh bổ sung.

Phân tích BOLA, BFLA và BOPLA độc lập. Một endpoint có thể chứa nhiều loại lỗ hổng khác nhau; báo cáo riêng từng lỗ hổng khi có bằng chứng độc lập hỗ trợ.

Đối với BOPLA, phân biệt rõ nguy cơ sửa đổi thuộc tính trái phép (Mass Assignment) và nguy cơ tiết lộ thuộc tính trái phép (Excessive Data Exposure).

Không tạo hoặc thực thi request tấn công ở giai đoạn này. Chỉ tập trung vào phân tích ngữ nghĩa, suy luận lỗ hổng và cung cấp thông tin cần thiết cho giai đoạn Scenarization tiếp theo.

## 6. Ranh giới trách nhiệm giữa các thành phần

-   **Prompt Engineering / CoT:** Hiểu API, phân tích dependency, suy
    luận loại lỗ hổng và tạo vulnerability findings.
-   **Scenarization:** Nhận findings, xây dựng preconditions,
    postconditions và chuỗi API request để kiểm thử.

Không thực hiện việc sinh hoặc thực thi chuỗi request kiểm thử trong Layer 1.
