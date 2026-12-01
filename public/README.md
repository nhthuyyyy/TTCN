# Hệ Thống Quản Lý Đặt Lịch Khám Bệnh và Bệnh Án Điện Tử

## 📱 Patient Portal (Mobile-First) - ✅ HOÀN THÀNH

### Màn hình đã triển khai:

1. **Homepage** (`patient/index.html`)
   - Hero section với gradient
   - 3 Feature cards
   - Navigation bar + Bottom navigation
   - CTA buttons: Đặt Lịch / Tìm Bác Sĩ
   - Đường dẫn gốc `/` chuyển tới trang này

2. **PP-01: Appointment Booking Wizard** (`patient/booking.html`)
   - Wizard 3 bước với Progress indicator
   - Bước 1: Chọn chuyên khoa (6 specialties)
   - Bước 2: Chọn bác sĩ + FullCalendar với slots
   - Bước 3: Form thông tin bệnh nhân (validation)
   - Touch-friendly, swipe gestures
   - Loading overlay

3. **PP-02: Doctor Search & Slot Selection** (`patient/doctor-search.html`)
   - Real-time search box
   - Filter chips (chuyên khoa)
   - Doctor cards với rating, experience, availability
   - Calendar Modal với FullCalendar
   - Slot selection panel
   - Filter modal (advanced)
   - Sort options

4. **PP-03: Medical Records Viewer** (`patient/medical-records.html`)
   - Summary dashboard (4 metric cards)
   - Filter & sort section
   - Appointment history list
   - Record detail modal với:
     - Thông tin khám
     - Chẩn đoán + ICD-10
     - Ghi chú lâm sàng
     - Đơn thuốc chi tiết
     - Lịch tái khám
   - PDF export button
   - Empty state + Load more

5. **PP-04: QR Code Display** (`patient/qr-code.html`)
   - Success confirmation screen
   - QR code generation (QRCode.js)
   - Appointment details table
   - Save QR as PNG
   - Add to Calendar (iCal)
   - Gradient background

---

## 🖥️ Receptionist Dashboard (Desktop) - ✅ 4/4 HOÀN THÀNH

### Màn hình đã triển khai:

1. **RD-01: QR Scanner Check-In** (`receptionist/qr-scanner.html`)
   - ✅ Sidebar navigation (fixed)
   - ✅ Live video stream với jsQR scanner
   - ✅ Scanner frame với animated corners
   - ✅ Scan line animation
   - ✅ Patient info card (hiện sau scan)
   - ✅ Priority determination (Ưu tiên/On-time/Late)
   - ✅ Manual input fallback
   - ✅ Recent check-ins list
   - ✅ Real-time clock
   - ✅ Camera controls (Start/Switch)

2. **RD-02: Priority Queue Management** (`receptionist/queue-management.html`)
   - ✅ 3-column layout (Ưu tiên / Đúng Giờ / Trễ)
   - ✅ Patient queue cards với badges
   - ✅ Wait time display (auto-update)
   - ✅ Call patient buttons
   - ✅ Doctor filter dropdown
   - ✅ Auto-update indicator
   - ✅ Sidebar navigation

3. **RD-03: Load Analytics Dashboard** (`receptionist/analytics.html`)
   - ✅ Chart.js integration (bar + line charts)
   - ✅ 4 Metrics cards (KPIs với trend indicators)
   - ✅ Date range picker
   - ✅ View selector (Day/Week/Month)
   - ✅ M/M/1 queue metrics table
   - ✅ Peak hours highlighting (amber color)
   - ✅ Doctor comparison chart
   - ✅ Warning alerts (>80% utilization)

4. **RD-04: Appointment Calendar** (`receptionist/calendar.html`)
   - ✅ FullCalendar với drag-drop
   - ✅ Month/Week/Day views
   - ✅ Event color-coding by status
   - ✅ Create/Edit appointment modal
   - ✅ Date/time picker integration
   - ✅ Validation & revert on error
   - ✅ Click empty slot to create

---

## 👨‍⚕️ Doctor Workspace (Desktop) - ✅ 3/3 HOÀN THÀNH

### Màn hình đã triển khai:

1. **DW-01: Patient Queue Sidebar** (`doctor/workspace.html`)
   - ✅ Right sticky sidebar với patient cards
   - ✅ Real-time queue display
   - ✅ Call patient buttons
   - ✅ Wait time display
   - ✅ Priority badges (Ưu tiên/Đúng giờ/Trễ)
   - ✅ Patient selection highlighting
   - ✅ Avatar + patient info

