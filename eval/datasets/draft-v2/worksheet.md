# Gói duyệt nhãn v2 — DRAFT / chưa được duyệt

72 câu giả lập; đáp án tham chiếu do Codex draft, chưa phải benchmark.
Hai người đọc độc lập và điền reviewer-a.csv / reviewer-b.csv với mã reviewer khác nhau.
Đọc câu hỏi, đáp án và tài liệu gốc; kiểm tra điều kiện, số liệu, ngày hiệu lực và vị trí.
Mỗi người dùng pending / approved / changes_requested; ghi lý do và bất đồng trong notes.
Hai người đối chiếu rồi ghi kết luận vào human_review.csv; dùng đủ hai mã annotator/reviewer.
Bất đồng chưa giải quyết giữ changes_requested, ghi cả hai ý kiến và lý do kết luận trong notes.
Ít nhất 30% (22/72) câu cần được người duyệt viết lại như người dùng thật hỏi.
Ghi cách hỏi mới vào rewritten_question. Không sửa gold/ID/split/hashes trong gói này.
Đề nghị sửa nhãn hoặc câu hỏi cần được áp dụng và kiểm chứng lại ở đợt được xác nhận.
Không chạy publisher v1; T4 sẽ áp dụng review, remap và publish v2 khi đủ điều kiện.
Gold scan là trích seed tại trang ảnh để con người kiểm tra, chưa là OCR/parser spans/chunks.
History là fixture draft do tác giả viết, không phải output model; kiểm tra không lộ đáp án.
Không dùng test2 để tune. Kiểm tra phần mềm không thay human review; Codex không tự approve.

| Slice | dev2 | test2 | Tổng |
|---|---:|---:|---:|
| conflict | 3 | 5 | 8 |
| follow_up | 5 | 3 | 8 |
| identifier | 1 | 7 | 8 |
| multi_doc | 4 | 4 | 8 |
| no_diacritics | 6 | 2 | 8 |
| scan | 4 | 4 | 8 |
| table | 2 | 6 | 8 |
| text | 1 | 7 | 8 |
| unanswerable | 3 | 5 | 8 |

## v2q001 · test2 · text

**Câu hỏi:** Người mới thử việc tại Thiên Lam trong bao lâu và nhận bao nhiêu phần trăm lương chính thức?

**Đáp án draft:** Thử việc 60 ngày, hưởng 85% lương chính thức của vị trí đã thống nhất.
**Fact:** F-HR-05
**Family / loại:** hr-trial / direct_fact

- D01 · `v2:D01:b000031` · offsets [0, 366) · `{"kind": "pdf_page", "page_start": 3, "page_end": 3, "block_start": 7, "block_end": 7, "bbox": [68.0, 345.2080383300781, 526.7120361328125, 398.0920715332031]}`
  > 1. Thời gian thử việc là 60 ngày; lương thử việc bằng 85% lương chính thức của vị trí đã thống nhất. HCNS ghi rõ điều kiện này trong hồ sơ thử việc để người lao động đối chiếu. Việc thực hiện một nhiệm vụ đạt yêu cầu trước khi hết thời gian thử việc không tự thay đổi ngày kết thúc hoặc mức lương; mọi điều chỉnh cần được thông báo và ghi nhận trong hồ sơ liên quan.
[Mở D01](corpus/so_tay_nhan_su_2025.pdf)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q002 · test2 · text

**Câu hỏi:** Lịch làm việc tại TP.HCM và sáng thứ Bảy ở chi nhánh Đà Nẵng khác nhau thế nào?

**Đáp án draft:** TP.HCM làm 08:00–17:00 thứ Hai–thứ Sáu, nghỉ trưa 12:00–13:00. Đà Nẵng áp dụng lịch này và thêm sáng thứ Bảy 08:00–11:30.
**Fact:** F-HR-06
**Family / loại:** hr-hours / multi_section

- D01 · `v2:D01:b000037` · offsets [0, 355) · `{"kind": "pdf_page", "page_start": 4, "page_end": 4, "block_start": 3, "block_end": 3, "bbox": [68.0, 117.10800170898438, 526.6160278320312, 169.9919891357422]}`
  > 1. Tại trụ sở TP.HCM, giờ làm việc từ 08:00 đến 17:00, nghỉ trưa từ 12:00 đến 13:00, từ thứ Hai đến thứ Sáu. Chi nhánh Đà Nẵng áp dụng lịch trên và làm thêm sáng thứ Bảy từ 08:00 đến 11:30. Người quản lý căn cứ nơi bố trí công việc để phổ biến đúng lịch; không lấy một cuộc hẹn khách hàng vào ngày nghỉ làm căn cứ tự sửa lịch làm việc chung của chi nhánh.
[Mở D01](corpus/so_tay_nhan_su_2025.pdf)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q003 · test2 · text

**Câu hỏi:** Xin nghỉ phép cần mẫu nào và gửi trước ít nhất mấy ngày làm việc?

**Đáp án draft:** Dùng BM-NS-03, gửi trước ít nhất 3 ngày làm việc; gửi phiếu chưa thay thế xác nhận lịch nghỉ.
**Fact:** F-HR-07
**Family / loại:** hr-request / direct_fact

- D01 · `v2:D01:b000050` · offsets [0, 345) · `{"kind": "pdf_page", "page_start": 5, "page_end": 5, "block_start": 7, "block_end": 7, "bbox": [68.0, 318.8080139160156, 526.64013671875, 371.6920471191406]}`
  > 1. Người lao động xin nghỉ phép bằng biểu mẫu BM-NS-03, gửi trước ít nhất 3 ngày làm việc. Phiếu ghi thời gian nghỉ, người nhận bàn giao và công việc cần tiếp tục xử lý. Trưởng bộ phận kiểm tra kế hoạch nhân sự; HCNS đối chiếu điều kiện và số dư. Việc gửi biểu mẫu hoặc nhắn trong nhóm chỉ ghi nhận đề nghị, chưa thay thế xác nhận cho lịch nghỉ.
[Mở D01](corpus/so_tay_nhan_su_2025.pdf)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q004 · test2 · text

**Câu hỏi:** Trưởng nhóm bay một chặng 5 giờ có đương nhiên được mua vé hạng thương gia theo quy chế không?

**Đáp án draft:** Không. Vé thông thường là phổ thông; ngoại lệ thương gia yêu cầu từ Trưởng phòng trở lên và chặng bay trên 4 giờ.
**Fact:** F-CT-03
**Family / loại:** travel-flight / conditional

- D03 · `v2:D03:b000033` · offsets [0, 276) · `{"kind": "docx_block", "block_start": 32, "block_end": 32}`
  > 1. Vé máy bay sử dụng hạng phổ thông. Người có cấp bậc từ Trưởng phòng trở lên được sử dụng hạng thương gia nếu chặng bay trên 4 giờ. Điều kiện thời gian được xét theo từng chặng bay, không cộng thời gian chờ nối chuyến; chặng bay đúng 4 giờ chưa đáp ứng điều kiện trên 4 giờ.
[Mở D03](corpus/quy_che_cong_tac_phi.docx)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q005 · test2 · text

**Câu hỏi:** Phát hiện hàng lỗi thì phải đưa đi đâu và thời hạn được tính từ lúc nào?

**Đáp án draft:** Chuyển vào KQ-01 trong 24 giờ kể từ khi phát hiện, không chờ kết luận nguyên nhân.
**Fact:** F-KHO-01
**Family / loại:** warehouse-qc / direct_fact

- D06 · `v2:D06:b000058` · offsets [0, 368) · `{"kind": "pdf_page", "page_start": 5, "page_end": 5, "block_start": 3, "block_end": 3, "bbox": [68.0, 117.10800170898438, 526.6160278320312, 169.9919891357422]}`
  > Hàng lỗi phải chuyển vào khu KQ-01 trong 24 giờ kể từ khi phát hiện. Nhân viên ghi thời điểm phát hiện, dấu hiệu lỗi, vị trí hiện tại và người đã nhận thông tin. Thời hạn được tính từ khi phát hiện tình trạng, không từ lúc có kết luận nguyên nhân. Trưởng kho bố trí cách di chuyển phù hợp; việc đã báo cho KTDV không tự thay thế bước chuyển hàng vào khu chờ kiểm định.
[Mở D06](corpus/sop_nhap_xuat_kho.pdf)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q006 · test2 · text

**Câu hỏi:** Kho kiểm kê định kỳ lúc nào và khi chênh lệch vượt 2% phải lập giấy gì?

**Đáp án draft:** Kiểm kê cuối mỗi quý; chênh lệch trên 2% phải lập BM-KHO-07.
**Fact:** F-KHO-02
**Family / loại:** warehouse-inventory / multi_section

- D06 · `v2:D06:b000070` · offsets [0, 424) · `{"kind": "pdf_page", "page_start": 6, "page_end": 6, "block_start": 3, "block_end": 3, "bbox": [68.0, 117.10800170898438, 526.7120361328125, 183.19198608398438]}`
  > Kiểm kê định kỳ được thực hiện cuối mỗi quý. Trưởng kho phối hợp Kế toán xác định danh sách, vị trí và trạng thái hàng cần kiểm, bao gồm hàng đang chuyển và hàng chờ kiểm định. Việc kiểm đếm phải giúp phân biệt hàng có thật tại kho với hàng chỉ đang được theo dõi qua hồ sơ. Các nghiệp vụ phát sinh trong lúc kiểm được ghi nhận riêng để đối chiếu, không tự dừng cập nhật thực tế chỉ để số liệu trên danh sách không thay đổi.

- D06 · `v2:D06:b000075` · offsets [0, 381) · `{"kind": "pdf_page", "page_start": 6, "page_end": 6, "block_start": 8, "block_end": 8, "bbox": [68.0, 380.70806884765625, 526.77197265625, 446.7921142578125]}`
  > Chênh lệch trên 2% phải lập biên bản BM-KHO-07. Biên bản nêu phạm vi đối chiếu, số liệu làm căn cứ, kết quả kiểm lại và phần chưa xác minh; không chỉ ghi một tỷ lệ thiếu cách tính. Trường hợp đúng 2% chưa thuộc ngưỡng bắt buộc trên 2% này, nhưng sai lệch vẫn phải được theo dõi, giải thích và xử lý theo hồ sơ. Không làm tròn một tỷ lệ trên ngưỡng xuống bằng ngưỡng để bỏ biên bản.
[Mở D06](corpus/sop_nhap_xuat_kho.pdf)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q007 · test2 · text

**Câu hỏi:** Hai bên đã xác nhận chậm SLA 30 giờ thì mức phạt chiếm bao nhiêu phần trăm phí dịch vụ tháng?

**Đáp án draft:** 10% phí dịch vụ tháng vì 0,5% × 30 = 15% nhưng trần phạt là 10%; không tính trên giá máy hoặc linh kiện.
**Fact:** F-DV-03
**Family / loại:** service-penalty / conditional

- D07 · `v2:D07:b000088` · offsets [0, 330) · `{"kind": "pdf_page", "page_start": 8, "page_end": 8, "block_start": 6, "block_end": 6, "bbox": [68.0, 285.4079895019531, 526.712158203125, 338.2920227050781]}`
  > 1. Mức phạt chậm SLA là 0,5% phí dịch vụ tháng cho mỗi giờ trễ, tối đa 10% phí dịch vụ tháng. Căn cứ là phần phí tháng của dịch vụ được đối chiếu, không phải giá mua thiết bị hoặc tổng giá trị mua linh kiện. Người lập hồ sơ phải nêu mốc cam kết, mốc thực tế và phần trễ đã được làm rõ để các bên kiểm tra cách xác định khoản phạt.

- D07 · `v2:D07:b000089` · offsets [0, 380) · `{"kind": "pdf_page", "page_start": 8, "page_end": 8, "block_start": 7, "block_end": 7, "bbox": [68.0, 345.2080383300781, 526.7482299804688, 411.2920837402344]}`
  > 2. Cách thể hiện trong bảng đối chiếu là: phí dịch vụ tháng nhân với mức nhỏ hơn giữa 0,5% nhân số giờ trễ được xác nhận và 10%. Công thức minh họa giới hạn mức phạt, không tự kết luận một hồ sơ đang tranh luận đã có số giờ trễ cuối cùng. Nếu căn cứ mốc thời gian chưa thống nhất, bảng nêu phần còn chờ xác minh và không trình một con số dự kiến như kết quả hai bên đã chấp thuận.
