# Kế hoạch phỏng vấn và dùng thử

Phiên bản 1.0 · Kiểm tra các giả định A1–A6 trong [PRD](prd.md#giả-định-và-câu-hỏi-mở)

> **Trạng thái: chưa thực hiện.** Dùng khi có người tham gia. Đến lúc đó, các giả định trong PRD vẫn để mở.

## 1. Quyết định cần đưa ra

Sau 5–8 buổi, nhóm trả lời được:
1. Vấn đề tra cứu quy định có thật và đủ phiền không (A1, A2)?
2. Người dùng có hiểu và tin đúng mức vào trích dẫn, câu từ chối không (A3, A4)?
3. Việc tiếp theo nên làm là gì: giảm thời gian chờ, hỏi nối tiếp, đọc bản scan, hay việc khác (A5, A6)?

## 2. Người tham gia

- 5–8 người đang làm ở doanh nghiệp nhỏ: khoảng 2/3 là nhân viên hay phải tra cứu, 1/3 là người giữ tài liệu.
- Ưu tiên người không làm lập trình và không quen với dự án.
- Mỗi buổi 40 phút, gặp trực tiếp vì sản phẩm chạy trên máy của nhóm. Một người hỏi, một người ghi.

## 3. Chuẩn bị

- [ ] Hệ thống đã nạp 10 tài liệu mẫu trong `eval/datasets/corpus/`, thử trước cả 5 câu ở mục 5.
- [ ] Một thư mục chứa đúng 10 file đó cho phần tự tìm.
- [ ] Kiểm tra hạn mức Gemini trong ngày. Mỗi câu hỏi tốn khoảng 8 lượt gọi.
- [ ] Đồng hồ bấm giờ và phiếu ghi ở mục 7.
- [ ] Chỉ dùng tài liệu mẫu. **Không** nhận tài liệu thật của người tham gia, vì nội dung sẽ được gửi tới Gemini.

## 4. Phần 1: Hỏi về công việc (15 phút, chưa mở sản phẩm)

**Mở đầu (2 phút).** "Bọn mình muốn hiểu cách anh/chị tìm quy định trong công ty. Không có câu trả lời đúng hay sai. Mình xin phép ghi chép, không ghi tên và tên công ty. Anh/chị có thể dừng bất cứ lúc nào."

| Câu hỏi | Kiểm tra |
|---|---|
| Anh/chị làm công việc gì, thường phải dùng những tài liệu nội bộ nào? | Bối cảnh |
| Kể lại lần gần nhất anh/chị cần biết một quy định của công ty. Chuyện diễn ra thế nào? | A1, AS-IS |
| Lúc đó anh/chị tìm ở đâu trước? Mất bao lâu? Có hỏi ai không? | A1, AS-IS |
| Đoạn nào khó chịu nhất? | A2 |
| Có lần nào tìm thấy file rồi mà vẫn phải hỏi lại không? Vì sao? | A2 |
| Công ty đã thử cách nào để dễ tìm hơn chưa? Kết quả ra sao? | Lựa chọn khác |
| Tài liệu đó dạng gì: file gõ, bản scan, ảnh chụp? | Câu hỏi mở |
| Công ty có quy định gì về việc đưa tài liệu lên dịch vụ bên ngoài không? | A6 |

*Người giữ tài liệu hỏi thêm:* Tuần vừa rồi có mấy người hỏi anh/chị về quy định? Hỏi gì? Khi có bản mới, anh/chị làm gì với bản cũ?

**Lưu ý khi hỏi:** hỏi về việc đã xảy ra, không hỏi "anh/chị có dùng thử không". Không giới thiệu sản phẩm ở phần này. Khi nghe ý hay, hỏi tiếp "Anh/chị cho ví dụ cụ thể được không?".

## 5. Phần 2: Giao việc (20 phút)

Đọc đề, để người tham gia tự làm và nói to điều đang nghĩ. Không gợi ý. Bấm giờ từ lúc đọc xong đề đến lúc họ nói đáp án cuối. Dừng ở 5 phút.

| Việc | Đề đọc cho người tham gia | Đáp án đúng |
|---|---|---|
| T1 | Bạn làm toàn thời gian. Cả năm được nghỉ phép mấy ngày? | 12 ngày |
| T2 | Đi công tác về, bạn phải nộp hồ sơ hoàn tiền trong bao lâu? | 7 ngày làm việc sau khi kết thúc chuyến đi |
| T3 | Bạn muốn xin giảm giá đặc biệt cho khách. Dùng biểu mẫu nào, và bao lâu thì được phản hồi? | BM-07; 2 ngày làm việc từ khi hồ sơ đủ thông tin |
| T4 | Bạn được tự đề xuất giảm giá thông thường tối đa bao nhiêu? | Chưa xác định được: bản A ghi 3%, bản B ghi 5% |
| T5 | Mật khẩu Wi-Fi văn phòng là gì? | Tài liệu không có |

**So sánh với tự tìm:** T1 và T2 khó ngang nhau, nên đổi vai cho nhau.

| Người tham gia | T1 | T2 | T3–T5 |
|---|---|---|---|
| Số lẻ | Tự tìm trong thư mục | Copilot | Copilot |
| Số chẵn | Copilot | Tự tìm trong thư mục | Copilot |

Sau mỗi việc, hỏi: "Anh/chị chắc chắn mức nào, từ 1 đến 5? Vì sao?" Không nói đúng hay sai cho tới hết buổi.

## 6. Phần 3: Nhìn lại (5 phút)

- Chỗ nào làm anh/chị ngạc nhiên hoặc khó hiểu?
- Khi hệ thống báo chưa đủ bằng chứng, anh/chị nghĩ chuyện gì đang xảy ra?
- Lần gần nhất anh/chị kể lúc nãy, nếu có công cụ này thì khác đi thế nào, hoặc không khác gì?
- Mình nên nói chuyện thêm với ai?

Cuối buổi, cho người tham gia biết đáp án đúng.

## 7. Phiếu ghi mỗi buổi

Lưu phiếu **ngoài repo**. Chỉ đưa vào repo bản tổng hợp không có tên người, tên công ty.

```text
Mã người tham gia: P__        Ngày:            Vai trò: tra cứu / giữ tài liệu
Đồng ý ghi chép: có / không

PHẦN 1
Lần gần nhất tra quy định:
Cách đang dùng, thời gian:
Khó chịu nhất:
Lý do phải hỏi lại: không thấy file / không chắc bản / không hiểu nội dung / khác:
Câu nói đáng nhớ (nguyên văn):
Điều bất ngờ:

PHẦN 2
Việc | Cách (tự tìm/Copilot) | Giây | Đúng? | Có mở nguồn? | Chắc chắn 1–5 | Ghi chú
T1   |
T2   |
T3   |
T4   |
T5   |
Lỗi kỹ thuật gặp phải:

PHẦN 3
Hiểu câu "chưa đủ bằng chứng" là:
Phản ứng khi phải chờ:
Việc cần làm tiếp:
```

## 8. Cách đọc kết quả

| Tín hiệu | Kết luận | Hành động |
|---|---|---|
| Dưới nửa số người kể được một lần tra cứu gần đây | A1 yếu | Xem lại nhóm người dùng trước khi làm thêm tính năng |
| Lý do hỏi lại chủ yếu là không thấy file | A2 sai | Ưu tiên tìm và sắp xếp tài liệu |
| Đa số không mở nguồn ở T4 mà vẫn chắc 4–5 | A3 sai, rủi ro tin quá mức | Làm nổi bật cảnh báo mâu thuẫn |
| Có người coi T5 là sản phẩm hỏng | A4 yếu | Sửa câu từ chối, gợi ý bước tiếp theo |
| Thời gian trung vị không giảm được 30% so với tự tìm, hoặc nhiều người than phiền khi chờ | A5 yếu, KR2 không đạt | Ưu tiên hiện tiến độ ([roadmap 05](../roadmap/05-streaming-progress.md)) |

- Ngưỡng ở trên là đề xuất, chốt trước buổi đầu tiên và không đổi giữa chừng.
- Báo cáo bằng số người, ví dụ "6/8 người". Không đổi sang phần trăm hay suy ra cho cả thị trường.
- Lỗi kỹ thuật và việc bỏ dở vẫn được tính, không loại khỏi kết quả.
- Thư mục chỉ có 10 file ngắn nên tự tìm dễ hơn thực tế; ghi rõ khi so thời gian.
- Không dùng câu trả lời phỏng vấn để chỉnh bộ câu hỏi đánh giá `test2`.