2. **DW-02: Diagnosis & Prescription Form** (`doctor/workspace.html`)
   - ✅ Patient info alert header
   - ✅ Diagnosis form (symptoms, diagnosis, ICD-10, notes)
   - ✅ Prescription section (dynamic medications)
   - ✅ Add/Remove medication rows
   - ✅ Medication fields (name, dosage, duration, instructions)
   - ✅ Preview button
   - ✅ Finalize & Save button

3. **DW-03: Medical Record History Timeline** (`doctor/workspace.html`)
   - ✅ Timeline design với markers
   - ✅ Past medical records cards
   - ✅ Diagnosis + ICD-10 display
   - ✅ View detail buttons
   - ✅ Status badges
   - ✅ Chronological order

---

## 🎨 Design System

### Color Palette (Bootstrap 5)
- **Primary Blue**: `#0d6efd` - Actions, Headers, Navigation
- **Success Green**: `#198754` - Available slots, Success states
- **Warning Amber**: `#ffc107` - Warnings, Late appointments
- **Danger Red**: `#dc3545` - Errors, Emergency, Unavailable

### Typography
- **Base**: 16px, line-height 1.5
- **Font Family**: System UI stack
- **Headings**: h1 (40px), h2 (32px), h3 (28px), h4 (24px), h5 (20px)

### Spacing Scale
- xs: 0.25rem (4px)
- sm: 0.5rem (8px)
- md: 1rem (16px)
- lg: 1.5rem (24px)
- xl: 3rem (48px)

### Responsive Breakpoints
- sm: 576px
- md: 768px
- lg: 992px
- xl: 1200px

---

## 🚀 Cách Chạy Demo

### Start the integrated Django app

Run these commands from the project root in PowerShell. Use the same terminal for
the database variables, migrations, demo data, and server:

```powershell
$env:DB_NAME = "clinic_db"
$env:DB_USER = "postgres"
$env:DB_PASSWORD = Read-Host "PostgreSQL password"
$env:DB_HOST = "localhost"
$env:DB_PORT = "5433"

python manage.py migrate
python manage.py seed_demo
python manage.py create_demo_staff_accounts
python manage.py createsuperuser
python manage.py runserver
```

For local development only, the command creates or resets a doctor account for
each doctor profile. The username is the doctor's name in lowercase ASCII with
spaces and diacritics removed (for example, `Nguyễn Văn A` becomes `nguyenvana`);
all doctor demo accounts use `bs123`. The receptionist account is `letan1` /
`lt123`. Inactive doctors or doctors in an inactive specialty get inactive
accounts. These passwords are for local development only.

The app's initial migration creates Vietnamese ASCII table and column names
for clinic data: `chuyen_khoa`, `bac_si`, `lich_lam_viec`, `benh_nhan`,
`lich_hen`, `ho_so_benh_an`, `chi_tiet_don_thuoc`, and
`nhat_ky_dieu_chinh_uu_tien`. Python model and API field names remain English;
machine codes such as slugs and appointment statuses also remain unchanged.

For an existing database using the current Vietnamese schema, stop the server
and run `python manage.py migrate` to apply pending migrations. Do not drop the
`public` schema: that would erase clinic data and Django accounts. Back up the
database before any schema-recovery operation.

Open `http://127.0.0.1:8000/`. The integrated booking, QR check-in, queue, and
doctor workspace flows require Django; opening HTML files directly with
`Start-Process` bypasses the API.

Patient medical-record and appointment lookup use a phone number and one-time
code. In development, the code is printed in the terminal running Django; SMS
delivery is not configured and the API never returns the code. Codes expire
after 5 minutes, are limited to 5 verification attempts, and can be requested
once per phone every 60 seconds. A successful lookup session expires after
15 minutes. This console-only delivery is disabled when `DEBUG=False`; configure
a real SMS provider before enabling the flow in production.

On the **Lịch hẹn** page, enter the phone number used when booking and submit
the OTP shown in the Django terminal. Without a verified session, the page
shows the phone and OTP forms and does not fall back to booking tokens stored
in the browser. After successful verification, the session can list, cancel,
reschedule, or open the QR code for appointments belonging to that normalized
phone number. The list API does not expose booking-management or QR tokens.
Use **Kết thúc phiên tra cứu** on shared devices; this also ends the phone-based
medical-record lookup session.

Use the Django Admin at `http://127.0.0.1:8000/admin/` to manage demo doctors,
working hours, and staff accounts. A doctor account must be linked to a Doctor
profile before using the doctor workspace; receptionist accounts need Django's
`is_staff` permission.