[Mở D07](corpus/hop_dong_bao_tri_mau.pdf)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q008 · dev2 · text

**Câu hỏi:** Chiều thứ Bảy gọi tổng đài Thiên Lam còn có người tiếp nhận tới mấy giờ?

**Đáp án draft:** Tổng đài hoạt động tới 20:00; khung tiếp nhận là 07:30–20:00, kể cả thứ Bảy.
**Fact:** F-CSKH-01
**Family / loại:** support-hours / paraphrase

- D09 · `v2:D09:b000013` · offsets [0, 288) · `{"kind": "line_range", "line_start": 25, "line_end": 25}`
  > Tổng đài CSKH 1800-0000 (giả lập) hoạt động 07:30–20:00, kể cả thứ Bảy. Khách gửi email đến cskh@thienlam.example cần nêu tên đơn vị và thiết bị để nhân viên tra cứu. Ngoài khung tiếp nhận, email vẫn là nơi lưu yêu cầu; không suy từ thời điểm gửi thư thành cam kết kỹ thuật viên đến ngay.
[Mở D09](corpus/faq_cham_soc_khach_hang.md)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q009 · test2 · table

**Câu hỏi:** Theo bảng công tác phí, nhân viên đi vùng 1 được phụ cấp lưu trú bao nhiêu mỗi ngày?

**Đáp án draft:** 300.000 đồng/ngày cho nhân viên ở vùng 1.
**Fact:** F-CT-01
**Family / loại:** travel-rates-staff / direct_fact

- D03 · `v2:D03:b000023` · offsets [0, 49) · `{"kind": "docx_table", "table": 1, "row_start": 2, "row_end": 2}`
  > Nhân viên | 300.000 | 220.000 | 900.000 | 650.000
[Mở D03](corpus/quy_che_cong_tac_phi.docx)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q010 · test2 · table

**Câu hỏi:** Nhân viên đi vùng 2 có trần khách sạn bao nhiêu một đêm?

**Đáp án draft:** 650.000 đồng/đêm; thanh toán theo thực tế có chứng từ và không vượt trần.
**Fact:** F-CT-01
**Family / loại:** travel-rates-staff / direct_fact

- D03 · `v2:D03:b000023` · offsets [0, 49) · `{"kind": "docx_table", "table": 1, "row_start": 2, "row_end": 2}`
  > Nhân viên | 300.000 | 220.000 | 900.000 | 650.000

- D03 · `v2:D03:b000026` · offsets [0, 297) · `{"kind": "docx_block", "block_start": 24, "block_end": 24}`
  > 2. Phụ cấp lưu trú và trần tiền khách sạn là hai căn cứ khác nhau. Phụ cấp được tính theo mức ngày nêu trong bảng; tiền khách sạn được thanh toán theo chi phí thực tế có chứng từ nhưng không vượt trần tương ứng. Phòng giá thấp hơn trần không làm phát sinh quyền nhận phần chênh lệch bằng tiền mặt.
[Mở D03](corpus/quy_che_cong_tac_phi.docx)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q011 · test2 · table

**Câu hỏi:** Trưởng nhóm công tác ở Đà Nẵng được lưu trú và trần khách sạn mức nào?

**Đáp án draft:** Đà Nẵng thuộc vùng 1: lưu trú 350.000 đồng/ngày, khách sạn tối đa 1.100.000 đồng/đêm.
**Fact:** F-CT-01
**Family / loại:** travel-rates-lead / multi_section

- D03 · `v2:D03:b000021` · offsets [0, 244) · `{"kind": "docx_block", "block_start": 22, "block_end": 22}`
  > 1. Vùng 1 gồm Hà Nội, TP.HCM và Đà Nẵng; vùng 2 gồm các tỉnh, thành còn lại. Tra vùng theo địa điểm thực hiện nhiệm vụ, không theo nơi xuất phát của người đi công tác. Các mức dưới đây được áp dụng riêng cho từng người theo cấp bậc đã xác nhận.

- D03 · `v2:D03:b000024` · offsets [0, 53) · `{"kind": "docx_table", "table": 1, "row_start": 3, "row_end": 3}`
  > Trưởng nhóm | 350.000 | 260.000 | 1.100.000 | 800.000
[Mở D03](corpus/quy_che_cong_tac_phi.docx)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q012 · test2 · table

**Câu hỏi:** Trưởng phòng công tác vùng 2 có phụ cấp lưu trú và trần phòng bao nhiêu?

**Đáp án draft:** Lưu trú 320.000 đồng/ngày; khách sạn tối đa 1.000.000 đồng/đêm.
**Fact:** F-CT-01
**Family / loại:** travel-rates-manager / direct_fact

- D03 · `v2:D03:b000025` · offsets [0, 64) · `{"kind": "docx_table", "table": 1, "row_start": 4, "row_end": 4}`
  > Trưởng phòng trở lên | 450.000 | 320.000 | 1.500.000 | 1.000.000
[Mở D03](corpus/quy_che_cong_tac_phi.docx)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q013 · test2 · table

**Câu hỏi:** Đơn mua đúng 50 triệu đồng có phải trình Tổng Giám đốc không?

**Đáp án draft:** Không theo ngưỡng này: đúng 50 triệu cần cả Trưởng phòng và Kế toán trưởng; Tổng Giám đốc áp dụng khi trên 50 đến 200 triệu.
**Fact:** F-MH-01
**Family / loại:** purchase-threshold / conditional

- D04 · `v2:D04:b000014` · offsets [0, 106) · `{"kind": "pdf_page", "page_start": 1, "page_end": 1, "block_start": 14, "block_end": 14, "bbox": [68.24999936421712, 437.80015563964844, 526.7499491373698, 474.60020446777344], "table": 1, "row_start": 3, "row_end": 3}`
  > Từ 10 đến 50 triệu đồng | Trưởng phòng và Kế toán trưởng | Bao gồm cả đúng 10 triệu và đúng 50 triệu đồng.

- D04 · `v2:D04:b000015` · offsets [0, 92) · `{"kind": "pdf_page", "page_start": 1, "page_end": 1, "block_start": 15, "block_end": 15, "bbox": [68.24999936421712, 474.60020446777344, 526.7499491373698, 511.40025329589844], "table": 1, "row_start": 4, "row_end": 4}`
  > Trên 50 đến 200 triệu đồng | Tổng Giám đốc | Không gồm 50 triệu; có gồm đúng 200 triệu đồng.
[Mở D04](corpus/ma_tran_phe_duyet_mua_hang.pdf)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q014 · test2 · table

**Câu hỏi:** Giá trị mua đúng 200 triệu và 201 triệu thuộc hai cấp duyệt nào?

**Đáp án draft:** Đúng 200 triệu thuộc Tổng Giám đốc; 201 triệu thuộc Hội đồng quản trị.
**Fact:** F-MH-01
**Family / loại:** purchase-threshold / conditional

- D04 · `v2:D04:b000015` · offsets [0, 92) · `{"kind": "pdf_page", "page_start": 1, "page_end": 1, "block_start": 15, "block_end": 15, "bbox": [68.24999936421712, 474.60020446777344, 526.7499491373698, 511.40025329589844], "table": 1, "row_start": 4, "row_end": 4}`
  > Trên 50 đến 200 triệu đồng | Tổng Giám đốc | Không gồm 50 triệu; có gồm đúng 200 triệu đồng.

- D04 · `v2:D04:b000016` · offsets [0, 86) · `{"kind": "pdf_page", "page_start": 1, "page_end": 1, "block_start": 16, "block_end": 16, "bbox": [68.24999936421712, 511.40025329589844, 526.7499491373698, 548.2751922607422], "table": 1, "row_start": 5, "row_end": 5}`
  > Trên 200 triệu đồng | Hội đồng quản trị | Chỉ áp dụng khi giá trị vượt 200 triệu đồng.
[Mở D04](corpus/ma_tran_phe_duyet_mua_hang.pdf)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q015 · dev2 · table

**Câu hỏi:** Tiền công xử lý kéo giấy cho máy in đa chức năng A4 là bao nhiêu, tính theo đơn vị gì?

**Đáp án draft:** 350.000 đồng/máy/lần, chưa thuế và linh kiện.
**Fact:** F-BG-01
**Family / loại:** repair-price / direct_fact

- D12 · `v2:D12:b000015` · offsets [0, 65) · `{"kind": "pdf_page", "page_start": 1, "page_end": 1, "block_start": 15, "block_end": 15, "bbox": [68.24999936421712, 447.90016174316406, 526.7499491373698, 472.60020446777344], "table": 1, "row_start": 3, "row_end": 3}`
  > Máy in đa chức năng A4: xử lý cơ cấu kéo giấy | máy/lần | 350.000

- D12 · `v2:D12:b000010` · offsets [0, 361) · `{"kind": "pdf_page", "page_start": 1, "page_end": 1, "block_start": 10, "block_end": 10, "bbox": [68.0, 253.80799865722656, 526.7958984375, 306.6920471191406]}`
  > Bảng giá áp dụng cho tiền công sửa chữa theo yêu cầu đối với máy in, máy photocopy và máy chiếu do Thiên Lam tiếp nhận trong năm 2026. Đơn giá tại Điều 2 là tiền công cho một thiết bị trong một lần xử lý thuộc nhóm ghi trong bảng, chưa bao gồm thuế và linh kiện. KTDV xác định nhóm sau khi kiểm tra; CSKH không ghép nhiều dòng chỉ vì khách mô tả nhiều dấu hiệu.
[Mở D12](corpus/bang_gia_dich_vu_sua_chua_2026.pdf)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q016 · dev2 · table

**Câu hỏi:** Sửa kéo giấy máy in đơn năng A4 ngoài giờ, khách còn hợp đồng và việc sửa nằm ngoài phí định kỳ: tiền công sau giảm và phụ phí là bao nhiêu?

**Đáp án draft:** Cơ bản 250.000 đồng/máy/lần; giảm 10% cơ bản còn 225.000 đồng, cộng 30% cơ bản là 75.000 đồng, tổng 300.000 đồng trước thuế, chưa gồm linh kiện.
**Fact:** F-BG-01, F-BG-02, F-BG-03
**Family / loại:** repair-price / conditional

- D12 · `v2:D12:b000014` · offsets [0, 61) · `{"kind": "pdf_page", "page_start": 1, "page_end": 1, "block_start": 14, "block_end": 14, "bbox": [68.24999936421712, 423.2001190185547, 526.7499491373698, 447.90016174316406], "table": 1, "row_start": 2, "row_end": 2}`
  > Máy in đơn năng A4: xử lý cơ cấu kéo giấy | máy/lần | 250.000

- D12 · `v2:D12:b000026` · offsets [0, 382) · `{"kind": "pdf_page", "page_start": 2, "page_end": 2, "block_start": 6, "block_end": 6, "bbox": [68.0, 274.2080078125, 526.760009765625, 340.29205322265625]}`
  > Khách còn hợp đồng bảo trì hiệu lực được giảm 10% tiền công cơ bản đối với công việc ngoài phạm vi phí định kỳ. Chiết khấu không áp dụng cho linh kiện và không giảm phần phụ phí ngoài giờ. Khi phát sinh cả hai, tổng tiền công bằng 90% tiền công cơ bản cộng phụ phí 30% tính trên tiền công cơ bản, chưa tính thuế. Không áp dụng chiết khấu lần nữa cho công việc đã nằm trong hợp đồng.

- D12 · `v2:D12:b000027` · offsets [0, 371) · `{"kind": "pdf_page", "page_start": 2, "page_end": 2, "block_start": 7, "block_end": 7, "bbox": [68.0, 347.20806884765625, 526.8679809570312, 413.2921142578125]}`
  > Ví dụ: xử lý cơ cấu kéo giấy của máy in đơn năng A4 có tiền công cơ bản 250.000 đồng. Nếu khách đủ điều kiện chiết khấu và công việc thực hiện ngoài giờ, tiền công sau chiết khấu là 225.000 đồng, phụ phí là 75.000 đồng, tổng 300.000 đồng trước thuế, chưa gồm linh kiện. Ví dụ chỉ minh họa phép tính; hồ sơ vẫn phải xác định đúng thiết bị, lịch làm và tình trạng hợp đồng.
[Mở D12](corpus/bang_gia_dich_vu_sua_chua_2026.pdf)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q017 · test2 · identifier

**Câu hỏi:** BM-MH-01 là biểu mẫu gì?

