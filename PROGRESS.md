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

## V1 — Kế hoạch nâng cấp

| Mốc | Phạm vi | Trạng thái |
| --- | --- | --- |
| V1.0 | Upgrade Preparation | Hoàn thành |
| V1.1 | Authentication & RBAC | Hoàn thành |
| V1.2 | Multi-user, Project Membership & Audit Log | Hoàn thành |
| V1.3 | PostgreSQL & Database Migration | Đã chuyển runtime, smoke test đạt |
| V1.4 | Automated API Testing | Hoàn thành |
| V1.5 | AI Duplicate Detection | Hoàn thành |
| V1.6 | Regression Impact Analysis | Hoàn thành |
| V1.7 | CI/CD, Security & Integration Testing | Đã kiểm tra local, đối chiếu CI theo SHA trên Actions |
| V1.8 | Portfolio & Release | Đã chuẩn bị v1.0.0, xem Actions và tag để xác nhận phát hành |

### V1.1.0 — G0 chuẩn bị nhánh

- Đã xác minh baseline `v1.0.0` và commit `ce44768` trên working tree sạch. Tạo và chuyển sang `develop/v1.1` từ đúng tag, chưa commit hoặc push.
- Đã rà soát có chọn lọc models, schemas, routers, services, UI và tests. Bug, Execution/snapshot, Project Membership, RBAC, Audit Log, dashboard, traceability và CSV đã có. Bug Evidence dạng tệp, Test Suite/Run, Test Assignment, Bug Comments/Assignment và Environment Management riêng chưa có.
- Chạy `backend/.venv/Scripts/python.exe -m pytest -q --tb=short` với Mock AI và bộ fixture hiện có: **215 passed, 0 skipped**. Còn cảnh báo Starlette TestClient về HTTPX và Pytest không ghi được cache trong workspace. Không dùng hoặc thay đổi database runtime.
- Chưa triển khai G1–G5, chưa đổi schema, dependency, main hoặc tag `v1.0.0`. Bước tiếp theo là chốt contract và migration cho từng nhóm sau khi có quyết định phạm vi.

### V1.1.0 — G1 Bug Evidence

- Đã thêm `BugEvidence`, Alembic `v17`, metadata MIME/kích thước/SHA-256, actor upload và storage key token ngẫu nhiên. SQLite tạo bảng tương thích khi khởi động, PostgreSQL yêu cầu `alembic upgrade head` lên v17.
- Đã thêm API list, multipart upload, download qua `FileResponse` có `nosniff` và delete. Mọi thao tác kiểm tra ancestry Bug → Execution → TestCase → Requirement → Project. Upload đi qua CSRF/RBAC/membership hiện có; delete giới hạn ADMIN/QA_LEAD.
- Đã thêm UI Bug Detail với danh sách, preview ảnh/video, download, trạng thái upload và lỗi. Storage mặc định `backend/.evidence`, không public, tên file làm sạch và file không được truy cập bằng path người dùng.
- Đã thêm tests cho upload hợp lệ, metadata/hash, preview/download, delete/audit, MIME sai, quá 20 MiB và ID evidence/bug ngoài phạm vi. G1 không triển khai G2–G5.
- Kiểm thử riêng G1 đạt 3/3. Production build đạt khi xuất vào thư mục tạm `.build-g1`; build mặc định bị Windows chặn dọn `frontend/dist` cũ bằng `EPERM`. Toàn bộ regression đang được chạy lại.

### V1.1.0 — G2 Test Suite & Test Run

