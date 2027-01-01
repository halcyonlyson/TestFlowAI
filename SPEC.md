# Đặc tả TestFlow AI

## Mốc tham chiếu MVP v0.1.0

Mục tiêu trong khoảng một ngày là demo quy trình quản lý kiểm thử thủ công cho An’s Pet, từ yêu cầu đến kết quả và lỗi có thể truy vết.

## Kiến trúc dự kiến

- React, Vite và Tailwind CSS cung cấp giao diện theo dự án. Giao diện gọi API JSON của FastAPI và tải CSV từ backend.
- Backend Python dùng Pydantic để kiểm tra dữ liệu và SQLAlchemy để lưu vào PostgreSQL hoặc SQLite cục bộ. Backend kiểm tra trạng thái và quan hệ giữa các bản ghi trước khi ghi.
- Mock AI mặc định sinh dữ liệu xác định, chạy ngoại tuyến. Bộ tích hợp OpenAI API dùng cùng cấu trúc đầu ra và được kiểm thử bằng phản hồi giả lập. Không dùng khóa thật.
- Pytest kiểm tra logic nội bộ với dữ liệu cô lập.

Ngoài phạm vi MVP có xác thực, RBAC, kiểm thử API tự động, phát hiện trùng lặp, phân tích tác động hồi quy và triển khai đám mây.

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

## Kế hoạch nâng cấp V1

V1.0 chuẩn bị nâng cấp từ tag `v0.1.0` trên nhánh `develop/v1`. V1.1 triển khai xác thực và phân quyền cấp hệ thống. V1.2 bổ sung thành viên dự án và nhật ký. V1.3 hỗ trợ PostgreSQL. V1.4 hỗ trợ kiểm thử API tự động. V1.5 gợi ý ca trùng lặp. V1.6 phân tích tác động từ nội dung yêu cầu. V1.7 kiểm thử tích hợp, rà soát bảo mật và CI.

| Mốc | Phạm vi | Điều kiện nghiệm thu dự kiến |
| --- | --- | --- |
| V1.1 | Authentication & RBAC | Đăng nhập, đăng xuất, hết hạn phiên và kiểm tra quyền trên API. Kiểm thử cả truy cập được phép và bị từ chối theo vai trò. |
| V1.2 | Multi-user, Project Membership & Audit Log | Giới hạn truy cập theo thành viên dự án. Ghi người thực hiện, thời điểm, thao tác và đối tượng. Kiểm tra truy cập chéo dự án, kể cả báo cáo và CSV. |
| V1.3 | PostgreSQL & Database Migration | Chạy thử di chuyển trên bản sao, đối soát dữ liệu và kiểm tra khôi phục trước khi chuyển hệ quản trị. |
| V1.4 | Automated API Testing | Chạy kiểm thử API trong phạm vi được phép, ghi nhận kết quả và liên kết ca kiểm thử. Giữ nguyên luồng thực thi thủ công. |
| V1.5 | AI Duplicate Detection | Gợi ý ca có khả năng trùng trong dự án được phép truy cập. QA quyết định xử lý, không tự xóa hay gộp. |
| V1.6 | Regression Impact Analysis | Từ thay đổi yêu cầu, chỉ ra ca liên quan và lý do đề xuất chạy lại. Không làm thay đổi snapshot hoặc trạng thái duyệt. |
| V1.7 | CI/CD, Security & Integration Testing | Tự động kiểm tra build, hồi quy, phân quyền, cách ly dự án và migration trên môi trường kiểm thử. Không đưa secrets vào log hoặc artifact. |
| V1.8 | Portfolio & Release | Cập nhật README, ảnh demo, kết quả, giới hạn, nâng cấp và khôi phục. Chỉ hợp nhất khi CI đúng SHA develop/v1 thành công và main không xung đột. Chỉ gắn v1.0.0 sau CI thành công trên main. Giữ v0.1.0 và đối chiếu SHA local/remote. |

### V1.1.0 — G0 chuẩn bị phạm vi Test Operations

G0 chỉ tạo nhánh, kiểm kê khả năng tái sử dụng và chốt phạm vi. Không triển khai G1–G5, không thay đổi schema runtime, RBAC hiện có, Project Membership hoặc Audit Log.