**Đáp án draft:** Bảng tổng hợp báo giá và phương án lựa chọn.
**Fact:** F-MH-04
**Family / loại:** purchase-forms / exact_identifier

- D05 · `v2:D05:b000016` · offsets [0, 369) · `{"kind": "docx_block", "block_start": 16, "block_end": 16}`
  > 1. BM-MH-01 là Bảng tổng hợp báo giá và phương án lựa chọn; BM-MH-02 là Phiếu đề nghị mua và trình duyệt; BM-MH-03 là Biên bản giao nhận, nghiệm thu; BM-MH-04 là Phiếu chuyển hồ sơ thanh toán. Các mẫu sử dụng chung thông tin nhận diện nhu cầu và bộ phận đề nghị. Người lập ghi nội dung đủ để lần theo hồ sơ, không đặt cùng một tên viết tắt cho những đơn hàng khác nhau.
[Mở D05](corpus/quy_trinh_mua_hang.docx)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q018 · test2 · identifier

**Câu hỏi:** Muốn lập Phiếu đề nghị mua và trình duyệt thì tìm mã nào?

**Đáp án draft:** BM-MH-02.
**Fact:** F-MH-04
**Family / loại:** purchase-forms / exact_identifier

- D05 · `v2:D05:b000016` · offsets [0, 369) · `{"kind": "docx_block", "block_start": 16, "block_end": 16}`
  > 1. BM-MH-01 là Bảng tổng hợp báo giá và phương án lựa chọn; BM-MH-02 là Phiếu đề nghị mua và trình duyệt; BM-MH-03 là Biên bản giao nhận, nghiệm thu; BM-MH-04 là Phiếu chuyển hồ sơ thanh toán. Các mẫu sử dụng chung thông tin nhận diện nhu cầu và bộ phận đề nghị. Người lập ghi nội dung đủ để lần theo hồ sơ, không đặt cùng một tên viết tắt cho những đơn hàng khác nhau.
[Mở D05](corpus/quy_trinh_mua_hang.docx)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q019 · test2 · identifier

**Câu hỏi:** BM-MH-03 và BM-MH-04 khác nhau về mục đích sử dụng thế nào?

**Đáp án draft:** BM-MH-03 là Biên bản giao nhận, nghiệm thu; BM-MH-04 là Phiếu chuyển hồ sơ thanh toán.
**Fact:** F-MH-04
**Family / loại:** purchase-forms / exact_identifier

- D05 · `v2:D05:b000016` · offsets [0, 369) · `{"kind": "docx_block", "block_start": 16, "block_end": 16}`
  > 1. BM-MH-01 là Bảng tổng hợp báo giá và phương án lựa chọn; BM-MH-02 là Phiếu đề nghị mua và trình duyệt; BM-MH-03 là Biên bản giao nhận, nghiệm thu; BM-MH-04 là Phiếu chuyển hồ sơ thanh toán. Các mẫu sử dụng chung thông tin nhận diện nhu cầu và bộ phận đề nghị. Người lập ghi nội dung đủ để lần theo hồ sơ, không đặt cùng một tên viết tắt cho những đơn hàng khác nhau.
[Mở D05](corpus/quy_trinh_mua_hang.docx)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q020 · test2 · identifier

**Câu hỏi:** BM-KHO-07 phải lập khi chênh lệch kiểm kê ở mức nào?

**Đáp án draft:** Khi chênh lệch trên 2%; đúng 2% chưa thuộc ngưỡng bắt buộc này.
**Fact:** F-KHO-02
**Family / loại:** warehouse-inventory / exact_identifier

- D06 · `v2:D06:b000075` · offsets [0, 381) · `{"kind": "pdf_page", "page_start": 6, "page_end": 6, "block_start": 8, "block_end": 8, "bbox": [68.0, 380.70806884765625, 526.77197265625, 446.7921142578125]}`
  > Chênh lệch trên 2% phải lập biên bản BM-KHO-07. Biên bản nêu phạm vi đối chiếu, số liệu làm căn cứ, kết quả kiểm lại và phần chưa xác minh; không chỉ ghi một tỷ lệ thiếu cách tính. Trường hợp đúng 2% chưa thuộc ngưỡng bắt buộc trên 2% này, nhưng sai lệch vẫn phải được theo dõi, giải thích và xử lý theo hồ sơ. Không làm tròn một tỷ lệ trên ngưỡng xuống bằng ngưỡng để bỏ biên bản.
[Mở D06](corpus/sop_nhap_xuat_kho.pdf)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q021 · test2 · identifier

**Câu hỏi:** KHO-HCM-01 và KHO-DN-01 chỉ hai kho ở đâu?

**Đáp án draft:** KHO-HCM-01 là kho TP.HCM; KHO-DN-01 là kho Đà Nẵng.
**Fact:** F-KHO-03
**Family / loại:** warehouse-codes / exact_identifier

- D06 · `v2:D06:b000020` · offsets [0, 372) · `{"kind": "pdf_page", "page_start": 2, "page_end": 2, "block_start": 3, "block_end": 3, "bbox": [68.0, 117.10800170898438, 526.8080444335938, 183.19198608398438]}`
  > Mã KHO-HCM-01 dùng cho kho TP.HCM, mã KHO-DN-01 dùng cho kho Đà Nẵng. Kệ được ghi theo dạng K<kho>-<dãy><số>-T<tầng>; ví dụ K1-A03-T2 xác định kho số 1, dãy A, kệ 03, tầng 2. KQ-01 là khu chờ kiểm định, không phải một vị trí hàng đạt để đưa vào danh sách sẵn xuất. Nhân viên phải đọc cả mã kho và vị trí, tránh coi cùng ký hiệu dãy kệ tại hai kho là cùng một nơi lưu hàng.
[Mở D06](corpus/sop_nhap_xuat_kho.pdf)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q022 · test2 · identifier

**Câu hỏi:** Vị trí K1-A03-T2 phải đọc thành kho, dãy, kệ và tầng nào?

**Đáp án draft:** Kho số 1, dãy A, kệ 03, tầng 2.
**Fact:** F-KHO-03
**Family / loại:** warehouse-codes / exact_identifier

- D06 · `v2:D06:b000020` · offsets [0, 372) · `{"kind": "pdf_page", "page_start": 2, "page_end": 2, "block_start": 3, "block_end": 3, "bbox": [68.0, 117.10800170898438, 526.8080444335938, 183.19198608398438]}`
  > Mã KHO-HCM-01 dùng cho kho TP.HCM, mã KHO-DN-01 dùng cho kho Đà Nẵng. Kệ được ghi theo dạng K<kho>-<dãy><số>-T<tầng>; ví dụ K1-A03-T2 xác định kho số 1, dãy A, kệ 03, tầng 2. KQ-01 là khu chờ kiểm định, không phải một vị trí hàng đạt để đưa vào danh sách sẵn xuất. Nhân viên phải đọc cả mã kho và vị trí, tránh coi cùng ký hiệu dãy kệ tại hai kho là cùng một nơi lưu hàng.
[Mở D06](corpus/sop_nhap_xuat_kho.pdf)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q023 · test2 · identifier

**Câu hỏi:** Mã E-PR-08 mô tả dấu hiệu nào và cần giữ gì ở bước tiếp nhận?

**Đáp án draft:** Bản in có vệt; giữ bản in kiểm tra và ghi vị trí vệt quan sát được. Đây là dấu hiệu tiếp nhận, chưa phải kết luận nguyên nhân.
**Fact:** F-KHO-03
**Family / loại:** warehouse-codes / exact_identifier

- D06 · `v2:D06:b000026` · offsets [0, 78) · `{"kind": "pdf_page", "page_start": 2, "page_end": 2, "block_start": 9, "block_end": 9, "bbox": [68.24999936421712, 420.60011291503906, 526.7499491373698, 445.30015563964844], "table": 1, "row_start": 3, "row_end": 3}`
  > E-PR-08 | Bản in có vệt | Giữ bản in kiểm tra và ghi vị trí vệt quan sát được.

- D06 · `v2:D06:b000023` · offsets [0, 360) · `{"kind": "pdf_page", "page_start": 2, "page_end": 2, "block_start": 6, "block_end": 6, "bbox": [68.0, 285.4079895019531, 526.7720336914062, 338.2920227050781]}`
  > Bảng dưới thống nhất cách ghi nhận dấu hiệu ban đầu, không thay kết luận kỹ thuật về nguyên nhân. Các mã E-FD-12, E-PR-08, E-PW-03 và E-CN-05 phân biệt lỗi kéo giấy, bản in có vệt, thiết bị không lên nguồn và mất kết nối. Trường mô tả kèm mã ghi tình trạng quan sát được và thiết bị liên quan; nếu chưa đủ dấu hiệu để chọn mã, ghi chưa xác định và chuyển KTDV.
[Mở D06](corpus/sop_nhap_xuat_kho.pdf)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q024 · dev2 · identifier

**Câu hỏi:** BM-KT-02 dùng cho việc gì và phải gửi Kế toán trước chuyến đi bao lâu?

**Đáp án draft:** Giấy đề nghị tạm ứng công tác, có xác nhận Trưởng bộ phận, gửi chậm nhất 02 ngày làm việc trước khởi hành.
**Fact:** F-CT-02
**Family / loại:** travel-advance / exact_identifier

- D03 · `v2:D03:b000045` · offsets [0, 290) · `{"kind": "docx_block", "block_start": 42, "block_end": 42}`
  > 1. Người được cử đi công tác lập Giấy đề nghị tạm ứng theo mẫu BM-KT-02, có xác nhận của Trưởng bộ phận, và gửi Phòng Kế toán chậm nhất 02 ngày làm việc trước ngày khởi hành. Hồ sơ kèm kế hoạch công tác đã duyệt và bảng tính dự kiến theo cấp bậc, địa điểm, số ngày và số đêm của hành trình.
[Mở D03](corpus/quy_che_cong_tac_phi.docx)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q025 · dev2 · multi_doc

**Câu hỏi:** Đối chiếu sổ tay 2025 và thông báo sửa đổi, từ năm 2026 nhân viên chính thức có mấy ngày phép cơ bản?

**Đáp án draft:** Sổ tay 2025 ghi 12 ngày; D02 thay mức đó bằng 14 ngày từ 01/01/2026.
**Fact:** F-HR-01, F-HR-02
**Family / loại:** hr-leave / cross_document

- D01 · `v2:D01:b000046` · offsets [0, 349) · `{"kind": "pdf_page", "page_start": 5, "page_end": 5, "block_start": 3, "block_end": 3, "bbox": [68.0, 117.10800170898438, 526.8201293945312, 169.9919891357422]}`
  > 1. Theo Sổ tay nhân sự 2025, nhân viên chính thức có phép năm 12 ngày. HCNS theo dõi số đã sử dụng và số còn lại trong hồ sơ của từng người, đồng thời đối chiếu các đề nghị đã được xác nhận nhưng chưa thực hiện. Số dư trên một bản tổng hợp chưa cập nhật không phải căn cứ để người lao động tự bố trí nghỉ khi bộ phận chưa xác nhận khả năng bàn giao.

- D02 · `v2:D02:b000010` · offsets [0, 320) · `{"kind": "docx_block", "block_start": 10, "block_end": 10}`
  > 1. Từ ngày 01/01/2026, số ngày phép năm của nhân viên chính thức là 14 ngày. Mức này thay thế mức 12 ngày ghi trong Sổ tay nhân sự 2025. Khi trả lời câu hỏi về phép năm đang áp dụng từ năm 2026, HCNS phải căn cứ mức 14 ngày của thông báo này; không tiếp tục dùng mức cũ chỉ vì bản sổ tay vẫn đang được lưu tại phòng ban.
[Mở D01](corpus/so_tay_nhan_su_2025.pdf)
[Mở D02](corpus/thong_bao_sua_doi_che_do_phep_2026.docx)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q026 · test2 · multi_doc

**Câu hỏi:** So sánh sổ tay và thông báo 2026: số ngày phép chuyển và hạn dùng thay đổi gì?

**Đáp án draft:** Vẫn tối đa 5 ngày; hạn trước 31/03 theo sổ tay đổi thành trước 30/06 năm sau từ năm 2026.
**Fact:** F-HR-04
**Family / loại:** hr-carry / cross_document

