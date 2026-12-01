# Requirements Document

## Introduction

Hệ thống quản lý đặt lịch khám bệnh và bệnh án điện tử tích hợp điều phối tải phòng khám là một hệ thống web responsive với 3 phân hệ chính: Portal cho Bệnh nhân (mobile-first), Dashboard cho Lễ tân/Quản trị (desktop), và Workspace cho Bác sĩ (desktop). Hệ thống sử dụng HTML5, CSS3, JavaScript (ES6+), Bootstrap 5, FullCalendar JS, và Chart.js để tối ưu hóa quy trình đặt lịch, quản lý hàng đợi theo Priority Queue, và quản lý bệnh án điện tử.

## Glossary

- **Patient_Portal**: Phân hệ giao diện dành cho bệnh nhân, tối ưu cho thiết bị di động
- **Receptionist_Dashboard**: Phân hệ giao diện dành cho nhân viên lễ tân và quản trị, tối ưu cho màn hình desktop
- **Doctor_Workspace**: Phân hệ giao diện dành cho bác sĩ, tối ưu cho màn hình desktop
- **Appointment_Slot**: Khung giờ khám bệnh cụ thể của bác sĩ
- **Priority_Queue**: Hệ thống hàng đợi ưu tiên với thứ tự: Cấp cứu/Ưu tiên > Đúng hẹn > Trễ giờ
- **Medical_Record**: Bệnh án điện tử của bệnh nhân
- **QR_Check_In_Code**: Mã QR được tạo khi đặt lịch thành công, dùng để check-in tại quầy
- **Slot_Lock**: Cơ chế khóa slot khám bệnh để tránh đặt trùng (select_for_update)
- **FullCalendar**: Thư viện JavaScript để hiển thị và tương tác với lịch đặt khám
- **Chart**: Thư viện Chart.js để hiển thị biểu đồ phân tích tải phòng khám
- **Bootstrap_Component**: Các thành phần UI từ Bootstrap 5 (Card, Modal, Button, Badge, Grid)

## Requirements

### Requirement 1: Patient Portal - Appointment Booking

**User Story:** Là một bệnh nhân, tôi muốn đặt lịch khám bệnh qua điện thoại di động một cách dễ dàng, để tôi không phải gọi điện hoặc đến trực tiếp phòng khám.

#### Acceptance Criteria

1. THE Patient_Portal SHALL display a mobile-first responsive interface optimized for touch interactions
2. THE Patient_Portal SHALL use Bootstrap 5 Grid System with breakpoints for mobile, tablet, and desktop
3. WHEN a patient accesses the appointment booking flow, THE Patient_Portal SHALL present a 3-step wizard interface
4. THE Patient_Portal SHALL integrate FullCalendar to display available Appointment_Slots
5. WHEN a patient selects an Appointment_Slot, THE System SHALL apply Slot_Lock using database select_for_update to prevent double booking
6. WHEN an appointment is successfully created, THE System SHALL generate a unique QR_Check_In_Code
7. THE QR_Check_In_Code SHALL encode appointment ID, patient ID, doctor ID, and appointment datetime
8. THE Patient_Portal SHALL display the QR_Check_In_Code with instructions to show it at the reception desk

### Requirement 2: Patient Portal - Doctor Search and Slot Selection

**User Story:** Là một bệnh nhân, tôi muốn tìm kiếm bác sĩ theo chuyên khoa và xem lịch rảnh của họ, để tôi chọn được thời gian phù hợp.

#### Acceptance Criteria