| Nhóm dự kiến | Hiện trạng tại v1.0.0 | Khả năng tái sử dụng | Phạm vi còn thiếu |
| --- | --- | --- | --- |
| Bug Evidence | Bug liên kết với Execution FAIL, có mô tả, bước tái hiện, expected/actual, severity và priority. G1 thêm ảnh/video ngoài public với metadata, SHA-256 và người upload | `Bug`, `Execution.snapshot`, báo cáo truy vết, quyền theo project, audit và storage key ngẫu nhiên | Chưa có retention policy, virus scanning hoặc object storage riêng |
| Test Suite & Test Run | G2 thêm Suite theo project, Run từ Suite/danh sách case, snapshot RunCase, trạng thái và kết quả | Requirement → TestCase → Suite/Run → Execution, dashboard, traceability, CSV, RBAC và audit | Chưa có bulk scheduling, parallel workers hoặc notification |
| Test Assignment | G3 giao Run Case cho Tester cùng project, có người giao, thời điểm, đổi/thu hồi trước kết quả | `ProjectMembership`, RBAC, `assigned_to_id`, audit và Execution hiện có | Chưa có hạn giao, thông báo, bulk assignment hoặc lịch sử assignment riêng |
| Bug Comments & Assignment | G4 thêm comment theo project và assignee Tester với audit, thời gian và membership checks | `Bug`, `BugComment`, status transitions, audit và project scoping | Chưa có notification, comment edit/delete hoặc assignment history riêng |
| Environment Management | API target được allowlist theo project, runner pin DNS/TLS | Project scoping, Pydantic validation và API runner config | Chưa có Environment thực thể, biến cấu hình an toàn, versioning, health check hay liên kết run |

G1–G5 sẽ được triển khai theo các mốc riêng sau khi chốt model, migration, API contract và UI. Mọi thiết kế mới phải giữ Mock AI mặc định, không đưa secret vào evidence, comment, assignment hoặc environment, và phải có kiểm thử SQLite tạm cùng PostgreSQL test riêng.

#### G1 — Bug Evidence contract

- `POST /bugs/{bug_id}/evidence` nhận một multipart file. Chỉ nhận JPEG, PNG, GIF, WebP, MP4 hoặc WebM có signature phù hợp, tối đa 20 MiB. Tên hiển thị được làm sạch, còn storage key là token ngẫu nhiên.
- `GET /bugs/{bug_id}/evidence` liệt kê metadata. `GET /bugs/{bug_id}/evidence/{evidence_id}` stream file qua API với `nosniff`. `DELETE` chỉ ADMIN hoặc QA_LEAD trong project. Mọi route đều đi qua session, CSRF, membership và ancestry check.
- `bug_evidence` lưu bug, tên an toàn, MIME đã kiểm tra, kích thước, SHA-256, storage key, actor và UTC timestamp. Migration `v17` chỉ tạo bảng/index mới, giữ nguyên dữ liệu v16. File nằm ngoài thư mục public, mặc định `backend/.evidence` và có thể đổi bằng `EVIDENCE_STORAGE_DIR`.
- G1 chưa bao gồm comment, assignment, suite/run hoặc environment. Chưa có antivirus, quota theo project, retention, object storage, resumable upload hoặc xử lý video/ảnh chuyên sâu.

#### G2 — Test Suite & Test Run contract

- `test_suites` thuộc một project. `test_suite_cases` có unique `(suite_id, test_case_id)` và chỉ nhận case cùng project. Chỉ ADMIN/QA_LEAD quản lý suite membership.
- `test_runs` thuộc project, có thể tham chiếu một suite. Khi tạo, hệ thống chốt snapshot của từng APPROVED TestCase vào `test_run_cases`. Không cho duplicate case, suite khác project hoặc case chưa APPROVED.
- `GET/POST /test-suites`, `GET /test-suites/{id}`, `POST/DELETE /test-suites/{id}/cases/{case_id}` quản lý suite. `GET/POST /test-runs`, `GET /test-runs/{id}`, `PATCH /test-runs/{id}/status` và `PATCH /test-runs/{id}/cases/{run_case_id}` quản lý run.
- Kết quả RunCase tạo đúng một Execution hiện có với snapshot RunCase. Bug tiếp tục liên kết Execution FAIL. RunCase đã có kết quả không được ghi đè. G2 chưa bao gồm assignment, comments, environment hoặc parallel execution.