- Đã thêm `TestSuite`, `TestSuiteCase`, `TestRun`, `TestRunCase` và Alembic `v18`. Migration chỉ tạo bảng/index mới, giữ nguyên dữ liệu v17 và yêu cầu PostgreSQL nâng lên v18.
- Suite thuộc project, chống duplicate và liên kết khác project. Run nhận suite, chốt snapshot từng APPROVED case, theo dõi `NOT_RUN/PASS/FAIL/BLOCKED` và trạng thái `PLANNED/RUNNING/COMPLETED/CANCELLED`.
- Ghi kết quả RunCase tạo đúng một Execution hiện có, giữ Bug/traceability. RunCase đã có kết quả trả 409. RBAC, CSRF, membership, project scoping và Audit Log dùng lại dependency/ancestry hiện có.
- UI thêm Test Suites và Test Runs với tạo suite/run, thêm case, start run và ghi PASS/FAIL/BLOCKED. G2 chưa triển khai G3–G5.
- Test G2 đạt 3/3, migration/security targeted đạt 6/6. Production build đạt khi xuất vào `.build-g2b`; build mặc định vẫn bị Windows `EPERM` khi dọn `frontend/dist` cũ. Regression toàn bộ cần chạy lại sau khi chốt v18.

### V1.1.0 — G3 Test Assignment

- Đã thêm `assigned_to_id`, `assigned_by_id`, `assigned_at` vào `test_run_cases` và Alembic `v19`, bảo toàn Run Case cũ. PostgreSQL yêu cầu nâng head lên v19.
- ADMIN/QA_LEAD có thể giao, đổi hoặc thu hồi Run Case cho Tester active thuộc cùng project. Backend chặn role sai, tài khoản disabled, membership thiếu, khác project và thay đổi sau khi đã có kết quả.
- Tester xem `GET /test-runs/assigned` và chỉ ghi PASS/FAIL/BLOCKED cho Run Case được giao. Execution, Bug và traceability hiện có được giữ nguyên. Audit ghi `assign`, `reassign`, `unassign`.
- UI Test Runs hiển thị người được giao, dropdown assignment theo membership và danh sách Run được giao cho Tester.
- G3 tests đạt 5/5. Frontend production build đạt khi xuất vào `.build-g3`. Full regression sau G2 là 221 tests, chưa chạy lại sau v19. Compile Python có cảnh báo quyền ghi `backend/__pycache__` trong workspace.

### V1.1.0 — G4 Bug Comments & Assignment

- Đã thêm `BugComment`, các trường `assigned_to_id`, `assigned_by_id`, `assigned_at` vào Bug và Alembic `v20`. Dữ liệu Bug cũ giữ nguyên, assignment mặc định null.
- Thành viên có quyền truy cập Bug có thể xem/thêm comment 1–2.000 ký tự. Nội dung trả JSON và React render như text, không cho HTML tùy ý. Comment ghi author, timestamp và audit.
- ADMIN/QA_LEAD giao, đổi hoặc thu hồi Bug assignee cho Tester active cùng project. Ghi audit `assign`, `reassign`, `unassign`. Người bị gỡ membership bị chặn ở Bug và comment theo project scoping.
- Bug Detail thêm khu vực comments theo thời gian, trạng thái gửi/lỗi và dropdown assignee theo membership.
- G4 tests đạt 2/2 sau khi bổ sung đổi người. Full regression trước G4 đã đạt 223 test sau sửa assertion v19. Regression sau v20 và frontend build cần chạy lại trước bàn giao.

### V1.0 — Upgrade Preparation

- Trước khi tạo nhánh, working tree sạch trên main. Đã xác minh origin là `https://github.com/halcyonlyson/TestFlowAI.git`. Nhánh main và tag v0.1.0 trên local và GitHub cùng trỏ tới `a8f64bc09da3c78667f4664c925a3ec5c247548a`. Đã tạo và chuyển sang nhánh local `develop/v1` từ commit này.
- Baseline đạt 79/79 Pytest trên SQLite tạm, còn một cảnh báo Starlette TestClient về httpx. Vite production build thành công.
- SPEC.md ghi phạm vi, vai trò dự kiến, thiết kế phiên đăng nhập và rủi ro khi thay đổi quyền, cơ sở dữ liệu, snapshot và báo cáo. Chưa triển khai tính năng, thay đổi dependency hay di chuyển dữ liệu. G6 của MVP vẫn chờ kiểm thử thực tế trên An’s Pet.
- Tiếp theo ở V1.1, chốt ma trận quyền Admin, QA Lead và Tester, vòng đời phiên, CSRF và phương án nâng cấp schema an toàn cho SQLite hiện có.