1. THE Patient_Portal SHALL provide a search interface with filters for specialty, doctor name, and date range
2. THE Patient_Portal SHALL display search results in Card components showing doctor name, specialty, rating, and availability summary
3. WHEN a patient selects a doctor, THE FullCalendar SHALL display available Appointment_Slots for the next 30 days
4. THE FullCalendar SHALL use color coding to indicate slot status: available (Success Green #198754), booked (Danger Red #dc3545), and partially available (Warning Amber #ffc107)
5. THE FullCalendar SHALL support touch gestures for swipe navigation between weeks and months
6. WHEN a patient taps an available Appointment_Slot, THE System SHALL show a confirmation Modal with appointment details

### Requirement 3: Patient Portal - Personal Medical Record Access

**User Story:** Là một bệnh nhân, tôi muốn tra cứu bệnh án và lịch sử khám bệnh của mình, để theo dõi tình trạng sức khỏe.

#### Acceptance Criteria

1. WHEN a patient logs in, THE Patient_Portal SHALL display a personal dashboard with appointment history and Medical_Record summary
2. THE Patient_Portal SHALL display past appointments in a sortable and filterable list
3. WHEN a patient selects an appointment, THE System SHALL display the complete Medical_Record including diagnosis, prescriptions, and doctor notes
4. THE Medical_Record SHALL display medication lists with dosage, frequency, and duration
5. THE Patient_Portal SHALL provide a download function to export Medical_Record as PDF

### Requirement 4: Receptionist Dashboard - QR Code Check-In

**User Story:** Là một nhân viên lễ tân, tôi muốn quét mã QR của bệnh nhân để check-in nhanh chóng, để giảm thời gian chờ đợi tại quầy.

#### Acceptance Criteria

1. THE Receptionist_Dashboard SHALL display a desktop-optimized interface with sidebar navigation
2. THE Receptionist_Dashboard SHALL provide a QR scanner interface using device camera or webcam
3. WHEN the receptionist scans a QR_Check_In_Code, THE System SHALL decode and validate the appointment information
4. WHEN a valid QR_Check_In_Code is scanned, THE System SHALL update appointment status to checked-in and add patient to Priority_Queue
5. WHEN an invalid or expired QR_Check_In_Code is scanned, THE System SHALL display an error message with reason
6. THE System SHALL determine priority level based on appointment type: emergency equals highest priority, on-time appointment equals medium priority, late appointment equals low priority

### Requirement 5: Receptionist Dashboard - Queue Management

**User Story:** Là một nhân viên lễ tân, tôi muốn quản lý hàng đợi bệnh nhân theo mức độ ưu tiên, để đảm bảo các trường hợp cấp cứu được ưu tiên.

#### Acceptance Criteria

1. THE Receptionist_Dashboard SHALL display a real-time Priority_Queue board showing all checked-in patients
2. THE Priority_Queue SHALL sort patients by priority level, then by check-in time within each priority level
3. THE Receptionist_Dashboard SHALL display patient cards with color-coded Badge components: emergency (Danger Red #dc3545), on-time (Success Green #198754), late (Warning Amber #ffc107)
4. THE Receptionist_Dashboard SHALL allow manual adjustment of patient priority with reason logging
5. WHEN a doctor becomes available, THE System SHALL automatically assign the next patient from Priority_Queue
6. THE Receptionist_Dashboard SHALL display estimated wait time for each patient based on queue position and average consultation duration

### Requirement 6: Receptionist Dashboard - Load Analytics

**User Story:** Là một quản trị viên phòng khám, tôi muốn xem biểu đồ phân tích mật độ bệnh nhân theo khung giờ, để lên kế hoạch điều phối nguồn lực.

#### Acceptance Criteria

1. THE Receptionist_Dashboard SHALL integrate Chart.js to display load analytics
2. THE Chart SHALL visualize patient density by time slots using bar chart or line chart
3. THE Chart SHALL display daily, weekly, and monthly views with date range selector
4. THE Chart SHALL highlight peak hours with Warning Amber color when patient count exceeds threshold
5. THE Receptionist_Dashboard SHALL display key metrics: total appointments, average wait time, average consultation time, and doctor utilization rate
6. THE System SHALL calculate metrics based on M/M/1 queueing model: arrival rate, service rate, and system utilization

### Requirement 7: Doctor Workspace - Patient Queue Display

**User Story:** Là một bác sĩ, tôi muốn xem danh sách bệnh nhân đang chờ khám theo thời gian thực, để biết số lượng và thứ tự bệnh nhân cần khám.

#### Acceptance Criteria

1. THE Doctor_Workspace SHALL display a desktop-optimized interface with patient queue sidebar
2. THE Doctor_Workspace SHALL show real-time updates when patients are added to or removed from the doctor's queue
3. THE queue display SHALL show patient name, priority Badge, check-in time, and basic information
4. WHEN a doctor selects a patient from queue, THE System SHALL load patient information and Medical_Record history
5. THE Doctor_Workspace SHALL display a call button to notify the patient to enter consultation room
6. WHEN a doctor calls a patient, THE System SHALL update patient status and notify Receptionist_Dashboard

### Requirement 8: Doctor Workspace - Diagnosis and Prescription

**User Story:** Là một bác sĩ, tôi muốn ghi chẩn đoán và kê đơn thuốc điện tử cho bệnh nhân, để hoàn tất bệnh án một cách nhanh chóng và chính xác.

#### Acceptance Criteria

1. THE Doctor_Workspace SHALL provide a diagnosis form with fields for symptoms, diagnosis, ICD-10 code, and clinical notes
2. THE diagnosis form SHALL use Bootstrap 5 Form components with validation
3. THE Doctor_Workspace SHALL provide a prescription form with medication search, dosage, frequency, duration, and special instructions
4. THE prescription form SHALL support adding multiple medications with autocomplete search
5. WHEN a doctor saves diagnosis and prescription, THE System SHALL create or update the patient's Medical_Record
6. THE System SHALL timestamp all Medical_Record entries with doctor ID and consultation datetime
7. THE Doctor_Workspace SHALL provide a preview function to review complete Medical_Record before finalizing
8. WHEN a doctor finalizes the Medical_Record, THE System SHALL mark appointment as completed and remove patient from Priority_Queue

### Requirement 9: UI Design System and Color Palette

**User Story:** Là một người dùng của hệ thống, tôi muốn giao diện có màu sắc và thiết kế chuyên nghiệp ngành y tế, để cảm thấy tin tưởng và dễ sử dụng.

#### Acceptance Criteria

1. THE System SHALL use Bootstrap 5 default color palette as base: Primary Blue #0d6efd, Success Green #198754, Warning Amber #ffc107, Danger Red #dc3545
2. THE System SHALL apply Primary Blue for primary actions, navigation, and headers
3. THE System SHALL apply Success Green for available slots, successful actions, and on-time status
4. THE System SHALL apply Warning Amber for warnings, late status, and attention-required items
5. THE System SHALL apply Danger Red for errors, cancellations, emergency status, and unavailable slots
6. THE System SHALL use Bootstrap 5 Typography scale with base font size 16px and line-height 1.5
7. THE System SHALL ensure minimum contrast ratio 4.5:1 for normal text and 3:1 for large text to meet WCAG AA standards
8. THE System SHALL use consistent spacing scale from Bootstrap 5: 0.25rem, 0.5rem, 1rem, 1.5rem, 3rem

### Requirement 10: Responsive Layout and Navigation

**User Story:** Là một người dùng, tôi muốn hệ thống hoạt động mượt mà trên cả điện thoại và máy tính, để tôi có thể truy cập từ bất kỳ thiết bị nào.

#### Acceptance Criteria

1. THE Patient_Portal SHALL implement mobile-first responsive design with breakpoints: 576px (sm), 768px (md), 992px (lg), 1200px (xl)
2. THE Patient_Portal SHALL use bottom navigation bar for mobile devices with icons and labels
3. THE Patient_Portal SHALL use hamburger menu for secondary navigation on mobile
4. THE Receptionist_Dashboard SHALL use fixed sidebar navigation for desktop with collapsible sections
5. THE Doctor_Workspace SHALL use fixed sidebar navigation for desktop with collapsible sections
6. THE System SHALL use CSS Grid or Bootstrap 5 Grid for layouts with responsive column configurations
7. WHEN viewport width is less than 768px, THE System SHALL stack columns vertically and increase touch target size to minimum 44x44 pixels
8. THE System SHALL disable horizontal scrolling on all screen sizes

### Requirement 11: FullCalendar Integration and Interaction

**User Story:** Là một bệnh nhân hoặc lễ tân, tôi muốn tương tác với lịch đặt khám một cách trực quan, để dễ dàng chọn và quản lý các ca khám.

#### Acceptance Criteria

1. THE System SHALL integrate FullCalendar library version 6 or higher
2. THE FullCalendar SHALL display in month view, week view, and day view with view switcher
3. THE FullCalendar SHALL render Appointment_Slots as events with doctor name, time, and availability status
4. WHEN a user clicks an event, THE FullCalendar SHALL trigger event detail Modal
5. THE FullCalendar SHALL support drag-and-drop for rescheduling appointments in Receptionist_Dashboard
6. WHEN an appointment is dragged to a new slot, THE System SHALL validate slot availability and apply Slot_Lock before updating
7. THE FullCalendar SHALL display loading indicator during data fetch and slot validation
8. THE FullCalendar SHALL update automatically when appointment data changes without full page reload

### Requirement 12: Parser for Appointment Data

**User Story:** Là một developer, tôi muốn parse dữ liệu lịch hẹn từ JSON, để tích hợp với FullCalendar và hiển thị đúng định dạng.

#### Acceptance Criteria

1. WHEN the system receives appointment data in JSON format, THE Appointment_Parser SHALL parse it into JavaScript objects
2. WHEN appointment data contains invalid fields, THE Appointment_Parser SHALL return descriptive validation errors
3. THE Appointment_Formatter SHALL format appointment objects into FullCalendar event format with title, start, end, and custom properties
4. FOR ALL valid appointment objects, parsing then formatting then parsing SHALL produce an equivalent object (round-trip property)

### Requirement 13: Data Security and Privacy

**User Story:** Là một bệnh nhân, tôi muốn thông tin y tế của mình được bảo mật, để đảm bảo quyền riêng tư cá nhân.

#### Acceptance Criteria

1. THE System SHALL encrypt sensitive Medical_Record data at rest using AES-256 encryption
2. THE System SHALL use HTTPS for all client-server communication
3. THE System SHALL implement role-based access control: patients access only their own Medical_Record, doctors access assigned patients, receptionists access appointment data only
4. WHEN a user attempts unauthorized access, THE System SHALL deny access and log the attempt
5. THE System SHALL require authentication for all subsystems using session tokens with 30-minute timeout
6. THE System SHALL mask sensitive information (patient ID, medical details) in logs and error messages

### Requirement 14: Performance and Load Handling

**User Story:** Là một người dùng, tôi muốn hệ thống phản hồi nhanh chóng ngay cả khi nhiều người cùng sử dụng, để không bị gián đoạn trong quá trình đặt lịch hoặc khám bệnh.

#### Acceptance Criteria

1. WHEN a patient requests appointment slots, THE System SHALL respond within 2 seconds for up to 30 days of data
2. WHEN multiple patients attempt to book the same Appointment_Slot simultaneously, THE Slot_Lock mechanism SHALL allow only one successful booking
3. THE System SHALL handle at least 100 concurrent users without performance degradation
4. THE FullCalendar SHALL implement lazy loading to load only visible date range data
5. THE Chart SHALL render within 1 second for up to 1000 data points
6. THE System SHALL use browser caching for static assets with cache-control headers
7. WHEN server response time exceeds 3 seconds, THE System SHALL display a loading indicator to user

### Requirement 15: Accessibility Compliance

**User Story:** Là một người dùng có khuyết tật, tôi muốn sử dụng hệ thống với công nghệ hỗ trợ, để có trải nghiệm tương đương với người dùng khác.

#### Acceptance Criteria

1. THE System SHALL provide alternative text for all informative images and icons
2. THE System SHALL ensure all interactive elements are keyboard accessible with visible focus indicators
3. THE System SHALL use ARIA labels for icon-only buttons and dynamic content regions
4. THE System SHALL maintain minimum contrast ratio 4.5:1 for normal text and 3:1 for large text
5. THE System SHALL use semantic HTML5 elements (nav, main, section, article, header, footer)
6. WHEN screen reader users navigate the Priority_Queue, THE System SHALL announce patient position and priority level
7. THE System SHALL provide skip navigation links to bypass repetitive content
8. THE FullCalendar SHALL be operable via keyboard navigation with arrow keys and Enter key