#### G3 — Test Assignment contract

- `test_run_cases.assigned_to_id`, `assigned_by_id` và `assigned_at` lưu Tester được giao. Chỉ ADMIN/QA_LEAD có thể giao, đổi hoặc thu hồi. Người nhận phải là tài khoản TESTER active và có membership đúng project.
- `PATCH /test-runs/{run_id}/cases/{run_case_id}/assignment` nhận `{"user_id": id}` để giao/đổi hoặc `{"user_id": null}` để thu hồi. Không cho đổi sau khi Run Case đã có kết quả. Audit ghi `assign`, `reassign` hoặc `unassign`.
- `GET /test-runs/assigned` trả các Run có case được giao cho Tester hiện tại. Tester chỉ ghi kết quả Run Case được giao cho mình. ADMIN/QA_LEAD giữ quyền quản lý hiện có.
- G3 không thêm assignment cho Bug, notification, deadline, bulk assignment hoặc history riêng. G4/G5 chưa triển khai.

#### G4 — Bug Comments & Assignment contract

- `bug_comments` lưu nội dung 1–2.000 ký tự, author và UTC timestamp. Thành viên có quyền xem Bug được xem/thêm comment. API trả text qua JSON để React render text an toàn, không dùng HTML tùy ý.
- `PATCH /bugs/{bug_id}/assignment` nhận Tester active cùng project hoặc `null` để thu hồi. Chỉ ADMIN/QA_LEAD được giao, đổi hoặc thu hồi. Audit dùng action `assign`, `reassign`, `unassign` trên resource `bug`.
- `GET/POST /bugs/{bug_id}/comments` liệt kê theo thời gian và thêm comment. Mọi route giữ session, CSRF, project ancestry và membership. Người bị gỡ khỏi project không còn truy cập Bug/comment.
- Migration `v20` thêm ba trường assignment vào `bugs` và bảng `bug_comments`. G4 chưa có comment edit/delete, notification, deadline, assignment history hoặc G5 Environment Management.

### V1.1 — Xác thực và phân quyền hệ thống

| Thao tác | ADMIN | QA_LEAD | TESTER |
| --- | --- | --- | --- |
| Xem phiên của mình, đăng xuất | Có | Có | Có |
| Quản lý tài khoản | Có | Không | Không |
| Dữ liệu dự án, duyệt ca, AI, thực thi và lỗi | Có | Không | Không |
| Dashboard, ma trận và CSV | Có | Không | Không |

- Health, tài liệu API, lấy CSRF trước đăng nhập và đăng nhập là công khai. FastAPI bảo vệ các router nghiệp vụ và quản trị. Trả 401 khi thiếu phiên hợp lệ, 403 khi thiếu quyền hoặc sai Origin/CSRF. V1.1 không cấp quyền dự án mặc định cho QA_LEAD và TESTER. Quyền theo dự án chờ V1.2.
- `users` chứa ID, username duy nhất viết thường, password_hash Argon2id, role và is_active. Chỉ trả ID, username, role và is_active. Bootstrap tương tác chỉ tạo Admin đầu tiên khi bảng rỗng. Không cho Admin tự hạ quyền hoặc tự vô hiệu hóa.
- `sessions` chứa token_hash SHA-256, user_id và expires_at theo giây Unix. Mỗi lần đăng nhập tạo token ngẫu nhiên 256 bit và thay phiên cũ của trình duyệt. Mặc định hết hạn tuyệt đối sau 8 giờ. Logout xóa phiên hiện tại. Thay đổi quyền, trạng thái hoặc đặt lại mật khẩu thu hồi mọi phiên của tài khoản trong cùng giao dịch.
- `GET /auth/csrf` phát challenge cookie 10 phút và CSRF token cho `POST /auth/login`. Đăng nhập và `GET /auth/me` trả CSRF token gắn với phiên. React giữ token CSRF trong bộ nhớ. Mọi thao tác ghi cần Origin trong danh sách cho phép và X-CSRF-Token hợp lệ. `POST /auth/logout` thu hồi phiên và xóa cookie.
- Cookie HttpOnly, SameSite=Strict, Path=/, không chỉ định Domain. Chế độ production bắt buộc cấu hình origin HTTPS và bật Secure với tiền tố `__Host-`. Không sử dụng wildcard CORS. Bộ giới hạn trong từng tiến trình cho phép 5 lần thử mỗi IP trong 60 giây, trả 429 khi vượt ngưỡng và xóa bộ đếm khi thành công. Sai mật khẩu, tài khoản không tồn tại và bị khóa trả cùng thông báo.
- `GET /users`, `POST /users` và `PATCH /users/{id}` dành cho ADMIN. Thay đổi schema chỉ tạo bảng mới còn thiếu, không chỉnh sửa bảng MVP. V1.1 chưa có đăng ký công khai, quên mật khẩu, MFA, OAuth, quản lý thành viên hoặc audit log.

