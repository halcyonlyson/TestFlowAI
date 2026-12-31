# Đặc tả MVP TestFlow AI

Mục tiêu trong khoảng một ngày là demo quy trình quản lý kiểm thử thủ công cho An’s Pet, từ yêu cầu đến kết quả và lỗi có thể truy vết.

## Kiến trúc dự kiến

- React, Vite và Tailwind CSS cung cấp giao diện theo dự án. Giao diện gọi API JSON của FastAPI và tải CSV từ backend.
- Backend Python dùng Pydantic để kiểm tra dữ liệu và SQLAlchemy để lưu vào SQLite cục bộ. Backend kiểm tra trạng thái và quan hệ giữa các bản ghi trước khi ghi.
- Mock AI mặc định sinh dữ liệu xác định, chạy ngoại tuyến. Bộ tích hợp OpenAI API dùng cùng cấu trúc đầu ra và được kiểm thử bằng phản hồi giả lập. Không dùng khóa thật.
- Pytest kiểm tra logic nội bộ với dữ liệu cô lập.

Ngoài phạm vi có xác thực, RBAC, kiểm thử API tự động, phát hiện trùng lặp, phân tích tác động hồi quy và triển khai đám mây.

## Quy trình và mô hình dữ liệu dự kiến

Mỗi bảng có khóa chính `id`. Các trường kết thúc bằng `_id` là khóa ngoại. Mỗi bản ghi con thuộc đúng một bản ghi cha.

| Bảng | Trường chính | Quy tắc |
| --- | --- | --- |
| Project | name, description | Tạo và chọn dự án An’s Pet |
| Requirement | project_id, title, description | Ghi yêu cầu đã xác minh của dự án |
| TestCase | requirement_id, title, steps, expected_result, status | AI tạo Draft. Người kiểm thử sửa bản nháp rồi chọn Approved hoặc Rejected |
| Execution | test_case_id, result, actual_result, executed_at | Chỉ chạy thủ công ca Approved. Mỗi lần chạy tạo một dòng Pass hoặc Fail |
| Bug | execution_id, title, description, status | Tạo từ lần chạy Fail, chuyển từ Open sang Closed khi đã xác nhận sửa lỗi |

Người kiểm thử thực hiện các bước trên An’s Pet và nhập kết quả vào TestFlow AI. Lịch sử chạy giữ nguyên khi kiểm thử lại.

## Tiêu chí nghiệm thu MVP

1. Tạo dự án và yêu cầu, tải lại vẫn thấy dữ liệu. Dữ liệu hiển thị riêng theo dự án.
2. Mock AI sinh ít nhất một bản nháp có bước thực hiện và kết quả mong đợi từ yêu cầu. Phản hồi sai cấu trúc không được lưu.
3. Sửa và duyệt được bản nháp. Backend từ chối ghi kết quả cho ca Draft hoặc Rejected.
4. Ghi được Pass và Fail, tạo và đóng lỗi liên kết với lần Fail. Không tạo lỗi từ lần Pass.
5. Ma trận hiển thị mọi yêu cầu, kể cả yêu cầu chưa có ca kiểm thử hoặc chưa có ca APPROVED. Phân biệt kết quả hiện tại với lịch sử, giữ liên kết lỗi theo lần chạy. Hai báo cáo CSV theo dự án dùng UTF-8 BOM, bảo toàn tiếng Việt và vô hiệu hóa công thức trong dữ liệu nhập.
6. Dashboard hiển thị tổng yêu cầu, ca theo trạng thái duyệt, kết quả hiện tại, lỗi theo trạng thái và mức độ nghiêm trọng. Các tỷ lệ tuân theo quy tắc G5 bên dưới.
7. Pytest và build frontend thành công. Demo được luồng trên với Mock AI và ghi rõ kết quả thực tế đã kiểm tra trên An’s Pet.

## Quy tắc báo cáo G5

Phạm vi dự án theo liên kết hiện tại từ yêu cầu tới ca, lần chạy và lỗi. Mỗi ca APPROVED chỉ đóng góp tối đa một kết quả. Chọn lần chạy mới nhất có snapshot khớp toàn bộ trường nhập của ca hiện tại, gồm ID yêu cầu, tiêu đề, mô tả, điều kiện, các bước theo thứ tự, kết quả mong đợi, ưu tiên và loại kiểm thử. So sánh thời gian UTC rồi ID giảm dần. Nếu khôi phục đúng nội dung và duyệt lại, kết quả khớp trước đây được tính lại.

| Chỉ số | Tử số | Mẫu số |
| --- | --- | --- |
| Requirement Coverage | Yêu cầu có ít nhất một ca APPROVED | Tất cả yêu cầu |
| Execution Coverage | Ca APPROVED có kết quả hiện tại | Tất cả ca APPROVED |
| Pass Rate | PASS | PASS + FAIL |
| Blocked Rate | BLOCKED | PASS + FAIL + BLOCKED |

API trả phần trăm làm tròn đến hai chữ số thập phân. Mẫu số bằng 0 trả null, giao diện hiển thị N/A. Mọi lỗi được tính một lần theo trạng thái hiện tại kể cả lỗi từ lịch sử. Open Bugs gồm OPEN, IN_PROGRESS và REOPENED.
