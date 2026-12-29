# Sơ đồ

| Sơ đồ | Trả lời câu hỏi | File |
|---|---|---|
| BPMN AS-IS | Hiện nay nhân viên tra một quy định thế nào? | [svg](bpmn-as-is.svg) · [bpmn](bpmn-as-is.bpmn) · [nguồn](bpmn-as-is.json) |
| BPMN TO-BE | Có Copilot thì quy trình đổi ra sao? | [svg](bpmn-to-be.svg) · [bpmn](bpmn-to-be.bpmn) · [nguồn](bpmn-to-be.json) |
| UML use case | Ai làm được gì với hệ thống? | [svg](use-case.svg) · [nguồn](use-case.puml) |
| UML sequence | Một câu hỏi đi qua các thành phần nào? | [svg](sequence-hoi-dap.svg) · [nguồn](sequence-hoi-dap.puml) |
| UML activity | Một tài liệu được xử lý qua các bước nào? | [svg](activity-nap-tai-lieu.svg) · [nguồn](activity-nap-tai-lieu.puml) |

## AS-IS: hiện nay

![BPMN AS-IS](bpmn-as-is.svg)

Toàn bộ quy trình này là **giả định**, cần người dùng xác nhận khi [phỏng vấn](../interview-plan.md):
- Tài liệu nằm trong một thư mục chung mà nhân viên mở được.
- Nhân viên tự tìm trước rồi mới hỏi.
- Mỗi loại tài liệu có một người phụ trách.
- Có lúc hỏi mà không được trả lời kịp.

## TO-BE: khi có Copilot

![BPMN TO-BE](bpmn-to-be.svg)

| Thay đổi | AS-IS | TO-BE |
|---|---|---|
| Tìm thông tin | Đoán file, đọc cả file | Hỏi một câu, hệ thống tìm đoạn |
| Kiểm chứng | Dựa vào phán đoán | Mở đúng đoạn nguồn |
| Không có đáp án | Mất công tìm rồi mới biết | Được báo ngay để đi hỏi |
| Người phụ trách | Nhận nhiều loại câu hỏi | Chỉ nhận câu tài liệu chưa trả lời được |

- "Đủ căn cứ" gồm cả câu trả lời một phần; khi đó màn hình nêu rõ phần còn thiếu.
- Bước tự sửa một lần khi AI trả sai định dạng nằm trong "Soạn trả lời kèm trích dẫn", xem chi tiết ở sơ đồ sequence.
- "Báo ngay" vẫn gồm thời gian chờ của hệ thống; một câu trả lời thường mất 30–45 giây.

## UML

![Use case](use-case.svg)

![Sequence](sequence-hoi-dap.svg)

![Activity](activity-nap-tai-lieu.svg)

## Sửa và dựng lại

- **BPMN:** sửa file `.json`, rồi chạy `spec_to_bpmn.py`, `bpmn_lint.py`, `spec_to_svg.py` và `simulate_tokens.py` của skill `bpmn-modeling`. File `.bpmn` cũng mở và kéo chỉnh được trên [bpmn.io](https://demo.bpmn.io).
- **UML:** sửa file `.puml`, rồi chạy `java -jar plantuml.jar -charset UTF-8 -tsvg *.puml`.