### V1.2 — Phân quyền theo dự án và nhật ký

Ma trận này thay thế giới hạn tạm thời của V1.1. Vai trò vẫn thuộc tài khoản. Bảng `project_memberships` liên kết User và Project qua khóa ngoại, cặp project_id và user_id duy nhất, có thời điểm tạo và cập nhật UTC. Một người có thể thuộc nhiều dự án. ADMIN có quyền toàn cục và không cần membership.

| Thao tác | ADMIN | QA_LEAD | TESTER |
| --- | --- | --- | --- |
| Quản lý tài khoản, membership, tạo và xóa Project | Có | Không | Không |
| Xem Project, Requirement, ca, lịch sử, lỗi và báo cáo, tải CSV | Mọi dự án | Được gán | Được gán |
| Sửa Project, quản lý Requirement | Mọi dự án | Được gán | Không |
| Tạo, sửa, sinh ca và thực thi ca APPROVED | Mọi dự án | Được gán | Được gán |
| Duyệt, từ chối và xóa ca | Mọi dự án | Được gán | Không |
| Tạo và cập nhật lỗi, chuyển trạng thái hợp lệ trừ CLOSED | Mọi dự án | Được gán | Được gán |
| Đóng hoặc xóa lỗi | Mọi dự án | Được gán | Không |
| Xem nhật ký | Toàn bộ | Nghiệp vụ dự án được gán | Không |

- GET và POST `/projects/{key}/members`, DELETE `/projects/{key}/members/{user_id}` chỉ dành cho Admin. Không cấp role qua membership. Gỡ membership có hiệu lực từ yêu cầu tiếp theo, giữ nguyên tài khoản và lịch sử. Vô hiệu hóa tài khoản thu hồi phiên nhưng giữ membership.
- Backend lọc danh sách và tra ngược Bug → Execution → Test Case → Requirement → Project. Kiểm tra cả nguồn và đích trước khi đổi liên kết. Không chuyển ca hoặc lỗi sang dự án khác. Chỉ Admin có thể chuyển yêu cầu chưa có ca giữa hai dự án theo hợp đồng MVP. Nếu không có membership, người dùng ngoài Admin nhận 403 cho nghiệp vụ. ID ngoài phạm vi trả 404 khi tra cứu.
- Giao dịch ghi SQLite kiểm tra phiên và quyền dưới khóa ghi. Khi chờ AI, dịch vụ nhả khóa, sau đó kiểm tra lại phiên, membership và yêu cầu trước khi lưu. Không cấp quyền dựa trên bộ chọn dự án hoặc project_id gửi kèm bản ghi con.
- `GET /audit-logs` lọc theo project_id, actor_id, resource_type, resource_id và action. QA Lead chỉ thấy sự kiện Project, Requirement, Test Case, Execution và Bug thuộc phạm vi hiện tại. Chỉ Admin thấy sự kiện tài khoản và membership. Không có API sửa hoặc xóa nhật ký.
- Bảng `audit_logs` lưu actor_id, action, resource_type, resource_id, project_id nếu có, timestamp và metadata. Bootstrap ban đầu không có người đăng nhập. Chỉ ghi tên trường thay đổi cùng giá trị được phép như ID liên kết, vai trò, trạng thái và ưu tiên. Không ghi văn bản nghiệp vụ, bí mật hoặc giá trị xác thực. Giao dịch thất bại khi ghi nhật ký phải hoàn tác thay đổi tương ứng.
- Khởi động bổ sung khóa ngoại nullable reviewed_by_id trên test_cases và executed_by_id trên executions nếu chưa có. Dòng cũ để null. Khi sửa nội dung ca, xóa người duyệt hiện tại và giữ sự kiện duyệt trước trong nhật ký. Snapshot mới có người duyệt tại thời điểm chạy. Các trường actor không tham gia so khớp nội dung cho KPI.