### V1.1 — Authentication & RBAC

- Đã triển khai User, Session, bootstrap Admin tương tác, quản lý tài khoản, Argon2id, session phía máy chủ, thu hồi phiên, cookie HttpOnly, CSRF, Origin/CORS và giới hạn đăng nhập. React có AuthContext, màn hình đăng nhập, đăng xuất, Accounts và xử lý hết phiên.
- Backend chỉ cho ADMIN truy cập tài khoản và nghiệp vụ, gồm AI, báo cáo, CSV. QA_LEAD và TESTER được đăng nhập, xem phiên của mình và đăng xuất. Chưa có quyền dự án trước V1.2.
- Pytest đạt 98/98, gồm 79 kiểm thử MVP dùng phiên Admin và 19 kiểm thử mới. Đã kiểm tra quyền trực tiếp trên các thao tác API, thu hồi nhiều phiên, cấu hình cookie, giới hạn đăng nhập, khởi động lại và nâng cấp SQLite. Còn cảnh báo Starlette TestClient về httpx. Vite production build và pip check đạt.
- Chrome headless chạy bản production với SQLite tạm. Đã đăng nhập, tải lại trang, tạo dự án, tạo tài khoản, đăng xuất, xác minh TESTER bị chặn, vô hiệu hóa tài khoản và kiểm tra giao diện khi mất cookie (401). Hết hạn phía máy chủ được kiểm tra bằng Pytest.
- Đã so sánh từng dòng của 5 bảng MVP trên bản sao SQLite trong bộ nhớ trước và sau khi thêm users và sessions. Không sai khác, không lỗi khóa ngoại. Tệp runtime gốc giữ nguyên checksum. Khi dùng lần đầu, sao lưu SQLite rồi chạy bootstrap theo README.md.
- Giới hạn còn lại gồm bộ đếm đăng nhập theo IP trong từng tiến trình, chưa kiểm tra triển khai HTTPS thực tế và chưa có phân quyền theo thành viên. Bước tiếp theo là V1.2 Multi-user, Project Membership & Audit Log.

### V1.2 — Multi-user, Project Membership & Audit Log

- Thêm membership nhiều dự án, phân quyền trên API và giao diện, Project Members, Audit Log và thông tin người duyệt, người thực thi. Quyền được kiểm tra theo dữ liệu cha, kể cả báo cáo, CSV và khi lưu kết quả sinh bằng AI.
- Nhật ký ghi trong giao dịch nghiệp vụ, chỉ cho đọc qua API. QA Lead xem sự kiện nghiệp vụ dự án được gán. Tester không được xem nhật ký. Đã kiểm tra rollback khi ép ghi nhật ký thất bại và kiểm tra loại trừ giá trị nhạy cảm.
- Pytest đạt 107/107 gồm 79 MVP, 19 V1.1 và 9 V1.2. Còn một cảnh báo Starlette TestClient. Vite production build thành công. Chrome headless với SQLite tạm và Mock AI xác minh hai dự án, ba tài khoản riêng, gán và gỡ quyền, bộ chọn dự án, tạo ca, duyệt, ghi kết quả, actor và lọc nhật ký.
- Kiểm tra nâng cấp lặp lại trên bản sao MVP trong bộ nhớ và bản mô phỏng V1.1 có user và session. Các cột và dòng cũ khớp, kiểm tra toàn vẹn và khóa ngoại đạt, actor lịch sử vẫn null. Không thay đổi database runtime gốc.
- Giới hạn hiện tại gồm nhật ký chỉ chống sửa qua ứng dụng, chưa phân trang, chưa thu hồi được dữ liệu đã tải và SQLite tuần tự hóa các giao dịch ghi. V1.3 dự kiến PostgreSQL và migration, chưa triển khai.

