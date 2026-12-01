# Design Document: Hệ Thống Quản Lý Đặt Lịch Khám Bệnh và Bệnh Án Điện Tử

## Overview

Hệ thống quản lý đặt lịch khám bệnh và bệnh án điện tử là một ứng dụng web responsive gồm 3 phân hệ độc lập với các mục đích sử dụng khác nhau:

1. **Patient Portal** (Mobile-First): Giao diện tối ưu cho bệnh nhân truy cập từ thiết bị di động để đặt lịch, tìm bác sĩ, và xem bệnh án cá nhân
2. **Receptionist Dashboard** (Desktop): Giao diện desktop cho lễ tân quản lý check-in QR code, hàng đợi ưu tiên, và phân tích tải phòng khám
3. **Doctor Workspace** (Desktop): Giao diện desktop cho bác sĩ xem hàng đợi, ghi chẩn đoán, và kê đơn thuốc điện tử

### Công nghệ Frontend Stack

- **HTML5, CSS3, JavaScript ES6+**: Nền tảng web chuẩn
- **Bootstrap 5**: Framework UI với Grid System, Components, và Color Palette chuyên nghiệp
- **FullCalendar JS v6+**: Thư viện lịch tương tác với drag-and-drop và responsive
- **Chart.js**: Thư viện biểu đồ để phân tích mật độ bệnh nhân
- **QR Code Generator**: Thư viện tạo mã QR check-in (ví dụ: qrcode.js hoặc jsQR)

### Đặc điểm kiến trúc

- **Responsive Design**: Mobile-first cho Patient Portal, desktop-optimized cho Dashboard và Workspace
- **Real-time Updates**: WebSocket hoặc Server-Sent Events để cập nhật hàng đợi và trạng thái
- **Component-Based**: Tái sử dụng UI components (Card, Modal, Badge, Button) từ Bootstrap 5
- **Accessibility**: Tuân thủ WCAG AA với ARIA labels, keyboard navigation, và contrast ratio
- **Security**: HTTPS, role-based access control, session timeout, và data encryption

## Architecture

### PHẦN 1: TỔNG QUAN KIẾN TRÚC GIAO DIỆN & TÍCH HỢP CÔNG CỤ FRONTEND

#### Bảng Tổng Hợp Các Màn Hình Chính

| Mã Màn Hình | Tên Màn Hình | Phân Hệ | Thiết Bị | Thư Viện Tích Hợp |
|------------|--------------|---------|----------|-------------------|
| PP-01 | Appointment Booking Wizard | Patient Portal | Mobile (Portrait) | Bootstrap 5 Grid, FullCalendar |
| PP-02 | Doctor Search & Slot Selection | Patient Portal | Mobile/Tablet | Bootstrap 5 Card, FullCalendar |
| PP-03 | Personal Medical Record | Patient Portal | Mobile/Tablet | Bootstrap 5 List, Table |
| PP-04 | QR Code Display | Patient Portal | Mobile (Portrait) | QR Code Generator |
| RD-01 | QR Scanner Check-In | Receptionist Dashboard | Desktop/Tablet | QR Scanner Library |
| RD-02 | Priority Queue Management | Receptionist Dashboard | Desktop | Bootstrap 5 Badge, Card |
| RD-03 | Load Analytics Dashboard | Receptionist Dashboard | Desktop (Wide Screen) | Chart.js |
| RD-04 | Appointment Calendar View | Receptionist Dashboard | Desktop | FullCalendar (Drag-Drop) |
| DW-01 | Patient Queue Sidebar | Doctor Workspace | Desktop | Bootstrap 5 Sidebar, Badge |
| DW-02 | Diagnosis & Prescription Form | Doctor Workspace | Desktop (Wide Screen) | Bootstrap 5 Form, Validation |
| DW-03 | Medical Record History | Doctor Workspace | Desktop | Bootstrap 5 Timeline, Accordion |

#### Bảng Màu Chủ Đạo Ngành Y Tế (Bootstrap 5 Palette)

| Tên Màu | Mã Hex | RGB | Công Dụng |
|---------|--------|-----|-----------|
| Primary Blue | #0d6efd | rgb(13, 110, 253) | Tiêu đề, nút chính, navigation, links |
| Success Green | #198754 | rgb(25, 135, 84) | Slot khả dụng, trạng thái đúng hẹn, thao tác thành công |
| Warning Amber | #ffc107 | rgb(255, 193, 7) | Cảnh báo, trễ hẹn, slot một phần khả dụng |
| Danger Red | #dc3545 | rgb(220, 53, 69) | Lỗi, hủy lịch, cấp cứu, slot không khả dụng |
| Secondary Gray | #6c757d | rgb(108, 117, 125) | Text phụ, disabled state, borders |
| Light Gray | #f8f9fa | rgb(248, 249, 250) | Background, cards, panels |
| Dark Gray | #212529 | rgb(33, 37, 41) | Text chính, headers |

**Contrast Compliance**: Tất cả các cặp màu text/background đảm bảo tỷ lệ tương phản tối thiểu 4.5:1 (normal text) và 3:1 (large text) theo WCAG AA.

#### Typography Bootstrap 5

| Element | Font Size | Line Height | Font Weight | Công Dụng |
|---------|-----------|-------------|-------------|-----------|
| Base | 16px (1rem) | 1.5 | 400 | Body text, form inputs |
| h1 | 2.5rem (40px) | 1.2 | 500 | Page titles |
| h2 | 2rem (32px) | 1.2 | 500 | Section headers |
| h3 | 1.75rem (28px) | 1.2 | 500 | Subsection headers |
| h4 | 1.5rem (24px) | 1.2 | 500 | Card headers |
| h5 | 1.25rem (20px) | 1.2 | 500 | Small headers |
| Small | 0.875rem (14px) | 1.5 | 400 | Helper text, captions |
| Badge | 0.75rem (12px) | 1 | 600 | Status badges |

**Font Family**: System font stack từ Bootstrap 5:
```css
font-family: system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
```

#### Spacing Scale (Bootstrap 5)

| Token | Giá Trị | Công Dụng |
|-------|---------|-----------|
| --bs-gutter-x | 1.5rem (24px) | Column gutter |
| p-1 | 0.25rem (4px) | Minimal padding |
| p-2 | 0.5rem (8px) | Small padding |
| p-3 | 1rem (16px) | Standard padding |
| p-4 | 1.5rem (24px) | Medium padding |
| p-5 | 3rem (48px) | Large padding |
| m-1 to m-5 | Same as padding | Margin utilities |

### System Architecture Layers

```
┌─────────────────────────────────────────────────────────────┐
│                    Presentation Layer                        │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │   Patient    │  │ Receptionist │  │    Doctor    │      │
│  │   Portal     │  │  Dashboard   │  │  Workspace   │      │
│  │  (Mobile)    │  │  (Desktop)   │  │  (Desktop)   │      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
│         │                  │                  │              │
│         └──────────────────┴──────────────────┘              │
│                            │                                 │
└────────────────────────────┼─────────────────────────────────┘
                             │
┌────────────────────────────┼─────────────────────────────────┐
│                    API Layer (REST/WebSocket)                │
│                            │                                 │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │ Appointment  │  │    Queue     │  │   Medical    │      │
│  │    API       │  │  Management  │  │  Record API  │      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
└────────────────────────────┼─────────────────────────────────┘
                             │
┌────────────────────────────┼─────────────────────────────────┐
│                   Business Logic Layer                       │
│                            │                                 │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │ Appointment  │  │   Priority   │  │ Appointment  │      │
│  │   Parser     │  │    Queue     │  │    Lock      │      │
│  │  Formatter   │  │   Handler    │  │   Manager    │      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
│                                                              │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │  QR Code     │  │   Medical    │  │   Analytics  │      │
│  │  Generator   │  │   Record     │  │   Engine     │      │
│  │   Validator  │  │   Manager    │  │  (M/M/1)     │      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
└────────────────────────────┼─────────────────────────────────┘
                             │
┌────────────────────────────┼─────────────────────────────────┐
│                      Data Access Layer                       │
│                            │                                 │
│  ┌──────────────────────────────────────────────────────┐   │
│  │         Database (SELECT FOR UPDATE lock)            │   │
│  │  - Appointments    - Patients    - Doctors           │   │
│  │  - Medical Records - Queue       - Analytics         │   │
│  └──────────────────────────────────────────────────────┘   │
└──────────────────────────────────────────────────────────────┘
```

### Component Architecture

#### Frontend Component Hierarchy

```
App Root
│
├── Patient Portal (Mobile-First)
│   ├── Navigation (Bottom Nav Bar)
│   ├── Appointment Booking Module
│   │   ├── Doctor Search Component
│   │   ├── FullCalendar Integration
│   │   ├── Slot Selection Component
│   │   └── QR Code Display Component
│   ├── Medical Record Module
│   │   ├── Appointment History List
│   │   ├── Medical Record Detail View
│   │   └── PDF Export Component
│   └── Authentication Module
│
├── Receptionist Dashboard (Desktop)
│   ├── Sidebar Navigation
│   ├── QR Scanner Module
│   │   ├── Camera/Webcam Component
│   │   ├── QR Decoder Component
│   │   └── Check-In Validation Component
│   ├── Queue Management Module
│   │   ├── Priority Queue Board
│   │   ├── Patient Card Component (Badge, Avatar)
│   │   └── Manual Priority Adjuster
│   ├── Analytics Module
│   │   ├── Chart.js Integration
│   │   ├── Metrics Dashboard
│   │   └── Date Range Selector
│   └── Calendar Module
│       ├── FullCalendar with Drag-Drop
│       └── Appointment Editor Modal
│
└── Doctor Workspace (Desktop)
    ├── Sidebar Navigation
    ├── Queue Sidebar Module
    │   ├── Real-time Queue List
    │   ├── Patient Call Button
    │   └── Patient Info Preview
    ├── Diagnosis Module
    │   ├── Diagnosis Form (Bootstrap Validation)
    │   ├── ICD-10 Code Search
    │   └── Clinical Notes Editor
    ├── Prescription Module
    │   ├── Medication Search (Autocomplete)
    │   ├── Medication List Builder
    │   └── Dosage/Frequency Inputs
    └── Medical Record Module
        ├── History Timeline (Accordion)
        ├── Record Preview Modal
        └── Finalize & Save Component
```

## Components and Interfaces

### PHẦN 2: ĐẶC TẢ CHI TIẾT TỪNG MÀN HÌNH

---

### PP-01: Appointment Booking Wizard (Patient Portal)

**Mô tả**: Wizard 3 bước để bệnh nhân đặt lịch khám bệnh