### V1.3 — PostgreSQL và di chuyển dữ liệu

- PostgreSQL dùng Psycopg 3 và Alembic. Khi DATABASE_URL trống, giữ SQLite. Ứng dụng và bootstrap kiểm tra revision PostgreSQL, không tự tạo bảng. TEST_DATABASE_URL chỉ dùng cho môi trường kiểm thử riêng.
- Giữ chuỗi UTC ISO 8601 để bảo toàn độ chính xác và hợp đồng API, JSON cho snapshot, bước kiểm thử và thay đổi audit. Hạn phiên là số giây Unix dạng BIGINT. Giữ khóa ngoại, ràng buộc duy nhất, version và chỉ mục, bổ sung chỉ mục người duyệt và người thực thi. Audit giữ ID dự án đã xóa.
- Khóa tư vấn PostgreSQL theo giao dịch bảo vệ kiểm tra quyền và ghi nghiệp vụ. Khóa đọc dùng chung, khóa ghi độc quyền. Giữ kiểm tra lại quyền sau khi chờ AI. Cách này ưu tiên nhất quán và giới hạn số giao dịch ghi đồng thời.
- Dừng ghi SQLite, sao lưu, nâng cấp bản sao tạm và nhập vào schema trống. So sánh từng dòng gồm ID, hash, liên kết, lịch sử và JSON, bỏ phiên đăng nhập. Khởi động lại sequence trong cùng giao dịch, tính cả ID dự án trong audit và mốc tự tăng membership. Dry-run và lỗi phải rollback. Chỉ chuyển runtime khi được xác nhận.

### V1.4 — Automated API Testing

- Alembic v14 thêm danh sách endpoint cho Project, cấu hình có revision cho Test Case và chi tiết API cho Execution. Giữ nguyên bản ghi thủ công, dùng chung lịch sử, dashboard, báo cáo và audit. Kết quả API của cấu hình cũ ở lại lịch sử khi đổi revision.
- ADMIN đặt danh sách HTTPS host/path chính xác theo dự án. Thành viên cấu hình GET/POST/PUT/PATCH/DELETE, headers công khai, query, JSON body và 1–20 assertion. Khi sửa, xóa người duyệt và chuyển DRAFT. ADMIN hoặc QA_LEAD có quyền dự án duyệt. Chỉ chạy APPROVED đúng revision, kiểm tra lại membership và endpoint. Ngoài GET phải xác nhận từng lần.
- Kiểm tra mã HTTP, thời gian tối đa, JSON hợp lệ, trường JSON bằng giá trị chỉ định và chuỗi con. Tất cả đạt là PASS, có sai lệch là FAIL, lỗi môi trường hoặc giới hạn khi chạy là BLOCKED. Lưu snapshot ca, revision, method, mã HTTP, thời gian và kết quả từng assertion. Không lưu phản hồi thô hoặc giá trị bí mật trong lịch sử, audit và báo cáo.
- HTTPX chỉ gọi IP công khai đã ghim sau phân giải DNS, xác minh TLS theo hostname, không dùng proxy môi trường hoặc theo redirect. Chỉ dùng fixture công khai. Giới hạn 5 giây, request 16 KiB, response 64 KiB, 10 lần chạy đã ghi nhận mỗi tài khoản mỗi phút. Không tự chạy lại yêu cầu ghi.

### V1.5 — AI Duplicate Detection