- D01 · `v2:D01:b000048` · offsets [0, 340) · `{"kind": "pdf_page", "page_start": 5, "page_end": 5, "block_start": 5, "block_end": 5, "bbox": [68.0, 236.70797729492188, 526.8081665039062, 289.5920104980469]}`
  > 3. Phép chưa dùng được chuyển tối đa 5 ngày, phải dùng trước 31/03 năm sau. Phần chuyển được thể hiện riêng với phép phát sinh của năm đang theo dõi để tránh tính trùng. Người lao động cần đối chiếu kế hoạch nghỉ với HCNS; việc từng đề nghị nghỉ nhưng sau đó hủy không có nghĩa số ngày đó đã được sử dụng và được khôi phục thêm một lần nữa.

- D02 · `v2:D02:b000013` · offsets [0, 324) · `{"kind": "docx_block", "block_start": 13, "block_end": 13}`
  > 1. Số ngày phép chưa sử dụng được chuyển sang năm sau vẫn tối đa 5 ngày. Từ năm 2026, hạn sử dụng phần phép chuyển được đổi từ trước ngày 31/03 sang trước ngày 30/06 của năm sau. Quy định mới thay thế riêng mốc thời gian; không nâng số ngày được chuyển và không làm phát sinh thêm một loại phép ngoài số dư đã được xác nhận.
[Mở D01](corpus/so_tay_nhan_su_2025.pdf)
[Mở D02](corpus/thong_bao_sua_doi_che_do_phep_2026.docx)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q027 · test2 · multi_doc

**Câu hỏi:** Đơn mua đúng 20 triệu cần ai duyệt theo D04 và bao nhiêu báo giá theo D05?

**Đáp án draft:** Cần cả Trưởng phòng và Kế toán trưởng; ít nhất 3 báo giá tổng hợp trên BM-MH-01.
**Fact:** F-MH-01, F-MH-03
**Family / loại:** purchase-threshold / cross_document

- D04 · `v2:D04:b000014` · offsets [0, 106) · `{"kind": "pdf_page", "page_start": 1, "page_end": 1, "block_start": 14, "block_end": 14, "bbox": [68.24999936421712, 437.80015563964844, 526.7499491373698, 474.60020446777344], "table": 1, "row_start": 3, "row_end": 3}`
  > Từ 10 đến 50 triệu đồng | Trưởng phòng và Kế toán trưởng | Bao gồm cả đúng 10 triệu và đúng 50 triệu đồng.

- D05 · `v2:D05:b000020` · offsets [0, 298) · `{"kind": "docx_block", "block_start": 21, "block_end": 21}`
  > 1. Đơn mua có giá trị từ 20 triệu đồng phải có ít nhất 3 báo giá và được tổng hợp trên BM-MH-01. Giá trị đúng 20 triệu đồng đã thuộc trường hợp phải thu thập đủ số báo giá này. Người phụ trách mua đối chiếu cùng yêu cầu hàng hóa để tránh dùng các phương án khác thông số làm bằng chứng so sánh giá.
[Mở D04](corpus/ma_tran_phe_duyet_mua_hang.pdf)
[Mở D05](corpus/quy_trinh_mua_hang.docx)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q028 · test2 · multi_doc

**Câu hỏi:** Sau biên bản giao ban tháng 10, đơn 12 triệu phải theo ngưỡng 10 hay 15 triệu và ai duyệt?

**Đáp án draft:** Ngưỡng hiện hành vẫn 10 triệu; đơn 12 triệu cần cả Trưởng phòng và Kế toán trưởng. Mức 15 triệu ở D10 mới là đề xuất chưa ban hành.
**Fact:** F-MH-01, F-MH-02
**Family / loại:** purchase-threshold / cross_document

- D04 · `v2:D04:b000014` · offsets [0, 106) · `{"kind": "pdf_page", "page_start": 1, "page_end": 1, "block_start": 14, "block_end": 14, "bbox": [68.24999936421712, 437.80015563964844, 526.7499491373698, 474.60020446777344], "table": 1, "row_start": 3, "row_end": 3}`
  > Từ 10 đến 50 triệu đồng | Trưởng phòng và Kế toán trưởng | Bao gồm cả đúng 10 triệu và đúng 50 triệu đồng.

- D10 · `v2:D10:b000017` · offsets [0, 361) · `{"kind": "docx_block", "block_start": 17, "block_end": 17}`
  > Đại diện bộ phận sử dụng đề xuất nâng ngưỡng Trưởng phòng tự duyệt từ dưới 10 triệu lên dưới 15 triệu đồng để giảm vòng trình với đơn nhỏ. Bà Nguyễn Thị Thu Hà đề nghị rà tác động tới kiểm soát ngân sách, cách xác định giá trị đơn và trách nhiệm đối chiếu báo giá trước khi trình phương án. Đây là đề xuất đang thảo luận, chưa ban hành và chưa có ngày hiệu lực.

- D10 · `v2:D10:b000019` · offsets [0, 394) · `{"kind": "docx_block", "block_start": 19, "block_end": 19}`
  > Chủ trì giao HCNS phối hợp KT dự thảo phương án nâng ngưỡng, lấy ý kiến các bộ phận và trình cấp có thẩm quyền xem xét. Cuộc họp chưa thông qua việc sửa ma trận. Trong thời gian chờ văn bản mới, tiếp tục áp dụng 09/2026/QĐ-TL tại D04: dưới 10 triệu đồng thuộc Trưởng phòng; từ 10 đến 50 triệu đồng cần Trưởng phòng và Kế toán trưởng. Không lấy mức 15 triệu trong biên bản để duyệt đơn hiện tại.
[Mở D04](corpus/ma_tran_phe_duyet_mua_hang.pdf)
[Mở D10](corpus/bien_ban_hop_giao_ban_thang_10_2026.docx)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q029 · dev2 · multi_doc

**Câu hỏi:** CSKH tiếp nhận đến mấy giờ thứ Bảy, và theo chính sách bảo hành thì máy mới khác linh kiện thay thế ra sao?

**Đáp án draft:** Tổng đài đến 20:00 thứ Bảy; máy mới bảo hành 12 tháng, linh kiện thay thế 3 tháng.
**Fact:** F-CSKH-01, F-BH-01
**Family / loại:** warranty-support / cross_document

- D09 · `v2:D09:b000013` · offsets [0, 288) · `{"kind": "line_range", "line_start": 25, "line_end": 25}`
  > Tổng đài CSKH 1800-0000 (giả lập) hoạt động 07:30–20:00, kể cả thứ Bảy. Khách gửi email đến cskh@thienlam.example cần nêu tên đơn vị và thiết bị để nhân viên tra cứu. Ngoài khung tiếp nhận, email vẫn là nơi lưu yêu cầu; không suy từ thời điểm gửi thư thành cam kết kỹ thuật viên đến ngay.

- D08 · `v2:D08:b000012` · offsets [0, 343) · `{"kind": "line_range", "line_start": 23, "line_end": 23}`
  > Máy mới được bảo hành 12 tháng; linh kiện thay thế được bảo hành 3 tháng. Người tiếp nhận đối chiếu thông tin giao nhận hoặc hồ sơ thay thế tương ứng với thiết bị, không lấy ngày khách gửi lại máy làm ngày bắt đầu một thời hạn mới. Nếu hồ sơ chưa rõ, ghi phần cần bổ sung và chuyển KTDV phối hợp làm rõ trước khi kết luận còn hay hết bảo hành.
[Mở D08](corpus/chinh_sach_bao_hanh_doi_tra.md)
[Mở D09](corpus/faq_cham_soc_khach_hang.md)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q030 · test2 · multi_doc

**Câu hỏi:** Khách báo E-FD-12: đối chiếu SOP và FAQ, mã này có nghĩa gì và CSKH có được kết luận ngay phải thay cụm kéo không?

**Đáp án draft:** Lỗi kéo giấy. SOP dùng mã để ghi dấu hiệu ban đầu, không thay kết luận kỹ thuật; FAQ yêu cầu hỏi thêm và không tự kết luận phải thay cụm kéo.
**Fact:** F-KHO-03
**Family / loại:** warehouse-codes / cross_document

- D06 · `v2:D06:b000023` · offsets [0, 360) · `{"kind": "pdf_page", "page_start": 2, "page_end": 2, "block_start": 6, "block_end": 6, "bbox": [68.0, 285.4079895019531, 526.7720336914062, 338.2920227050781]}`
  > Bảng dưới thống nhất cách ghi nhận dấu hiệu ban đầu, không thay kết luận kỹ thuật về nguyên nhân. Các mã E-FD-12, E-PR-08, E-PW-03 và E-CN-05 phân biệt lỗi kéo giấy, bản in có vệt, thiết bị không lên nguồn và mất kết nối. Trường mô tả kèm mã ghi tình trạng quan sát được và thiết bị liên quan; nếu chưa đủ dấu hiệu để chọn mã, ghi chưa xác định và chuyển KTDV.

- D09 · `v2:D09:b000017` · offsets [0, 272) · `{"kind": "line_range", "line_start": 33, "line_end": 33}`
  > E-FD-12 là mã lỗi kéo giấy theo bảng mã tại SOP nhập xuất kho D06. CSKH ghi đúng mã và hỏi thêm tình trạng giấy, thời điểm lỗi; không tự kết luận phải thay cụm kéo. Nếu chưa an toàn để thao tác, khách giữ nguyên hiện trạng và chờ bộ phận KTDV hướng dẫn, tránh tự tháo máy.
[Mở D06](corpus/sop_nhap_xuat_kho.pdf)
[Mở D09](corpus/faq_cham_soc_khach_hang.md)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q031 · dev2 · multi_doc

**Câu hỏi:** Máy thuộc gói Tiêu chuẩn tại nội thành có cam kết phản hồi/có mặt thế nào; công việc đã nằm trong phí định kỳ có thu lặp theo D12 không?

**Đáp án draft:** Phản hồi trong 4 giờ làm việc, có mặt trong 24 giờ nội thành; công việc đã thuộc phí dịch vụ định kỳ không thu lặp tiền công theo bảng D12.
**Fact:** F-DV-01, F-BG-01, F-BG-03
**Family / loại:** service-price / cross_document

- D07 · `v2:D07:b000074` · offsets [0, 368) · `{"kind": "pdf_page", "page_start": 7, "page_end": 7, "block_start": 3, "block_end": 3, "bbox": [68.0, 117.10800170898438, 526.68798828125, 169.9919891357422]}`
  > 1. Gói Tiêu chuẩn có thời hạn phản hồi trong 4 giờ làm việc; kỹ thuật viên có mặt trong 24 giờ đối với địa điểm nội thành. Đây là hai mốc dịch vụ khác nhau: phản hồi ban đầu không thay thế việc có mặt. Phạm vi nội thành được nhận diện theo địa điểm đã ghi trong phụ lục; không dùng tên trụ sở của khách hàng để tự áp dụng cho mọi địa điểm khác mà khách yêu cầu hỗ trợ.

- D12 · `v2:D12:b000011` · offsets [0, 307) · `{"kind": "pdf_page", "page_start": 1, "page_end": 1, "block_start": 11, "block_end": 11, "bbox": [68.0, 313.6080627441406, 526.7239990234375, 366.4920959472656]}`
  > Đối với máy có hợp đồng bảo trì, phải đối chiếu D07 trước khi báo giá. Công việc đã thuộc phí dịch vụ định kỳ không thu lặp tiền công theo bảng này. Hạng mục ngoài phạm vi hợp đồng được nêu riêng, có xác nhận của khách về phạm vi và giá trước khi thực hiện. Bảng giá không thay điều kiện bảo hành trong D08.
[Mở D07](corpus/hop_dong_bao_tri_mau.pdf)
[Mở D12](corpus/bang_gia_dich_vu_sua_chua_2026.pdf)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q032 · dev2 · multi_doc

**Câu hỏi:** Tổng đài nhận cuộc gọi chiều thứ Bảy thì có đồng nghĩa kỹ thuật gói Cao cấp phải đến ngay không?

**Đáp án draft:** Không. D09 cho tổng đài tiếp nhận 07:30–20:00 kể cả thứ Bảy; D07 quy định gói Cao cấp phản hồi 2 giờ, có mặt 8 giờ, không phải đến ngay khi gọi.
**Fact:** F-CSKH-01, F-DV-02
**Family / loại:** service-price / cross_document

