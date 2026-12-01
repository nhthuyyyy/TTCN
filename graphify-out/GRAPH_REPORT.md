# Graph Report - doANTTCN  (2026-11-29)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 376 nodes · 837 edges · 35 communities (20 shown, 15 thin omitted)
- Extraction: 89% EXTRACTED · 11% INFERRED · 0% AMBIGUOUS · INFERRED: 95 edges (avg confidence: 0.94)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- Community 0
- Community 1
- Community 2
- Community 3
- Community 4
- Community 5
- Community 6
- Community 7
- Community 8
- Community 9
- Community 10
- Community 11
- Community 12
- Community 13
- Community 14
- Community 15
- Community 16
- Community 17
- Community 18
- Community 19
- Community 20
- Community 21
- Community 22
- Community 23
- Community 24
- Community 25
- Community 26

## God Nodes (most connected - your core abstractions)
1. `ClinicApiTests` - 47 edges
2. `Appointment` - 43 edges
3. `_error()` - 39 edges
4. `Doctor` - 21 edges
5. `_body()` - 21 edges
6. `_appointment_data()` - 18 edges
7. `RescheduleError` - 16 edges
8. `DoctorSchedule` - 16 edges
9. `MedicalRecord` - 15 edges
10. `execute_reschedule()` - 15 edges

## Surprising Connections (you probably didn't know these)
- `ClinicApiTests` --uses--> `Appointment`  [INFERRED]
  pages/tests.py → pages/models.py
- `ClinicApiTests` --uses--> `Doctor`  [INFERRED]
  pages/tests.py → pages/models.py
- `ClinicApiTests` --uses--> `DoctorSchedule`  [INFERRED]
  pages/tests.py → pages/models.py
- `ClinicApiTests` --uses--> `MedicalRecord`  [INFERRED]
  pages/tests.py → pages/models.py
- `ClinicApiTests` --uses--> `Patient`  [INFERRED]
  pages/tests.py → pages/models.py

## Import Cycles
- None detected.

## Communities (35 total, 15 thin omitted)

### Community 1 - "Community 1"
Cohesion: 0.11
Nodes (19): confirm_reschedule(), patient_confirm_reschedule(), reschedule_appointment(), Appointment, Meta, Priority, Status, Doctor (+11 more)

### Community 2 - "Community 2"
Cohesion: 0.11
Nodes (15): _body(), cancel_appointment(), check_reschedule(), _error(), _optional_doctor_id(), _patient_appointment_for_verified_phone(), patient_cancel_appointment(), patient_check_reschedule() (+7 more)

### Community 3 - "Community 3"
Cohesion: 0.11
Nodes (11): _appointment_data(), appointment_qr_details(), call_patient(), current_user(), doctor_slots(), doctors(), manage_appointment_details(), patient_appointment_qr_details() (+3 more)

### Community 5 - "Community 5"
Cohesion: 0.13
Nodes (7): _deliver_patient_otp(), _otp_hash(), request_patient_records_otp(), verify_patient_records_otp(), Migration, normalize_existing_patient_phones(), normalize_vietnamese_phone()

### Community 6 - "Community 6"
Cohesion: 0.28
Nodes (16): appendRescheduleOption(), beginResendCooldown(), clearMessage(), findAvailableSlots(), loadAppointments(), loadLegacyAppointments(), loadSameSpecialtyDoctors(), localDateValue() (+8 more)

### Community 8 - "Community 8"
Cohesion: 0.27
Nodes (14): formatDateTime(), goToStep(), hideLoading(), initBookingConfirmation(), initDoctorSelection(), initNavigationButtons(), initSpecialtySelection(), loadDoctorsBySpecialty() (+6 more)

### Community 9 - "Community 9"
Cohesion: 0.16
Nodes (7): medical_record_detail(), medical_records(), patient_record_detail(), patient_records(), _record_access_queryset(), _record_data(), _verified_phone_records()

