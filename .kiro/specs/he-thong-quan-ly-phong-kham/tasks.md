# Implementation Plan: Hệ Thống Quản Lý Đặt Lịch Khám Bệnh và Bệnh Án Điện Tử

## Overview

Hệ thống quản lý đặt lịch khám bệnh và bệnh án điện tử với 3 phân hệ chính: Patient Portal (mobile-first), Receptionist Dashboard (desktop), và Doctor Workspace (desktop). Triển khai sử dụng HTML5, CSS3, JavaScript ES6+, Node.js backend, Bootstrap 5, FullCalendar JS, Chart.js, và WebSocket cho real-time updates.

**Công nghệ stack:**
- Frontend: HTML5, CSS3, JavaScript ES6+, Bootstrap 5
- Backend: Node.js, Express.js
- Database: MySQL với SELECT FOR UPDATE lock mechanism
- Real-time: WebSocket (ws library)
- Third-party: FullCalendar v6+, Chart.js v4+, qrcode.js, jsQR
- Testing: Jest (unit), fast-check (property-based), Cypress (E2E)

## Tasks

- [ ] 1. Setup project structure and core infrastructure
  - [ ] 1.1 Initialize Node.js project and install dependencies
    - Create package.json with all required dependencies: express, mysql2, ws, bcrypt, jsonwebtoken, dotenv
    - Install dev dependencies: jest, fast-check, cypress, eslint, prettier
    - Setup folder structure: /src, /public, /tests, /config
    - _Requirements: 10.1, 10.6, 14.6_

  - [ ] 1.2 Create database schema and seed data
    - Implement SQL schema from design document (patients, doctors, appointments, medical_records, prescriptions, priority_queue, queue_priority_logs tables)
    - Add database indexes for performance (appointment_datetime, patient_id, doctor_id, status)
    - Create seed script with 100 mock patients, 20 doctors, 500 appointments
    - _Requirements: 14.1_

  - [ ] 1.3 Setup Bootstrap 5 custom theme with medical color palette
    - Create custom SCSS file with color overrides (Primary Blue #0d6efd, Success Green #198754, Warning Amber #ffc107, Danger Red #dc3545)
    - Configure typography scale (base 16px, line-height 1.5) and spacing scale (0.25rem to 3rem)
    - Ensure WCAG AA contrast ratios (4.5:1 for normal text, 3:1 for large text)
    - Build responsive breakpoints (576px, 768px, 992px, 1200px)
    - _Requirements: 9.1, 9.2, 9.3, 9.4, 9.5, 9.6, 9.7, 9.8, 10.1_

  - [ ] 1.4 Implement authentication and session management
    - Create user registration/login endpoints with bcrypt password hashing
    - Implement JWT token generation with 30-minute expiration
    - Create authentication middleware for protected routes
    - Implement role-based access control (RBAC) for patient, receptionist, doctor roles
    - Setup session timeout mechanism
    - _Requirements: 13.3, 13.4, 13.5_

- [ ] 2. Checkpoint - Verify infrastructure setup
  - Ensure database schema created successfully
  - Ensure authentication endpoints work with Postman/curl
  - Ensure Bootstrap theme renders correctly with proper colors and contrast ratios

- [ ] 3. Implement Appointment Parser and Formatter with property-based tests
  - [ ] 3.1 Create AppointmentParser module for JSON parsing
    - Implement parse() function to convert JSON appointment data to JavaScript objects
    - Validate required fields (id, patient_id, doctor_id, appointment_datetime, status)
    - Return descriptive validation errors for invalid/missing fields
    - _Requirements: 12.1, 12.2_

  - [ ] 3.2 Create AppointmentFormatter module for FullCalendar integration
    - Implement toFullCalendarEvent() function to convert appointment objects to FullCalendar event format
    - Include required properties (id, title, start, end) and extendedProps (patient_id, doctor_id, status, priority_level)
    - Implement fromFullCalendarEvent() function for reverse conversion
    - _Requirements: 12.3_

  - [ ]* 3.3 Write property test for appointment JSON parsing (Property 1)
    - **Property 1: Appointment JSON Parsing Produces Valid Objects**
    - **Validates: Requirements 12.1**
    - Create fast-check arbitrary for valid appointment JSON strings
    - Test that parse() produces objects with all required fields
    - Run 100 iterations per test

  - [ ]* 3.4 Write property test for invalid data error handling (Property 2)
    - **Property 2: Invalid Appointment Data Produces Descriptive Errors**
    - **Validates: Requirements 12.2**
    - Create fast-check arbitrary for invalid appointment JSON (missing fields, wrong types)
    - Test that parse() returns descriptive error messages
    - Verify error messages contain keywords like "required", "invalid", "missing"

  - [ ]* 3.5 Write property test for formatter validation (Property 3)
    - **Property 3: Appointment Formatter Produces Valid FullCalendar Events**
    - **Validates: Requirements 12.3**
    - Create fast-check arbitrary for valid appointment objects
    - Test that toFullCalendarEvent() produces events with required FullCalendar properties
    - Verify extendedProps contain patient_id, doctor_id, status, priority_level

  - [ ]* 3.6 Write property test for round-trip consistency (Property 4)
    - **Property 4: Appointment Data Round-Trip Preserves Equivalence**
    - **Validates: Requirements 12.4**
    - Test: parse → format → fromFullCalendarEvent produces equivalent object
    - Verify id, patient_id, doctor_id, appointment_datetime remain identical
    - Handle datetime serialization/deserialization correctly

- [ ] 4. Implement slot lock mechanism and appointment booking API
  - [ ] 4.1 Create appointment booking API with SELECT FOR UPDATE lock
    - Implement POST /api/appointments endpoint with slot validation
    - Use MySQL SELECT FOR UPDATE to lock slot during booking transaction
    - Return 409 Conflict if slot is already booked
    - Generate unique QR code data (JSON with appointment_id, patient_id, doctor_id, datetime)
    - _Requirements: 1.5, 1.6, 1.7, 14.2, 14.3_

  - [ ] 4.2 Create appointment CRUD APIs
    - Implement GET /api/appointments (list with filters)
    - Implement GET /api/appointments/:id (detail)
    - Implement PUT /api/appointments/:id (reschedule with lock)
    - Implement DELETE /api/appointments/:id (cancel)
    - _Requirements: 1.1, 14.1_

  - [ ] 4.3 Create doctor search and slot availability APIs
    - Implement GET /api/doctors (search by specialty, name)
    - Implement GET /api/doctors/:id/slots (available slots for 30 days)
    - Implement GET /api/slots/availability (check specific slot availability)
    - Return slot status: available, booked, partial
    - _Requirements: 2.1, 2.2_

- [ ] 5. Implement Patient Portal UI components (Mobile-First)
  - [ ] 5.1 Create PP-01: Appointment Booking Wizard (3-step wizard)
    - Build HTML structure with Bootstrap Card, Progress Bar, Button Group
    - Implement Step 1: Specialty selection with button grid
    - Implement Step 2: Doctor selection with search input and FullCalendar embedded view
    - Implement Step 3: Patient info form with validation
    - Implement wizard navigation (Next/Back buttons, step state management)
    - Connect to booking API and handle success/error responses
    - _Requirements: 1.1, 1.2, 1.3, 1.4, 10.1, 10.7_

  - [ ] 5.2 Create PP-02: Doctor Search & Slot Selection
    - Build search interface with Bootstrap Input Group, Dropdown filters
    - Implement doctor card grid (responsive: 1 column mobile, 2 columns tablet)
    - Integrate FullCalendar in Modal with month/week view
    - Implement touch gestures for swipe navigation (FullCalendar mobile plugin)
    - Apply color coding: Green (available), Red (booked), Amber (partial)
    - _Requirements: 2.1, 2.2, 2.3, 2.4, 2.5, 2.6, 10.1_

  - [ ] 5.3 Create PP-03: Personal Medical Record viewer
    - Build dashboard summary cards (upcoming appointments, total records)
    - Implement appointment history list with Bootstrap List Group (sortable, filterable)
    - Create medical record detail Modal (full screen on mobile)
    - Display diagnosis, ICD-10, prescriptions in responsive Bootstrap Table
    - Implement PDF export functionality (client-side jsPDF or server endpoint)
    - _Requirements: 3.1, 3.2, 3.3, 3.4, 3.5, 10.1_

  - [ ] 5.4 Create PP-04: QR Code Display screen
    - Build success confirmation screen with Bootstrap Card, Alert
    - Integrate qrcode.js to generate QR code on Canvas element (300x300px, error correction M)
    - Display appointment details in borderless table
    - Implement "Save QR Image" button (Canvas toDataURL download)
    - Implement "Add to Calendar" button (generate iCal file)
    - _Requirements: 1.6, 1.7, 1.8, 10.1_

  - [ ] 5.5 Create Patient Portal bottom navigation bar (mobile)
    - Build fixed bottom navigation with Bootstrap Nav component
    - Add icons and labels for Home, Appointments, Medical Records, Profile
    - Implement active state highlighting
    - Ensure minimum touch target size 44x44 pixels
    - _Requirements: 10.2, 10.7, 15.2_

- [ ] 6. Checkpoint - Verify Patient Portal functionality
  - Test complete booking flow from specialty selection to QR code display
  - Test doctor search and slot selection on mobile viewport (375x667)
  - Test medical record viewing and PDF export
  - Ensure all forms validate correctly

- [ ] 7. Implement Receptionist Dashboard UI (Desktop)
  - [ ] 7.1 Create RD-01: QR Scanner Check-In interface
    - Build HTML structure with Bootstrap Sidebar + Main Content area
    - Integrate jsQR library for QR code scanning from webcam
    - Implement video stream display (640x480) with canvas overlay
    - Implement QR decode and validation logic
    - Display patient info card after successful scan
    - Implement check-in confirmation button with priority level determination (emergency/on-time/late)
    - Add manual input fallback (appointment code lookup)
    - _Requirements: 4.1, 4.2, 4.3, 4.4, 4.5, 4.6_

  - [ ] 7.2 Create RD-02: Priority Queue Management board
    - Build 3-column layout (Emergency, On-Time, Late) with Bootstrap Grid
    - Implement patient card component with Bootstrap Badge, Avatar, time display
    - Calculate and display wait time (auto-update every 10 seconds)
    - Calculate estimated wait time based on queue position and average consultation time
    - Implement manual priority adjustment Modal with reason logging
    - Implement "Call Patient" button with WebSocket notification
    - _Requirements: 5.1, 5.2, 5.3, 5.4, 5.5, 5.6_

  - [ ] 7.3 Create RD-03: Load Analytics Dashboard with Chart.js
    - Build metrics cards section (total appointments, avg wait time, avg consultation time, doctor utilization)
    - Integrate Chart.js for patient density bar/line chart
    - Implement view selector (Day/Week/Month) with Bootstrap Button Group
    - Add date range picker for custom date selection
    - Highlight peak hours (count > threshold) with amber color
    - Calculate and display M/M/1 queue metrics (λ, μ, ρ, L, W) in Bootstrap Table
    - _Requirements: 6.1, 6.2, 6.3, 6.4, 6.5, 6.6_

  - [ ] 7.4 Create RD-04: Appointment Calendar with drag-and-drop
    - Integrate FullCalendar with drag-drop and interaction plugins
    - Configure month/week/day views with toolbar
    - Render appointments as events with color coding by status
    - Implement drag event handler with slot validation and lock mechanism
    - Create appointment create/edit Modal with Bootstrap Form (patient/doctor autocomplete, datepicker, timepicker)
    - Handle drag failure with revert and error alert
    - _Requirements: 11.1, 11.2, 11.3, 11.4, 11.5, 11.6, 11.7, 11.8_

  - [ ] 7.5 Create Receptionist Dashboard sidebar navigation
    - Build fixed sidebar with Bootstrap Nav (vertical pills)
    - Add navigation items: QR Scanner, Queue, Analytics, Calendar
    - Implement active state highlighting
    - Add collapsible sections for desktop layout
    - _Requirements: 10.4_

- [ ] 8. Implement Doctor Workspace UI (Desktop)
  - [ ] 8.1 Create DW-01: Patient Queue Sidebar with real-time updates
    - Build sticky sidebar with Bootstrap Card (full height, scrollable)
    - Implement patient card component in List Group (avatar, name, age, priority badge, wait time)
    - Add "Call Patient" button for each patient
    - Connect to WebSocket for real-time queue updates
    - Implement auto-refresh fallback (polling every 30 seconds)
    - _Requirements: 7.1, 7.2, 7.3, 7.4, 7.5, 7.6_

  - [ ] 8.2 Create DW-02: Diagnosis & Prescription Form
    - Build patient info header with avatar, name, timer
    - Create diagnosis form section (symptoms, diagnosis, ICD-10 code with autocomplete, clinical notes)
    - Create prescription section with repeatable medication cards
    - Implement "Add Medication" button to add new medication item
    - Add medication autocomplete search
    - Implement form validation (required fields: diagnosis, ICD-10, at least 1 medication if needed)
    - Create preview Modal to review complete medical record
    - Implement "Finalize & Save" button with API call
    - _Requirements: 8.1, 8.2, 8.3, 8.4, 8.5, 8.6, 8.7, 8.8_

  - [ ] 8.3 Create DW-03: Medical Record History Timeline
    - Build accordion timeline with Bootstrap Accordion component
    - Display past medical records sorted by date (most recent first)
    - Show diagnosis, ICD-10, clinical notes, and prescriptions table in collapsible body
    - Implement search filter (client-side or server-side)
    - Add "Load More" button for pagination (default: 10 records)
    - Handle empty state (no medical history)
    - _Requirements: 7.4, 8.6_

  - [ ] 8.4 Create Doctor Workspace sidebar navigation
    - Build fixed sidebar with Bootstrap Nav (vertical pills)
    - Add navigation items: Queue, Diagnosis, History
    - Implement active state highlighting
    - _Requirements: 10.5_

- [ ] 9. Implement real-time WebSocket functionality
  - [ ] 9.1 Create WebSocket server for queue updates
    - Setup WebSocket server using ws library
    - Implement channel subscription mechanism (queue per doctor_id)
    - Broadcast queue_updated event when patient checks in or is removed
    - Broadcast patient_called event when doctor calls patient
    - Broadcast appointment_status_changed event on status updates
    - _Requirements: 5.5, 7.2, 7.6_

  - [ ] 9.2 Implement WebSocket client connections in frontend
    - Create WebSocket client utility for receptionist dashboard (RD-02)
    - Create WebSocket client utility for doctor workspace (DW-01)
    - Handle connection open/close/error events
    - Implement automatic reconnection with exponential backoff
    - Add fallback to polling if WebSocket fails
    - _Requirements: 5.5, 7.2, 7.6_

- [ ] 10. Implement security features
  - [ ] 10.1 Implement data encryption for medical records
    - Setup AES-256 encryption for sensitive fields (diagnosis, clinical_notes, prescriptions)
    - Encrypt data before storing in database
    - Decrypt data when retrieving for authorized users
    - _Requirements: 13.1_

  - [ ] 10.2 Implement HTTPS configuration and CORS
    - Configure Express server with HTTPS (TLS 1.2+)
    - Setup CORS middleware with origin whitelist
    - Implement Content Security Policy headers
    - _Requirements: 13.2_

  - [ ] 10.3 Implement audit logging for security events
    - Log unauthorized access attempts with user_id, timestamp, resource
    - Log priority adjustments with old/new priority and reason
    - Mask sensitive information in logs (patient_id, medical details)
    - _Requirements: 13.4, 13.6_

- [ ] 11. Implement accessibility features
  - [ ] 11.1 Add ARIA labels and semantic HTML5 elements
    - Use semantic elements (nav, main, section, article, header, footer) throughout
    - Add aria-label for icon-only buttons
    - Add aria-live regions for dynamic content (queue updates, alerts)
    - Implement skip navigation links
    - _Requirements: 15.1, 15.3, 15.5, 15.6, 15.7_

  - [ ] 11.2 Implement keyboard navigation support
    - Ensure all interactive elements are keyboard accessible (Tab, Enter, Escape)
    - Add visible focus indicators (Bootstrap default blue outline)
    - Implement arrow key navigation for FullCalendar
    - Test keyboard operability for all critical flows
    - _Requirements: 15.2, 15.8_

  - [ ]* 11.3 Run accessibility audit with axe-core
    - Install cypress-axe for automated accessibility testing
    - Create Cypress tests for each main screen (PP-01, RD-02, DW-02, etc.)
    - Run cy.checkA11y() on all critical pages
    - Fix violations to achieve zero violations report
    - _Requirements: 15.1, 15.2, 15.3, 15.4, 15.5, 15.6, 15.7, 15.8_

- [ ] 12. Implement performance optimizations
  - [ ] 12.1 Setup code splitting and lazy loading
    - Configure Webpack/Vite for code splitting
    - Lazy load FullCalendar and Chart.js modules
    - Implement lazy loading for images (loading="lazy" attribute)
    - Setup FullCalendar lazy loading (load only visible date range)
    - _Requirements: 14.1, 14.4, 14.5_

  - [ ] 12.2 Implement caching strategies
    - Set cache-control headers for static assets (7 days)
    - Setup Redis caching for doctor lists, specialty lists (TTL: 1 hour)
    - Implement browser caching with service worker (optional)
    - _Requirements: 14.6_

  - [ ] 12.3 Add database query optimizations
    - Verify indexes are created on frequently queried columns
    - Optimize SELECT FOR UPDATE queries to minimize lock duration
    - Setup database connection pooling with max connections limit
    - _Requirements: 14.1, 14.2, 14.3_

  - [ ] 12.4 Implement loading indicators for async operations
    - Add spinner overlays for API calls > 1 second
    - Show loading state in FullCalendar during data fetch
    - Display loading indicators when server response time exceeds 3 seconds
    - _Requirements: 14.7_

- [ ] 13. Checkpoint - Integration testing and bug fixes
  - Test complete end-to-end flows for all three subsystems
  - Test concurrent booking scenario (2 users booking same slot)
  - Test real-time updates across receptionist dashboard and doctor workspace
  - Fix any integration bugs discovered

- [ ] 14. Write integration tests with Cypress
  - [ ]* 14.1 Write E2E test for patient appointment booking flow
    - Test: Navigate to PP-01 → Select specialty → Select doctor → Choose slot → Confirm → Verify QR code
    - Test on mobile viewport (375x667) and tablet (768x1024)
    - Test error handling: attempt to book already booked slot

  - [ ]* 14.2 Write E2E test for receptionist QR check-in and queue management
    - Test: Scan valid QR code → Verify patient info → Confirm check-in → Verify patient added to queue
    - Test manual priority adjustment → Verify reason logged
    - Test calling patient → Verify WebSocket notification sent

  - [ ]* 14.3 Write E2E test for doctor diagnosis and prescription workflow
    - Test: Select patient from queue → Enter diagnosis → Add medications → Preview → Finalize → Verify saved
    - Test patient removed from queue after finalize
    - Test medical history display shows newly added record

  - [ ]* 14.4 Write E2E test for FullCalendar drag-and-drop reschedule
    - Test: Drag appointment to new available slot → Verify API called → Verify calendar updated
    - Test: Drag to booked slot → Verify event reverts → Verify error alert shown

  - [ ]* 14.5 Write E2E test for real-time queue updates
    - Test: Open receptionist dashboard and doctor workspace → Check-in patient → Verify both update
    - Test: Call patient from doctor workspace → Verify receptionist dashboard shows status change

- [ ] 15. Performance and load testing
  - [ ]* 15.1 Run Lighthouse audit on all main pages
    - Target: Performance score > 90, Accessibility score > 90
    - Test on mobile and desktop viewports
    - Verify First Contentful Paint < 1.5s, Largest Contentful Paint < 2.5s

  - [ ]* 15.2 Run load testing with 100 concurrent users
    - Use Apache JMeter or Artillery to simulate concurrent bookings
    - Verify response time < 2 seconds for booking API
    - Verify database lock mechanism prevents double booking
    - _Requirements: 14.2, 14.3_

- [ ] 16. Final checkpoint - Production readiness
  - Verify all critical paths tested and working
  - Verify security features implemented (HTTPS, encryption, RBAC, audit logging)
  - Verify accessibility compliance (zero axe-core violations)
  - Verify performance metrics meet targets
  - Review error handling and logging
  - Prepare deployment documentation

## Notes

- Tasks marked with `*` are optional test-related sub-tasks that can be skipped for faster MVP delivery
- Property-based tests (3.3-3.6) validate the Appointment Parser/Formatter module (Requirement 12)
- Integration tests (14.1-14.5) ensure UI and API work together correctly
- Each task references specific requirements for traceability
- Checkpoints ensure incremental validation and reduce risk
- WebSocket implementation includes fallback to polling for reliability
- Database lock mechanism (SELECT FOR UPDATE) is critical for preventing double booking

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1.1", "1.3"] },
    { "id": 1, "tasks": ["1.2", "1.4", "3.1"] },
    { "id": 2, "tasks": ["3.2", "4.1", "4.3"] },
    { "id": 3, "tasks": ["3.3", "3.4", "3.5", "3.6", "4.2", "5.5", "7.5", "8.4"] },
    { "id": 4, "tasks": ["5.1", "5.2", "7.1", "8.1"] },
    { "id": 5, "tasks": ["5.3", "5.4", "7.2", "7.3", "8.2"] },
    { "id": 6, "tasks": ["7.4", "8.3", "9.1", "10.1", "10.2"] },
    { "id": 7, "tasks": ["9.2", "10.3", "11.1", "12.1"] },
    { "id": 8, "tasks": ["11.2", "11.3", "12.2", "12.3", "12.4"] },
    { "id": 9, "tasks": ["14.1", "14.2", "14.3", "14.4", "14.5"] },
    { "id": 10, "tasks": ["15.1", "15.2"] }
  ]
}
```