- D09 · `v2:D09:b000013` · offsets [0, 288) · `{"kind": "line_range", "line_start": 25, "line_end": 25}`
  > Tổng đài CSKH 1800-0000 (giả lập) hoạt động 07:30–20:00, kể cả thứ Bảy. Khách gửi email đến cskh@thienlam.example cần nêu tên đơn vị và thiết bị để nhân viên tra cứu. Ngoài khung tiếp nhận, email vẫn là nơi lưu yêu cầu; không suy từ thời điểm gửi thư thành cam kết kỹ thuật viên đến ngay.

- D07 · `v2:D07:b000077` · offsets [0, 349) · `{"kind": "pdf_page", "page_start": 7, "page_end": 7, "block_start": 6, "block_end": 6, "bbox": [68.0, 272.2080078125, 526.7962036132812, 325.092041015625]}`
  > 1. Gói Cao cấp có thời hạn phản hồi 2 giờ và kỹ thuật viên có mặt trong 8 giờ. Gói áp dụng cho thiết bị, địa điểm được xác nhận trong phụ lục tương ứng. Khi một khách hàng có các nhóm máy sử dụng gói khác nhau, đầu mối tra danh mục trước khi phân công; không mặc định toàn bộ máy được hưởng gói Cao cấp chỉ vì khách từng ký gói này cho một máy khác.
[Mở D07](corpus/hop_dong_bao_tri_mau.pdf)
[Mở D09](corpus/faq_cham_soc_khach_hang.md)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q033 · dev2 · conflict

**Câu hỏi:** Sổ tay nói 12 ngày phép còn thông báo nói 14 ngày. Năm 2026 phải dùng số nào?

**Đáp án draft:** 14 ngày từ 01/01/2026; D02 đã thay mức 12 ngày của sổ tay 2025.
**Fact:** F-HR-01, F-HR-02
**Family / loại:** hr-leave / conflict

- D01 · `v2:D01:b000046` · offsets [0, 349) · `{"kind": "pdf_page", "page_start": 5, "page_end": 5, "block_start": 3, "block_end": 3, "bbox": [68.0, 117.10800170898438, 526.8201293945312, 169.9919891357422]}`
  > 1. Theo Sổ tay nhân sự 2025, nhân viên chính thức có phép năm 12 ngày. HCNS theo dõi số đã sử dụng và số còn lại trong hồ sơ của từng người, đồng thời đối chiếu các đề nghị đã được xác nhận nhưng chưa thực hiện. Số dư trên một bản tổng hợp chưa cập nhật không phải căn cứ để người lao động tự bố trí nghỉ khi bộ phận chưa xác nhận khả năng bàn giao.

- D02 · `v2:D02:b000010` · offsets [0, 320) · `{"kind": "docx_block", "block_start": 10, "block_end": 10}`
  > 1. Từ ngày 01/01/2026, số ngày phép năm của nhân viên chính thức là 14 ngày. Mức này thay thế mức 12 ngày ghi trong Sổ tay nhân sự 2025. Khi trả lời câu hỏi về phép năm đang áp dụng từ năm 2026, HCNS phải căn cứ mức 14 ngày của thông báo này; không tiếp tục dùng mức cũ chỉ vì bản sổ tay vẫn đang được lưu tại phòng ban.
[Mở D01](corpus/so_tay_nhan_su_2025.pdf)
[Mở D02](corpus/thong_bao_sua_doi_che_do_phep_2026.docx)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q034 · dev2 · conflict

**Câu hỏi:** Phòng ban vẫn lưu sổ tay 2025 thì có thể tiếp tục áp dụng 12 ngày phép sau 01/01/2026 không?

**Đáp án draft:** Không. D02 quy định 14 ngày và thay thế 12 ngày từ 01/01/2026, kể cả khi bản sổ tay cũ còn lưu.
**Fact:** F-HR-01, F-HR-02
**Family / loại:** hr-leave / conflict

- D01 · `v2:D01:b000046` · offsets [0, 349) · `{"kind": "pdf_page", "page_start": 5, "page_end": 5, "block_start": 3, "block_end": 3, "bbox": [68.0, 117.10800170898438, 526.8201293945312, 169.9919891357422]}`
  > 1. Theo Sổ tay nhân sự 2025, nhân viên chính thức có phép năm 12 ngày. HCNS theo dõi số đã sử dụng và số còn lại trong hồ sơ của từng người, đồng thời đối chiếu các đề nghị đã được xác nhận nhưng chưa thực hiện. Số dư trên một bản tổng hợp chưa cập nhật không phải căn cứ để người lao động tự bố trí nghỉ khi bộ phận chưa xác nhận khả năng bàn giao.

- D02 · `v2:D02:b000010` · offsets [0, 320) · `{"kind": "docx_block", "block_start": 10, "block_end": 10}`
  > 1. Từ ngày 01/01/2026, số ngày phép năm của nhân viên chính thức là 14 ngày. Mức này thay thế mức 12 ngày ghi trong Sổ tay nhân sự 2025. Khi trả lời câu hỏi về phép năm đang áp dụng từ năm 2026, HCNS phải căn cứ mức 14 ngày của thông báo này; không tiếp tục dùng mức cũ chỉ vì bản sổ tay vẫn đang được lưu tại phòng ban.
[Mở D01](corpus/so_tay_nhan_su_2025.pdf)
[Mở D02](corpus/thong_bao_sua_doi_che_do_phep_2026.docx)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q035 · test2 · conflict

**Câu hỏi:** Phép năm 2026 chuyển sang 2027 phải dùng trước 31/03 hay 30/06? Tối đa vẫn 5 ngày chứ?

**Đáp án draft:** Tối đa 5 ngày và dùng trước 30/06/2027; mốc 31/03 ở sổ tay đã được thông báo sửa đổi thay thế.
**Fact:** F-HR-04
**Family / loại:** hr-carry / conflict

- D01 · `v2:D01:b000048` · offsets [0, 340) · `{"kind": "pdf_page", "page_start": 5, "page_end": 5, "block_start": 5, "block_end": 5, "bbox": [68.0, 236.70797729492188, 526.8081665039062, 289.5920104980469]}`
  > 3. Phép chưa dùng được chuyển tối đa 5 ngày, phải dùng trước 31/03 năm sau. Phần chuyển được thể hiện riêng với phép phát sinh của năm đang theo dõi để tránh tính trùng. Người lao động cần đối chiếu kế hoạch nghỉ với HCNS; việc từng đề nghị nghỉ nhưng sau đó hủy không có nghĩa số ngày đó đã được sử dụng và được khôi phục thêm một lần nữa.

- D02 · `v2:D02:b000013` · offsets [0, 324) · `{"kind": "docx_block", "block_start": 13, "block_end": 13}`
  > 1. Số ngày phép chưa sử dụng được chuyển sang năm sau vẫn tối đa 5 ngày. Từ năm 2026, hạn sử dụng phần phép chuyển được đổi từ trước ngày 31/03 sang trước ngày 30/06 của năm sau. Quy định mới thay thế riêng mốc thời gian; không nâng số ngày được chuyển và không làm phát sinh thêm một loại phép ngoài số dư đã được xác nhận.

- D02 · `v2:D02:b000014` · offsets [0, 347) · `{"kind": "docx_block", "block_start": 14, "block_end": 14}`
  > 2. Với phép chưa dùng của năm 2026 chuyển sang năm 2027, số được chuyển tối đa là 5 ngày và phải sử dụng trước ngày 30/06/2027. Ví dụ này dùng để hướng dẫn cách đọc mốc năm sau, không phải một ngoại lệ cho riêng năm 2027. HCNS ghi riêng năm phát sinh phép và hạn sử dụng để người lao động nhận biết phần phép chuyển với phần phép của năm hiện tại.
[Mở D01](corpus/so_tay_nhan_su_2025.pdf)
[Mở D02](corpus/thong_bao_sua_doi_che_do_phep_2026.docx)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q036 · dev2 · conflict

**Câu hỏi:** Tăng phép cơ bản lên 14 ngày có xóa quy tắc cộng phép mỗi 5 năm thâm niên trong sổ tay không?

**Đáp án draft:** Không. D02 giữ quy định cứ đủ 5 năm thâm niên cộng 1 ngày; thay đổi phép cơ bản không xóa phần phép thâm niên.
**Fact:** F-HR-03
**Family / loại:** hr-seniority / conflict

- D01 · `v2:D01:b000047` · offsets [0, 306) · `{"kind": "pdf_page", "page_start": 5, "page_end": 5, "block_start": 4, "block_end": 4, "bbox": [68.0, 176.90798950195312, 526.699951171875, 229.79197692871094]}`
  > 2. Cứ đủ 5 năm thâm niên, người lao động được cộng thêm 1 ngày phép năm. HCNS kiểm tra mốc thâm niên và ghi rõ căn cứ khi cập nhật số ngày; người lao động có thể đề nghị kiểm tra nếu hồ sơ chưa thống nhất. Việc nhận nhiệm vụ mới hoặc được bổ nhiệm làm quản lý không tự thay thế mốc thâm niên đang theo dõi.

- D02 · `v2:D02:b000011` · offsets [0, 319) · `{"kind": "docx_block", "block_start": 11, "block_end": 11}`
  > 2. Nội dung sửa đổi chỉ thay thế số ngày phép cơ bản nêu trên. Quy định cứ đủ 5 năm thâm niên được cộng thêm 1 ngày phép trong Sổ tay nhân sự 2025 không thay đổi. HCNS đối chiếu hồ sơ thâm niên riêng khi xác định quyền lợi của từng người; không coi việc tăng phép cơ bản là lý do xóa phần phép được cộng theo thâm niên.
[Mở D01](corpus/so_tay_nhan_su_2025.pdf)
[Mở D02](corpus/thong_bao_sua_doi_che_do_phep_2026.docx)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q037 · test2 · conflict

**Câu hỏi:** Biên bản tháng 10 nêu mức 15 triệu. Trưởng phòng có được tự duyệt đơn 14 triệu ngay không?

**Đáp án draft:** Không. Mức 15 triệu là đề xuất chưa ban hành; hiện đơn 14 triệu cần cả Trưởng phòng và Kế toán trưởng theo D04.
**Fact:** F-MH-01, F-MH-02
**Family / loại:** purchase-threshold / conflict

- D10 · `v2:D10:b000017` · offsets [0, 361) · `{"kind": "docx_block", "block_start": 17, "block_end": 17}`
  > Đại diện bộ phận sử dụng đề xuất nâng ngưỡng Trưởng phòng tự duyệt từ dưới 10 triệu lên dưới 15 triệu đồng để giảm vòng trình với đơn nhỏ. Bà Nguyễn Thị Thu Hà đề nghị rà tác động tới kiểm soát ngân sách, cách xác định giá trị đơn và trách nhiệm đối chiếu báo giá trước khi trình phương án. Đây là đề xuất đang thảo luận, chưa ban hành và chưa có ngày hiệu lực.

- D10 · `v2:D10:b000019` · offsets [0, 394) · `{"kind": "docx_block", "block_start": 19, "block_end": 19}`
  > Chủ trì giao HCNS phối hợp KT dự thảo phương án nâng ngưỡng, lấy ý kiến các bộ phận và trình cấp có thẩm quyền xem xét. Cuộc họp chưa thông qua việc sửa ma trận. Trong thời gian chờ văn bản mới, tiếp tục áp dụng 09/2026/QĐ-TL tại D04: dưới 10 triệu đồng thuộc Trưởng phòng; từ 10 đến 50 triệu đồng cần Trưởng phòng và Kế toán trưởng. Không lấy mức 15 triệu trong biên bản để duyệt đơn hiện tại.

- D04 · `v2:D04:b000014` · offsets [0, 106) · `{"kind": "pdf_page", "page_start": 1, "page_end": 1, "block_start": 14, "block_end": 14, "bbox": [68.24999936421712, 437.80015563964844, 526.7499491373698, 474.60020446777344], "table": 1, "row_start": 3, "row_end": 3}`
  > Từ 10 đến 50 triệu đồng | Trưởng phòng và Kế toán trưởng | Bao gồm cả đúng 10 triệu và đúng 50 triệu đồng.
[Mở D04](corpus/ma_tran_phe_duyet_mua_hang.pdf)
[Mở D10](corpus/bien_ban_hop_giao_ban_thang_10_2026.docx)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q038 · test2 · conflict

**Câu hỏi:** Biên bản đã có chữ ký thì ngưỡng tự duyệt của Trưởng phòng đã tăng lên 15 triệu chưa?