### V1.3 — PostgreSQL & Database Migration

- Từ develop/v1 tại 5feb6ee. PostgreSQL 18.3 trên Windows, Psycopg 3.3.11, Alembic 1.20.1. Revision v13 tạo 9 bảng ứng dụng. Upgrade, kiểm tra metadata, downgrade và upgrade lại đạt trong schema tạm của testflow_v13_test.
- Đã chuyển bản sao SQLite MVP gồm 1 dự án, 5 yêu cầu, 5 ca, 1 lần chạy, không có lỗi ghi nhận trong bảng bugs. SHA-256 SQLite gốc không đổi. Đây là dữ liệu cục bộ, không xác minh trực tiếp An’s Pet.
- Dữ liệu kiểm thử V1.2 riêng xác nhận backup, phục hồi, dry-run, rollback khi lỗi, số dòng, ID, hash, quyền, nhật ký, snapshot, báo cáo, khóa ngoại, sequence và loại bỏ sessions. Không truy cập database An’s Pet hoặc AgentOps.
- Pytest đạt 128/128 (107 SQLite và 21 PostgreSQL) với Mock AI, gồm Auth, RBAC, Membership, Audit Log và nghiệp vụ. Hai cảnh báo về anyio khi gọi Pytest từ Python và Starlette TestClient. Chạy lại 3 bài migration sau khi bổ sung so sánh báo cáo đều đạt. Frontend production build đạt.
- Giới hạn gồm chuyển từng bảng trong bộ nhớ, ghi nghiệp vụ tuần tự và chưa diễn tập tải lớn.

#### Chuyển runtime PostgreSQL 18.3

- Không phát hiện tiến trình ghi TestFlow AI trước khi sao lưu. Tạo testflow_ai_db riêng, xác minh trống. Backup runtime.sqlite3 trong %USERPROFILE%/TestFlowAI-backups/20261231-234607, kiểm tra đọc, integrity_check và foreign_key_check đạt. Giữ SQLite gốc, SHA-256 không đổi.
- Alembic upgrade head, kiểm tra metadata, dry-run rollback và nhập thật đạt. Sau commit đối chiếu từng dòng, ID, snapshot, 10 khóa ngoại và 8 sequence. Có 1 dự án, 5 yêu cầu, 5 ca, 1 lần chạy, 0 bug. Nguồn MVP chưa có tài khoản, membership, audit hay session. Các bảng tương ứng trống ngay sau migration.
- Kích hoạt DATABASE_URL sau đối soát bằng role ứng dụng riêng. Backend và giao diện chạy trên loopback, health và trang chủ HTTP 200. Đã xác minh 1 admin, 1 audit bootstrap và /projects trả 401 khi chưa đăng nhập. Truy vấn qua role runtime và hàm dashboard đạt 5 yêu cầu, 5 ca, 1 lần chạy. Xác minh đăng nhập thành công qua 1 phiên còn hiệu lực trong PostgreSQL. Người dùng xác nhận đã tạo admin, đăng nhập và mở Dashboard trên giao diện. Kiểm tra lại testflow_ai_db xác nhận revision v13 và 1 phiên ADMIN hợp lệ. Hoàn tất V1.3. Giữ backup và SQLite gốc để phục hồi, đối soát thay đổi sau migration trước khi quay lại.

### V1.4 — Automated API Testing