**Layout Structure**:
```
Container (Mobile-First)
└── Row
    └── Col-12
        ├── Progress Bar (Step Indicator 1/3, 2/3, 3/3)
        ├── Card (Step 1: Chọn Chuyên Khoa)
        │   ├── Card-Header: "Chọn Chuyên Khoa"
        │   ├── Card-Body
        │   │   └── Button Group (Specialty Buttons)
        │   └── Card-Footer: Button "Tiếp Theo" (Primary)
        ├── Card (Step 2: Chọn Bác Sĩ & Khung Giờ)
        │   ├── Card-Header: "Chọn Bác Sĩ"
        │   ├── Card-Body
        │   │   ├── Search Input (Filter)
        │   │   └── List Group (Doctor Cards)
        │   │       └── FullCalendar Component (Embedded)
        │   └── Card-Footer: Button "Quay Lại" (Secondary), Button "Tiếp Theo" (Primary)
        └── Card (Step 3: Xác Nhận)
            ├── Card-Header: "Xác Nhận Thông Tin"
            ├── Card-Body
            │   ├── Alert Info (Appointment Summary)
            │   └── Form (Patient Info: Name, Phone, Reason)
            └── Card-Footer: Button "Quay Lại" (Secondary), Button "Xác Nhận Đặt Lịch" (Success)
```