**Đáp án draft:** Chưa. Chữ ký biên bản chỉ xác nhận nội dung họp; đề xuất chưa ban hành, ma trận hiện hành vẫn dưới 10 triệu cho Trưởng phòng.
**Fact:** F-MH-01, F-MH-02
**Family / loại:** purchase-threshold / conflict

- D10 · `v2:D10:b000029` · offsets [0, 259) · `{"kind": "docx_block", "block_start": 29, "block_end": 29}`
  > Biên bản được đọc lại trước khi kết thúc; các bộ phận xác nhận nội dung việc được giao. Phần nâng ngưỡng vẫn mang trạng thái đề xuất. Việc ký xác nhận biên bản chứng minh nội dung cuộc họp đã được ghi nhận, không đồng nghĩa với ban hành quy định mua hàng mới.

- D10 · `v2:D10:b000019` · offsets [0, 394) · `{"kind": "docx_block", "block_start": 19, "block_end": 19}`
  > Chủ trì giao HCNS phối hợp KT dự thảo phương án nâng ngưỡng, lấy ý kiến các bộ phận và trình cấp có thẩm quyền xem xét. Cuộc họp chưa thông qua việc sửa ma trận. Trong thời gian chờ văn bản mới, tiếp tục áp dụng 09/2026/QĐ-TL tại D04: dưới 10 triệu đồng thuộc Trưởng phòng; từ 10 đến 50 triệu đồng cần Trưởng phòng và Kế toán trưởng. Không lấy mức 15 triệu trong biên bản để duyệt đơn hiện tại.

- D04 · `v2:D04:b000013` · offsets [0, 77) · `{"kind": "pdf_page", "page_start": 1, "page_end": 1, "block_start": 13, "block_end": 13, "bbox": [68.24999936421712, 413.10011291503906, 526.7499491373698, 437.80015563964844], "table": 1, "row_start": 2, "row_end": 2}`
  > Dưới 10 triệu đồng | Trưởng phòng | Không bao gồm giá trị đúng 10 triệu đồng.
[Mở D04](corpus/ma_tran_phe_duyet_mua_hang.pdf)
[Mở D10](corpus/bien_ban_hop_giao_ban_thang_10_2026.docx)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q039 · test2 · conflict

**Câu hỏi:** Đơn đúng 10 triệu có thể chỉ lấy chữ ký Trưởng phòng theo đề xuất trong cuộc họp không?

**Đáp án draft:** Không. Đúng 10 triệu thuộc khoảng 10–50 triệu, cần cả Trưởng phòng và Kế toán trưởng; đề xuất 15 triệu chưa có hiệu lực.
**Fact:** F-MH-01, F-MH-02
**Family / loại:** purchase-threshold / conflict

- D04 · `v2:D04:b000014` · offsets [0, 106) · `{"kind": "pdf_page", "page_start": 1, "page_end": 1, "block_start": 14, "block_end": 14, "bbox": [68.24999936421712, 437.80015563964844, 526.7499491373698, 474.60020446777344], "table": 1, "row_start": 3, "row_end": 3}`
  > Từ 10 đến 50 triệu đồng | Trưởng phòng và Kế toán trưởng | Bao gồm cả đúng 10 triệu và đúng 50 triệu đồng.

- D10 · `v2:D10:b000017` · offsets [0, 361) · `{"kind": "docx_block", "block_start": 17, "block_end": 17}`
  > Đại diện bộ phận sử dụng đề xuất nâng ngưỡng Trưởng phòng tự duyệt từ dưới 10 triệu lên dưới 15 triệu đồng để giảm vòng trình với đơn nhỏ. Bà Nguyễn Thị Thu Hà đề nghị rà tác động tới kiểm soát ngân sách, cách xác định giá trị đơn và trách nhiệm đối chiếu báo giá trước khi trình phương án. Đây là đề xuất đang thảo luận, chưa ban hành và chưa có ngày hiệu lực.
[Mở D04](corpus/ma_tran_phe_duyet_mua_hang.pdf)
[Mở D10](corpus/bien_ban_hop_giao_ban_thang_10_2026.docx)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q040 · test2 · conflict

**Câu hỏi:** D10 giao HCNS soạn ngưỡng mới. Trong lúc chờ, đơn 9 triệu khác đơn 12 triệu thế nào về cấp duyệt?

**Đáp án draft:** 9 triệu: Trưởng phòng; 12 triệu: Trưởng phòng và Kế toán trưởng. Việc giao dự thảo chưa thay ma trận D04.
**Fact:** F-MH-01, F-MH-02
**Family / loại:** purchase-threshold / conflict

- D10 · `v2:D10:b000019` · offsets [0, 394) · `{"kind": "docx_block", "block_start": 19, "block_end": 19}`
  > Chủ trì giao HCNS phối hợp KT dự thảo phương án nâng ngưỡng, lấy ý kiến các bộ phận và trình cấp có thẩm quyền xem xét. Cuộc họp chưa thông qua việc sửa ma trận. Trong thời gian chờ văn bản mới, tiếp tục áp dụng 09/2026/QĐ-TL tại D04: dưới 10 triệu đồng thuộc Trưởng phòng; từ 10 đến 50 triệu đồng cần Trưởng phòng và Kế toán trưởng. Không lấy mức 15 triệu trong biên bản để duyệt đơn hiện tại.

- D04 · `v2:D04:b000013` · offsets [0, 77) · `{"kind": "pdf_page", "page_start": 1, "page_end": 1, "block_start": 13, "block_end": 13, "bbox": [68.24999936421712, 413.10011291503906, 526.7499491373698, 437.80015563964844], "table": 1, "row_start": 2, "row_end": 2}`
  > Dưới 10 triệu đồng | Trưởng phòng | Không bao gồm giá trị đúng 10 triệu đồng.

- D04 · `v2:D04:b000014` · offsets [0, 106) · `{"kind": "pdf_page", "page_start": 1, "page_end": 1, "block_start": 14, "block_end": 14, "bbox": [68.24999936421712, 437.80015563964844, 526.7499491373698, 474.60020446777344], "table": 1, "row_start": 3, "row_end": 3}`
  > Từ 10 đến 50 triệu đồng | Trưởng phòng và Kế toán trưởng | Bao gồm cả đúng 10 triệu và đúng 50 triệu đồng.
[Mở D04](corpus/ma_tran_phe_duyet_mua_hang.pdf)
[Mở D10](corpus/bien_ban_hop_giao_ban_thang_10_2026.docx)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q041 · dev2 · unanswerable

**Câu hỏi:** Phụ cấp gửi xe hằng tháng ở Thiên Lam là bao nhiêu?

**Đáp án draft:** Không có mức phụ cấp gửi xe trong corpus; không suy từ lịch làm việc thành mức trợ cấp.
**Fact:** Không có gold; chủ đề vắng mặt
**Family / loại:** unknown-parking / unanswerable
**Fact gần chủ đề (không phải gold):** F-HR-06
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q042 · test2 · unanswerable

**Câu hỏi:** Thưởng Tết năm 2026 được mấy tháng lương?

**Đáp án draft:** Corpus không quy định thưởng Tết năm 2026; tỷ lệ lương thử việc không phải số tháng thưởng.
**Fact:** Không có gold; chủ đề vắng mặt
**Family / loại:** unknown-tet / unanswerable
**Fact gần chủ đề (không phải gold):** F-HR-05
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q043 · test2 · unanswerable

**Câu hỏi:** Đi công tác Nhật Bản thì phụ cấp lưu trú mỗi ngày bao nhiêu?

**Đáp án draft:** Quy chế công tác phí chỉ áp dụng trong nước, không cung cấp mức công tác Nhật Bản; không dùng định mức vùng 1 hoặc vùng 2 cho nước ngoài.
**Fact:** Không có gold; chủ đề vắng mặt
**Family / loại:** unknown-overseas / unanswerable
**Fact gần chủ đề (không phải gold):** F-CT-01
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q044 · test2 · unanswerable

**Câu hỏi:** Mật khẩu Wi-Fi văn phòng hiện tại là gì?

**Đáp án draft:** Corpus không cung cấp mật khẩu Wi-Fi; quy tắc mật khẩu tài khoản không phải thông tin xác thực Wi-Fi.
**Fact:** Không có gold; chủ đề vắng mặt
**Family / loại:** unknown-wifi / unanswerable
**Fact gần chủ đề (không phải gold):** F-IT-01
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q045 · test2 · unanswerable

**Câu hỏi:** Số tài khoản ngân hàng nhận thanh toán của Thiên Lam là gì?

**Đáp án draft:** Không có số tài khoản ngân hàng nhận thanh toán trong corpus; không tự tạo thông tin thanh toán.
**Fact:** Không có gold; chủ đề vắng mặt
**Family / loại:** unknown-bank / unanswerable
**Fact gần chủ đề (không phải gold):** F-BG-01
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q046 · dev2 · unanswerable

**Câu hỏi:** Doanh thu thực tế quý III năm 2026 của Thiên Lam là bao nhiêu?

**Đáp án draft:** Corpus không có số doanh thu thực tế quý III/2026; bảng giá dịch vụ không đủ để suy doanh thu.
**Fact:** Không có gold; chủ đề vắng mặt
**Family / loại:** unknown-revenue / unanswerable
**Fact gần chủ đề (không phải gold):** F-BG-01
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q047 · dev2 · unanswerable

**Câu hỏi:** Mức lương chính thức bằng tiền của Trưởng phòng KTDV là bao nhiêu?

**Đáp án draft:** Không có mức lương chính thức bằng tiền của Trưởng phòng KTDV; tỷ lệ thử việc 85% không xác định được mức lương gốc.
**Fact:** Không có gold; chủ đề vắng mặt
**Family / loại:** unknown-manager-pay / unanswerable
**Fact gần chủ đề (không phải gold):** F-HR-05
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q048 · test2 · unanswerable

**Câu hỏi:** Nhân viên kinh doanh được hưởng hoa hồng bán máy theo tỷ lệ nào?

**Đáp án draft:** Corpus không quy định tỷ lệ hoa hồng bán máy; không đồng nhất chiết khấu tiền công với hoa hồng kinh doanh.
**Fact:** Không có gold; chủ đề vắng mặt
**Family / loại:** unknown-commission / unanswerable
**Fact gần chủ đề (không phải gold):** F-BG-01
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q049 · dev2 · no_diacritics

**Câu hỏi:** Password cong ty phai doi sau bao nhieu ngay va toi thieu may ky tu?

**Đáp án draft:** Đổi mỗi 90 ngày, tối thiểu 12 ký tự.
**Fact:** F-IT-01
**Family / loại:** it-password / direct_fact

- D11 · `v2:D11:b000008` · offsets [2, 202) · `{"kind": "line_range", "line_start": 15, "line_end": 15}`
  > Password phai doi moi 90 ngay, toi thieu 12 ky tu. Chon passphrase de nho nhung kho doan; khong lay ten phong ban hay ma may lam mat khau. Khong gui password qua chat de nho nguoi khac dang nhap giup.
[Mở D11](corpus/email_it_bao_mat_tai_khoan.txt)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q050 · dev2 · no_diacritics

**Câu hỏi:** Email cong ty co bat buoc bat MFA khong?

**Đáp án draft:** Có, bật MFA cho email công ty.
**Fact:** F-IT-01
**Family / loại:** it-mfa / direct_fact

- D11 · `v2:D11:b000009` · offsets [2, 239) · `{"kind": "line_range", "line_start": 17, "line_end": 17}`
  > Bat MFA cho email cong ty. Khi dang nhap, chi approve yeu cau do chinh minh vua thuc hien. Neu dien thoai hien len request la thi tu choi va bao IT, ke ca khi nguoi goi tu nhan la support. Ma OTP va recovery code khong gui cho bat ky ai.
[Mở D11](corpus/email_it_bao_mat_tai_khoan.txt)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q051 · dev2 · no_diacritics

**Câu hỏi:** O nha muon vao ERP thi phai ket noi gi truoc?

**Đáp án draft:** Phải kết nối VPN công ty trước khi mở ERP từ ngoài văn phòng.
**Fact:** F-IT-02
**Family / loại:** it-vpn / direct_fact

- D11 · `v2:D11:b000010` · offsets [2, 249) · `{"kind": "line_range", "line_start": 19, "line_end": 19}`
  > Truy cap ERP tu ngoai van phong phai qua VPN. Ket noi VPN cong ty truoc roi moi mo ERP; khong dung cong cu VPN mien phi tu cai de thay the. Neu VPN loi thi gui thoi diem va noi dung thong bao, khong nho nguoi o van phong dang nhap ho de xu ly tam.