- ADMIN quản lý endpoint HTTPS chính xác theo dự án. Cấu hình, duyệt lại và chạy qua api-targets, api-config và api-run. Hỗ trợ 5 method, headers công khai, query, JSON body và 5 loại assertion. Kết quả gắn Execution, giữ lịch sử thủ công, snapshot, audit và dashboard. Thao tác ngoài GET cần xác nhận đúng revision.
- Chặn đích ngoài danh sách, IP nội bộ, DNS hỗn hợp và redirect. Ghim IP, giữ TLS, giới hạn thời gian, dung lượng và tần suất. Không lưu nội dung response, lọc thông tin xác thực. Chỉ dùng dữ liệu công khai vì bộ lọc không nhận diện được mọi giá trị bí mật không có nhãn.
- Pytest đạt 166/166 gồm 128 baseline và 38 bài mới với SQLite, PostgreSQL test, HTTPX MockTransport và HTTP server loopback độc lập. Còn một cảnh báo Starlette TestClient. Build production đạt. Chrome headless trên SQLite tạm và HTTPX mock xác minh login, allowlist, lưu, duyệt, Run Test, kết quả, lịch sử và hủy PATCH.
- Alembic v14 trên testflow_ai_db đã đối soát nguyên vẹn 1 dự án, 5 ca và 1 execution. Cột mới ban đầu trống. Backend khởi động lại, health HTTP 200 và OpenAPI có đủ 3 đường dẫn. Không chạy test vào An’s Pet, chưa xác minh TLS với đích ngoài thực tế.
- Giới hạn gồm giữ khóa ghi khi chạy tối đa 5 giây cho lời gọi mạng và chưa hỗ trợ API yêu cầu xác thực. Bước tiếp theo là xác nhận endpoint và dữ liệu được phép trước khi thử trên hệ thống thực. Không tự gửi lại yêu cầu ghi khi kết nối gián đoạn.

### V1.5 — AI Duplicate Detection

- Quét trong dự án theo quyền, loại chính ca đang xét. Exact sau chuẩn hóa Unicode và TF-IDF/cosine có trọng số trên 5 trường. Mặc định offline, ngưỡng 75%, xét tối đa 100 ca khác mới nhất, hiển thị 10 ứng viên. Đánh giá ngữ nghĩa OpenAI tách riêng và chỉ chạy khi QA có quyền xác nhận chia sẻ dữ liệu công khai.
- Giao diện cảnh báo sau tạo, sửa, generate. So sánh cạnh nhau, Scan, Mark as Duplicate và Dismiss. Quyết định theo cặp lưu trong Audit Log, hết hiệu lực khi sửa nội dung. Không tự xóa, gộp hoặc sửa ca.
- Pytest đạt 191/191 gồm 166 baseline và 25 bài V1.5. Kiểm tra tiếng Anh, tiếng Việt, ngưỡng, mục tiêu khác nhau, giới hạn, RBAC, cô lập dự án, quyền bị thu hồi, quyết định hết hạn và OpenAI giả lập. Còn một cảnh báo Starlette TestClient. Build frontend đạt. Chrome headless trên SQLite tạm xác minh quét, ngưỡng, so sánh, đánh dấu trùng, dismiss, hết hạn và cảnh báo sau sửa và sinh ca bằng Mock AI.
- Alembic v15 trên testflow_ai_db bảo toàn dữ liệu gốc của 5 ca và 1 audit log, xác minh revision nội dung riêng cho từng ca. Backend đã khởi động lại, health 200, OpenAPI có 3 đường dẫn, quét không đăng nhập trả 401.
- Chưa gọi OpenAI thật, chưa đánh giá độ chính xác trên dữ liệu An’s Pet thực tế. So khớp từ vựng có thể bỏ sót diễn đạt khác hoặc gợi ý nhầm ca khác mục tiêu. Bước tiếp theo là QA rà soát các cặp mẫu được phép chia sẻ để hiệu chỉnh ngưỡng.

### V1.6 — Regression Impact Analysis

