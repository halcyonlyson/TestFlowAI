# Quy tắc làm việc với TestFlow AI

## Triển khai

- Kiểm tra giai đoạn trong PROGRESS.md và đối chiếu phần liên quan của SPEC.md trước khi sửa. G0 chỉ khởi tạo dự án.
- Giữ MVP trong ngân sách khoảng một ngày. Không tự mở rộng phạm vi hoặc thêm tài liệu Markdown.
- Đặt giao diện trong frontend/, API và xử lý dữ liệu trong backend/, kiểm thử trong tests/. Giữ thay đổi nhỏ, tránh thêm phụ thuộc khi chưa cần.
- Dùng An’s Pet làm hệ thống được kiểm thử. Không giả định tính năng hoặc kết quả thực tế khi chưa có bằng chứng.
- Giữ nguyên thay đổi của người dùng. Không commit hay push nếu chưa được yêu cầu.

## Bảo mật

- Dùng Mock AI mặc định. Không dùng hoặc lưu API key thật. Không đưa thông tin xác thực vào frontend, mã nguồn, fixture, log hay báo cáo.
- Chỉ dùng dữ liệu được phép chia sẻ. Không gửi dữ liệu nhạy cảm tới dịch vụ AI. Kiểm tra đầu vào và phản hồi AI bằng Pydantic trước khi lưu.
- Kiểm tra Git status và các tệp thay đổi để phát hiện secrets trước khi bàn giao.

## Kiểm thử và báo cáo

- Dùng Pytest cho logic thay đổi, SQLite tạm và Mock AI để cô lập kiểm thử. Bao gồm trường hợp hợp lệ và vi phạm quy tắc nghiệp vụ.
- Khi có giao diện, kiểm tra build và luồng thao tác bị ảnh hưởng. Phân biệt dữ liệu demo với kết quả đã quan sát trên An’s Pet.
- Cập nhật PROGRESS.md sau mỗi giai đoạn. Ghi rõ kiểm tra đã chạy, phần chưa xác minh và bước tiếp theo.

## Tiết kiệm token

- Tìm theo tên tệp và từ khóa, chỉ đọc đoạn cần thiết. Ưu tiên diff và log lỗi ngắn. Không in toàn bộ mã nguồn hay lặp lại nội dung tài liệu.
