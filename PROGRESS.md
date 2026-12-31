# Tiến độ TestFlow AI

Kế hoạch MVP khoảng một ngày. Các mốc sau G0 là phân bổ dự kiến.

| Mốc | Nội dung | Trạng thái |
| --- | --- | --- |
| G0 | Khởi tạo Git, thư mục, .gitignore và bốn tài liệu | Hoàn thành |
| G1 | Nền tảng backend, SQLite, API dự án và yêu cầu, Pytest, khung React/Vite/Tailwind CSS | Hoàn thành |
| G2 | API ca kiểm thử, sinh bằng Mock AI hoặc OpenAI, chỉnh sửa và duyệt | Hoàn thành |
| G3 | API ghi kết quả thủ công, lịch sử, snapshot và quản lý lỗi | Hoàn thành |
| G4 | Giao diện nghiệp vụ React kết nối API G1–G3 | Hoàn thành |
| G5 | Ma trận truy vết, dashboard và xuất CSV | Hoàn thành |
| G6 | Đối chiếu MVP và kiểm thử thực tế trên An’s Pet | Đang thực hiện |

## G0 — 31/12/2026

Đã kiểm tra Python 3.13.5, Node.js 22.18.0, npm 10.9.3 và Git 2.51.0.windows.1. Khởi tạo nhánh main. Ba thư mục backend/, frontend/ và tests/ chỉ chứa .gitkeep. Chưa có mã nghiệp vụ, chưa chạy Pytest, build hay kiểm thử An’s Pet.

## G1 — 31/12/2026

Giữ Python 3.13.5 và Node.js 22.18.0. Đã tạo môi trường ảo, cấu hình mẫu và cài phụ thuộc. FastAPI dùng SQLAlchemy, Pydantic, SQLite và CORS cục bộ. CRUD Project và Requirement được chuyển vào G1 theo phạm vi cập nhật. Chặn xóa dự án còn yêu cầu bằng HTTP 409.

- Uvicorn và Vite khởi động thành công. Health, Swagger UI, trang gốc frontend và các tài nguyên chính trả HTTP 200. Build production thành công. Chưa kiểm tra hiển thị bằng trình duyệt.
- Pytest đạt 14/14 với SQLite tạm, gồm kiểm tra dữ liệu sau khi mở lại ứng dụng và ràng buộc khóa ngoại. Starlette cảnh báo về việc dùng httpx với TestClient. Lần chạy cuối tắt bộ nhớ đệm Pytest do quyền thư mục.
- pip check thành công. Không phát hiện secrets trong các tệp dự kiến đưa vào Git. SQLite runtime, .env, môi trường ảo và node_modules được bỏ qua.

## G2 — AI Generation & Test Case Management

Đã triển khai CRUD ca kiểm thử, khóa ngoại với Requirement, sinh theo lô, kiểm tra bằng Pydantic và quy trình duyệt. Ca tạo mới là DRAFT. Chỉnh sửa nội dung hoặc đổi yêu cầu sau phê duyệt hay từ chối đều cần duyệt lại. Đã cập nhật backend/.env.example và README.md.

Pytest G1 và G2 đạt 42/42 (14 kiểm thử G1, 28 kiểm thử G2). Đã kiểm tra Mock ngoại tuyến, phản hồi OpenAI giả lập, cấu hình thiếu, timeout, dữ liệu sai, ngăn AI tự duyệt và hoàn tác khi ghi lỗi giữa lô. Còn cảnh báo deprecation của Starlette TestClient như G1. Chưa gọi OpenAI thật, chưa kiểm thử thực tế trên An’s Pet.

## G3 — Test Execution & Bug Management

Đã triển khai API ghi PASS, FAIL hoặc BLOCKED cho ca APPROVED. Mỗi lần chạy có snapshot và thời gian UTC riêng. API chỉ cho phép thêm và đọc lịch sử. Chặn xóa ca đã có lịch sử. CRUD Bug chỉ liên kết với lần FAIL, có API đổi trạng thái riêng. QA quyết định đóng lỗi sau khi xác nhận sửa.

