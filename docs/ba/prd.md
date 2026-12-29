# PRD: SME Knowledge Copilot

Phiên bản 1.0 · Nhân, Vy

Tài liệu liên quan: [user story](user-stories.md) · [bảng truy vết](traceability.md) · [yêu cầu phi chức năng và rủi ro AI](nfr.md) · [sơ đồ](diagrams/README.md) · [kế hoạch phỏng vấn](interview-plan.md) · [spec kỹ thuật](../../SME_Knowledge_Copilot_RAG_Specification.md)

## 1. Tóm tắt

SME Knowledge Copilot giúp nhân viên doanh nghiệp nhỏ hỏi bằng tiếng Việt và nhận câu trả lời từ chính tài liệu nội bộ, kèm đoạn nguồn để tự kiểm tra. Khi tài liệu không có đáp án, hệ thống nói rõ là chưa đủ bằng chứng.

## 2. Bối cảnh

- Quy định, biểu mẫu và hướng dẫn của doanh nghiệp nhỏ thường nằm rải rác trong nhiều file Word, PDF và ghi chú.
- Muốn biết một quy định, nhân viên phải đoán file, đọc cả file, rồi vẫn phải hỏi người phụ trách vì không chắc bản nào đang áp dụng ([sơ đồ AS-IS](diagrams/bpmn-as-is.svg)).
- Chatbot AI phổ thông không biết tài liệu riêng của công ty và có thể trả lời sai một cách tự tin. Với quy định nội bộ, một câu trả lời sai mà nghe chắc chắn nguy hiểm hơn không trả lời.

## 3. Mục tiêu

Nhân viên tự tìm được quy định đúng và tự kiểm chứng được, bớt phụ thuộc vào việc hỏi người khác.

| Kết quả then chốt | Hiện tại | Mục tiêu đề xuất |
|---|---|---|
| **KR3 (chỉ số chính).** Câu trả lời đúng và trích dẫn đúng trên bộ câu hỏi giữ riêng | 29/30 câu, 36/36 trích dẫn | Không thấp hơn khi thay đổi hệ thống |
| KR1. Người dùng hoàn thành đúng việc tra cứu được giao trong buổi thử | Chưa đo, cần người dùng thử | Từ 4/5 việc trở lên, ở đa số người tham gia |
| KR2. Thời gian tìm một quy định so với tự tìm trong thư mục | Chưa đo, cần người dùng thử | Thời gian trung vị giảm ít nhất 30%, tính cả thời gian chờ AI |

KR3 đo trên 10 tài liệu giả lập ([README](../../README.md)). Cách đo KR1 và KR2 có trong [kế hoạch dùng thử](interview-plan.md), chưa thực hiện. Ngưỡng 4/5 và 30% là đề xuất, chốt trước buổi đo đầu tiên.

## 4. Người dùng

| Nhóm | Việc cần làm | Ràng buộc |
|---|---|---|
| **Người cần tra cứu**: nhân viên, nhất là người mới | Biết quy định đúng để làm việc ngay | Không rành thuật ngữ, có khi gõ không dấu |
| **Người giữ tài liệu**: hành chính, nhân sự, trưởng nhóm | Đưa tài liệu vào, gỡ bản cũ, bớt trả lời câu lặp lại | Không có đội IT riêng |

## 5. Giá trị mang lại

### Người cần tra cứu

- **Ai:** nhân viên cần áp dụng một quy định nhưng không nhớ nó nằm ở đâu.
- **Vì sao:** tìm lâu và không chắc mình đọc đúng bản.
- **Trước đây:** mở từng file trong thư mục chung, rồi nhắn hỏi và chờ.
- **Cách giải quyết:** hỏi bằng câu bình thường, nhận câu trả lời gắn với đoạn nguồn mở được.
- **Sau đó:** tự quyết định được, hoặc biết ngay là phải hỏi ai đó.
- **Lựa chọn khác:** tìm theo tên file (phải đoán đúng từ khóa); hỏi đồng nghiệp (phải chờ); chatbot phổ thông (phải tự đưa tài liệu vào, khó quản lý quyền và bản cũ).

> Hỏi một câu, có quy định đúng kèm chỗ để kiểm chứng.

### Người giữ tài liệu