- Ghi revision, snapshot trước/sau, actor và UTC khi đổi nội dung Requirement. Giữ tất cả liên kết trực tiếp, gợi ý ca khác bằng TF-IDF/cosine nội bộ dự án. Risk HIGH/MEDIUM/LOW có lý do. OpenAI tùy chọn, mặc định offline.
- Regression Plan có bộ lọc và liên kết. ADMIN/QA_LEAD xác nhận hoặc loại đề xuất, có audit. Không tự chạy, không thay đổi trạng thái duyệt ca. Dashboard, Traceability và CSV tách kết quả hết hiệu lực, giữ snapshot và lịch sử.
- Hai lượt Pytest đạt 191/191 baseline và 17/17 bài mới, gồm SQLite, PostgreSQL test, nhiều revision, no-op, rollback, RBAC, cô lập dự án, báo cáo và OpenAI giả lập. Còn cảnh báo Starlette TestClient. Frontend production build đạt. Chrome headless trên SQLite tạm xác minh lịch sử, so sánh, lọc kế hoạch, Confirm, Exclude, liên kết execution, trạng thái stale/pending.
- Alembic v16 đã áp dụng trên testflow_ai_db, đối chiếu toàn bộ trường cũ của 5 yêu cầu, 5 ca, 1 execution. Backend khởi động lại, health 200, OpenAPI đủ 4 endpoint, truy cập kế hoạch chưa đăng nhập trả 401.
- Chưa kiểm chứng độ chính xác trên An’s Pet hoặc gọi OpenAI thật. Mốc trước v16 không có actor/thời điểm gốc. Lịch sử JSON phù hợp dự án nhỏ. Bước tiếp theo là QA kiểm tra các đề xuất trên thay đổi yêu cầu đã được phép chia sẻ và hiệu chỉnh ngưỡng nếu cần.

### V1.7 — CI, bảo mật và kiểm thử tích hợp

- Đối chiếu MVP gồm quản lý dự án và yêu cầu, Mock AI, review, execution, bug, dashboard, ma trận và CSV. Kiểm thử TestFlow AI đạt. G6 vẫn cần kiểm chứng nghiệp vụ thực tế trên An’s Pet trong môi trường được phép. Không truy cập An’s Pet.
- V1.1–V1.2 kiểm tra đăng nhập, phiên, CSRF, CORS, RBAC, membership và audit. Cookie production kiểm tra qua HTTPS giả lập. V1.3 cài sạch và pip check đạt, Alembic upgrade/check từ schema trống lên v16, nâng dữ liệu v13, chuyển và phục hồi bản sao SQLite. Không thay đổi database runtime.
- V1.4–V1.6 kiểm tra API runner, cảnh báo trùng, regression, IDOR theo dự án trên 12 đường dẫn, báo cáo và redaction. Test HTTP cục bộ giới hạn ở fixture cụ thể, giữ kiểm tra SSRF. Bổ sung luồng Mock AI → duyệt → lỗi → đóng lỗi → thay đổi yêu cầu → retest.
- Pytest đạt 215/215, gồm 208 baseline và 7 lượt mới, không skip. Còn cảnh báo Starlette TestClient về HTTPX. Giữ HTTPX hiện tại để tránh thay đổi thư viện khi chưa kiểm chứng tương thích. npm ci và production build đạt. Chrome headless xác minh luồng và bố cục rộng 1440, 768, 390 px. pip-audit kiểm tra 36 gói và npm audit không phát hiện lỗ hổng đã biết tại thời điểm chạy.
- Workflow TestFlow CI cho push và pull request vào main/develop/v1, PostgreSQL service độc lập, Mock AI, migration, kiểm thử, build và security checks, không CD. Đối chiếu trạng thái từng SHA trên GitHub Actions. Chưa xác minh triển khai HTTPS thật, giới hạn đăng nhập liên tiến trình hoặc khôi phục PostgreSQL thực tế. Bước tiếp theo là kiểm chứng các giới hạn này trước khi triển khai.

### V1.8 – Portfolio & Release v1.0.0