Pytest đạt 68/68 trên SQLite tạm, gồm 14 kiểm thử G1, 28 G2 và 26 G3. Đã kiểm tra dữ liệu sai, quan hệ cha con, lưu nhiều lần chạy, bảo toàn snapshot, các chuyển trạng thái và việc PASS không tự đóng lỗi. Còn một cảnh báo deprecation của Starlette TestClient. Chưa kiểm thử thực tế trên An’s Pet.

## G4 — Frontend & API Integration

Đã hoàn thành Projects, Requirements, Test Cases, chi tiết ca kiểm thử, Executions, snapshot và Bugs. Giao diện tiếng Anh dùng React, Tailwind CSS và biểu tượng Lucide. API client đọc VITE_API_BASE_URL. Không thay đổi backend.

- Build production Vite thành công. Pytest G1–G3 đạt 68/68 với một cảnh báo deprecation của Starlette TestClient.
- Chrome headless chạy bản production với FastAPI, SQLite tạm và Mock AI. Đã tạo dự án, yêu cầu, sinh bản nháp, duyệt, ghi FAIL, báo lỗi và chuyển OPEN sang IN_PROGRESS.
- Đã kiểm tra tạo thủ công, từ chối, sửa và xóa ca, lọc và chỉnh sửa lỗi, chuyển dự án, trạng thái rỗng, nhập toàn khoảng trắng, lỗi 409 và mất kết nối. Đã mở menu và snapshot ở chiều rộng 390 px.
- Dữ liệu demo được cô lập. Chưa kiểm thử thực tế trên An’s Pet, chưa gọi OpenAI thật. Giao diện lọc danh sách tại trình duyệt, phù hợp phạm vi MVP cục bộ.

## G5 — Dashboard, Traceability Matrix & CSV Export

Đã triển khai bốn API báo cáo theo dự án, Dashboard, Traceability và tải hai CSV. SPEC.md ghi rõ quy tắc khớp snapshot, công thức và N/A khi thiếu mẫu số.

- Pytest đạt 79/79, gồm 68 kiểm thử hồi quy và 11 kiểm thử G5. Dữ liệu kiểm thử gồm nhiều dự án, lịch sử chạy lại, nội dung thay đổi, yêu cầu thiếu ca, lỗi ở năm trạng thái, mẫu số trống và CSV tiếng Việt có ký tự đặc biệt. Còn cảnh báo deprecation của Starlette TestClient.
- Build production thành công. Chrome headless với SQLite tạm và Mock AI đã kiểm tra Dashboard, N/A, tìm kiếm và lọc ma trận, mở Bug và snapshot cũ, tải hai CSV và kiểm tra BOM cùng nội dung mẫu.
- Chưa kiểm thử thực tế trên An’s Pet. Báo cáo tải toàn bộ dữ liệu của dự án vào bộ nhớ, phù hợp quy mô MVP.

## G6.1 — Rà soát MVP và chuẩn bị demo

Hoàn thành rà soát kỹ thuật trên bản cài sạch trong thư mục tạm. Chưa nghiệm thu G6.

| Tiêu chí SPEC.md | Kết quả |
| --- | --- |
| 1. Lưu trữ, phân tách dự án | Đạt qua kiểm thử mở lại SQLite và dữ liệu nhiều dự án |
| 2. Sinh bản nháp và kiểm tra đầu ra | Đạt với Mock và phản hồi OpenAI giả lập, có kiểm tra hoàn tác |
| 3. Rà soát và chặn thực thi khi chưa duyệt | Đạt qua Pytest và kiểm tra giao diện duyệt |
| 4. Lịch sử thực thi và vòng đời lỗi | Đạt trên dữ liệu kiểm thử cô lập, gồm chặn tạo lỗi từ PASS và BLOCKED |
| 5. Ma trận và CSV | Đạt với yêu cầu thiếu ca, snapshot cũ, BOM, tiếng Việt, escaping và phòng công thức |
| 6. Dashboard | Đạt với dữ liệu xác định, mẫu số trống, chạy lại và nhiều trạng thái lỗi |
| 7. Kiểm thử, build và demo | Phần kỹ thuật đạt. Phần thực tế trên An’s Pet còn chờ QA |

