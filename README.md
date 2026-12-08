# ReturnGuard

Chụp hóa đơn → đọc ngày mua + cửa hàng → tra chính sách đổi trả chính thức (kèm ngoại lệ theo sản phẩm) → tính hạn → nhắc trước khi hết hạn.

## Chạy backend
```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # điền ANTHROPIC_API_KEY
uvicorn main:app --reload --port 8000
```

## Chạy frontend
```bash
cd frontend
npm install
npm run dev                 # http://localhost:5173 (proxy /api -> :8000)
```

## Cách hoạt động
1. `POST /api/scan`: mô hình thị giác đọc ảnh -> cửa hàng, ngày, quốc gia, danh sách hàng (trường nào không đọc được thì để trống, không đoán).
2. `POST /api/receipts`: tra chính sách chính thức của cửa hàng bằng web search, lưu cache 30 ngày kèm ngày kiểm tra và link nguồn. Tính hạn riêng từng mặt hàng (ngoại lệ thắng mặc định), lấy hạn sớm nhất.
3. Nhắc nhở: file `.ics` (báo trước 7/3/1 ngày) + thông báo trình duyệt khi mở app.

## Hạn chế và bước tiếp theo
- Hạn là dự kiến: chính sách đổi theo hạng thành viên, khu vực, thời điểm (vd. mùa lễ). App luôn hiển thị nguồn và ngày kiểm tra.
- Chưa có đăng nhập, nên mọi hóa đơn dùng chung một DB. Thêm auth trước khi triển khai thật.
- Nhắc khi app đóng: thêm APScheduler + email/push (FCM). Bảo hành: thêm cột `warranty_months` và cùng cơ chế tra cứu.