### Test trên Mobile Viewport
1. Mở Chrome DevTools (F12)
2. Toggle Device Toolbar (Ctrl+Shift+M)
3. Chọn iPhone 12 Pro hoặc Responsive
4. Set viewport: 375x667 (Mobile) hoặc 768x1024 (Tablet)

---

## 📦 Dependencies (CDN)

### CSS
- Bootstrap 5.3.0
- Bootstrap Icons 1.10.0
- Custom medical-theme.css

### JavaScript
- Bootstrap 5.3.0 Bundle
- FullCalendar 6.1.8
- jsQR 1.4.0 (QR Scanner)
- QRCode.js 1.0.0 (QR Generator)
- jsPDF 2.5.1 (PDF Export)

---

## ✨ Tính Năng Đã Triển Khai

### Patient Portal ✅
- [x] 3-step booking wizard với FullCalendar
- [x] Real-time doctor search & filter
- [x] Medical records viewer với detail modal
- [x] Phone OTP medical-record lookup (development console delivery)
- [x] QR code generation & download
- [x] iCal calendar export
- [x] Mobile-first responsive design
- [x] Touch gestures support
- [x] Form validation (HTML5 + Bootstrap)
- [x] Loading states & empty states
- [x] Accessibility (ARIA labels, keyboard nav)

### Receptionist Dashboard ✅
- [x] Live QR code scanner (jsQR + MediaDevices API)
- [x] Priority determination (Emergency/On-time/Late)
- [x] Manual code input fallback
- [x] 3-column priority queue board
- [x] Auto-update mechanism (10s interval)
- [x] Recent check-ins tracking
- [x] Desktop sidebar navigation

---

## 🔧 Django Backend API

The backend is implemented in Django and uses the configured PostgreSQL
database. Run `python manage.py seed_demo` to create fake specialties, doctors,
working hours, a fake patient, and an upcoming demo appointment.

```
GET    /api/specialties/                          - Chuyên khoa
GET    /api/doctors/?specialty=&search=           - Tìm bác sĩ
GET    /api/doctors/<id>/slots/?start_date=&end_date= - Lịch trống
POST   /api/appointments/                         - Đặt lịch, khóa slot, cấp mã quản lý
GET    /api/appointments/manage/<public_id>/       - Xem lịch bằng mã quản lý
POST   /api/appointments/manage/<public_id>/cancel/ - Hủy lịch bằng mã quản lý
POST   /api/appointments/manage/<public_id>/reschedule/ - Đổi giờ, cấp lại QR/mã quản lý
POST   /api/appointments/check-reschedule/        - Kiểm tra slot và gợi ý thay thế
POST   /api/appointments/search-reschedule/       - Tìm 6 giờ trống sớm nhất trong chuyên khoa
POST   /api/appointments/confirm-reschedule/      - Xác nhận đổi bác sĩ/khung giờ
GET    /api/appointments/qr/<public_id>/?token=   - Chi tiết xác nhận QR
POST   /api/auth/login/                           - Đăng nhập nhân viên
GET    /api/auth/me/                              - Tài khoản hiện tại
POST   /api/check-in/                             - Check-in bằng QR
GET    /api/queue/                                - Hàng đợi (nhân viên/bác sĩ)
POST   /api/queue/<public_id>/call/               - Gọi bệnh nhân
POST   /api/queue/<public_id>/priority/           - Điều chỉnh ưu tiên
GET    /api/medical-records/                      - Bệnh án theo tài khoản
GET    /api/medical-records/<id>/                 - Chi tiết bệnh án
POST   /api/medical-records/finalize/             - Lưu bệnh án bác sĩ
POST   /api/patient/records/request-otp/           - Yêu cầu OTP tra cứu
POST   /api/patient/records/verify-otp/             - Xác thực OTP
GET    /api/patient/records/                       - Bệnh án theo số điện thoại đã xác thực
GET    /api/patient/records/<id>/                  - Chi tiết bệnh án đã xác thực
POST   /api/patient/records/logout/                - Kết thúc phiên tra cứu
GET    /api/patient/appointments/                  - Lịch hẹn theo số điện thoại đã xác thực
GET    /api/patient/appointments/<uuid>/qr/        - QR cho lịch thuộc phiên đã xác thực
POST   /api/patient/appointments/<uuid>/cancel/    - Hủy lịch thuộc phiên đã xác thực
POST   /api/patient/appointments/check-reschedule/ - Kiểm tra slot khi đã xác thực
POST   /api/patient/appointments/search-reschedule/ - Tìm giờ trống theo phiên OTP
POST   /api/patient/appointments/confirm-reschedule/ - Xác nhận đổi lịch khi đã xác thực
```