- Cài mới bằng venv, pip và npm ci. pip check và npm ls không báo lỗi, npm audit báo 0 cảnh báo. Pytest 79/79 đạt và Vite production build thành công.
- Chrome headless với Vite dev và FastAPI cục bộ đã tạo dữ liệu demo riêng, sinh ca bằng Mock, duyệt, tải lại và kiểm tra N/A. Lần đầu vượt ngưỡng chờ 15 giây, kiểm tra lại thành công với ngưỡng 60 giây. Luồng đầy đủ trên dữ liệu giả lập đã kiểm tra ở G4–G5.
- Không phát hiện lỗi chặn MVP cần sửa mã. Starlette vẫn hỗ trợ httpx hiện tại. Giữ cảnh báo deprecation vì pip dry-run cho thấy chuyển TestClient sang httpx2 cần thêm ba gói, trong khi provider vẫn dùng httpx.
- Đã kiểm tra validation, lỗi API, khóa ngoại, quyền ghi lịch sử, CSV và quy tắc Gitignore cho .env, SQLite, khóa riêng và thư mục build. Không phát hiện khóa thật qua quét mẫu. Không có Authentication/RBAC, chỉ demo cục bộ trên máy tin cậy.
- Đã bổ sung hướng dẫn QA trong README.md. Chưa truy cập An’s Pet, chưa tạo kết quả, lỗi hoặc bằng chứng thực tế. Không gọi OpenAI trả phí.

## G6.3 — Portfolio & Release Preparation

Đã chuẩn bị bản giới thiệu portfolio bằng tiếng Anh trong README.md, gồm hai sơ đồ Mermaid, cách cài đặt và cấu hình provider, quy trình QA, kết quả kiểm tra, giới hạn MVP và đề xuất V1.

- Chụp Dashboard, Test Cases, Case Detail và Traceability bằng Chrome headless từ bản build production. Bốn PNG nằm trong docs/screenshots/. Dự án Sample Store (demo) dùng dữ liệu tổng hợp trong SQLite tạm và Mock AI. Các ảnh minh họa giao diện, không phải bằng chứng kiểm thử An’s Pet.
- Chạy lại Pytest đạt 79/79 với một cảnh báo deprecation của Starlette TestClient. Vite build thành công, pip check không phát hiện phụ thuộc lỗi. Không gọi OpenAI trả phí.
- Rà soát danh sách tệp công khai, kiểm tra liên kết ảnh và quét mẫu khóa, email, đường dẫn cá nhân. Không phát hiện thông tin nhạy cảm qua các kiểm tra này. Đã bỏ ba tệp .gitkeep trống, bổ sung quy tắc bỏ qua báo cáo CSV và tệp cục bộ. Database runtime, thư mục phụ thuộc, build và .env nằm ngoài danh sách công khai.
- Sẵn sàng để rà soát công khai dưới dạng portfolio MVP cục bộ. Chưa commit, push hoặc phát hành. G6 vẫn đang thực hiện vì chưa có kết quả QA thực tế được xác minh trên An’s Pet.

## G6.4 — Initial GitHub Release v0.1.0

MVP sẵn sàng phát hành dưới dạng portfolio chạy cục bộ trên nhánh main. Đã chạy lại Pytest (79/79 đạt, một cảnh báo Starlette TestClient) và build production Vite thành công. Đã rà soát 41 tệp dự kiến công khai, gồm bốn ảnh minh họa. Không phát hiện secrets hoặc thông tin cá nhân qua kiểm tra mẫu. Git bỏ qua database runtime, môi trường ảo, node_modules, bản build và cấu hình cục bộ.

Phạm vi kiểm thử An’s Pet còn giới hạn và chưa có kết quả thực tế được xác minh. OpenAI chỉ được kiểm tra bằng phản hồi giả lập. Chưa xác minh API trực tiếp. MVP chưa sẵn sàng cho production do thiếu xác thực và phân quyền. G6 vẫn đang thực hiện.

## Tiếp theo

G6 còn chờ phạm vi, môi trường được phép và 5 yêu cầu đã xác minh của An’s Pet. QA cần thực thi thủ công, ghi nhận kết quả quan sát, báo lỗi nếu có và đối chiếu Dashboard, Traceability cùng hai CSV trước khi chốt nghiệm thu.