**UI Components**:
- Bootstrap Progress Bar
- Bootstrap Card
- Bootstrap Button (Primary #0d6efd, Secondary #6c757d, Success #198754)
- Bootstrap Form Control
- Bootstrap Alert
- FullCalendar JS (Month/Week View)

**Dữ Liệu**:
- **Input**: User selections (specialty_id, doctor_id, slot_datetime), patient info (name, phone, reason)
- **Output**: Appointment object { id, patient_id, doctor_id, datetime, status: 'confirmed', qr_code }

**Luồng Thao Tác**:
1. Bệnh nhân chọn chuyên khoa → hiển thị danh sách bác sĩ
2. Chọn bác sĩ → FullCalendar load slots 30 ngày
3. Tap vào slot khả dụng (Success Green) → Modal xác nhận chi tiết
4. Nhập thông tin cá nhân → Gửi request booking
5. Backend apply SELECT FOR UPDATE lock → Tạo appointment → Generate QR code
6. Redirect sang màn hình PP-04 hiển thị QR code

**Logic Nghiệp Vụ**:
- Slot color coding: Available (Green #198754), Booked (Red #dc3545), Partial (Amber #ffc107)
- Touch gesture: Swipe left/right để chuyển tuần/tháng
- Validation: Phone regex, required fields
- Loading indicator khi validate slot availability

---

### PP-02: Doctor Search & Slot Selection (Patient Portal)

**Mô tả**: Tìm kiếm bác sĩ theo chuyên khoa, tên, rating và xem lịch rảnh

**Layout Structure**:
```
Container
└── Row
    ├── Col-12 (Search Section)
    │   └── Card
    │       ├── Card-Header: "Tìm Kiếm Bác Sĩ"
    │       └── Card-Body
    │           ├── Input Group (Search Input với Icon)
    │           ├── Dropdown (Filter Chuyên Khoa)
    │           └── Date Range Picker
    ├── Col-12 (Results Section)
    │   └── Row (2 columns trên tablet, 1 column trên mobile)
    │       └── Col-md-6, Col-12 (Doctor Card)
    │           ├── Card-Img-Top (Doctor Avatar)
    │           ├── Card-Body
    │           │   ├── Card-Title: Doctor Name
    │           │   ├── Badge (Specialty)
    │           │   ├── Star Rating (★★★★☆)
    │           │   └── Text-Muted: Availability Summary
    │           └── Card-Footer: Button "Xem Lịch" (Primary)
    └── Col-12 (Calendar Modal - Triggered)
        └── Modal
            ├── Modal-Header: "Lịch Khám - Dr. [Name]"
            ├── Modal-Body
            │   └── FullCalendar Component
            └── Modal-Footer: Button "Đóng" (Secondary)
```

**UI Components**:
- Bootstrap Input Group
- Bootstrap Dropdown
- Bootstrap Card (với Image)
- Bootstrap Badge
- Bootstrap Modal (Large size)
- FullCalendar JS (Month View, Event Colors)

**Dữ Liệu**:
- **Input**: Search query (doctor_name, specialty_id, date_range)
- **Output**: Array of doctor objects { id, name, specialty, rating, avatar_url, availability_summary }

**Luồng Thao Tác**:
1. Nhập từ khóa search hoặc chọn filter → API call
2. Hiển thị kết quả dạng Card grid (responsive)
3. Tap "Xem Lịch" → Open Modal → Load FullCalendar với slots của bác sĩ đó
4. Tap vào slot → Confirmation Modal → Redirect sang PP-01 Step 3

**Logic Nghiệp Vụ**:
- Debounce search input (500ms)
- Color coding: Same as PP-01
- Touch gestures trong FullCalendar: Swipe, tap, long-press
- Loading skeleton khi fetch data

---

### PP-03: Personal Medical Record (Patient Portal)

**Mô tả**: Tra cứu bệnh án và lịch sử khám bệnh của bệnh nhân

**Layout Structure**:
```
Container
└── Row
    ├── Col-12 (Dashboard Summary)
    │   └── Row
    │       ├── Col-6 (Upcoming Appointments Card)
    │       │   ├── Card-Header: "Lịch Hẹn Sắp Tới"
    │       │   └── Card-Body: Badge Count + Icon
    │       └── Col-6 (Total Records Card)
    │           ├── Card-Header: "Bệnh Án"
    │           └── Card-Body: Badge Count + Icon
    ├── Col-12 (Appointment History)
    │   └── Card
    │       ├── Card-Header: "Lịch Sử Khám Bệnh"
    │       ├── Card-Body
    │       │   ├── Input Group (Search Filter)
    │       │   ├── Dropdown (Sort By Date/Doctor)
    │       │   └── List Group
    │       │       └── List-Group-Item (Clickable)
    │       │           ├── Row
    │       │           │   ├── Col-9: Date, Doctor, Specialty
    │       │           │   └── Col-3: Badge (Status)
    │       │           └── Icon: Chevron Right
    │       └── Pagination
    └── Col-12 (Medical Record Detail Modal - Triggered)
        └── Modal (Full Screen on Mobile)
            ├── Modal-Header: "Bệnh Án - [Date]"
            ├── Modal-Body (Scrollable)
            │   ├── Section: Thông Tin Khám
            │   │   ├── Table (Responsive): Bác sĩ, Ngày giờ, ICD-10
            │   │   └── Card: Chẩn Đoán & Ghi Chú
            │   └── Section: Đơn Thuốc
            │       └── Table (Responsive): Tên thuốc, Liều lượng, Tần suất, Thời gian
            └── Modal-Footer: Button "Tải PDF" (Primary), Button "Đóng" (Secondary)
```

**UI Components**:
- Bootstrap Card
- Bootstrap List Group (Clickable)
- Bootstrap Table (Responsive)
- Bootstrap Badge
- Bootstrap Pagination
- Bootstrap Modal (Full screen trên mobile)
- Icons (Bootstrap Icons hoặc Font Awesome)

**Dữ Liệu**:
- **Input**: patient_id (from session), filter params (date_range, sort_by)
- **Output**: Array of appointment_records { id, date, doctor_name, specialty, status, medical_record_id }
- **Medical Record Detail**: { diagnosis, icd_10_code, clinical_notes, prescriptions: [{ name, dosage, frequency, duration }] }

**Luồng Thao Tác**:
1. Load dashboard summary với số lượng lịch hẹn sắp tới và tổng số bệnh án
2. Hiển thị list appointments (sortable, filterable)
3. Tap vào một appointment → Open Modal → Fetch medical record detail
4. Trong Modal, tap "Tải PDF" → Generate PDF và download

**Logic Nghiệp Vụ**:
- Status badge colors: Completed (Success Green), Upcoming (Primary Blue), Cancelled (Danger Red)
- PDF generation: Client-side library (jsPDF) hoặc server-side endpoint
- Responsive table: Horizontal scroll trên mobile nhỏ

---

### PP-04: QR Code Display (Patient Portal)

**Mô tả**: Hiển thị mã QR check-in sau khi đặt lịch thành công

**Layout Structure**:
```
Container (Centered Vertically)
└── Row (Justify-Content-Center)
    └── Col-12, Col-md-8, Col-lg-6
        └── Card (Text-Center)
            ├── Card-Header (BG-Success): "Đặt Lịch Thành Công" với Icon Check
            ├── Card-Body
            │   ├── Alert-Success: "Lịch hẹn của bạn đã được xác nhận"
            │   ├── Table (Borderless): Appointment Details
            │   │   ├── Bác sĩ: Dr. [Name]
            │   │   ├── Chuyên khoa: [Specialty]
            │   │   ├── Ngày giờ: [Datetime]
            │   │   └── Địa điểm: [Clinic Address]
            │   ├── QR Code Canvas (Large, Center)
            │   └── Text-Muted: "Vui lòng xuất trình mã QR này tại quầy lễ tân"
            └── Card-Footer
                ├── Button "Lưu Ảnh QR" (Primary)
                ├── Button "Thêm vào Lịch" (Secondary)
                └── Button "Về Trang Chủ" (Outline-Primary)
```

**UI Components**:
- Bootstrap Card
- Bootstrap Alert
- Bootstrap Table (Borderless)
- Bootstrap Button Group
- QR Code Generator (Canvas element)
- Icons (Check, Calendar, Home)

**Dữ Liệu**:
- **Input**: Appointment object { id, patient_id, doctor_id, doctor_name, specialty, datetime, qr_code_data }
- **Output**: QR code image (PNG), iCal file (nếu chọn "Thêm vào Lịch")

**Luồng Thao Tác**:
1. Sau khi booking thành công (từ PP-01), redirect sang màn hình này
2. QR code được generate từ chuỗi JSON: `{ appointment_id, patient_id, doctor_id, datetime }`
3. Tap "Lưu Ảnh QR" → Download QR code as PNG
4. Tap "Thêm vào Lịch" → Generate iCal file và trigger download
5. Tap "Về Trang Chủ" → Navigate về dashboard

**Logic Nghiệp Vụ**:
- QR code encoding: JSON string, Base64, hoặc URL
- QR code size: 300x300px (responsive)
- Color: Black & White (high contrast)
- Error correction level: Medium (M)

---

### RD-01: QR Scanner Check-In (Receptionist Dashboard)

**Mô tả**: Quét mã QR của bệnh nhân để check-in nhanh chóng

**Layout Structure**:
```
Container-Fluid (Full Width)
└── Row
    ├── Col-md-3 (Sidebar Navigation - Persistent)
    │   └── Nav (Vertical Pills)
    │       ├── Nav-Item: QR Scanner (Active)
    │       ├── Nav-Item: Hàng Đợi
    │       ├── Nav-Item: Phân Tích
    │       └── Nav-Item: Lịch Khám
    └── Col-md-9 (Main Content)
        └── Card (Large, Centered)
            ├── Card-Header: "Quét Mã QR Check-In"
            ├── Card-Body
            │   ├── Row
            │   │   ├── Col-lg-6 (Scanner Section)
            │   │   │   ├── Video Element (Camera Stream, 640x480)
            │   │   │   ├── Canvas Overlay (QR Detection Box)
            │   │   │   └── Button Group: "Bật Camera", "Chuyển Camera" (Front/Back)
            │   │   └── Col-lg-6 (Result Section)
            │   │       ├── Alert (Dismissible - Success/Error)
            │   │       ├── Card (Patient Info - After Scan)
            │   │       │   ├── Card-Body
            │   │       │   │   ├── Avatar (Large)
            │   │       │   │   ├── Patient Name (h4)
            │   │       │   │   ├── Badge: Priority Level
            │   │       │   │   ├── Table: Appointment Details
            │   │       │   │   └── Text-Muted: Check-in Time
            │   │       │   └── Card-Footer: Button "Xác Nhận Check-In" (Success)
            │   │       └── List Group (Recent Check-Ins)
            │   └── Manual Input Fallback
            │       └── Form: Input "Mã Đặt Lịch" + Button "Tra Cứu"
            └── Card-Footer: Text-Muted "QR Scanner Ready"
```

**UI Components**:
- Bootstrap Sidebar (Nav Pills Vertical)
- Bootstrap Card
- Bootstrap Alert (Dismissible)
- Bootstrap Badge
- Bootstrap Table
- Bootstrap Button
- HTML5 Video Element
- Canvas Element (QR Overlay)
- QR Scanner Library (jsQR hoặc html5-qrcode)

**Dữ Liệu**:
- **Input**: QR code data (decoded JSON string) { appointment_id, patient_id, doctor_id, datetime }
- **Output**: Check-in confirmation { check_in_time, priority_level, queue_position }

**Luồng Thao Tác**:
1. Lễ tân mở màn hình scanner → Request camera permission
2. Camera stream hiển thị trong video element
3. jsQR library quét liên tục (30fps) → Detect QR code
4. Khi detect thành công → Decode data → API call validate appointment
5. Nếu valid → Hiển thị patient info card → Lễ tân tap "Xác Nhận Check-In"
6. Backend update appointment status → Add to Priority_Queue → Return queue position
7. Hiển thị Alert Success với queue position

**Logic Nghiệp Vụ**:
- Priority level determination:
  - Emergency = Highest priority (Danger Red Badge)
  - On-time (within 15 min) = Medium priority (Success Green Badge)
  - Late (> 15 min) = Low priority (Warning Amber Badge)
- QR validation: Check appointment_datetime, patient_id, doctor_id
- Error handling: Invalid QR, Expired appointment, Already checked-in
- Fallback: Manual input với appointment code

---

### RD-02: Priority Queue Management (Receptionist Dashboard)

**Mô tả**: Quản lý hàng đợi bệnh nhân theo mức độ ưu tiên

**Layout Structure**:
```
Container-Fluid
└── Row
    ├── Col-md-3 (Sidebar - Persistent)
    └── Col-md-9 (Main Content)
        ├── Card (Header with Controls)
        │   ├── Card-Header
        │   │   ├── Row
        │   │   │   ├── Col-md-6: "Hàng Đợi Bệnh Nhân" (h4)
        │   │   │   └── Col-md-6 (Text-End)
        │   │   │       ├── Badge (Total Count)
        │   │   │       └── Dropdown: Filter (Theo Bác Sĩ)
        │   └── Card-Body
        │       └── Row
        │           ├── Col-lg-4 (Emergency Queue)
        │           │   ├── Alert-Danger: "Cấp Cứu / Ưu Tiên" + Badge Count
        │           │   └── List Group (Sortable)
        │           │       └── List-Group-Item (Patient Card)
        │           │           ├── Badge: Priority (Red)
        │           │           ├── Avatar
        │           │           ├── Name + Age
        │           │           ├── Doctor
        │           │           ├── Check-in Time
        │           │           ├── Wait Time (auto-update)
        │           │           └── Button Group: "Gọi", "Điều Chỉnh"
        │           ├── Col-lg-4 (On-Time Queue)
        │           │   ├── Alert-Success: "Đúng Giờ" + Badge Count
        │           │   └── List Group (Same structure)
        │           └── Col-lg-4 (Late Queue)
        │               ├── Alert-Warning: "Trễ Giờ" + Badge Count
        │               └── List Group (Same structure)
        └── Modal (Adjust Priority - Triggered)
            ├── Modal-Header: "Điều Chỉnh Mức Độ Ưu Tiên"
            ├── Modal-Body
            │   ├── Form Select: New Priority Level
            │   └── Textarea: Reason (Required)
            └── Modal-Footer: Button "Hủy", Button "Xác Nhận" (Warning)
```

**UI Components**:
- Bootstrap Card
- Bootstrap Badge (with different colors)
- Bootstrap List Group (Drag-and-drop capable)
- Bootstrap Alert
- Bootstrap Button Group (Small)
- Bootstrap Modal
- Bootstrap Form (Select, Textarea)
- Real-time update mechanism (WebSocket/SSE)

**Dữ Liệu**:
- **Input**: Filter params (doctor_id, date)
- **Output**: Priority queues { emergency: [], on_time: [], late: [] }
- **Patient Card Data**: { id, name, age, avatar, doctor, check_in_time, wait_time, priority, estimated_wait }

**Luồng Thao Tác**:
1. Load priority queue board (auto-refresh mỗi 10s hoặc real-time WebSocket)
2. Hiển thị 3 cột: Emergency, On-Time, Late
3. Bệnh nhân được sort theo: Priority level → Check-in time
4. Lễ tân có thể tap "Điều Chỉnh" → Open Modal → Select new priority + Enter reason → Submit
5. Khi bác sĩ available, tap "Gọi" → Notify patient → Update status → Remove from queue
6. Wait time tự động cập nhật (current_time - check_in_time)

**Logic Nghiệp Vụ**:
- Auto-assignment: Khi doctor status = "available", tự động assign patient tiếp theo từ queue
- Estimated wait time calculation: (queue_position - 1) × average_consultation_time
- Priority adjustment logging: Log user_id, timestamp, old_priority, new_priority, reason
- Real-time updates: Use WebSocket để push queue changes đến all connected clients

---

### RD-03: Load Analytics Dashboard (Receptionist Dashboard)

**Mô tả**: Biểu đồ phân tích mật độ bệnh nhân theo khung giờ

**Layout Structure**:
```
Container-Fluid
└── Row
    ├── Col-md-3 (Sidebar - Persistent)
    └── Col-md-9 (Main Content)
        ├── Row (Metrics Cards)
        │   ├── Col-md-3 (Total Appointments Card)
        │   │   ├── Card-Body
        │   │   │   ├── Icon: Calendar
        │   │   │   ├── h2: Count
        │   │   │   └── Text-Muted: "Tổng Lượt Khám"
        │   │   └── Card-Footer: Percent Change
        │   ├── Col-md-3 (Avg Wait Time Card)
        │   ├── Col-md-3 (Avg Consultation Time Card)
        │   └── Col-md-3 (Doctor Utilization Card)
        ├── Card (Chart Controls)
        │   ├── Card-Header
        │   │   └── Row
        │   │       ├── Col-md-4: "Phân Tích Mật Độ Bệnh Nhân"
        │   │       ├── Col-md-4: Button Group (Day/Week/Month View)
        │   │       └── Col-md-4: Date Range Picker
        │   └── Card-Body
        │       └── Canvas (Chart.js Line/Bar Chart)
        │           ├── X-Axis: Time Slots (e.g., 8:00, 9:00, ...)
        │           ├── Y-Axis: Patient Count
        │           ├── Bar Color: Blue (Normal), Amber (Peak Hours > Threshold)
        │           └── Tooltip: Hover details
        └── Card (M/M/1 Queue Metrics)
            ├── Card-Header: "Mô Hình Hàng Đợi M/M/1"
            └── Card-Body
                └── Table (Responsive)
                    ├── Arrival Rate (λ): patients/hour
                    ├── Service Rate (μ): patients/hour
                    ├── Utilization (ρ = λ/μ): percentage
                    ├── Avg Queue Length (L): count
                    └── Avg Wait Time (W): minutes
```

**UI Components**:
- Bootstrap Card (Metrics cards with icons)
- Bootstrap Button Group (Toggle)
- Date Range Picker (3rd-party library: daterangepicker.js)
- Chart.js (Line Chart / Bar Chart)
- Bootstrap Table (Responsive)
- Icons (Bootstrap Icons hoặc Font Awesome)

**Dữ Liệu**:
- **Input**: Date range (start_date, end_date), view_type (day/week/month)
- **Output**: 
  - Metrics: { total_appointments, avg_wait_time, avg_consultation_time, doctor_utilization }
  - Chart data: { labels: [time_slots], datasets: [{ data: [counts] }] }
  - M/M/1 metrics: { arrival_rate, service_rate, utilization, avg_queue_length, avg_wait_time }

**Luồng Thao Tác**:
1. Load analytics dashboard với date range mặc định (today)
2. Hiển thị 4 metric cards ở top
3. Hiển thị Chart.js với patient density by time slots
4. User chọn view type (Day/Week/Month) → Re-fetch data → Update chart
5. User chọn date range → Re-fetch → Update all components
6. Hover vào chart bars → Tooltip hiển thị chi tiết (time slot, count, doctors available)

**Logic Nghiệp Vụ**:
- Peak hours detection: Highlight bars với color Amber khi count > threshold (e.g., 80% capacity)
- M/M/1 calculations:
  - λ (lambda) = total_patients / total_hours
  - μ (mu) = total_patients / total_consultation_hours
  - ρ (rho) = λ / μ (phải < 1 để hệ thống stable)
  - L = ρ / (1 - ρ)
  - W = 1 / (μ - λ)
- Chart responsive: Resize khi window resize
- Export chart as PNG: Chart.js toBase64Image()

---

### RD-04: Appointment Calendar View (Receptionist Dashboard)

**Mô tả**: Lịch khám với drag-and-drop để reschedule appointments

**Layout Structure**:
```
Container-Fluid
└── Row
    ├── Col-md-3 (Sidebar - Persistent)
    └── Col-md-9 (Main Content)
        └── Card (Full Calendar)
            ├── Card-Header
            │   └── Row
            │       ├── Col-md-6: "Lịch Khám Bệnh"
            │       └── Col-md-6 (Text-End): Button "Tạo Lịch Mới" (Primary)
            └── Card-Body
                └── FullCalendar Component
                    ├── View Options: Month, Week, Day (Toolbar)
                    ├── Date Navigation: Prev, Today, Next (Toolbar)
                    ├── Events (Appointments)
                    │   ├── Event Color: By Status (Green/Red/Amber)
                    │   ├── Event Title: Patient Name + Doctor Name
                    │   ├── Draggable: Yes
                    │   └── Resizable: No
                    └── Slot Click Handler → Open Create Modal
        
        Modal (Create/Edit Appointment - Triggered)
        ├── Modal-Header: "Tạo Lịch Hẹn Mới" / "Sửa Lịch Hẹn"
        ├── Modal-Body
        │   └── Form
        │       ├── Form-Select: Patient (Autocomplete)
        │       ├── Form-Select: Doctor (Autocomplete)
        │       ├── Input: Date (Datepicker)
        │       ├── Input: Time (Timepicker)
        │       ├── Textarea: Reason
        │       └── Form-Select: Priority (Optional)
        └── Modal-Footer: Button "Hủy", Button "Lưu" (Primary)
```

**UI Components**:
- FullCalendar JS v6+ (with Drag-Drop plugin)
- Bootstrap Card
- Bootstrap Modal
- Bootstrap Form (with validation)
- Autocomplete (3rd-party: typeahead.js hoặc Bootstrap-compatible)
- Datepicker/Timepicker (Bootstrap Datepicker)

**Dữ Liệu**:
- **Input**: Calendar view params (date_range, doctor_filter)
- **Output**: Array of events { id, title, start, end, color, extendedProps: { patient_id, doctor_id, status } }

**Luồng Thao Tác**:
1. Load FullCalendar với appointments trong date range
2. Events được render với color coding theo status
3. Lễ tân có thể:
   - Click vào empty slot → Open Modal "Tạo Lịch Hẹn Mới"
   - Click vào event → Open Modal "Sửa Lịch Hẹn" (pre-filled)
   - Drag event sang slot khác → Validate availability → API call reschedule
4. Khi drag event:
   - FullCalendar trigger eventDrop handler
   - Show loading indicator
   - API call: PUT /appointments/:id với new datetime
   - Backend apply SELECT FOR UPDATE lock → Check slot availability → Update
   - If success: Event stays in new position
   - If fail (slot taken): Revert event → Show error Alert

**Logic Nghiệp Vụ**:
- Slot validation: Khi drag, check slot availability trước khi update
- Lock mechanism: SELECT FOR UPDATE để tránh race condition
- Color coding: Available (Green), Booked (Red), Partial (Amber)
- Loading state: Show spinner khi validate slot
- Error handling: Revert drag nếu slot không khả dụng

---

### DW-01: Patient Queue Sidebar (Doctor Workspace)

**Mô tả**: Sidebar hiển thị hàng đợi bệnh nhân theo thời gian thực

**Layout Structure**:
```
Container-Fluid
└── Row
    ├── Col-md-3 (Queue Sidebar - Sticky)
    │   └── Card (Full Height)
    │       ├── Card-Header: "Hàng Đợi Của Bạn" + Badge Count
    │       ├── Card-Body (Scrollable)
    │       │   └── List Group
    │       │       └── List-Group-Item (Patient Card - Clickable)
    │       │           ├── Badge: Priority (Top Right)
    │       │           ├── Avatar (Small)
    │       │           ├── Name (h6)
    │       │           ├── Age + Gender
    │       │           ├── Check-in Time
    │       │           ├── Wait Time (Auto-update)
    │       │           └── Button "Gọi Bệnh Nhân" (Primary, Small)
    │       └── Card-Footer
    │           ├── Text-Muted: "Trung Bình: 15 phút/ca"
    │           └── Button "Làm Mới" (Outline-Primary, Small)
    └── Col-md-9 (Main Workspace Content)
        └── (Other DW components: DW-02, DW-03)
```

**UI Components**:
- Bootstrap Card (Sticky, Full Height)
- Bootstrap List Group (Scrollable)
- Bootstrap Badge
- Bootstrap Button (Small size)
- Avatar component (Image or Initials)
- Real-time update (WebSocket/SSE)

**Dữ Liệu**:
- **Input**: doctor_id (from session)
- **Output**: Array of queued_patients { id, name, age, gender, avatar, priority, check_in_time, wait_time }

**Luồng Thao Tác**:
1. Load queue sidebar khi doctor login
2. Sidebar update real-time khi có patient mới check-in hoặc removed
3. Doctor click vào patient card → Load patient info và medical history sang main workspace (DW-03)
4. Doctor tap "Gọi Bệnh Nhân" → API call notify patient → Update patient status → Show Alert "Đã gọi [Patient Name]"
5. Patient card removed khỏi queue sau khi finalize medical record

**Logic Nghiệp Vụ**:
- Real-time updates: WebSocket connection để receive queue changes
- Wait time calculation: (current_time - check_in_time), format "25 phút"
- Auto-refresh: Fallback polling mỗi 30s nếu WebSocket disconnect
- Priority sort: Emergency > On-time > Late, then by check-in time

---

### DW-02: Diagnosis & Prescription Form (Doctor Workspace)

**Mô tả**: Form ghi chẩn đoán và kê đơn thuốc điện tử

**Layout Structure**:
```
Container-Fluid
└── Row
    ├── Col-md-3 (Queue Sidebar - từ DW-01)
    └── Col-md-9 (Main Workspace)
        ├── Card (Patient Info Header)
        │   ├── Card-Body
        │   │   └── Row
        │   │       ├── Col-md-2: Avatar (Large)
        │   │       ├── Col-md-7
        │   │       │   ├── Name (h3)
        │   │       │   ├── Age + Gender + Patient ID
        │   │       │   └── Badge: Priority
        │   │       └── Col-md-3 (Text-End)
        │   │           ├── Button "Lịch Sử Bệnh Án" (Secondary)
        │   │           └── Timer: "Thời gian khám: 12:30"
        └── Row
            ├── Col-lg-6 (Diagnosis Section)
            │   └── Card
            │       ├── Card-Header: "Chẩn Đoán"
            │       └── Card-Body
            │           └── Form
            │               ├── Form-Group: Label "Triệu Chứng"
            │               │   └── Textarea (Rows: 3)
            │               ├── Form-Group: Label "Chẩn Đoán"
            │               │   └── Textarea (Rows: 3, Required)
            │               ├── Form-Group: Label "Mã ICD-10"
            │               │   └── Input (Autocomplete, Required)
            │               ├── Form-Group: Label "Ghi Chú Lâm Sàng"
            │               │   └── Textarea (Rows: 4)
            │               └── Form-Feedback (Invalid)
            └── Col-lg-6 (Prescription Section)
                └── Card
                    ├── Card-Header: "Đơn Thuốc" + Button "Thêm Thuốc" (Success, Small)
                    └── Card-Body
                        ├── Medication List (Repeatable)
                        │   └── Card (Medication Item - Removable)
                        │       ├── Card-Body
                        │       │   ├── Form-Group: Label "Tên Thuốc"
                        │       │   │   └── Input (Autocomplete, Required)
                        │       │   ├── Row
                        │       │   │   ├── Col-md-4: Label "Liều Lượng"
                        │       │   │   │   └── Input (e.g., "500mg")
                        │       │   │   ├── Col-md-4: Label "Tần Suất"
                        │       │   │   │   └── Select (e.g., "2 lần/ngày")
                        │       │   │   └── Col-md-4: Label "Thời Gian"
                        │       │   │       └── Input (e.g., "7 ngày")
                        │       │   └── Form-Group: Label "Hướng Dẫn"
                        │       │       └── Textarea (Rows: 2)
                        │       └── Card-Footer: Button "Xóa" (Danger, Small)
                        └── Card-Footer
                            ├── Button "Xem Trước" (Outline-Primary)
                            └── Button "Hoàn Tất & Lưu" (Success)
        
        Modal (Preview Medical Record - Triggered)
        ├── Modal-Header: "Xem Trước Bệnh Án"
        ├── Modal-Body (Scrollable)
        │   ├── Section: Thông Tin Bệnh Nhân (Read-only)
        │   ├── Section: Chẩn Đoán (Read-only)
        │   └── Section: Đơn Thuốc (Table, Read-only)
        └── Modal-Footer: Button "Đóng", Button "Xác Nhận & Hoàn Tất" (Success)
```

**UI Components**:
- Bootstrap Card
- Bootstrap Form (with validation)
- Bootstrap Textarea
- Bootstrap Input (with autocomplete)
- Bootstrap Select
- Bootstrap Button Group
- Bootstrap Modal (Large size)
- Autocomplete (typeahead.js)
- Form Validation (Bootstrap native validation)

**Dữ Liệu**:
- **Input**: Selected patient_id, appointment_id
- **Output**: Medical record object { patient_id, appointment_id, symptoms, diagnosis, icd_10_code, clinical_notes, prescriptions: [{ medication, dosage, frequency, duration, instructions }], doctor_id, timestamp }

**Luồng Thao Tác**:
1. Bác sĩ select patient từ queue (DW-01) → Load patient info vào header
2. Timer bắt đầu tính thời gian khám
3. Bác sĩ nhập triệu chứng, chẩn đoán, mã ICD-10 (autocomplete search)
4. Bác sĩ tap "Thêm Thuốc" → Thêm medication card mới
5. Nhập thông tin thuốc (medication autocomplete, dosage, frequency, duration, instructions)
6. Có thể thêm nhiều thuốc (repeatable card)
7. Tap "Xem Trước" → Open Modal preview → Review all information
8. Tap "Xác Nhận & Hoàn Tất" → API call save medical record → Update appointment status = "completed" → Remove patient khỏi queue → Show Success Alert

**Logic Nghiệp Vụ**:
- Form validation: Required fields (diagnosis, icd_10_code, at least 1 medication if prescription needed)
- ICD-10 autocomplete: Search database với debounce 300ms
- Medication autocomplete: Search medication database
- Timestamp: Auto-generated khi save
- Doctor ID: From session
- Prevent duplicate submission: Disable button after first submit

---

### DW-03: Medical Record History (Doctor Workspace)

**Mô tả**: Timeline lịch sử bệnh án của bệnh nhân

**Layout Structure**:
```
Container-Fluid
└── Row
    ├── Col-md-3 (Queue Sidebar - từ DW-01)
    └── Col-md-9 (Main Workspace)
        └── Card (Medical History)
            ├── Card-Header
            │   └── Row
            │       ├── Col-md-6: "Lịch Sử Bệnh Án - [Patient Name]"
            │       └── Col-md-6 (Text-End): Input Search (Filter)
            └── Card-Body (Scrollable)
                └── Accordion (Timeline)
                    └── Accordion-Item (Medical Record Entry)
                        ├── Accordion-Header (Clickable)
                        │   ├── Icon: Calendar
                        │   ├── Date: "15/01/2024"
                        │   ├── Doctor: "Dr. Nguyễn Văn A"
                        │   └── Badge: Specialty
                        └── Accordion-Body (Collapsible)
                            ├── Row
                            │   ├── Col-md-6
                            │   │   ├── Strong: "Chẩn Đoán"
                            │   │   ├── Text: [Diagnosis text]
                            │   │   ├── Strong: "Mã ICD-10"
                            │   │   └── Text: [ICD code]
                            │   └── Col-md-6
                            │       ├── Strong: "Ghi Chú"
                            │       └── Text: [Clinical notes]
                            └── Strong: "Đơn Thuốc"
                                └── Table (Responsive)
                                    └── Thead: Tên Thuốc, Liều Lượng, Tần Suất, Thời Gian
                                    └── Tbody: [Medication rows]
```

**UI Components**:
- Bootstrap Card
- Bootstrap Accordion
- Bootstrap Table (Responsive)
- Bootstrap Badge
- Bootstrap Input (Search filter)
- Icons (Calendar, Stethoscope)

**Dữ Liệu**:
- **Input**: patient_id
- **Output**: Array of medical_records (sorted by date DESC) { id, date, doctor_name, specialty, diagnosis, icd_10_code, clinical_notes, prescriptions: [{ medication, dosage, frequency, duration }] }

**Luồng Thao Tác**:
1. Doctor click vào patient từ queue → Trigger load medical history
2. Hiển thị accordion timeline (most recent on top)
3. Click vào accordion header → Expand to show full record detail
4. Search filter: Filter records theo date, diagnosis, doctor name

**Logic Nghiệp Vụ**:
- Default: Show only last 10 records, "Load More" button to fetch older records
- Search: Client-side filter hoặc server-side search
- Accordion: Only one item expanded at a time (Bootstrap default behavior)
- Empty state: "Chưa có lịch sử khám bệnh" nếu patient mới

---

## PHẦN 3: SƠ ĐỒ ĐIỀU HƯỚNG VÀ WIREFRAME

### Ma Trận Điều Hướng Giữa Các Màn Hình

| Từ Màn Hình | Đến Màn Hình | Trigger | Navigation Type |
|------------|--------------|---------|-----------------|
| PP-01 (Step 1) | PP-01 (Step 2) | Button "Tiếp Theo" | Internal state |
| PP-01 (Step 2) | PP-01 (Step 3) | Button "Tiếp Theo" | Internal state |
| PP-01 (Step 3) | PP-04 | Button "Xác Nhận" + API success | Redirect |
| PP-02 | PP-01 (Step 3) | Modal "Xem Lịch" → Select slot | Redirect with params |
| PP-03 | - | Standalone (Read-only) | - |
| PP-04 | PP-01 or Dashboard | Button "Về Trang Chủ" | Navigate |
| RD-01 | RD-02 | After successful check-in | Auto-refresh RD-02 |
| RD-02 | DW-01 | Button "Gọi" (notify doctor) | Push notification |
| RD-03 | - | Standalone (Analytics) | - |
| RD-04 | RD-01 | After create appointment | Refresh calendar |
| DW-01 | DW-02 | Click patient card | Load patient data |
| DW-01 | DW-03 | Button "Lịch Sử Bệnh Án" | Load history |
| DW-02 | DW-01 | Button "Hoàn Tất" + API success | Remove from queue |

### Wireframe Dạng Văn Bản

#### Patient Portal (Mobile View)

```
┌────────────────────────────────┐
│  [Logo]  Đặt Lịch Khám Bệnh   │ ← Header (Fixed)
├────────────────────────────────┤
│                                │
│  ┌──────────────────────────┐ │
│  │ Bước 1/3: Chọn Chuyên Khoa│ │
│  ├──────────────────────────┤ │
│  │ [Nội Khoa]  [Ngoại Khoa] │ │
│  │ [Nhi Khoa]  [Tim Mạch]   │ │
│  │ [Tiêu Hóa]  [Thần Kinh]  │ │
│  └──────────────────────────┘ │
│                                │
│  [Tiếp Theo →]                │
│                                │
├────────────────────────────────┤
│ [🏠] [📅] [📋] [👤]           │ ← Bottom Nav (Fixed)
└────────────────────────────────┘
```

#### Receptionist Dashboard (Desktop View)

```
┌───────┬──────────────────────────────────────────────┐
│ Logo  │         Hệ Thống Quản Lý Phòng Khám        │ ← Top Nav
├───────┴──────────────────────────────────────────────┤
│ │     │                                             │
│ │ QR  │   ┌────────────────────────────────────┐   │
│ │ ✓   │   │  [📹 Camera Stream]                │   │
│ │     │   │  ┌──────────────────────┐          │   │
│ │ Hàng│   │  │ QR Detection Box      │          │   │
│ │ Đợi │   │  └──────────────────────┘          │   │
│ │     │   └────────────────────────────────────┘   │
│ │ Phân│   ┌────────────────────────────────────┐   │
│ │ Tích│   │ ✅ Check-in Thành Công             │   │
│ │     │   │ Bệnh Nhân: Nguyễn Văn A            │   │
│ │ Lịch│   │ [Xác Nhận Check-In]                │   │
│ │     │   └────────────────────────────────────┘   │
│ │     │                                             │
└─┴─────┴─────────────────────────────────────────────┘
   Sidebar      Main Content Area
```

#### Doctor Workspace (Desktop View)

```
┌────────┬────────────────────────────────────────────┐
│ Logo   │      Doctor Workspace - Dr. [Name]        │ ← Top Nav
├────────┴────────────────────────────────────────────┤
│ │      │                                            │
│ │Hàng Đợi│  ┌─────────────────────────────────┐    │
│ │(5)   │  │ Bệnh Nhân: Nguyễn Văn A         │    │
│ │━━━━━━│  │ Nam, 35 tuổi  🔴 Ưu Tiên       │    │
│ │▪ [A] │  ├─────────────────────────────────┤    │
│ │  🔴  │  │ Chẩn Đoán:                      │    │
│ │  25p │  │ [____________________________]  │    │
│ │      │  │                                 │    │
│ │▪ [B] │  │ Mã ICD-10: [_______] 🔍        │    │
│ │  🟢  │  │                                 │    │
│ │  12p │  │ Đơn Thuốc:                      │    │
│ │      │  │ ┌─────────────────────────┐    │    │
│ │▪ [C] │  │ │ 💊 Paracetamol 500mg    │    │    │
│ │  🟢  │  │ │ 2 lần/ngày, 7 ngày      │    │    │
│ │  8p  │  │ └─────────────────────────┘    │    │
│ │      │  │ [+ Thêm Thuốc]                 │    │
│ │[Làm  │  │                                 │    │
│ │ Mới] │  │ [Xem Trước] [Hoàn Tất & Lưu]   │    │
│ │      │  └─────────────────────────────────┘    │
└─┴──────┴────────────────────────────────────────────┘
  Sidebar     Main Workspace Area
```

## Data Models

### Database Schema (Conceptual)

```sql
-- Patients Table
CREATE TABLE patients (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(255) NOT NULL,
    date_of_birth DATE NOT NULL,
    gender ENUM('M', 'F', 'Other'),
    phone VARCHAR(20),
    email VARCHAR(255),
    address TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Doctors Table
CREATE TABLE doctors (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(255) NOT NULL,
    specialty VARCHAR(100) NOT NULL,
    rating DECIMAL(2,1) DEFAULT 0.0,
    avatar_url VARCHAR(500),
    average_consultation_time INT DEFAULT 15, -- minutes
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Appointments Table
CREATE TABLE appointments (
    id INT PRIMARY KEY AUTO_INCREMENT,
    patient_id INT NOT NULL,
    doctor_id INT NOT NULL,
    appointment_datetime DATETIME NOT NULL,
    status ENUM('confirmed', 'checked_in', 'in_consultation', 'completed', 'cancelled') DEFAULT 'confirmed',
    priority_level ENUM('emergency', 'on_time', 'late') DEFAULT 'on_time',
    check_in_time DATETIME NULL,
    qr_code_data TEXT,
    reason TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (patient_id) REFERENCES patients(id),
    FOREIGN KEY (doctor_id) REFERENCES doctors(id),
    INDEX idx_datetime (appointment_datetime),
    INDEX idx_status (status)
);

-- Medical Records Table
CREATE TABLE medical_records (
    id INT PRIMARY KEY AUTO_INCREMENT,
    appointment_id INT NOT NULL,
    patient_id INT NOT NULL,
    doctor_id INT NOT NULL,
    symptoms TEXT,
    diagnosis TEXT NOT NULL,
    icd_10_code VARCHAR(10) NOT NULL,
    clinical_notes TEXT,
    record_datetime DATETIME NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (appointment_id) REFERENCES appointments(id),
    FOREIGN KEY (patient_id) REFERENCES patients(id),
    FOREIGN KEY (doctor_id) REFERENCES doctors(id),
    INDEX idx_patient (patient_id),
    INDEX idx_record_date (record_datetime)
);

-- Prescriptions Table
CREATE TABLE prescriptions (
    id INT PRIMARY KEY AUTO_INCREMENT,
    medical_record_id INT NOT NULL,
    medication_name VARCHAR(255) NOT NULL,
    dosage VARCHAR(50) NOT NULL,
    frequency VARCHAR(100) NOT NULL,
    duration VARCHAR(50) NOT NULL,
    special_instructions TEXT,
    FOREIGN KEY (medical_record_id) REFERENCES medical_records(id) ON DELETE CASCADE
);

-- Priority Queue Table (In-Memory or DB)
CREATE TABLE priority_queue (
    id INT PRIMARY KEY AUTO_INCREMENT,
    appointment_id INT NOT NULL,
    doctor_id INT NOT NULL,
    priority_level ENUM('emergency', 'on_time', 'late') NOT NULL,
    check_in_time DATETIME NOT NULL,
    queue_position INT NOT NULL,
    estimated_wait_time INT, -- minutes
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (appointment_id) REFERENCES appointments(id),
    FOREIGN KEY (doctor_id) REFERENCES doctors(id),
    INDEX idx_doctor_priority (doctor_id, priority_level, check_in_time)
);

-- Queue Priority Adjustments Log Table
CREATE TABLE queue_priority_logs (
    id INT PRIMARY KEY AUTO_INCREMENT,
    appointment_id INT NOT NULL,
    old_priority ENUM('emergency', 'on_time', 'late') NOT NULL,
    new_priority ENUM('emergency', 'on_time', 'late') NOT NULL,
    reason TEXT NOT NULL,
    adjusted_by INT NOT NULL, -- receptionist user_id
    adjusted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (appointment_id) REFERENCES appointments(id)
);
```

### Frontend Data Models (JavaScript)

#### Appointment Object
```javascript
{
  id: 123,
  patient_id: 456,
  patient_name: "Nguyễn Văn A",
  doctor_id: 789,
  doctor_name: "Dr. Trần Thị B",
  specialty: "Nội Khoa",
  appointment_datetime: "2024-01-20T10:00:00",
  status: "confirmed", // confirmed, checked_in, in_consultation, completed, cancelled
  priority_level: "on_time", // emergency, on_time, late
  check_in_time: null,
  qr_code_data: "eyJhcHBvaW50bWVudF9pZCI6MTIzLCJwYXRpZW50X2lkIjo0NTZ9",
  reason: "Đau đầu kéo dài"
}
```

#### FullCalendar Event Format
```javascript
{
  id: "appointment-123",
  title: "Nguyễn Văn A - Dr. Trần Thị B",
  start: "2024-01-20T10:00:00",
  end: "2024-01-20T10:30:00",
  color: "#198754", // Green (available), #dc3545 (booked), #ffc107 (partial)
  extendedProps: {
    patient_id: 456,
    doctor_id: 789,
    status: "confirmed",
    priority_level: "on_time"
  },
  editable: true, // Allow drag-drop in RD-04
  display: "block"
}
```

#### Medical Record Object
```javascript
{
  id: 999,
  appointment_id: 123,
  patient_id: 456,
  patient_name: "Nguyễn Văn A",
  doctor_id: 789,
  doctor_name: "Dr. Trần Thị B",
  symptoms: "Đau đầu, chóng mặt, buồn nôn",
  diagnosis: "Migraine cấp tính",
  icd_10_code: "G43.1",
  clinical_notes: "Bệnh nhân có tiền sử migraine 5 năm. Khuyến nghị nghỉ ngơi, tránh stress.",
  record_datetime: "2024-01-20T10:30:00",
  prescriptions: [
    {
      id: 1,
      medication_name: "Paracetamol",
      dosage: "500mg",
      frequency: "2 lần/ngày",
      duration: "7 ngày",
      special_instructions: "Uống sau bữa ăn"
    },
    {
      id: 2,
      medication_name: "Ibuprofen",
      dosage: "400mg",
      frequency: "3 lần/ngày",
      duration: "5 ngày",
      special_instructions: "Uống khi đau"
    }
  ]
}
```

#### Priority Queue Item
```javascript
{
  id: 1,
  appointment_id: 123,
  patient_id: 456,
  patient_name: "Nguyễn Văn A",
  patient_age: 35,
  patient_gender: "M",
  patient_avatar: "https://example.com/avatar.jpg",
  doctor_id: 789,
  doctor_name: "Dr. Trần Thị B",
  priority_level: "emergency", // emergency, on_time, late
  check_in_time: "2024-01-20T09:45:00",
  wait_time_minutes: 25, // Current wait time
  estimated_wait_time: 15, // Based on queue position
  queue_position: 1
}
```

#### Chart.js Analytics Data
```javascript
{
  labels: ["08:00", "09:00", "10:00", "11:00", "12:00", "13:00", "14:00", "15:00", "16:00"],
  datasets: [
    {
      label: "Số Lượng Bệnh Nhân",
      data: [5, 12, 18, 15, 8, 10, 14, 11, 6],
      backgroundColor: function(context) {
        const value = context.dataset.data[context.dataIndex];
        return value > 15 ? "#ffc107" : "#0d6efd"; // Amber if peak hour, Blue otherwise
      },
      borderColor: "#0d6efd",
      borderWidth: 1
    }
  ],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: { display: true },
      tooltip: {
        callbacks: {
          label: function(context) {
            return `Bệnh nhân: ${context.parsed.y}`;
          }
        }
      }
    },
    scales: {
      y: {
        beginAtZero: true,
        title: { display: true, text: "Số Lượng" }
      },
      x: {
        title: { display: true, text: "Khung Giờ" }
      }
    }
  }
}
```

### API Endpoints (RESTful)

#### Appointment APIs
- `GET /api/appointments?patient_id=:id` - Lấy danh sách appointments của bệnh nhân
- `GET /api/appointments/:id` - Lấy chi tiết appointment
- `POST /api/appointments` - Tạo appointment mới (apply SELECT FOR UPDATE lock)
- `PUT /api/appointments/:id` - Cập nhật appointment (reschedule)
- `DELETE /api/appointments/:id` - Hủy appointment
- `POST /api/appointments/:id/check-in` - Check-in appointment (QR code validation)

#### Doctor & Slot APIs
- `GET /api/doctors?specialty=:specialty&name=:name` - Tìm kiếm bác sĩ
- `GET /api/doctors/:id/slots?start_date=:date&end_date=:date` - Lấy slots của bác sĩ
- `GET /api/slots/availability?doctor_id=:id&datetime=:datetime` - Check slot availability

#### Medical Record APIs
- `GET /api/medical-records?patient_id=:id` - Lấy lịch sử bệnh án
- `GET /api/medical-records/:id` - Lấy chi tiết bệnh án
- `POST /api/medical-records` - Tạo bệnh án mới (sau khi finalize)
- `GET /api/medical-records/:id/pdf` - Export bệnh án sang PDF

#### Queue APIs
- `GET /api/queue?doctor_id=:id` - Lấy priority queue của bác sĩ
- `POST /api/queue/:appointment_id/call` - Gọi bệnh nhân vào phòng khám
- `PUT /api/queue/:appointment_id/priority` - Điều chỉnh priority level
- `DELETE /api/queue/:appointment_id` - Remove khỏi queue (sau khi complete)

#### Analytics APIs
- `GET /api/analytics/patient-density?start_date=:date&end_date=:date&view=:view` - Lấy dữ liệu mật độ bệnh nhân
- `GET /api/analytics/metrics?date=:date` - Lấy metrics (total appointments, avg wait time, etc.)
- `GET /api/analytics/queue-model?doctor_id=:id&date=:date` - Lấy M/M/1 queue metrics

#### QR Code APIs
- `POST /api/qr/generate` - Generate QR code cho appointment
- `POST /api/qr/validate` - Validate QR code khi scan

### WebSocket Events (Real-time Updates)

#### Queue Updates
```javascript
// Server → Client
{
  event: "queue_updated",
  data: {
    doctor_id: 789,
    queue: [/* array of queue items */],
    timestamp: "2024-01-20T10:00:00"
  }
}

// Server → Client (Patient called)
{
  event: "patient_called",
  data: {
    appointment_id: 123,
    patient_name: "Nguyễn Văn A",
    room_number: "P101"
  }
}

// Server → Client (Appointment status changed)
{
  event: "appointment_status_changed",
  data: {
    appointment_id: 123,
    old_status: "checked_in",
    new_status: "in_consultation"
  }
}
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*


### Applicability of Property-Based Testing

**Assessment**: This system is primarily a UI/UX web application with Bootstrap, FullCalendar, and Chart.js. Most requirements concern UI rendering, user interactions, external services (QR scanning, database, WebSocket), and infrastructure.

**PBT is NOT applicable for Requirements 1-11, 13-15** because they involve:
- UI rendering and layout (use snapshot tests, visual regression tests)
- User interactions (use example-based integration tests with Cypress/Playwright)
- External service integrations (use integration tests with 1-3 examples)
- Database operations like SELECT FOR UPDATE (use integration tests)
- Performance metrics (use load testing tools)
- Accessibility (use axe-core or manual testing with assistive technologies)

**PBT IS applicable ONLY for Requirement 12** (Appointment Parser & Formatter) because it involves pure functions with clear round-trip properties suitable for property-based testing.

### Property 1: Appointment JSON Parsing Produces Valid Objects

*For any* valid JSON appointment data string, the Appointment_Parser SHALL successfully parse it and produce a JavaScript object containing all required fields (id, patient_id, doctor_id, appointment_datetime, status).

**Validates: Requirements 12.1**

### Property 2: Invalid Appointment Data Produces Descriptive Errors

*For any* invalid JSON appointment data (missing required fields, incorrect types, malformed JSON), the Appointment_Parser SHALL return descriptive validation errors that identify the specific problem.

**Validates: Requirements 12.2**

### Property 3: Appointment Formatter Produces Valid FullCalendar Events

*For any* valid appointment object, the Appointment_Formatter SHALL produce a FullCalendar event object with required properties (id, title, start, end) and extended properties (patient_id, doctor_id, status, priority_level).

**Validates: Requirements 12.3**

### Property 4: Appointment Data Round-Trip Preserves Equivalence

*For any* valid appointment object, the sequence (parse JSON → format to FullCalendar → extract back to appointment object) SHALL produce an equivalent appointment object with identical semantic data.

**Validates: Requirements 12.4**

## Error Handling

### Frontend Error Handling

#### Network Errors
- **Connection Timeout**: Display Alert với message "Không thể kết nối đến máy chủ. Vui lòng kiểm tra kết nối mạng."
- **API Error (4xx, 5xx)**: Display Alert với error message từ server hoặc generic message
- **Retry Mechanism**: Cho phép user tap "Thử Lại" button để retry request

#### Validation Errors
- **Form Validation**: Bootstrap native validation với `was-validated` class
- **Invalid Fields**: Highlight với border-danger (#dc3545) và feedback message dưới field
- **Required Fields**: Hiển thị asterisk (*) màu đỏ và message "Trường này bắt buộc"

#### Business Logic Errors
- **Slot Already Booked**: Alert "Khung giờ này đã được đặt bởi người khác. Vui lòng chọn khung giờ khác."
- **QR Code Invalid**: Alert "Mã QR không hợp lệ hoặc đã hết hạn."
- **Queue Empty**: Empty state với icon và text "Hiện tại không có bệnh nhân trong hàng đợi"

#### UI State Errors
- **Loading State**: Display spinner overlay với text "Đang tải..."
- **Empty State**: Card với icon và message (e.g., "Chưa có lịch sử khám bệnh")
- **404 Not Found**: Redirect về home với Alert "Không tìm thấy trang"

### Backend Error Handling

#### Database Errors
- **Lock Timeout (SELECT FOR UPDATE)**: Return 409 Conflict với message "Khung giờ đang được xử lý bởi người khác"
- **Duplicate Entry**: Return 400 Bad Request với message "Lịch hẹn này đã tồn tại"
- **Foreign Key Violation**: Return 400 Bad Request với message "Dữ liệu tham chiếu không tồn tại"

#### Authentication/Authorization Errors
- **401 Unauthorized**: Redirect to login page với message "Phiên làm việc đã hết hạn"
- **403 Forbidden**: Return error "Bạn không có quyền truy cập tài nguyên này"
- **Session Timeout**: Auto redirect to login after 30 minutes inactivity

#### Validation Errors
- **Missing Required Fields**: Return 400 với JSON `{ "error": "Field X is required" }`
- **Invalid Format**: Return 400 với JSON `{ "error": "Invalid datetime format" }`
- **Out of Range**: Return 400 với JSON `{ "error": "Appointment date must be in future" }`

#### Queue Management Errors
- **Priority Adjustment Failed**: Return 500 với message "Không thể điều chỉnh ưu tiên"
- **Patient Already Called**: Return 409 với message "Bệnh nhân đã được gọi vào phòng khám"

### Error Logging

#### Frontend Logging
- Log errors to browser console (development mode)
- Send error reports to backend error tracking service (production)
- Include: Error message, stack trace, user agent, timestamp, user_id

#### Backend Logging
- Log all errors with severity levels: ERROR, WARNING, INFO
- Include: Timestamp, request_id, user_id, endpoint, error message, stack trace
- Store logs in centralized logging system (e.g., ELK stack)
- Alert on critical errors (e.g., database connection failure)

## Testing Strategy

### Unit Testing

**Target**: Pure functions và business logic components

**Test Cases**:
1. **Appointment Parser (Requirement 12)**
   - Example: Parse valid JSON with all fields → Verify object structure
   - Example: Parse JSON missing required field → Verify error message
   - Example: Parse JSON with invalid datetime format → Verify error
   
2. **Appointment Formatter (Requirement 12)**
   - Example: Format appointment object → Verify FullCalendar event structure
   - Example: Format with missing patient_name → Verify default title
   
3. **Priority Level Calculator**
   - Example: Appointment within 15 min of scheduled time → priority = "on_time"
   - Example: Appointment > 15 min late → priority = "late"
   - Example: Emergency flag = true → priority = "emergency"

4. **Wait Time Calculator**
   - Example: Check-in at 10:00, current time 10:25 → wait_time = 25 minutes
   - Example: Queue position = 3, avg_consultation = 15 min → estimated_wait = 30 min

5. **M/M/1 Queue Metrics Calculator**
   - Example: λ = 5, μ = 6 → ρ = 0.833, L = 5, W = 12 min
   - Example: λ = 8, μ = 8 → ρ = 1.0 (unstable, should alert)

### Property-Based Testing

**Library**: fast-check (for JavaScript/TypeScript)

**Configuration**: Minimum 100 iterations per property test

**Property Tests** (for Requirement 12 only):

1. **Property 1: Appointment JSON Parsing**
   ```javascript
   // Feature: he-thong-quan-ly-phong-kham, Property 1: Appointment JSON Parsing Produces Valid Objects
   fc.assert(
     fc.property(appointmentJsonArbitrary(), (jsonString) => {
       const result = AppointmentParser.parse(jsonString);
       expect(result).toHaveProperty('id');
       expect(result).toHaveProperty('patient_id');
       expect(result).toHaveProperty('doctor_id');
       expect(result).toHaveProperty('appointment_datetime');
       expect(result).toHaveProperty('status');
     }),
     { numRuns: 100 }
   );
   ```

2. **Property 2: Invalid Data Produces Errors**
   ```javascript
   // Feature: he-thong-quan-ly-phong-kham, Property 2: Invalid Appointment Data Produces Descriptive Errors
   fc.assert(
     fc.property(invalidAppointmentJsonArbitrary(), (jsonString) => {
       const result = AppointmentParser.parse(jsonString);
       expect(result.error).toBeDefined();
       expect(result.error).toMatch(/required|invalid|missing/i);
     }),
     { numRuns: 100 }
   );
   ```

3. **Property 3: Formatter Produces Valid Events**
   ```javascript
   // Feature: he-thong-quan-ly-phong-kham, Property 3: Appointment Formatter Produces Valid FullCalendar Events
   fc.assert(
     fc.property(appointmentObjectArbitrary(), (appointment) => {
       const event = AppointmentFormatter.toFullCalendarEvent(appointment);
       expect(event).toHaveProperty('id');
       expect(event).toHaveProperty('title');
       expect(event).toHaveProperty('start');
       expect(event).toHaveProperty('end');
       expect(event.extendedProps).toHaveProperty('patient_id');
       expect(event.extendedProps).toHaveProperty('doctor_id');
     }),
     { numRuns: 100 }
   );
   ```

4. **Property 4: Round-Trip Equivalence**
   ```javascript
   // Feature: he-thong-quan-ly-phong-kham, Property 4: Appointment Data Round-Trip Preserves Equivalence
   fc.assert(
     fc.property(appointmentObjectArbitrary(), (originalAppointment) => {
       const json = AppointmentParser.stringify(originalAppointment);
       const parsed = AppointmentParser.parse(json);
       const formatted = AppointmentFormatter.toFullCalendarEvent(parsed);
       const backToAppointment = AppointmentFormatter.fromFullCalendarEvent(formatted);
       
       expect(backToAppointment.id).toBe(originalAppointment.id);
       expect(backToAppointment.patient_id).toBe(originalAppointment.patient_id);
       expect(backToAppointment.doctor_id).toBe(originalAppointment.doctor_id);
       expect(new Date(backToAppointment.appointment_datetime)).toEqual(
         new Date(originalAppointment.appointment_datetime)
       );
     }),
     { numRuns: 100 }
   );
   ```

### Integration Testing

**Target**: UI components, API endpoints, database operations, external services

**Framework**: Cypress hoặc Playwright (E2E), Jest + Supertest (API)

**Test Scenarios**:

1. **Patient Portal - Appointment Booking Flow (PP-01, PP-02, PP-04)**
   - Navigate to appointment booking → Select specialty → Select doctor → Choose slot → Confirm → Verify QR code displayed
   - Attempt to book already booked slot → Verify error message
   - Test on mobile viewport (375x667) and tablet (768x1024)

2. **Receptionist Dashboard - QR Check-In (RD-01, RD-02)**
   - Scan valid QR code → Verify patient info displayed → Confirm check-in → Verify patient added to queue
   - Scan invalid QR code → Verify error message
   - Scan expired QR code → Verify appropriate error

3. **Doctor Workspace - Diagnosis & Prescription (DW-01, DW-02, DW-03)**
   - Select patient from queue → Enter diagnosis → Add medications → Preview → Finalize → Verify medical record saved
   - Verify patient removed from queue after finalize
   - Load medical history → Verify past records displayed correctly

4. **FullCalendar Drag-Drop (RD-04)**
   - Drag appointment to new slot → Verify API called with new datetime → Verify calendar updated
   - Drag to already booked slot → Verify event reverts and error shown

5. **Real-time Queue Updates (RD-02, DW-01)**
   - Open receptionist dashboard and doctor workspace → Check-in patient → Verify both dashboards update automatically
   - Call patient from doctor workspace → Verify receptionist dashboard shows updated status

6. **Analytics Dashboard (RD-03)**
   - Load dashboard → Verify metrics and chart rendered → Change date range → Verify data updated
   - Select day/week/month view → Verify chart adapts

7. **Database Lock Mechanism**
   - Simulate 2 concurrent requests to book same slot → Verify only 1 succeeds, other gets 409 Conflict
   - Verify SELECT FOR UPDATE locks row correctly

### Accessibility Testing

**Tools**: axe-core (automated), Manual testing with NVDA/JAWS (screen readers)

**Automated Tests (Cypress + axe-core)**:
```javascript
describe('Accessibility Tests', () => {
  it('PP-01: Appointment Booking Wizard should have no violations', () => {
    cy.visit('/patient/appointments/new');
    cy.injectAxe();
    cy.checkA11y();
  });
  
  it('RD-02: Priority Queue should announce queue updates', () => {
    cy.visit('/receptionist/queue');
    cy.injectAxe();
    cy.checkA11y();
  });
});
```

**Manual Test Cases**:
1. Navigate all screens using only keyboard (Tab, Enter, Escape)
2. Verify focus indicators visible (Bootstrap default blue outline)
3. Test with screen reader (NVDA):
   - Verify ARIA labels on icon-only buttons
   - Verify queue position announced
   - Verify form errors announced
4. Verify color is not the only means of conveying information (use icons + text)
5. Verify minimum contrast ratio 4.5:1 (use Lighthouse or WAVE)

### Performance Testing

**Tools**: Lighthouse, WebPageTest, Apache JMeter

**Test Scenarios**:

1. **Page Load Performance**
   - Target: First Contentful Paint < 1.5s, Largest Contentful Paint < 2.5s
   - Test on 3G network simulation
   - Verify lazy loading works (FullCalendar loads only visible date range)

2. **Concurrent User Load**
   - Simulate 100 concurrent users booking appointments
   - Verify response time < 2 seconds
   - Verify database lock mechanism handles race conditions

3. **Chart Rendering**
   - Test Chart.js with 1000 data points
   - Verify render time < 1 second

4. **Real-time Update Performance**
   - Simulate 50 WebSocket connections (receptionists + doctors)
   - Verify queue updates broadcast within 500ms

### Test Data Management

**Test Fixtures**:
- Mock patients: 100 patients with realistic Vietnamese names
- Mock doctors: 20 doctors across 10 specialties
- Mock appointments: 500 appointments across 30 days
- Mock medical records: 300 records with prescriptions

**Database Seeding**:
```javascript
// seeds/test-data.js
module.exports = {
  patients: [
    { id: 1, name: "Nguyễn Văn A", dob: "1989-05-15", gender: "M", phone: "0901234567" },
    { id: 2, name: "Trần Thị B", dob: "1995-08-20", gender: "F", phone: "0912345678" },
    // ... 98 more
  ],
  doctors: [
    { id: 1, name: "Dr. Lê Văn C", specialty: "Nội Khoa", rating: 4.5 },
    { id: 2, name: "Dr. Phạm Thị D", specialty: "Nhi Khoa", rating: 4.8 },
    // ... 18 more
  ],
  // ...
};
```

### CI/CD Pipeline Testing

**Stages**:
1. **Lint & Format**: ESLint, Prettier
2. **Unit Tests**: Jest (all unit tests must pass)
3. **Property Tests**: fast-check (100 iterations each, all must pass)
4. **Integration Tests**: Cypress (E2E smoke tests on staging environment)
5. **Accessibility Tests**: axe-core (no violations allowed)
6. **Performance Tests**: Lighthouse CI (scores > 90 for Performance, Accessibility, Best Practices)
7. **Security Scan**: npm audit, OWASP ZAP

**Coverage Requirements**:
- Unit test coverage: > 80% for business logic
- Property test coverage: 100% for parser/formatter functions
- Integration test coverage: All critical user flows (booking, check-in, diagnosis)

### Regression Testing

**When to Run**:
- Before every production deployment
- After every major feature addition
- Weekly scheduled regression suite

**Test Suite**:
- All critical path tests (booking, check-in, diagnosis, queue management)
- Visual regression tests (Percy or BackstopJS) for UI components
- API contract tests (Pact) to ensure backend compatibility

## Deployment Considerations

### Browser Compatibility

**Supported Browsers**:
- Chrome/Edge (Chromium) 90+
- Firefox 88+
- Safari 14+
- Mobile Safari (iOS 14+)
- Chrome Mobile (Android 8+)

**Polyfills**:
- ES6+ features: Use Babel with @babel/preset-env
- CSS Grid: Supported natively in all target browsers
- WebSocket: Supported natively, fallback to polling if unavailable

### Performance Optimizations

**Frontend**:
- **Code Splitting**: Use dynamic imports for FullCalendar and Chart.js
- **Lazy Loading**: Load images and charts only when in viewport
- **Minification**: Minify CSS and JS (Webpack/Vite)
- **Caching**: Set cache-control headers for static assets (7 days)
- **CDN**: Serve Bootstrap, FullCalendar, Chart.js from CDN

**Backend**:
- **Database Indexing**: Index frequently queried columns (appointment_datetime, patient_id, doctor_id, status)
- **Query Optimization**: Use SELECT FOR UPDATE only when necessary, release locks quickly
- **Caching**: Cache doctor lists, specialty lists in Redis (TTL: 1 hour)
- **Connection Pooling**: Limit database connections to prevent exhaustion

### Security Considerations

**Frontend Security**:
- **XSS Prevention**: Sanitize all user input before rendering (use DOMPurify)
- **CSRF Protection**: Include CSRF tokens in all state-changing requests
- **Content Security Policy**: Set CSP headers to prevent inline scripts

**Backend Security**:
- **SQL Injection Prevention**: Use parameterized queries (prepared statements)
- **Authentication**: Use JWT tokens with 30-minute expiration, refresh tokens for extended sessions
- **Authorization**: Role-based access control (RBAC) - patients, receptionists, doctors, admins
- **Encryption**: AES-256 for medical records at rest, HTTPS (TLS 1.2+) for data in transit
- **Rate Limiting**: Limit API requests to 100 per minute per user

### Monitoring and Alerting

**Metrics to Monitor**:
- **Frontend**: Page load time, JavaScript errors, API response times
- **Backend**: API endpoint latency, database query time, error rates, WebSocket connections
- **Business Metrics**: Appointments booked per hour, average wait time, queue length

**Alerting Rules**:
- Alert if API response time > 3 seconds (95th percentile)
- Alert if database connection pool > 80% utilized
- Alert if WebSocket connection failures > 10% of attempts
- Alert if error rate > 1% of total requests

**Tools**:
- **Application Monitoring**: New Relic, Datadog, or AWS CloudWatch
- **Log Aggregation**: ELK Stack (Elasticsearch, Logstash, Kibana)
- **Uptime Monitoring**: Pingdom, UptimeRobot

---

## Implementation Notes

### Bootstrap 5 Customization

**Custom SCSS Variables**:
```scss
// Override Bootstrap defaults
$primary: #0d6efd;
$success: #198754;
$warning: #ffc107;
$danger: #dc3545;

$font-size-base: 1rem; // 16px
$line-height-base: 1.5;

$spacer: 1rem; // 16px base spacer
$spacers: (
  0: 0,
  1: $spacer * 0.25, // 4px
  2: $spacer * 0.5,  // 8px
  3: $spacer,        // 16px
  4: $spacer * 1.5,  // 24px
  5: $spacer * 3,    // 48px
);

$grid-breakpoints: (
  xs: 0,
  sm: 576px,
  md: 768px,
  lg: 992px,
  xl: 1200px,
  xxl: 1400px
);

@import "~bootstrap/scss/bootstrap";
```

### FullCalendar Configuration

**Initialization**:
```javascript
import { Calendar } from '@fullcalendar/core';
import dayGridPlugin from '@fullcalendar/daygrid';
import timeGridPlugin from '@fullcalendar/timegrid';
import interactionPlugin from '@fullcalendar/interaction';

const calendar = new Calendar(calendarEl, {
  plugins: [dayGridPlugin, timeGridPlugin, interactionPlugin],
  initialView: 'timeGridWeek',
  locale: 'vi',
  headerToolbar: {
    left: 'prev,next today',
    center: 'title',
    right: 'dayGridMonth,timeGridWeek,timeGridDay'
  },
  slotMinTime: '08:00:00',
  slotMaxTime: '18:00:00',
  slotDuration: '00:30:00',
  editable: true, // Enable drag-drop for RD-04
  droppable: true,
  events: '/api/appointments/events', // AJAX endpoint
  eventClick: function(info) {
    // Open detail modal
    showAppointmentDetail(info.event.id);
  },
  eventDrop: function(info) {
    // Handle drag-drop reschedule
    rescheduleAppointment(info.event.id, info.event.start);
  }
});

calendar.render();
```

### Chart.js Configuration

**Bar Chart for Patient Density**:
```javascript
import Chart from 'chart.js/auto';

const ctx = document.getElementById('densityChart').getContext('2d');
const densityChart = new Chart(ctx, {
  type: 'bar',
  data: {
    labels: ['08:00', '09:00', '10:00', '11:00', '12:00', '13:00', '14:00', '15:00', '16:00'],
    datasets: [{
      label: 'Số Lượng Bệnh Nhân',
      data: [5, 12, 18, 15, 8, 10, 14, 11, 6],
      backgroundColor: function(context) {
        const value = context.dataset.data[context.dataIndex];
        const threshold = 15; // Peak hour threshold
        return value > threshold ? '#ffc107' : '#0d6efd';
      },
      borderColor: '#0d6efd',
      borderWidth: 1
    }]
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: { display: true, position: 'top' },
      tooltip: {
        callbacks: {
          label: function(context) {
            return `Bệnh nhân: ${context.parsed.y}`;
          }
        }
      }
    },
    scales: {
      y: {
        beginAtZero: true,
        ticks: { precision: 0 },
        title: { display: true, text: 'Số Lượng' }
      },
      x: {
        title: { display: true, text: 'Khung Giờ' }
      }
    }
  }
});
```

### QR Code Generation

**Using qrcode.js**:
```javascript
import QRCode from 'qrcode';

async function generateAppointmentQR(appointmentData) {
  const qrData = JSON.stringify({
    appointment_id: appointmentData.id,
    patient_id: appointmentData.patient_id,
    doctor_id: appointmentData.doctor_id,
    datetime: appointmentData.appointment_datetime
  });
  
  const canvas = document.getElementById('qr-canvas');
  await QRCode.toCanvas(canvas, qrData, {
    width: 300,
    margin: 2,
    color: {
      dark: '#000000',
      light: '#FFFFFF'
    },
    errorCorrectionLevel: 'M'
  });
  
  return canvas.toDataURL('image/png');
}
```

### WebSocket Real-Time Updates

**Client-Side Connection**:
```javascript
const socket = new WebSocket('wss://example.com/ws/queue');

socket.onopen = function() {
  console.log('WebSocket connected');
  // Subscribe to doctor's queue
  socket.send(JSON.stringify({
    action: 'subscribe',
    channel: `queue_${doctorId}`
  }));
};

socket.onmessage = function(event) {
  const data = JSON.parse(event.data);
  
  if (data.event === 'queue_updated') {
    updateQueueUI(data.data.queue);
  }
  
  if (data.event === 'patient_called') {
    showNotification(`${data.data.patient_name} được gọi vào phòng ${data.data.room_number}`);
  }
};

socket.onerror = function(error) {
  console.error('WebSocket error:', error);
  // Fallback to polling
  startPolling();
};
```

### Slot Lock Implementation (Backend)

**Using SELECT FOR UPDATE**:
```javascript
// Node.js + MySQL example
async function bookAppointment(patientId, doctorId, datetime) {
  const connection = await pool.getConnection();
  
  try {
    await connection.beginTransaction();
    
    // Lock the slot
    const [slots] = await connection.query(
      `SELECT * FROM doctor_slots 
       WHERE doctor_id = ? AND slot_datetime = ? AND is_available = 1 
       FOR UPDATE`,
      [doctorId, datetime]
    );
    
    if (slots.length === 0) {
      throw new Error('Slot không khả dụng hoặc đã được đặt');
    }
    
    // Create appointment
    const [result] = await connection.query(
      `INSERT INTO appointments (patient_id, doctor_id, appointment_datetime, status) 
       VALUES (?, ?, ?, 'confirmed')`,
      [patientId, doctorId, datetime]
    );
    
    // Mark slot as unavailable
    await connection.query(
      `UPDATE doctor_slots SET is_available = 0 WHERE id = ?`,
      [slots[0].id]
    );
    
    await connection.commit();
    
    return { appointment_id: result.insertId, success: true };
    
  } catch (error) {
    await connection.rollback();
    throw error;
  } finally {
    connection.release();
  }
}
```

---

## Appendix

### Glossary Mapping to Components

| Thuật Ngữ | Component/Library | Màn Hình Liên Quan |
|-----------|-------------------|-------------------|
| Patient_Portal | HTML + Bootstrap 5 | PP-01, PP-02, PP-03, PP-04 |
| Receptionist_Dashboard | HTML + Bootstrap 5 | RD-01, RD-02, RD-03, RD-04 |
| Doctor_Workspace | HTML + Bootstrap 5 | DW-01, DW-02, DW-03 |
| Appointment_Slot | FullCalendar Event | PP-02, RD-04 |
| Priority_Queue | JavaScript Array + WebSocket | RD-02, DW-01 |
| Medical_Record | JavaScript Object + API | PP-03, DW-02, DW-03 |
| QR_Check_In_Code | qrcode.js / jsQR | PP-04, RD-01 |
| Slot_Lock | SELECT FOR UPDATE (MySQL/PostgreSQL) | Backend API |
| FullCalendar | @fullcalendar/core v6+ | PP-02, RD-04 |
| Chart | Chart.js v4+ | RD-03 |
| Bootstrap_Component | Bootstrap 5.3+ | All screens |

### Third-Party Library Versions

| Library | Version | Purpose | Installation |
|---------|---------|---------|-------------|
| Bootstrap | 5.3.x | UI Framework | `npm install bootstrap` or CDN |
| FullCalendar | 6.x | Interactive Calendar | `npm install @fullcalendar/core @fullcalendar/daygrid @fullcalendar/timegrid @fullcalendar/interaction` |
| Chart.js | 4.x | Analytics Charts | `npm install chart.js` |
| qrcode.js | 1.x | QR Code Generation | `npm install qrcode` |
| jsQR | 1.x | QR Code Scanning | `npm install jsqr` |
| fast-check | 3.x | Property-Based Testing | `npm install --save-dev fast-check` |
| Cypress | 13.x | E2E Testing | `npm install --save-dev cypress` |
| axe-core | 4.x | Accessibility Testing | `npm install --save-dev axe-core cypress-axe` |

### Color Palette Quick Reference

```css
:root {
  /* Bootstrap 5 Colors */
  --bs-primary: #0d6efd;
  --bs-success: #198754;
  --bs-warning: #ffc107;
  --bs-danger: #dc3545;
  --bs-secondary: #6c757d;
  --bs-light: #f8f9fa;
  --bs-dark: #212529;
  
  /* Custom Medical Theme */
  --medical-primary: var(--bs-primary);
  --medical-available: var(--bs-success);
  --medical-warning: var(--bs-warning);
  --medical-urgent: var(--bs-danger);
  --medical-neutral: var(--bs-secondary);
  
  /* Priority Colors */
  --priority-emergency: var(--bs-danger);
  --priority-ontime: var(--bs-success);
  --priority-late: var(--bs-warning);
}
```

### Responsive Breakpoint Quick Reference

```css
/* Mobile First Approach */

/* Extra small devices (portrait phones, less than 576px) */
/* No media query needed - this is default */

/* Small devices (landscape phones, 576px and up) */
@media (min-width: 576px) { ... }

/* Medium devices (tablets, 768px and up) */
@media (min-width: 768px) { ... }

/* Large devices (desktops, 992px and up) */
@media (min-width: 992px) { ... }

/* Extra large devices (large desktops, 1200px and up) */
@media (min-width: 1200px) { ... }

/* Extra extra large devices (larger desktops, 1400px and up) */
@media (min-width: 1400px) { ... }
```

### API Response Format Standards

**Success Response**:
```json
{
  "success": true,
  "data": { /* response data */ },
  "message": "Operation successful"
}
```

**Error Response**:
```json
{
  "success": false,
  "error": {
    "code": "SLOT_UNAVAILABLE",
    "message": "Khung giờ này đã được đặt",
    "details": {
      "slot_datetime": "2024-01-20T10:00:00",
      "doctor_id": 789
    }
  }
}
```

**Validation Error Response**:
```json
{
  "success": false,
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Dữ liệu không hợp lệ",
    "fields": {
      "phone": "Số điện thoại không đúng định dạng",
      "appointment_datetime": "Thời gian hẹn phải trong tương lai"
    }
  }
}
```

---

## Summary

This design document provides a comprehensive technical specification for the Medical Appointment and Electronic Medical Record Management System. The system leverages modern web technologies (HTML5, CSS3, JavaScript ES6+) and proven UI frameworks (Bootstrap 5, FullCalendar, Chart.js) to deliver a responsive, accessible, and user-friendly experience across three distinct subsystems: Patient Portal (mobile-first), Receptionist Dashboard (desktop), and Doctor Workspace (desktop).

**Key Design Highlights**:
- **Responsive UI**: Mobile-first design for patients, desktop-optimized for staff and doctors
- **Real-Time Updates**: WebSocket integration for live queue management
- **Robust Concurrency**: SELECT FOR UPDATE database locks prevent double-booking
- **Accessibility**: WCAG AA compliant with keyboard navigation and screen reader support
- **Testing Strategy**: Property-based tests for parser logic, integration tests for UI/API, accessibility tests with axe-core
- **Security**: HTTPS, RBAC, AES-256 encryption, session management
- **Performance**: Lazy loading, code splitting, CDN usage, database indexing

The system is ready for implementation following this design specification.