Bệnh án chỉ trả về cho tài khoản bệnh nhân/bác sĩ đã liên kết. QR dùng token
ngẫu nhiên; không nhúng thông tin định danh bệnh nhân vào nội dung QR.
Mã quản lý lịch hẹn là một bí mật riêng với token QR; mã được xoay sau khi
đổi/hủy lịch. Giao diện có thể tiếp tục dùng mã đã lưu trong `sessionStorage` của tab cũ,
hoặc dùng OTP để khôi phục danh sách lịch trên tab/thiết bị mới. Các API cũ
nhận mã quản lý vẫn được giữ để tương thích.
Migration `0002_appointment_manage_token` cấp mã riêng cho những lịch hẹn đã tồn tại.
Migration `0003_patient_phone_normalized_patientaccessotp` chuẩn hóa số điện
thoại bệnh nhân hiện có và tạo bảng lưu OTP.
Migration `0004_remove_appointment_unique_active_doctor_appointment_slot_and_more`
thêm liên kết lịch sử đổi lịch, bộ đếm số lần đổi (tối đa 2) và trạng thái
`rescheduled`.

Đổi lịch mới dùng số điện thoại và `booking_code`; đây là bí mật `manage_token`
được trả về khi đặt lịch (API tiếp tục hỗ trợ tên `manage_token` cũ). Endpoint
kiểm tra nhận:

```json
{
  "appointment_id": "UUID lịch hiện tại",
  "phone": "0912345678",
  "booking_code": "manage_token",
  "desired_at": "2026-11-28T08:30:00+07:00"
}
```

Nếu slot bác sĩ hiện tại còn trống, kết quả có `result: "AVAILABLE_SAME_DOCTOR"`.
Nếu slot đã đầy, `result: "SLOT_FULL"` kèm `same_specialty_doctors` còn nhận
đúng giờ đó và tối đa 3 `nearest_slots` của bác sĩ đang chọn. Mỗi slot gợi ý là
slot 30 phút, bắt đầu sau ít nhất 1 giờ và nằm trong 30 ngày tới.

Trang Lịch hẹn còn có thao tác tìm nhanh qua
`/api/appointments/search-reschedule/` (hoặc bản `/api/patient/...` khi đã xác
thực OTP). API tìm tối đa 6 giờ trống sớm nhất trong 30 ngày tới, gồm bác sĩ
hiện tại và các bác sĩ đang hoạt động cùng chuyên khoa; kết quả không bao gồm
slot cũ. Bệnh nhân có thể chọn bác sĩ khác ngay trong danh sách rồi xác nhận.
Slot được kiểm tra lại trong transaction khi xác nhận; nếu vừa có người đặt,
API trả xung đột và giữ nguyên lịch cũ.

Ví dụ kết quả khi slot đầy:

```json
{
  "result": "SLOT_FULL",
  "desired": {
    "doctor_id": 1,
    "doctor_name": "BS. Nguyễn Văn A",
    "scheduled_at": "2026-11-28T08:30:00+07:00"
  },
  "same_specialty_doctors": [{"id": 2, "name": "BS. Nguyễn Văn B"}],
  "nearest_slots": [
    {
      "doctor_id": 1,
      "doctor_name": "BS. Nguyễn Văn A",
      "scheduled_at": "2026-11-27T16:00:00+07:00"
    }
  ]
}
```

Để xác nhận, gửi `appointment_id`, `phone`, `booking_code`, `doctor_id` và
`scheduled_at` tới `/api/appointments/confirm-reschedule/`. `doctor_id` là bác
sĩ hiện tại hoặc bác sĩ thay thế được gợi ý. Server kiểm tra lại slot trong
transaction; nếu đã bị người khác lấy thì trả HTTP 409 và giữ nguyên lịch cũ.
Khi thành công, lịch cũ chuyển sang `rescheduled`, lịch mới liên kết
`previous_appointment`, nhận mã quản lý/QR mới. Hàng đợi hiện được dựng từ trạng
thái lịch hẹn, không có bảng `Queue` riêng; vì vậy lịch cũ tự rời khỏi hàng đợi
và lịch mới sẽ vào hàng sau khi check-in.

```json
{
  "appointment_id": "UUID lịch hiện tại",
  "phone": "0912345678",
  "booking_code": "manage_token",
  "doctor_id": 2,
  "scheduled_at": "2026-11-28T08:30:00+07:00"
}
```