- Baseline develop/v1 0982454, [GitHub Actions SUCCESS](https://github.com/halcyonlyson/TestFlowAI/actions/runs/53011516449). README tiếng Anh cập nhật kiến trúc, luồng QA, RBAC, cài đặt, PostgreSQL/Alembic và CI. Bốn ảnh Chrome từ production build dùng Sample Store trên SQLite tạm.
- Pytest 215/215 với SQLite, PostgreSQL kiểm thử và Mock AI. Cảnh báo HTTPX và quyền ghi cache Pytest. Vite build đạt. Đã kiểm tra ảnh, mẫu secrets, Gitignore và diff.
- Chưa xác minh OpenAI live, kết quả thực tế An’s Pet, HTTPS thực, giới hạn đăng nhập đa tiến trình hay backup/restore PostgreSQL.
- Tại thời điểm tạo commit, bước tiếp theo là kiểm tra [Actions theo SHA](https://github.com/halcyonlyson/TestFlowAI/actions/workflows/ci.yml) trên develop/v1 rồi main trước khi tạo tag và bản phát hành. Giữ v0.1.0 tại a8f64bc.
### V1.1.0 - G5 Environment Management

Đã hoàn tất model/schema/service/router, UI quản lý và chọn environment, migration Alembic v21, project scoping/RBAC/CSRF/audit, HTTPS/SSRF validation, health check an toàn và snapshot environment của Test Run. Đã thêm test CRUD, duplicate, URL nguy hiểm, isolation, inactive và snapshot; frontend build cô lập đạt. Full regression cần chạy lại với basetemp khả dụng; lần chạy gần nhất bị Windows chặn thư mục pytest tạm.
### G6 - Nghiệm thu v1.1.0

Đã kiểm tra branch/HEAD, migration v21, security diff và frontend production build cô lập (PASS). Full regression chưa đạt nghiệm thu: pytest tiếp tục bị treo/không trả kết quả trên Windows dù đã chuyển TMP/TEMP và basetemp sang thư mục workspace mới; không có kết luận passed/failed hợp lệ. PostgreSQL integration chưa thể xác minh trong phiên do cùng bộ test bị treo. Trạng thái: NOT READY; cần chạy lại trên runner có quyền temp và PostgreSQL test service.
### G6.1 - Chẩn đoán blocker

Verbose pytest xác định treo ngay tại `tests/test_environment.py::test_environment_crud_health_and_run_snapshot` trong fixture/setup, trước assertion. Nhiều tiến trình Python pytest/backend còn sót từ các lần chạy trước đã giữ tài nguyên; đã dừng các tiến trình test thuộc virtualenv, không đụng runtime. Chạy lại với TMP/TEMP/basetemp mới và tắt plugin anyio vẫn treo, nên chưa có số liệu regression hợp lệ. WSL2 bị hệ điều hành từ chối (`Wsl/E_ACCESSDENIED`), không thể dùng runner Ubuntu. PostgreSQL integration và migration v21 chưa thể xác minh trong điều kiện hiện tại. Frontend build và diff check vẫn PASS. Kết luận: NOT READY; cần runner sạch/quyền tiến trình và PostgreSQL test service.
### G6.1 diagnostic update

Faulthandler captured the exact wait: `tests/support.py:27` entering Starlette `TestClient`, blocked in AnyIO `run_blocking_portal` while Python 3.13 ProactorEventLoop creates its Windows socketpair (`socket.py:295 accept` / `asyncio/windows_events.py`). The Environment test has not reached DB setup, transaction, health check, HTTPX mock, or teardown. A 25-second process timeout reproduced it; no application assertion or network call is responsible. WSL2 remains unavailable with `Wsl/E_ACCESSDENIED`. No safe in-scope code fix was identified; changing timeout or skipping would hide an environment/runtime defect. Status remains NOT READY.
### G6.3 - Windows event-loop workaround

Đã thử `WindowsSelectorEventLoopPolicy` trong `tests/support.py` trước khi tạo TestClient, chỉ ở test process; test Environment vẫn treo và bị timeout 45 giây. Đã hoàn nguyên thử nghiệm vì không khắc phục được. `py -0p` không phát hiện Python 3.12; không có runtime thay thế khả dụng. Không sửa production, không skip/assertion. Trạng thái NOT READY; cần môi trường Python/Windows khác hoặc sửa tương thích Starlette/AnyIO có kiểm chứng riêng.
### G6.4 - ASGITransport attempt

Đã rà soát `create_app` lifespan: DB engine được tạo trong `app.router.lifespan_context`, còn HTTPX `ASGITransport` không tự quản lý lifespan. Vì vậy AsyncClient chỉ có thể thay TestClient nếu helper tự mở lifespan context và tự duy trì cookie/CSRF; đây là thay đổi infrastructure lớn cho toàn bộ bộ test hiện tại. Không áp dụng dở dang để tránh thay đổi semantics. Blocker Windows nằm trước request tại AnyIO portal, không phải health check hay DB. Trạng thái NOT READY.
### G6.5 - Docker nghiệm thu

Docker CLI có nhưng Docker Engine không khả dụng: không kết nối được `npipe:////./pipe/docker_engine` (daemon chưa chạy/không tồn tại), đồng thời Docker config bị Access Denied. Do đó không tạo container Linux/Python 3.12 hay PostgreSQL test container, không có kết quả pytest/migration hợp lệ. Frontend production build cô lập PASS (`.build-g65`), secret scan không phát hiện key thật, `git diff --check` PASS. Trạng thái NOT READY; không tạo hoặc dọn tài nguyên Docker vì daemon bị chặn.
### G6.5 Docker retry

Docker Desktop daemon is now reachable only with escalated host permission (Docker Desktop 4.103.0, Linux engine). The initial full-repository mount was correctly rejected by the safety layer because it could expose `.env`, runtime data or uploads. A sanitized copy attempt using `robocopy` did not complete within the command window, so no container test was started and no Docker resources were created. Pytest/PostgreSQL/migration results remain unavailable; status NOT READY.
### G6.5 Docker nghiệm thu - kết quả

Bản sao sanitized ngoài repo chỉ gồm backend/frontend/tests/config cần thiết, không có `.git`, `.env`, runtime DB/uploads, venv/cache/build; xác nhận đủ migration v17-v21 và test G1-G5. Linux `python:3.12-slim`: Environment `2 passed`; full regression `198 passed, 4 skipped, 1 warning`, exit 0. PostgreSQL 16 container riêng đã tạo và dọn; integration không chạy được vì fixture guard yêu cầu host `localhost/127.0.0.1`, trong container kết nối qua `host.docker.internal` nên trả `Expected local testflow_v13_test` (3 setup errors), không phải lỗi migration. Frontend build/diff check PASS. Do PostgreSQL migration/FK chưa có bằng chứng hợp lệ, trạng thái NOT READY.
### G6.5 - PostgreSQL nghiệm thu hoàn tất

PostgreSQL 16 test container chạy riêng với pytest container dùng `--network container:<postgres>` và `TEST_DATABASE_URL` qua `127.0.0.1`, giữ nguyên guard. `tests/test_postgres.py`: 3 passed. Full regression với PostgreSQL bật: **227 passed, 0 failed, 0 skipped, 1 warning**, exit 0; bốn skip trước đó là các test yêu cầu PostgreSQL khi biến môi trường chưa bật. Migration fixture đã upgrade schema test lên head v21, kiểm tra dữ liệu legacy/FK và teardown schema; test downgrade/upgrade riêng theo fixture hoàn tất. Container và source tạm đã dọn. Kết luận: READY cho nghiệm thu kiểm thử v1.1.0 (giới hạn còn lại là cảnh báo Starlette HTTPX).