- **Ai:** người thường xuyên bị hỏi cùng một loại câu.
- **Vì sao:** mất thời gian trả lời, và lo người khác dùng bản cũ.
- **Trước đây:** gửi lại file hoặc trả lời từng người.
- **Cách giải quyết:** tải tài liệu lên một lần; xóa là hệ thống ngừng dùng ngay.
- **Sau đó:** chỉ còn nhận những câu thật sự chưa có trong tài liệu.
- **Lựa chọn khác:** wiki nội bộ (phải viết lại nội dung); thư mục chung (không trả lời câu hỏi).

> Tải tài liệu lên một lần, để mọi người tự tra và tự kiểm chứng.

## 6. Giải pháp

Luồng chính: [sơ đồ TO-BE](diagrams/bpmn-to-be.svg).

**Tính năng của bản đầu**

| Tính năng | Nội dung | Story | Ưu tiên |
|---|---|---|---|
| Nạp tài liệu | PDF có chữ, DOCX, TXT, MD; xử lý nền, thấy trạng thái | US-01, US-02 | Must |
| Hỏi đáp có trích dẫn | Mỗi ý gắn với đoạn nguồn | US-03 | Must |
| Từ chối đúng lúc | Nói rõ khi thiếu căn cứ hoặc tài liệu mâu thuẫn | US-04 | Must |
| Xem nguồn | Mở đúng đoạn đã dùng | US-05 | Must |
| Xóa an toàn | Ngừng dùng ngay khi xóa | US-06 | Must |
| Riêng tư | Lịch sử hỏi chỉ chủ nhân xem được | US-07 | Must |
| Báo lỗi rõ | Lỗi AI không bị nói thành "không có thông tin" | US-09 | Must |
| Không bị tài liệu điều khiển | Chỉ dẫn cài trong tài liệu không đổi được cách AI trả lời | US-11 | Must |
| Giới hạn phạm vi | Hỏi trong thư mục hoặc tài liệu đã chọn | US-08 | Should |
| Đo chất lượng | So sánh các cấu hình trên cùng bộ câu hỏi | US-10 | Should |

Yêu cầu về bảo mật, tốc độ, quyền riêng tư và rủi ro riêng của AI: [nfr.md](nfr.md).

### Giả định và câu hỏi mở

Các ý dưới đây là giả định của nhóm, chưa kiểm chứng với người dùng. Xếp theo mức rủi ro.

| Mã | Giả định | Nếu sai thì |
|---|---|---|
| A1 | Nhân viên gặp việc tra cứu quy định đủ thường xuyên để thấy phiền | Phải chọn nhóm hoặc loại tài liệu khác |
| A2 | Lý do phải hỏi lại là không chắc bản nào đúng, không chỉ vì không tìm thấy file | Trọng tâm nên là tìm file, không phải trả lời |
| A3 | Người dùng có mở nguồn để kiểm tra | Cần làm nguồn nổi bật hơn trong câu trả lời |
| A4 | Câu "chưa đủ bằng chứng" được hiểu là đáng tin, không phải là hỏng | Cần đổi cách diễn đạt và gợi ý bước tiếp theo |
| A5 | Chờ 30–45 giây cho một câu trả lời là chấp nhận được | Ưu tiên hiện tiến độ hoặc rút ngắn thời gian |
| A6 | Doanh nghiệp chấp nhận gửi đoạn trích tài liệu tới dịch vụ AI bên ngoài | Ưu tiên phương án chạy model tại chỗ |

Câu hỏi mở: tài liệu thật có bao nhiêu bản scan; ai là người quyết định dùng công cụ mới; mức chi trả.

## 7. Phạm vi phát hành

| Giai đoạn | Nội dung |
|---|---|
| **Bản đầu** | Các tính năng ở mục 6 |
| **Tiếp theo** | Hỏi nối tiếp, hiện tiến độ trả lời, nút phản hồi, đọc bản scan, quản lý phiên bản tài liệu. Thứ tự theo [roadmap](../roadmap/README.md) |
| **Không làm** | Tự động gửi email, tạo việc hay ra quyết định thay người; chuyển giọng nói thành văn bản; đăng nhập một lần (SSO); phục vụ nhiều công ty trên cùng hệ thống |