Thành công trả `appointment` mới cùng `manage_token`/`booking_code` và `qr_token`
mới; frontend cần thay thông tin truy cập cũ bằng các giá trị này.

## 🐘 Cấu hình PostgreSQL cho Django

Ứng dụng dùng PostgreSQL; mặc định kết nối tới database `clinic_db` trên `localhost:5433` với user `postgres`. Có thể cấu hình lại bằng các biến môi trường `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, và `DB_PORT`.

Trong PowerShell, đặt thông tin kết nối, tạo database rỗng (ví dụ bằng `createdb clinic_db`), sau đó chạy:

```powershell
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

`db.sqlite3` cũ được giữ nguyên và không tự động chuyển dữ liệu sang PostgreSQL.

---

## 📝 Notes

### FullCalendar Integration
- Version: 6.1.8
- Locale: Vietnamese (vi)
- Views: Month, Week, Day, TimeGrid
- Features: Touch gestures, drag-drop, event click
- Color coding: Available (Green), Booked (Red), Partial (Amber)

### QR Code Format
```json
{
  "appointment_id": "APT-12345",
  "patient_id": "P001",
  "doctor_id": "D001",
  "datetime": "2024-07-12T09:00:00Z"
}
```

### Priority Queue Logic
- **Ưu tiên (Priority)**: Highest priority (Red badge)
  - Phụ nữ mang thai
  - Người già (≥65 tuổi)
  - Trẻ em (<6 tuổi)
- **On-Time**: Medium priority (Green badge) - within ±15 minutes
- **Late**: Low priority (Amber badge) - > 15 minutes late

**Priority Determination Algorithm:**
```javascript
function determinePriority(appointmentTime, patientAge, patientGender, isPregnant) {
  // Check priority conditions first
  if (isPregnant || patientAge >= 65 || patientAge < 6) {
    return { level: 'priority', badge: 'Ưu tiên' };
  }
  
  // Then check time-based priority
  const timeDiff = (now - appointmentTime) / 60000; // minutes
  if (timeDiff > 30) return { level: 'late' };
  if (timeDiff >= -15 && timeDiff <= 15) return { level: 'on-time' };
  return { level: 'early' };
}
```

### Browser Compatibility
- Chrome/Edge: Full support
- Firefox: Full support
- Safari: Full support (iOS 14.5+)
- Camera API: HTTPS required (or localhost)

---

## 🎯 Roadmap

### Phase 1 - Frontend UI ✅ HOÀN THÀNH
- ✅ Patient Portal (5/5 screens)
- ✅ Receptionist Dashboard (4/4 screens)
- ✅ Doctor Workspace (3/3 screens)
- ✅ **Tổng cộng: 12 màn hình hoàn chỉnh**

### Phase 2 - Django Backend (MVP)
- [x] PostgreSQL schema and Django migrations
- [x] Django Admin and fake demo data command
- [x] APIs for doctors, slots, booking, QR check-in, queue, and medical records
- [x] Session login and basic role/ownership checks
- [x] Slot locking and duplicate appointment constraint
- [x] Patient appointment viewing, rescheduling, and cancellation with per-appointment access tokens
- [x] Same-specialty doctor and nearest-slot reschedule suggestions (API)
- [ ] Patient self-registration and verified account recovery
- [ ] WebSocket updates and analytics/calendar APIs

### Phase 3 - Integration
- [x] Connect doctor search, booking, QR, receptionist scanner/queue, and doctor workspace
- [x] Connect patient appointment management
- [x] Connect reschedule suggestions to patient appointment UI
- [x] Connect patient medical-record lookup with phone OTP
- [x] Implement Slot Lock mechanism
- [ ] Real-time queue updates
- [ ] PDF generation server-side
- [ ] Email notifications
- [ ] Receptionist analytics/calendar APIs

### Phase 4 - Testing & Deployment
- [x] Django API and model tests
- [ ] Unit tests (Jest)
- [ ] Property-based tests (fast-check)
- [ ] Integration tests (Cypress)
- [ ] Accessibility tests (axe-core)
- [ ] Load testing (100 concurrent users)
- [ ] Docker containerization
- [ ] Production deployment

---

## 📧 Contact

Sinh viên: Nguyễn Nhật Huy
MSSV: DH52300697
Đề tài: Xây dựng hệ thống quản lý đặt lịch khám bệnh và bệnh án điện tử tích hợp điều phối tải phòng khám