### Community 10 - "Community 10"
Cohesion: 0.24
Nodes (6): AppointmentAdmin, DoctorAdmin, MedicalRecordAdmin, PatientAdmin, PriorityAdjustmentLogAdmin, SpecialtyAdmin

### Community 11 - "Community 11"
Cohesion: 0.18
Nodes (6): adjust_priority(), check_in(), _patient_age(), _priority_for(), _require_staff(), staff_cancel_appointment()

### Community 12 - "Community 12"
Cohesion: 0.22
Nodes (4): Migration, Migration, populate_manage_tokens(), Migration

### Community 13 - "Community 13"
Cohesion: 0.38
Nodes (9): appendRecordSection(), beginResendCooldown(), clearMessage(), element(), loadRecords(), renderRecord(), renderRecords(), requestOtp() (+1 more)

### Community 15 - "Community 15"
Cohesion: 0.25
Nodes (4): analytics(), build_clinic_analytics(), _date_range_for_view(), _scheduled_capacity_and_hours()

### Community 16 - "Community 16"
Cohesion: 0.25
Nodes (4): create_appointment(), _create_appointment_from_payload(), _slot_schedule(), staff_reschedule_appointment()

### Community 17 - "Community 17"
Cohesion: 0.29
Nodes (3): _calendar_event_data(), _parse_bound_datetime(), staff_appointments()

### Community 18 - "Community 18"
Cohesion: 0.29
Nodes (3): PriorityAdjustmentLog, Meta, VietnameseDatabaseSchemaTests

### Community 19 - "Community 19"
Cohesion: 0.33
Nodes (4): DoctorScheduleInline, DoctorSchedule, Meta, Weekday

### Community 20 - "Community 20"
Cohesion: 0.33
Nodes (3): specialties(), Specialty, Meta

### Community 21 - "Community 21"
Cohesion: 0.53
Nodes (4): read(), remove(), replace(), save()

### Community 22 - "Community 22"
Cohesion: 0.40
Nodes (3): PrescriptionItemInline, PrescriptionItem, Meta

### Community 23 - "Community 23"
Cohesion: 0.40
Nodes (3): Patient, Gender, Meta

## Knowledge Gaps
- **15 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `ClinicApiTests` connect `Community 0` to `Community 1`, `Community 7`, `Community 18`, `Community 19`, `Community 20`, `Community 23`, `Community 25`?**
  _High betweenness centrality (0.162) - this node is a cross-community bridge._
- **Are the 8 inferred relationships involving `ClinicApiTests` (e.g. with `Appointment` and `Doctor`) actually correct?**
  _`ClinicApiTests` has 8 INFERRED edges - model-reasoned connections that need verification._
- **Should `Community 0` be split into smaller, more focused modules?**
  _Cohesion score 0.1358974358974359 - nodes in this community are weakly interconnected._
- **Why does `Appointment` connect `Community 1` to `Community 0`, `Community 2`, `Community 3`, `Community 7`, `Community 10`, `Community 11`, `Community 14`, `Community 15`, `Community 16`, `Community 17`, `Community 18`, `Community 28`?**
  _High betweenness centrality (0.133) - this node is a cross-community bridge._
- **Are the 33 inferred relationships involving `Appointment` (e.g. with `adjust_priority()` and `appointment_qr_details()`) actually correct?**
  _`Appointment` has 33 INFERRED edges - model-reasoned connections that need verification._
- **Should `Community 1` be split into smaller, more focused modules?**
  _Cohesion score 0.11428571428571428 - nodes in this community are weakly interconnected._
- **Why does `Doctor` connect `Community 1` to `Community 0`, `Community 2`, `Community 3`, `Community 7`, `Community 10`, `Community 14`, `Community 15`, `Community 16`, `Community 18`, `Community 29`?**
  _High betweenness centrality (0.050) - this node is a cross-community bridge._