- So sánh title, description, preconditions, test_steps và expected_result trong cùng dự án có quyền, loại chính ca đang xét. GET /test-cases/{id}/duplicates hỗ trợ ngưỡng 0–1 mặc định 0,75 và summary cho cảnh báo khi tạo, sửa, sinh ca. Xét tối đa 100 ca khác mới nhất theo ID và trả tối đa 10 ứng viên kèm lý do, phương pháp, điểm và nội dung.
- Offline so sánh chính xác sau chuẩn hóa Unicode NFKC, chữ hoa/thường và khoảng trắng. So khớp gần dùng TF-IDF/cosine trên từng cặp theo trường, tối đa 512 token đầu mỗi trường. Trọng số lần lượt 30/10/5/25/30, bỏ trường trống cả hai phía. Điểm từ vựng cao vẫn có thể khác mục tiêu.
- ADMIN hoặc QA_LEAD được phân quyền có thể yêu cầu OpenAI đánh giá ngữ nghĩa riêng qua POST /test-cases/{id}/duplicates/{other}/semantic. Chỉ sau xác nhận chia sẻ dữ liệu công khai, tối đa 6.000 ký tự JSON, lọc dữ liệu nhạy cảm và kiểm tra Pydantic. Kiểm tra lại quyền và revision sau khi chờ. Không tự gửi dữ liệu khi quét hoặc lưu, không dùng kết quả AI thay quyết định QA.
- POST /test-cases/{id}/duplicates/{other}/review cho ADMIN hoặc QA_LEAD ghi duplicate hoặc dismiss vào Audit Log. Quyết định gắn cặp ID theo thứ tự tăng dần, có hiệu lực hai chiều, không sửa, xóa hoặc gộp ca. Alembic v15 thêm content_revision và chỉ mục tra cứu. Từ chối review cũ khi nội dung hoặc quyết định đã thay đổi. TESTER chỉ xem và quét trong dự án được giao.

### V1.6 — Regression Impact Analysis

- Lưu revision theo yêu cầu gồm số thứ tự, title/description trước và sau, actor và thời gian UTC. Nội dung không đổi sau kiểm tra đầu vào không tạo revision. Dữ liệu trước v16 là mốc 1, không suy đoán tác giả hoặc thời điểm cũ.
- Mỗi thay đổi tạo kế hoạch. Direct gồm mọi ca liên kết, HIGH nếu priority HIGH, còn lại MEDIUM. Potential dùng TF-IDF/cosine giữa từ thêm/bớt kèm ngữ cảnh và 5 trường ca khác trong cùng dự án, tối đa 100 ca gần nhất và 10 đề xuất từ 0,18. HIGH từ 0,65 với priority HIGH, MEDIUM từ 0,35 nếu chưa HIGH, còn lại LOW. Điểm đo trùng từ vựng, không biểu thị xác suất.
- Mọi thành viên được phép xem. ADMIN hoặc QA_LEAD được phân quyền xác nhận/loại đề xuất đang chờ. Lưu quyết định, thời điểm và actor trong kế hoạch và Audit Log. Phiên bản đề xuất mới cho cùng cặp thay thế bản cũ. Tùy chọn OpenAI chỉ khi QA đồng ý chia sẻ dữ liệu công khai, kiểm tra Pydantic và xác minh lại quyền. Không tự chạy, tự xác nhận hoặc thay đổi trạng thái duyệt ca.
- Execution gắn revision yêu cầu lúc ghi. Direct khiến kết quả của revision cũ hết hiệu lực. Với Potential chỉ khi xác nhận mới loại các lần chạy đã có khỏi kết quả hiện hành. Retest hoàn thành với PASS hoặc FAIL còn hiệu lực, BLOCKED vẫn cần chạy lại. Dashboard đếm số lần chạy stale và số ca duy nhất đang chờ. Traceability giữ snapshot, lỗi và lịch sử.
- API gồm lịch sử theo yêu cầu, kế hoạch theo dự án, review và đánh giá ngữ nghĩa theo đề xuất. Alembic v16 bổ sung revisions, regression_key và requirement_revision. Chỉ phân tích dữ liệu nghiệp vụ trong TestFlow AI.

### V1.7 — CI, bảo mật và kiểm thử tích hợp