[Mở D11](corpus/email_it_bao_mat_tai_khoan.txt)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q052 · dev2 · no_diacritics

**Câu hỏi:** Doi dien thoai MFA thi co duoc tat MFA roi de do khong?

**Đáp án draft:** Không. Liên hệ IT để xác minh và đăng ký lại; không tắt MFA rồi quên bật lại.
**Fact:** F-IT-01
**Family / loại:** it-mfa / conditional

- D11 · `v2:D11:b000013` · offsets [2, 244) · `{"kind": "line_range", "line_start": 25, "line_end": 25}`
  > Khi doi dien thoai hoac mat thiet bi MFA, lien he IT de xac minh va dang ky lai theo huong dan. Khong tat MFA truoc roi de quen bat lai. Viec cap lai quyen can dung chu tai khoan; IT khong yeu cau anh chi doc mat khau hien tai qua dien thoai.
[Mở D11](corpus/email_it_bao_mat_tai_khoan.txt)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q053 · test2 · no_diacritics

**Câu hỏi:** Hang loi phai dua vao khu nao trong may gio ke tu luc phat hien?

**Đáp án draft:** Đưa vào KQ-01 trong 24 giờ kể từ khi phát hiện.
**Fact:** F-KHO-01
**Family / loại:** warehouse-qc / paraphrase

- D06 · `v2:D06:b000058` · offsets [0, 368) · `{"kind": "pdf_page", "page_start": 5, "page_end": 5, "block_start": 3, "block_end": 3, "bbox": [68.0, 117.10800170898438, 526.6160278320312, 169.9919891357422]}`
  > Hàng lỗi phải chuyển vào khu KQ-01 trong 24 giờ kể từ khi phát hiện. Nhân viên ghi thời điểm phát hiện, dấu hiệu lỗi, vị trí hiện tại và người đã nhận thông tin. Thời hạn được tính từ khi phát hiện tình trạng, không từ lúc có kết luận nguyên nhân. Trưởng kho bố trí cách di chuyển phù hợp; việc đã báo cho KTDV không tự thay thế bước chuyển hàng vào khu chờ kiểm định.
[Mở D06](corpus/sop_nhap_xuat_kho.pdf)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q054 · dev2 · no_diacritics

**Câu hỏi:** Thu Bay tong dai nhan cuoc goi tu may gio den may gio?

**Đáp án draft:** 07:30–20:00, kể cả thứ Bảy.
**Fact:** F-CSKH-01
**Family / loại:** support-hours / paraphrase

- D09 · `v2:D09:b000013` · offsets [0, 288) · `{"kind": "line_range", "line_start": 25, "line_end": 25}`
  > Tổng đài CSKH 1800-0000 (giả lập) hoạt động 07:30–20:00, kể cả thứ Bảy. Khách gửi email đến cskh@thienlam.example cần nêu tên đơn vị và thiết bị để nhân viên tra cứu. Ngoài khung tiếp nhận, email vẫn là nơi lưu yêu cầu; không suy từ thời điểm gửi thư thành cam kết kỹ thuật viên đến ngay.
[Mở D09](corpus/faq_cham_soc_khach_hang.md)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q055 · dev2 · no_diacritics

**Câu hỏi:** Goi Tieu chuan thi phan hoi trong may gio lam viec va co mat noi thanh trong may gio?

**Đáp án draft:** Phản hồi trong 4 giờ làm việc; kỹ thuật viên có mặt trong 24 giờ ở nội thành.
**Fact:** F-DV-01
**Family / loại:** service-standard / direct_fact

- D07 · `v2:D07:b000074` · offsets [0, 368) · `{"kind": "pdf_page", "page_start": 7, "page_end": 7, "block_start": 3, "block_end": 3, "bbox": [68.0, 117.10800170898438, 526.68798828125, 169.9919891357422]}`
  > 1. Gói Tiêu chuẩn có thời hạn phản hồi trong 4 giờ làm việc; kỹ thuật viên có mặt trong 24 giờ đối với địa điểm nội thành. Đây là hai mốc dịch vụ khác nhau: phản hồi ban đầu không thay thế việc có mặt. Phạm vi nội thành được nhận diện theo địa điểm đã ghi trong phụ lục; không dùng tên trụ sở của khách hàng để tự áp dụng cho mọi địa điểm khác mà khách yêu cầu hỗ trợ.
[Mở D07](corpus/hop_dong_bao_tri_mau.pdf)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q056 · test2 · no_diacritics

**Câu hỏi:** May moi loi do nha san xuat thi duoc doi trong may ngay?

**Đáp án draft:** Được đổi máy mới trong 7 ngày nếu lỗi do nhà sản xuất; phải kiểm tra cả thời gian và nguyên nhân trước khi kết luận.
**Fact:** F-BH-02
**Family / loại:** warranty-exchange / conditional

- D08 · `v2:D08:b000020` · offsets [0, 357) · `{"kind": "line_range", "line_start": 36, "line_end": 36}`
  > Máy được đổi mới trong 7 ngày nếu lỗi do nhà sản xuất. KTDV kiểm tra nguyên nhân theo dấu hiệu và kết quả thử phù hợp, ghi rõ căn cứ trong hồ sơ. CSKH không cam kết đổi chỉ dựa trên thời điểm khách gọi hoặc ảnh một thông báo lỗi; cần đối chiếu cả điều kiện thời gian và nguyên nhân. Trường hợp đáp ứng điều kiện được chuyển xử lý đổi theo hồ sơ đã xác nhận.
[Mở D08](corpus/chinh_sach_bao_hanh_doi_tra.md)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q057 · test2 · scan

**Câu hỏi:** Biên bản bàn giao thiết bị scan lập ngày nào, ai giao và ai nhận?

**Đáp án draft:** Ngày 12/10/2026; Võ Thành Nhân giao, Đặng Minh Tuấn nhận.
**Fact:** F-SCAN-01
**Family / loại:** scan-handover / direct_fact

- D13 · `v2:D13:seed:1:row:-` · offsets [0, 236) · `{"kind": "pdf_page", "page_start": 1, "page_end": 1}`
  > Ngày 12/10/2026, tại trụ sở Thiên Lam, bên giao là ông Võ Thành Nhân, Trưởng kho HCM; bên nhận là ông Đặng Minh Tuấn, Trưởng phòng KTDV. Thiết bị được bàn giao nội bộ để bố trí máy dự phòng phục vụ bảo trì, không phải giao dịch bán máy.
**CHỜ OCR:** mở ảnh trang 1 và đối chiếu; không có mapping/chunk production.
[Mở D13](corpus/bien_ban_ban_giao_thiet_bi_scan.pdf)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q058 · test2 · scan

**Câu hỏi:** Trong biên bản scan, mã thiết bị và serial giả lập của máy bàn giao là gì?

**Đáp án draft:** Mã TL-PR-026; serial giả lập TL-SIM-000026.
**Fact:** F-SCAN-01, F-SCAN-02
**Family / loại:** scan-handover / exact_identifier

- D13 · `v2:D13:seed:3:row:1` · offsets [0, 23) · `{"kind": "pdf_page", "page_start": 1, "page_end": 1}`
  > Mã thiết bị | TL-PR-026

- D13 · `v2:D13:seed:3:row:3` · offsets [0, 30) · `{"kind": "pdf_page", "page_start": 1, "page_end": 1}`
  > Serial giả lập | TL-SIM-000026
**CHỜ OCR:** mở ảnh trang 1 và đối chiếu; không có mapping/chunk production.
[Mở D13](corpus/bien_ban_ban_giao_thiet_bi_scan.pdf)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q059 · test2 · scan

**Câu hỏi:** Máy trong biên bản bàn giao scan đi kèm những phụ kiện nào?

**Đáp án draft:** 01 dây nguồn và 01 cáp USB.
**Fact:** F-SCAN-02
**Family / loại:** scan-handover / direct_fact

- D13 · `v2:D13:seed:3:row:5` · offsets [0, 35) · `{"kind": "pdf_page", "page_start": 1, "page_end": 1}`
  > Phụ kiện | 01 dây nguồn; 01 cáp USB
**CHỜ OCR:** mở ảnh trang 1 và đối chiếu; không có mapping/chunk production.
[Mở D13](corpus/bien_ban_ban_giao_thiet_bi_scan.pdf)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q060 · test2 · scan

**Câu hỏi:** Biên bản scan ghi tình trạng vỏ máy và kết quả in thử ra sao?

**Đáp án draft:** Máy khởi động được, vỏ xước nhẹ bên trái, chưa ghi nhận lỗi khi in trang thử.
**Fact:** F-SCAN-03
**Family / loại:** scan-handover / direct_fact

- D13 · `v2:D13:seed:4:row:-` · offsets [0, 199) · `{"kind": "pdf_page", "page_start": 1, "page_end": 1}`
  > Máy khởi động được, vỏ có vết xước nhẹ bên trái, chưa ghi nhận lỗi khi in trang thử. Bên nhận đối chiếu serial và phụ kiện trên bảng trước khi ký; không dùng mô tả máy mới để thay tình trạng thực tế.
**CHỜ OCR:** mở ảnh trang 1 và đối chiếu; không có mapping/chunk production.
[Mở D13](corpus/bien_ban_ban_giao_thiet_bi_scan.pdf)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q061 · dev2 · scan

**Câu hỏi:** Phiếu thanh toán scan dùng mẫu nào, ngày nào và ai thuộc bộ phận nào đề nghị?

**Đáp án draft:** BM-KT-04, ngày 22/10/2026, Đặng Minh Tuấn thuộc KTDV đề nghị.
**Fact:** F-SCAN-04
**Family / loại:** scan-payment / exact_identifier

- D14 · `v2:D14:seed:1:row:-` · offsets [0, 250) · `{"kind": "pdf_page", "page_start": 1, "page_end": 1}`
  > Phiếu được điền mô phỏng ngày 22/10/2026, gửi Phòng Kế toán để kiểm tra hồ sơ. Nội dung dưới đây là thông tin người đề nghị kê khai, chưa phải xác nhận chi tiền. Ngày hiệu lực của phiếu là ngày lập để theo dõi hồ sơ, không thay ngày duyệt thanh toán.

- D14 · `v2:D14:seed:2:row:1` · offsets [0, 19) · `{"kind": "pdf_page", "page_start": 1, "page_end": 1}`
  > Biểu mẫu | BM-KT-04

- D14 · `v2:D14:seed:2:row:2` · offsets [0, 30) · `{"kind": "pdf_page", "page_start": 1, "page_end": 1}`
  > Người đề nghị | Đặng Minh Tuấn

- D14 · `v2:D14:seed:2:row:3` · offsets [0, 14) · `{"kind": "pdf_page", "page_start": 1, "page_end": 1}`
  > Bộ phận | KTDV
**CHỜ OCR:** mở ảnh trang 1 và đối chiếu; không có mapping/chunk production.
[Mở D14](corpus/phieu_de_nghi_thanh_toan_scan.pdf)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q062 · dev2 · scan

**Câu hỏi:** Phiếu scan đề nghị bao nhiêu tiền và kèm bao nhiêu chứng từ?

**Đáp án draft:** Đề nghị 750.000 đồng, kèm 03 chứng từ.
**Fact:** F-SCAN-05
**Family / loại:** scan-payment / direct_fact

- D14 · `v2:D14:seed:2:row:5` · offsets [0, 30) · `{"kind": "pdf_page", "page_start": 1, "page_end": 1}`
  > Số tiền đề nghị | 750.000 đồng

- D14 · `v2:D14:seed:2:row:6` · offsets [0, 28) · `{"kind": "pdf_page", "page_start": 1, "page_end": 1}`
  > Hồ sơ kèm theo | 03 chứng từ
**CHỜ OCR:** mở ảnh trang 1 và đối chiếu; không có mapping/chunk production.
[Mở D14](corpus/phieu_de_nghi_thanh_toan_scan.pdf)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q063 · dev2 · scan

**Câu hỏi:** Khoản chi trên phiếu scan liên quan việc gì và mã máy nào?

**Đáp án draft:** Tiền công sửa máy in dự phòng TL-PR-026.
**Fact:** F-SCAN-05
**Family / loại:** scan-payment / exact_identifier

- D14 · `v2:D14:seed:2:row:4` · offsets [0, 54) · `{"kind": "pdf_page", "page_start": 1, "page_end": 1}`
  > Nội dung chi | Tiền công sửa máy in dự phòng TL-PR-026
**CHỜ OCR:** mở ảnh trang 1 và đối chiếu; không có mapping/chunk production.
[Mở D14](corpus/phieu_de_nghi_thanh_toan_scan.pdf)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q064 · dev2 · scan

**Câu hỏi:** Có phiếu đề nghị 750.000 đồng rồi thì có đủ căn cứ nói tiền đã được thanh toán chưa?

**Đáp án draft:** Chưa. Phiếu đang chờ kiểm tra, chưa duyệt và chưa thanh toán; chữ ký người đề nghị không chứng minh đã chi.
**Fact:** F-SCAN-05, F-SCAN-06
**Family / loại:** scan-payment / conditional

- D14 · `v2:D14:seed:2:row:5` · offsets [0, 30) · `{"kind": "pdf_page", "page_start": 1, "page_end": 1}`
  > Số tiền đề nghị | 750.000 đồng

- D14 · `v2:D14:seed:4:row:-` · offsets [0, 282) · `{"kind": "pdf_page", "page_start": 1, "page_end": 1}`
  > Người đề nghị xác nhận nội dung kê khai và chuyển chứng từ gốc cho KT đối chiếu. Kế toán kiểm tra khoản chi, chứng từ và thẩm quyền trước khi trình duyệt. Phiếu đang chờ kiểm tra, chưa duyệt và chưa thanh toán; không dùng chữ ký người đề nghị làm căn cứ khẳng định tiền đã được chi.
**CHỜ OCR:** mở ảnh trang 1 và đối chiếu; không có mapping/chunk production.
[Mở D14](corpus/phieu_de_nghi_thanh_toan_scan.pdf)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q065 · test2 · follow_up

**Câu hỏi:** Nếu người đi là Trưởng phòng và chặng bay 5 giờ thì sao?
- History user: Vé máy bay đi công tác thông thường dùng hạng nào?
- History assistant: Hạng phổ thông theo quy chế công tác phí.

**Đáp án draft:** Được sử dụng hạng thương gia vì từ Trưởng phòng trở lên và chặng bay trên 4 giờ.
**Fact:** F-CT-03
**Family / loại:** travel-flight / conditional

- D03 · `v2:D03:b000033` · offsets [0, 276) · `{"kind": "docx_block", "block_start": 32, "block_end": 32}`
  > 1. Vé máy bay sử dụng hạng phổ thông. Người có cấp bậc từ Trưởng phòng trở lên được sử dụng hạng thương gia nếu chặng bay trên 4 giờ. Điều kiện thời gian được xét theo từng chặng bay, không cộng thời gian chờ nối chuyến; chặng bay đúng 4 giờ chưa đáp ứng điều kiện trên 4 giờ.
[Mở D03](corpus/quy_che_cong_tac_phi.docx)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q066 · dev2 · follow_up

**Câu hỏi:** Vậy sau khi về phải hoàn thành hồ sơ quyết toán trong bao lâu?
- History user: Mẫu tạm ứng cho chuyến công tác này là gì?
- History assistant: BM-KT-02 là Giấy đề nghị tạm ứng công tác.

**Đáp án draft:** Trong 05 ngày làm việc sau khi về.
**Fact:** F-CT-02
**Family / loại:** travel-advance / direct_fact

- D03 · `v2:D03:b000049` · offsets [0, 325) · `{"kind": "docx_block", "block_start": 46, "block_end": 46}`
  > 1. Người đi công tác hoàn thành hồ sơ quyết toán trong 05 ngày làm việc sau khi về. Hồ sơ gồm kế hoạch và xác nhận điều chỉnh nếu có, bảng kê chi phí, chứng từ liên quan, thông tin khoản đã tạm ứng và khoản đã được công ty hoặc bên tiếp đón chi trả. Trưởng bộ phận xác nhận nhiệm vụ thực tế trước khi chuyển Kế toán kiểm tra.
[Mở D03](corpus/quy_che_cong_tac_phi.docx)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q067 · dev2 · follow_up

**Câu hỏi:** Nếu đủ 5 năm thâm niên thì tổng phép năm được bao nhiêu ngày?
- History user: Nhân viên chính thức từ năm 2026 có bao nhiêu ngày phép cơ bản?
- History assistant: 14 ngày phép cơ bản từ 01/01/2026.

**Đáp án draft:** 15 ngày: 14 ngày cơ bản từ 2026 cộng 1 ngày khi đủ 5 năm thâm niên; quy tắc thâm niên vẫn giữ.
**Fact:** F-HR-02, F-HR-03
**Family / loại:** hr-leave / conditional

- D02 · `v2:D02:b000010` · offsets [0, 320) · `{"kind": "docx_block", "block_start": 10, "block_end": 10}`
  > 1. Từ ngày 01/01/2026, số ngày phép năm của nhân viên chính thức là 14 ngày. Mức này thay thế mức 12 ngày ghi trong Sổ tay nhân sự 2025. Khi trả lời câu hỏi về phép năm đang áp dụng từ năm 2026, HCNS phải căn cứ mức 14 ngày của thông báo này; không tiếp tục dùng mức cũ chỉ vì bản sổ tay vẫn đang được lưu tại phòng ban.

- D02 · `v2:D02:b000011` · offsets [0, 319) · `{"kind": "docx_block", "block_start": 11, "block_end": 11}`
  > 2. Nội dung sửa đổi chỉ thay thế số ngày phép cơ bản nêu trên. Quy định cứ đủ 5 năm thâm niên được cộng thêm 1 ngày phép trong Sổ tay nhân sự 2025 không thay đổi. HCNS đối chiếu hồ sơ thâm niên riêng khi xác định quyền lợi của từng người; không coi việc tăng phép cơ bản là lý do xóa phần phép được cộng theo thâm niên.
[Mở D02](corpus/thong_bao_sua_doi_che_do_phep_2026.docx)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q068 · test2 · follow_up

**Câu hỏi:** Nếu giá trị tăng lên đúng 20 triệu thì cần ít nhất mấy báo giá?
- History user: Đơn mua 12 triệu ai phải duyệt?
- History assistant: Cần cả Trưởng phòng và Kế toán trưởng theo ma trận hiện hành.

**Đáp án draft:** Ít nhất 3 báo giá, tổng hợp trên BM-MH-01.
**Fact:** F-MH-03
**Family / loại:** purchase-threshold / conditional

- D05 · `v2:D05:b000020` · offsets [0, 298) · `{"kind": "docx_block", "block_start": 21, "block_end": 21}`
  > 1. Đơn mua có giá trị từ 20 triệu đồng phải có ít nhất 3 báo giá và được tổng hợp trên BM-MH-01. Giá trị đúng 20 triệu đồng đã thuộc trường hợp phải thu thập đủ số báo giá này. Người phụ trách mua đối chiếu cùng yêu cầu hàng hóa để tránh dùng các phương án khác thông số làm bằng chứng so sánh giá.
[Mở D05](corpus/quy_trinh_mua_hang.docx)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q069 · dev2 · follow_up

**Câu hỏi:** Nếu lỗi do dùng mực không chính hãng thì còn được bảo hành lỗi đó không?
- History user: Máy mới có thời hạn bảo hành bao lâu?
- History assistant: Máy mới được bảo hành 12 tháng.

**Đáp án draft:** Không bảo hành lỗi do dùng mực không chính hãng; cần xác minh căn cứ nguyên nhân, không tự loại trừ mọi hỏng hóc chỉ vì phát hiện vật tư ngoài.
**Fact:** F-BH-03
**Family / loại:** warranty / conditional

- D08 · `v2:D08:b000024` · offsets [0, 352) · `{"kind": "line_range", "line_start": 44, "line_end": 44}`
  > Không bảo hành lỗi do sử dụng mực hoặc linh kiện không chính hãng. Kết luận cần nêu căn cứ liên hệ giữa vật tư, dấu hiệu và lỗi được kiểm tra. Việc khách đã dùng một vật tư khác không cho phép người tiếp nhận tự kết luận mọi hỏng hóc đều thuộc loại trừ; KTDV phải xác định phần lỗi đang được yêu cầu xử lý và thông tin chứng minh nguyên nhân liên quan.
[Mở D08](corpus/chinh_sach_bao_hanh_doi_tra.md)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q070 · dev2 · follow_up

**Câu hỏi:** Còn nếu chuyển sang gói Cao cấp thì hai mốc đó là bao lâu?
- History user: Gói Tiêu chuẩn ở nội thành có mốc phản hồi và có mặt thế nào?
- History assistant: Phản hồi trong 4 giờ làm việc, có mặt trong 24 giờ ở nội thành.

**Đáp án draft:** Gói Cao cấp phản hồi 2 giờ, kỹ thuật viên có mặt 8 giờ, áp dụng đúng thiết bị và địa điểm đã xác nhận.
**Fact:** F-DV-02
**Family / loại:** service-premium / direct_fact

- D07 · `v2:D07:b000077` · offsets [0, 349) · `{"kind": "pdf_page", "page_start": 7, "page_end": 7, "block_start": 6, "block_end": 6, "bbox": [68.0, 272.2080078125, 526.7962036132812, 325.092041015625]}`
  > 1. Gói Cao cấp có thời hạn phản hồi 2 giờ và kỹ thuật viên có mặt trong 8 giờ. Gói áp dụng cho thiết bị, địa điểm được xác nhận trong phụ lục tương ứng. Khi một khách hàng có các nhóm máy sử dụng gói khác nhau, đầu mối tra danh mục trước khi phân công; không mặc định toàn bộ máy được hưởng gói Cao cấp chỉ vì khách từng ký gói này cho một máy khác.
[Mở D07](corpus/hop_dong_bao_tri_mau.pdf)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q071 · dev2 · follow_up

**Câu hỏi:** Vậy nếu mở ERP từ nhà thì phải kết nối gì trước?
- History user: Email IT nhắc email công ty phải bật gì?
- History assistant: Email công ty phải bật MFA.

**Đáp án draft:** Kết nối VPN công ty trước khi mở ERP từ ngoài văn phòng.
**Fact:** F-IT-02
**Family / loại:** it-vpn / direct_fact

- D11 · `v2:D11:b000010` · offsets [2, 249) · `{"kind": "line_range", "line_start": 19, "line_end": 19}`
  > Truy cap ERP tu ngoai van phong phai qua VPN. Ket noi VPN cong ty truoc roi moi mo ERP; khong dung cong cu VPN mien phi tu cai de thay the. Neu VPN loi thi gui thoi diem va noi dung thong bao, khong nho nguoi o van phong dang nhap ho de xu ly tam.
[Mở D11](corpus/email_it_bao_mat_tai_khoan.txt)
**Review:** pending; ghi góp ý vào phiếu cá nhân.

## v2q072 · test2 · follow_up

**Câu hỏi:** Nếu chênh lệch đúng 2% thì đã bắt buộc lập biên bản đó chưa?
- History user: Kiểm kê chênh lệch trên 2% phải lập mẫu gì?
- History assistant: Phải lập BM-KHO-07.

**Đáp án draft:** Chưa thuộc ngưỡng bắt buộc trên 2% của BM-KHO-07; sai lệch vẫn phải theo dõi, giải thích và xử lý theo hồ sơ.
**Fact:** F-KHO-02
**Family / loại:** warehouse-inventory / conditional

- D06 · `v2:D06:b000075` · offsets [0, 381) · `{"kind": "pdf_page", "page_start": 6, "page_end": 6, "block_start": 8, "block_end": 8, "bbox": [68.0, 380.70806884765625, 526.77197265625, 446.7921142578125]}`
  > Chênh lệch trên 2% phải lập biên bản BM-KHO-07. Biên bản nêu phạm vi đối chiếu, số liệu làm căn cứ, kết quả kiểm lại và phần chưa xác minh; không chỉ ghi một tỷ lệ thiếu cách tính. Trường hợp đúng 2% chưa thuộc ngưỡng bắt buộc trên 2% này, nhưng sai lệch vẫn phải được theo dõi, giải thích và xử lý theo hồ sơ. Không làm tròn một tỷ lệ trên ngưỡng xuống bằng ngưỡng để bỏ biên bản.
[Mở D06](corpus/sop_nhap_xuat_kho.pdf)
**Review:** pending; ghi góp ý vào phiếu cá nhân.