- TestFlow CI chạy trên push và pull request vào main hoặc develop/v1, quyền đọc, Python 3.13, Node 22, PostgreSQL 18 riêng, thông tin kết nối tạm và Mock AI. Không sử dụng secrets runtime, không triển khai CD.
- Kiểm tra tệp nhạy cảm, cài sạch, pip check, Alembic upgrade/check, SQLite và PostgreSQL, migration cũ có dữ liệu, frontend build, pip-audit và npm audit. Không chấp nhận bỏ qua test trong CI.
- Kiểm thử xuyên suốt từ sinh ca tới duyệt, lỗi, sửa yêu cầu, xác nhận kế hoạch và retest. Đối chiếu giới hạn truy cập dự án, phiên, CSRF, CORS, cookie production, SSRF, lọc dữ liệu nhạy cảm, CSV và validation. Chỉ ánh xạ endpoint fixture cụ thể sang HTTP server cục bộ trong test transport.
- Chrome desktop và responsive là bước xác minh local. Phân biệt kết quả kiểm thử phần mềm với nghiệm thu trên An’s Pet, HTTPS thực tế và diễn tập phục hồi PostgreSQL.

### Rủi ro tương thích và bảo toàn MVP

| Thành phần hiện tại | Rủi ro và hướng xử lý |
| --- | --- |
| React tải danh sách được phép rồi lọc theo dự án | Backend giới hạn phạm vi trên từng yêu cầu. Dữ liệu người dùng đã xem hoặc tải xuống trước khi bị gỡ quyền không thể thu hồi từ xa. |
| API client và CORS local | React gửi cookie liên nguồn với credentials. Vite và API cần cùng hostname khi dùng cấu hình local. Tránh trộn localhost với 127.0.0.1 do SameSite=Strict. |
| SQLAlchemy tạo bảng khi khởi động | Việc tạo bảng mới không cập nhật cấu trúc bảng cũ. Từ thay đổi schema đầu tiên của V1.1, chuẩn bị nâng cấp có phiên bản trên SQLite. Xác định cách gán chủ sở hữu dữ liệu cũ trước khi giới hạn thành viên, không gán tác giả giả cho lịch sử. |
| SQLite và xử lý đồng thời | PRAGMA và BEGIN IMMEDIATE cần cách thay thế khi chuyển PostgreSQL. Kiểm tra khóa ngoại, version của ca và lỗi, tính nhất quán khi duyệt, sửa và chạy đồng thời. |
| Snapshot JSON, thời gian UTC và báo cáo | Tách thông tin người dùng, audit và nguồn thực thi khỏi trường nội dung dùng so khớp snapshot. Kiểm tra thứ tự bước, timestamp, ID và kết quả tính KPI trên cùng bộ dữ liệu trước và sau chuyển đổi. |
| Provider và kiểm thử | Giữ Mock mặc định và kiểm tra phản hồi bằng Pydantic. Tách gợi ý trùng lặp khỏi thao tác sinh ca. Duy trì kiểm thử ngoại tuyến và bổ sung fixture theo quyền khi bảo vệ API. |

Trước khi thay đổi dữ liệu, tạo bản sao lưu nhất quán và thử khôi phục trên môi trường riêng. Không reset, xóa hoặc ghi đè SQLite runtime của MVP. Khi di chuyển, đối chiếu số bản ghi từng bảng, ID, liên kết, lịch sử thực thi, lỗi và báo cáo. Chỉ chuyển sang đích đã kiểm chứng. Nếu đối soát không đạt, giữ nguồn cũ và dùng quy trình khôi phục đã thử.
### V1.1.0 - G5 Environment Management

- `environments` thuộc project lưu tên duy nhất, loại DEV/TEST/STAGING/PROD, HTTPS base URL, version, mô tả và trạng thái active. Alembic v21 thêm bảng và liên kết nullable `test_runs.environment_id` cùng `environment_snapshot`.
- ADMIN/QA_LEAD quản lý environment theo project; thành viên được xem. Run chỉ nhận environment active cùng project và lưu snapshot bất biến khi tạo, không tự động health check.
- API `/environments` và `/environments/{id}/health` giữ RBAC, membership, CSRF và audit. URL chỉ HTTPS, không userinfo/query/fragment, chỉ port 443, chặn địa chỉ nội bộ và redirect; health không lưu body/secrets.
- UI quản lý environment và chọn environment khi tạo Test Run. Health check dùng HTTPX runner hiện có với timeout/SSRF safeguards.
