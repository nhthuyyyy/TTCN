import json
from datetime import datetime, time, timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import connection
from django.test import Client, TestCase
from django.utils import timezone
from django.test.utils import override_settings

from .models import (
    Appointment,
    Doctor,
    DoctorSchedule,
    MedicalRecord,
    Patient,
    PatientAccessOtp,
    PriorityAdjustmentLog,
    PrescriptionItem,
    Specialty,
)


class ClinicApiTests(TestCase):
    def setUp(self):
        self.specialty = Specialty.objects.create(
            slug="cardiology",
            name="Tim mạch",
        )
        self.doctor = Doctor.objects.create(
            name="Nguyễn Văn A",
            title="BS.",
            specialty=self.specialty,
        )
        for weekday in range(7):
            DoctorSchedule.objects.create(
                doctor=self.doctor,
                weekday=weekday,
                start_time=time(8),
                end_time=time(18),
                slot_duration_minutes=30,
            )
        self.visit_at = self.next_slot()

    def next_slot(self, days_ahead=1):
        visit_date = timezone.localdate() + timedelta(days=days_ahead)
        return timezone.make_aware(datetime.combine(visit_date, time(9)))

    def create_appointment(self, **overrides):
        patient = Patient.objects.create(
            name="Nguyễn Văn Demo",
            phone="0900000001",
        )
        values = {
            "patient": patient,
            "doctor": self.doctor,
            "scheduled_at": self.visit_at,
            "reason": "Khám định kỳ",
        }
        values.update(overrides)
        return Appointment.objects.create(**values)

    def post_json(self, path, body):
        return self.client.post(
            path,
            data=json.dumps(body),
            content_type="application/json",
        )

    def test_root_redirects_to_patient_portal_homepage(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], "/patient/index.html")

        response = self.client.get(response["Location"])
        self.assertEqual(response.status_code, 200)
        content = b"".join(response.streaming_content).decode("utf-8")
        self.assertIn("Đặt Lịch Khám Bệnh Dễ Dàng", content)
        self.assertIn('href="booking.html"', content)
        self.assertEqual(self.client.get("/index.html").status_code, 404)
        login_response = self.client.get("/login.html")
        login_content = b"".join(login_response.streaming_content).decode("utf-8")
        self.assertIn('href="/"', login_content)
        for path in (
            "/patient/booking.html",
            "/patient/appointments.html",
            "/patient/doctor-search.html",
            "/patient/medical-records.html",
            "/css/medical-theme.css",
        ):
            self.assertEqual(self.client.get(path).status_code, 200, path)

    def test_public_catalog_and_slots(self):
        response = self.client.get("/api/specialties/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["results"][0]["slug"], "cardiology")

        response = self.client.get(
            "/api/doctors/",
            {"specialty": "cardiology", "search": "Nguyễn"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()["results"]), 1)

        response = self.client.get(
            f"/api/doctors/{self.doctor.pk}/slots/",
            {
                "start_date": self.visit_at.date().isoformat(),
                "end_date": self.visit_at.date().isoformat(),
            },
        )
        slots = response.json()["results"]
        selected = next(
            slot
            for slot in slots
            if slot["start"] == self.visit_at.isoformat()
        )
        self.assertTrue(selected["extendedProps"]["available"])

    def test_booking_creates_patient_and_rejects_duplicate_slot(self):
        body = {
            "doctor_id": self.doctor.pk,
            "scheduled_at": self.visit_at.isoformat(),
            "patient": {
                "name": "Demo Patient",
                "phone": "0912345678",
                "email": "demo@example.test",
                "reason": "Đau đầu",
            },
        }
        response = self.post_json("/api/appointments/", body)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Patient.objects.count(), 1)
        appointment_data = response.json()
        appointment = Appointment.objects.get(
            public_id=appointment_data["appointment"]["id"]
        )
        self.assertTrue(appointment_data["qr_token"])
        self.assertEqual(
            appointment_data["manage_token"], str(appointment.manage_token)
        )
        self.assertEqual(
            appointment_data["booking_code"], str(appointment.manage_token)
        )

        duplicate = self.post_json("/api/appointments/", body)
        self.assertEqual(duplicate.status_code, 409)
        self.assertEqual(Appointment.objects.count(), 1)

        detail = self.client.get(
            f"/api/appointments/qr/{appointment.public_id}/",
            {"token": appointment_data["qr_token"]},
        )
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(
            detail.json()["appointment"]["patient"]["name"], "Demo Patient"
        )
        invalid_token = self.client.get(
            f"/api/appointments/qr/{appointment.public_id}/",
            {"token": "invalid"},
        )
        self.assertEqual(invalid_token.status_code, 404)

    def test_booking_rejects_time_outside_schedule(self):
        body = {
            "doctor_id": self.doctor.pk,
            "scheduled_at": timezone.make_aware(
                datetime.combine(self.visit_at.date(), time(19))
            ).isoformat(),
            "patient": {
                "name": "Demo Patient",
                "phone": "0912345678",
                "reason": "Khám",
            },
        }
        response = self.post_json("/api/appointments/", body)
        self.assertEqual(response.status_code, 400)
        self.assertEqual(Appointment.objects.count(), 0)

    def test_manage_token_scopes_appointment_and_rotates_after_reschedule(self):
        appointment = self.create_appointment()
        manage_token = str(appointment.manage_token)
        qr_token = str(appointment.qr_token)

        details = self.client.get(
            f"/api/appointments/manage/{appointment.public_id}/",
            HTTP_X_APPOINTMENT_TOKEN=manage_token,
        )
        self.assertEqual(details.status_code, 200)
        self.assertEqual(
            details.json()["appointment"]["id"], str(appointment.public_id)
        )
        self.assertEqual(
            self.client.get(
                f"/api/appointments/manage/{appointment.public_id}/",
                HTTP_X_APPOINTMENT_TOKEN=qr_token,
            ).status_code,
            404,
        )

        new_time = timezone.make_aware(
            datetime.combine(self.visit_at.date(), time(8, 30))
        )
        response = self.post_json(
            f"/api/appointments/manage/{appointment.public_id}/reschedule/",
            {
                "token": manage_token,
                "scheduled_at": new_time.isoformat(),
            },
        )
        self.assertEqual(response.status_code, 200)
        appointment.refresh_from_db()
        self.assertEqual(appointment.status, Appointment.Status.RESCHEDULED)
        self.assertEqual(appointment.reschedule_count, 1)
        replacement = Appointment.objects.get(
            public_id=response.json()["appointment"]["id"]
        )
        self.assertEqual(replacement.scheduled_at, new_time)
        self.assertEqual(replacement.previous_appointment_id, appointment.pk)
        self.assertEqual(replacement.reschedule_count, 1)
        self.create_appointment(scheduled_at=self.visit_at)
        self.assertNotEqual(response.json()["manage_token"], manage_token)
        self.assertNotEqual(response.json()["qr_token"], qr_token)
        self.assertEqual(
            self.client.get(
                f"/api/appointments/manage/{appointment.public_id}/",
                HTTP_X_APPOINTMENT_TOKEN=manage_token,
            ).status_code,
            404,
        )

    def test_cancel_requires_management_token_and_invalidates_qr(self):
        appointment = self.create_appointment()
        qr_token = str(appointment.qr_token)
        invalid_response = self.post_json(
            f"/api/appointments/manage/{appointment.public_id}/cancel/",
            {"token": qr_token},
        )
        self.assertEqual(invalid_response.status_code, 404)
        appointment.refresh_from_db()
        self.assertEqual(appointment.status, Appointment.Status.CONFIRMED)

        response = self.post_json(
            f"/api/appointments/manage/{appointment.public_id}/cancel/",
            {"token": str(appointment.manage_token)},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()["appointment"]["status"],
            Appointment.Status.CANCELLED,
        )
        appointment.refresh_from_db()
        self.assertNotEqual(str(appointment.qr_token), qr_token)
        qr_response = self.client.get(
            f"/api/appointments/qr/{appointment.public_id}/",
            {"token": qr_token},
        )
        self.assertEqual(qr_response.status_code, 404)

    def test_reschedule_rejects_booked_slots_and_does_not_change_appointment(self):
        appointment = self.create_appointment()
        occupied = self.create_appointment(
            scheduled_at=timezone.make_aware(
                datetime.combine(self.visit_at.date(), time(8, 30))
            )
        )
        response = self.post_json(
            f"/api/appointments/manage/{appointment.public_id}/reschedule/",
            {
                "token": str(appointment.manage_token),
                "scheduled_at": occupied.scheduled_at.isoformat(),
            },
        )
        self.assertEqual(response.status_code, 409)
        appointment.refresh_from_db()
        self.assertEqual(appointment.scheduled_at, self.visit_at)

    def test_check_reschedule_returns_same_doctor_availability(self):
        appointment = self.create_appointment()
        desired_at = timezone.make_aware(
            datetime.combine(self.visit_at.date(), time(8, 30))
        )
        response = self.post_json(
            "/api/appointments/check-reschedule/",
            {
                "appointment_id": str(appointment.public_id),
                "phone": appointment.patient.phone,
                "booking_code": str(appointment.manage_token),
                "desired_at": desired_at.isoformat(),
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["result"], "AVAILABLE_SAME_DOCTOR")
        self.assertEqual(
            response.json()["desired"]["doctor_id"], self.doctor.pk
        )

    def test_full_slot_suggests_same_specialty_doctors_and_nearest_slots(self):
        appointment = self.create_appointment(
            scheduled_at=self.next_slot(days_ahead=3).replace(hour=12)
        )
        desired_at = self.next_slot(days_ahead=1)
        self.create_appointment(scheduled_at=desired_at)
        alternate_doctor = Doctor.objects.create(
            name="Nguyễn Văn B",
            title="BS.",
            specialty=self.specialty,
        )
        for weekday in range(7):
            DoctorSchedule.objects.create(
                doctor=alternate_doctor,
                weekday=weekday,
                start_time=time(8),
                end_time=time(18),
                slot_duration_minutes=30,
            )

        response = self.post_json(
            "/api/appointments/check-reschedule/",
            {
                "appointment_id": str(appointment.public_id),
                "phone": appointment.patient.phone,
                "booking_code": str(appointment.manage_token),
                "desired_at": desired_at.isoformat(),
            },
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["result"], "SLOT_FULL")
        self.assertEqual(
            [doctor["id"] for doctor in data["same_specialty_doctors"]],
            [alternate_doctor.pk],
        )
        self.assertGreaterEqual(len(data["nearest_slots"]), 1)
        self.assertLessEqual(len(data["nearest_slots"]), 3)
        suggested_times = [
            datetime.fromisoformat(slot["scheduled_at"])
            for slot in data["nearest_slots"]
        ]
        self.assertEqual(suggested_times, sorted(suggested_times))
        for suggested_time in suggested_times:
            self.assertGreater(suggested_time, timezone.now() + timedelta(minutes=59))
            self.assertLess(suggested_time, appointment.scheduled_at)

    def test_search_reschedule_returns_soonest_slots_across_specialty(self):
        appointment = self.create_appointment()
        alternate_doctor = Doctor.objects.create(
            name="Nguyễn Văn B",
            title="BS.",
            specialty=self.specialty,
        )
        for weekday in range(7):
            DoctorSchedule.objects.create(
                doctor=alternate_doctor,
                weekday=weekday,
                start_time=time(8),
                end_time=time(18),
                slot_duration_minutes=30,
            )

        other_specialty = Specialty.objects.create(
            slug="dermatology",
            name="Da liễu",
        )
        other_doctor = Doctor.objects.create(
            name="Bác sĩ khác chuyên khoa",
            title="BS.",
            specialty=other_specialty,
        )
        for weekday in range(7):
            DoctorSchedule.objects.create(
                doctor=other_doctor,
                weekday=weekday,
                start_time=time(8),
                end_time=time(18),
                slot_duration_minutes=30,
            )

        response = self.post_json(
            "/api/appointments/search-reschedule/",
            {
                "appointment_id": str(appointment.public_id),
                "phone": appointment.patient.phone,
                "booking_code": str(appointment.manage_token),
            },
        )
        self.assertEqual(response.status_code, 200)
        results = response.json()["results"]
        self.assertEqual(len(results), 6)
        result_times = [
            datetime.fromisoformat(item["scheduled_at"]) for item in results
        ]
        self.assertEqual(result_times, sorted(result_times))
        self.assertTrue(
            all(
                item["doctor_id"] in (self.doctor.pk, alternate_doctor.pk)
                for item in results
            )
        )
        self.assertIn(
            alternate_doctor.pk,
            {item["doctor_id"] for item in results},
        )
        self.assertTrue(
            all(
                result_time > timezone.now() + timedelta(minutes=59)
                and result_time <= timezone.now() + timedelta(days=30)
                for result_time in result_times
            )
        )
        self.assertTrue(
            all(
                not (
                    item["doctor_id"] == self.doctor.pk
                    and datetime.fromisoformat(item["scheduled_at"])
                    == appointment.scheduled_at
                )
                for item in results
            )
        )
        doctor_filter = self.post_json(
            "/api/appointments/search-reschedule/",
            {
                "appointment_id": str(appointment.public_id),
                "phone": appointment.patient.phone,
                "booking_code": str(appointment.manage_token),
                "doctor_id": alternate_doctor.pk,
            },
        )
        self.assertEqual(doctor_filter.status_code, 200)
        self.assertTrue(doctor_filter.json()["results"])
        self.assertEqual(
            {item["doctor_id"] for item in doctor_filter.json()["results"]},
            {alternate_doctor.pk},
        )

    def test_confirm_reschedule_requires_phone_and_creates_history(self):
        appointment = self.create_appointment()
        alternate_doctor = Doctor.objects.create(
            name="Nguyễn Văn B",
            title="BS.",
            specialty=self.specialty,
        )
        for weekday in range(7):
            DoctorSchedule.objects.create(
                doctor=alternate_doctor,
                weekday=weekday,
                start_time=time(8),
                end_time=time(18),
                slot_duration_minutes=30,
            )
        new_time = timezone.make_aware(
            datetime.combine(self.visit_at.date(), time(8, 30))
        )
        response = self.post_json(
            "/api/appointments/confirm-reschedule/",
            {
                "appointment_id": str(appointment.public_id),
                "phone": appointment.patient.phone,
                "booking_code": str(appointment.manage_token),
                "doctor_id": alternate_doctor.pk,
                "scheduled_at": new_time.isoformat(),
            },
        )
        self.assertEqual(response.status_code, 200)
        replacement = Appointment.objects.get(
            public_id=response.json()["appointment"]["id"]
        )
        appointment.refresh_from_db()
        self.assertEqual(appointment.status, Appointment.Status.RESCHEDULED)
        self.assertEqual(replacement.doctor_id, alternate_doctor.pk)
        self.assertEqual(replacement.previous_appointment_id, appointment.pk)
        self.assertEqual(replacement.scheduled_at, new_time)
        self.assertTrue(response.json()["booking_code"])
        self.assertNotEqual(
            str(replacement.manage_token),
            str(appointment.manage_token),
        )

    def test_reschedule_rejects_wrong_phone_and_limit(self):
        appointment = self.create_appointment(reschedule_count=2)
        request = {
            "appointment_id": str(appointment.public_id),
            "phone": "0900000099",
            "booking_code": str(appointment.manage_token),
            "desired_at": self.next_slot().replace(hour=10).isoformat(),
        }
        wrong_phone = self.post_json(
            "/api/appointments/check-reschedule/",
            request,
        )
        self.assertEqual(wrong_phone.status_code, 404)

        request["phone"] = appointment.patient.phone
        limit_reached = self.post_json(
            "/api/appointments/check-reschedule/",
            request,
        )
        self.assertEqual(limit_reached.status_code, 409)

    def test_staff_checkin_and_queue_require_staff_session(self):
        appointment = self.create_appointment()
        self.assertEqual(self.client.get("/api/queue/").status_code, 401)

        user_model = get_user_model()
        receptionist = user_model.objects.create_user(
            username="receptionist",
            password="test-password",
            is_staff=True,
        )
        self.assertTrue(
            self.client.login(username=receptionist.username, password="test-password")
        )
        response = self.post_json(
            "/api/check-in/",
            {
                "appointment_id": str(appointment.public_id),
                "token": str(appointment.qr_token),
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()["appointment"]["status"],
            Appointment.Status.CHECKED_IN,
        )
        self.assertEqual(self.client.get("/api/queue/").json()["results"][0]["id"],
                         str(appointment.public_id))
        duplicate_checkin = self.post_json(
            "/api/check-in/",
            {
                "appointment_id": str(appointment.public_id),
                "token": str(appointment.qr_token),
            },
        )
        self.assertEqual(duplicate_checkin.status_code, 409)

    def test_staff_login_requires_csrf_and_creates_short_session(self):
        user_model = get_user_model()
        user_model.objects.create_user(
            username="receptionist",
            password="test-password",
            is_staff=True,
        )
        client = Client(enforce_csrf_checks=True)
        page = client.get("/login.html")
        csrf_token = page.cookies["csrftoken"].value
        response = client.post(
            "/api/auth/login/",
            data=json.dumps(
                {
                    "username": "receptionist",
                    "password": "test-password",
                    "role": "receptionist",
                }
            ),
            content_type="application/json",
            HTTP_X_CSRFTOKEN=csrf_token,
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["redirect"], "/receptionist/qr-scanner.html")
        self.assertEqual(client.get("/api/auth/me/").json()["role"], "receptionist")

    def test_patient_records_are_scoped_to_the_authenticated_patient(self):
        user_model = get_user_model()
        owner = user_model.objects.create_user(username="patient-owner")
        other_user = user_model.objects.create_user(username="other-patient")
        patient = Patient.objects.create(
            user=owner,
            name="Chủ hồ sơ",
            phone="0900000002",
        )
        other_patient = Patient.objects.create(
            user=other_user,
            name="Bệnh nhân khác",
            phone="0900000003",
        )
        appointment = self.create_appointment(patient=patient)
        MedicalRecord.objects.create(
            appointment=appointment,
            diagnosis="Chẩn đoán mẫu",
        )

        self.assertEqual(self.client.get("/api/medical-records/").status_code, 401)
        self.client.force_login(other_user)
        self.assertEqual(
            self.client.get("/api/medical-records/").json()["results"], []
        )
        self.client.force_login(owner)
        records = self.client.get("/api/medical-records/").json()["results"]
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["diagnosis"], "Chẩn đoán mẫu")
        self.assertNotEqual(patient.pk, other_patient.pk)

    @override_settings(DEBUG=True, OTP_DELIVERY_MODE="console")
    @patch("pages.api._deliver_patient_otp")
    def test_phone_otp_returns_records_for_all_matching_patient_rows(self, deliver_otp):
        first_patient = Patient.objects.create(
            name="Bệnh nhân A",
            phone="0900000002",
        )
        second_patient = Patient.objects.create(
            name="Bệnh nhân A",
            phone="+84 900 000 002",
        )
        other_patient = Patient.objects.create(
            name="Bệnh nhân B",
            phone="0900000003",
        )
        first_appointment = self.create_appointment(
            patient=first_patient,
            scheduled_at=self.visit_at,
        )
        second_appointment = self.create_appointment(
            patient=second_patient,
            scheduled_at=timezone.make_aware(
                datetime.combine(self.visit_at.date(), time(10))
            ),
        )
        other_appointment = self.create_appointment(
            patient=other_patient,
            scheduled_at=timezone.make_aware(
                datetime.combine(self.visit_at.date(), time(11))
            ),
        )
        first_record = MedicalRecord.objects.create(
            appointment=first_appointment,
            diagnosis="Kết quả A1",
        )
        second_record = MedicalRecord.objects.create(
            appointment=second_appointment,
            diagnosis="Kết quả A2",
        )
        other_record = MedicalRecord.objects.create(
            appointment=other_appointment,
            diagnosis="Kết quả riêng",
        )

        request = self.post_json(
            "/api/patient/records/request-otp/",
            {"phone": "+84 900 000 002"},
        )
        self.assertEqual(request.status_code, 200)
        code = deliver_otp.call_args.args[1]
        self.assertNotIn(code, request.content.decode())
        self.assertEqual(PatientAccessOtp.objects.count(), 1)

        verify = self.post_json(
            "/api/patient/records/verify-otp/",
            {"phone": "0900000002", "code": code},
        )
        self.assertEqual(verify.status_code, 200)
        records = self.client.get("/api/patient/records/").json()["results"]
        self.assertEqual(
            {record["id"] for record in records},
            {first_record.pk, second_record.pk},
        )
        self.assertEqual(
            self.client.get(
                f"/api/patient/records/{first_record.pk}/"
            ).status_code,
            200,
        )
        self.assertEqual(
            self.client.get(
                f"/api/patient/records/{other_record.pk}/"
            ).status_code,
            404,
        )

    @override_settings(DEBUG=True, OTP_DELIVERY_MODE="console")
    @patch("pages.api._deliver_patient_otp")
    def test_phone_otp_lists_matching_appointments_without_management_tokens(
        self, deliver_otp
    ):
        first_patient = Patient.objects.create(
            name="Bệnh nhân A",
            phone="0900000002",
        )
        second_patient = Patient.objects.create(
            name="Bệnh nhân A",
            phone="+84 900 000 002",
        )
        other_patient = Patient.objects.create(
            name="Bệnh nhân B",
            phone="0900000003",
        )
        first = self.create_appointment(patient=first_patient)
        second = self.create_appointment(
            patient=second_patient,
            scheduled_at=timezone.make_aware(
                datetime.combine(self.visit_at.date(), time(10))
            ),
        )
        other = self.create_appointment(
            patient=other_patient,
            scheduled_at=timezone.make_aware(
                datetime.combine(self.visit_at.date(), time(11))
            ),
        )

        self.assertEqual(
            self.client.get("/api/patient/appointments/").status_code,
            401,
        )
        requested = self.post_json(
            "/api/patient/records/request-otp/",
            {"phone": "0900000002"},
        )
        self.assertEqual(requested.status_code, 200)
        code = deliver_otp.call_args.args[1]
        verified = self.post_json(
            "/api/patient/records/verify-otp/",
            {"phone": "0900000002", "code": code},
        )
        self.assertEqual(verified.status_code, 200)

        response = self.client.get("/api/patient/appointments/")
        self.assertEqual(response.status_code, 200)
        appointments = response.json()["results"]
        self.assertEqual(
            {item["id"] for item in appointments},
            {str(first.public_id), str(second.public_id)},
        )
        for item in appointments:
            self.assertNotIn("manage_token", item)
            self.assertNotIn("booking_code", item)
            self.assertNotIn("qr_token", item)

        qr_response = self.client.get(
            f"/api/patient/appointments/{first.public_id}/qr/"
        )
        self.assertEqual(qr_response.status_code, 200)
        self.assertEqual(
            json.loads(qr_response.json()["qr_payload"])["token"],
            str(first.qr_token),
        )
        self.assertEqual(
            self.client.get(
                f"/api/patient/appointments/{other.public_id}/qr/"
            ).status_code,
            404,
        )

        self.post_json("/api/patient/records/logout/", {})
        self.assertEqual(
            self.client.get("/api/patient/appointments/").status_code,
            401,
        )

    @override_settings(DEBUG=True, OTP_DELIVERY_MODE="console")
    @patch("pages.api._deliver_patient_otp")
    def test_verified_patient_can_cancel_owned_appointment(self, deliver_otp):
        appointment = self.create_appointment()
        original_manage_token = str(appointment.manage_token)
        self.post_json(
            "/api/patient/records/request-otp/",
            {"phone": appointment.patient.phone},
        )
        self.post_json(
            "/api/patient/records/verify-otp/",
            {
                "phone": appointment.patient.phone,
                "code": deliver_otp.call_args.args[1],
            },
        )

        response = self.post_json(
            f"/api/patient/appointments/{appointment.public_id}/cancel/",
            {},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()["appointment"]["status"],
            Appointment.Status.CANCELLED,
        )
        self.assertNotIn("manage_token", response.json())
        self.assertNotIn("qr_token", response.json())
        appointment.refresh_from_db()
        self.assertNotEqual(
            str(appointment.manage_token),
            original_manage_token,
        )

    @override_settings(DEBUG=True, OTP_DELIVERY_MODE="console")
    @patch("pages.api._deliver_patient_otp")
    def test_verified_patient_can_check_and_confirm_reschedule(
        self, deliver_otp
    ):
        appointment = self.create_appointment()
        desired_at = timezone.make_aware(
            datetime.combine(self.visit_at.date(), time(8, 30))
        )
        self.post_json(
            "/api/patient/records/request-otp/",
            {"phone": appointment.patient.phone},
        )
        self.post_json(
            "/api/patient/records/verify-otp/",
            {
                "phone": appointment.patient.phone,
                "code": deliver_otp.call_args.args[1],
            },
        )

        options = self.post_json(
            "/api/patient/appointments/search-reschedule/",
            {"appointment_id": str(appointment.public_id)},
        )
        self.assertEqual(options.status_code, 200)
        self.assertTrue(options.json()["results"])
        self.assertNotIn("manage_token", options.json())
        self.assertNotIn("qr_token", options.json())

        check = self.post_json(
            "/api/patient/appointments/check-reschedule/",
            {
                "appointment_id": str(appointment.public_id),
                "desired_at": desired_at.isoformat(),
            },
        )
        self.assertEqual(check.status_code, 200)
        self.assertEqual(check.json()["result"], "AVAILABLE_SAME_DOCTOR")

        confirm = self.post_json(
            "/api/patient/appointments/confirm-reschedule/",
            {
                "appointment_id": str(appointment.public_id),
                "doctor_id": self.doctor.pk,
                "scheduled_at": desired_at.isoformat(),
            },
        )
        self.assertEqual(confirm.status_code, 200)
        self.assertNotIn("manage_token", confirm.json())
        self.assertNotIn("qr_token", confirm.json())
        appointment.refresh_from_db()
        self.assertEqual(appointment.status, Appointment.Status.RESCHEDULED)
        self.assertEqual(
            datetime.fromisoformat(
                confirm.json()["appointment"]["scheduled_at"]
            ),
            desired_at,
        )

    @override_settings(DEBUG=True, OTP_DELIVERY_MODE="console")
    @patch("pages.api._deliver_patient_otp")
    def test_phone_otp_expires_and_is_limited_to_five_attempts(self, deliver_otp):
        self.assertEqual(
            self.client.get("/api/patient/records/").status_code,
            401,
        )
        self.post_json(
            "/api/patient/records/request-otp/",
            {"phone": "0900000001"},
        )
        otp = PatientAccessOtp.objects.get()
        otp.expires_at = timezone.now() - timedelta(seconds=1)
        otp.save(update_fields=("expires_at",))
        expired = self.post_json(
            "/api/patient/records/verify-otp/",
            {"phone": "0900000001", "code": deliver_otp.call_args.args[1]},
        )
        self.assertEqual(expired.status_code, 400)
        self.assertEqual(self.client.get("/api/patient/records/").status_code, 401)

        PatientAccessOtp.objects.all().delete()
        self.post_json(
            "/api/patient/records/request-otp/",
            {"phone": "0900000001"},
        )
        issued_code = deliver_otp.call_args.args[1]
        wrong_code = "000000" if issued_code != "000000" else "000001"
        for _ in range(5):
            response = self.post_json(
                "/api/patient/records/verify-otp/",
                {"phone": "0900000001", "code": wrong_code},
            )
            self.assertEqual(response.status_code, 400)
        self.assertEqual(PatientAccessOtp.objects.get().attempts, 5)
        self.assertIsNotNone(PatientAccessOtp.objects.get().consumed_at)

    @override_settings(DEBUG=True, OTP_DELIVERY_MODE="console")
    @patch("pages.api._deliver_patient_otp")
    def test_otp_request_is_rate_limited_and_disabled_outside_debug(self, deliver_otp):
        first = self.post_json(
            "/api/patient/records/request-otp/",
            {"phone": "0900000001"},
        )
        self.assertEqual(first.status_code, 200)
        self.assertNotIn(deliver_otp.call_args.args[1], first.content.decode())
        throttled = self.post_json(
            "/api/patient/records/request-otp/",
            {"phone": "0900000001"},
        )
        self.assertEqual(throttled.status_code, 429)
        self.assertEqual(deliver_otp.call_count, 1)

        otp = PatientAccessOtp.objects.get()
        otp.created_at = timezone.now() - timedelta(seconds=61)
        otp.save(update_fields=("created_at",))
        allowed_after_cooldown = self.post_json(
            "/api/patient/records/request-otp/",
            {"phone": "0900000001"},
        )
        self.assertEqual(allowed_after_cooldown.status_code, 200)
        self.assertEqual(deliver_otp.call_count, 2)

        PatientAccessOtp.objects.all().delete()
        with override_settings(DEBUG=False, OTP_DELIVERY_MODE="console"):
            disabled = self.post_json(
                "/api/patient/records/request-otp/",
                {"phone": "0900000002"},
            )
        self.assertEqual(disabled.status_code, 503)

    def test_doctor_can_finalize_record_for_own_active_appointment(self):
        user_model = get_user_model()
        doctor_user = user_model.objects.create_user(username="doctor")
        self.doctor.user = doctor_user
        self.doctor.save(update_fields=("user",))
        appointment = self.create_appointment(
            status=Appointment.Status.IN_CONSULTATION
        )
        self.client.force_login(doctor_user)

        response = self.post_json(
            "/api/medical-records/finalize/",
            {
                "appointment_id": str(appointment.public_id),
                "symptoms": "Đau đầu",
                "diagnosis": "Chẩn đoán mẫu",
                "icd10_code": "R51",
                "clinical_notes": "Theo dõi",
                "prescriptions": [
                    {
                        "name": "Thuốc mẫu",
                        "dosage": "1 viên",
                        "frequency": "1 lần/ngày",
                        "duration": "5 ngày",
                        "instructions": "Sau ăn",
                    }
                ],
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            Appointment.objects.get(pk=appointment.pk).status,
            Appointment.Status.COMPLETED,
        )
        self.assertEqual(response.json()["record"]["prescriptions"][0]["name"],
                         "Thuốc mẫu")

    def test_demo_seed_command_is_repeatable(self):
        call_command("seed_demo", verbosity=0)
        first_counts = (
            Specialty.objects.count(),
            Doctor.objects.count(),
            Patient.objects.count(),
            Appointment.objects.count(),
        )
        call_command("seed_demo", verbosity=0)
        self.assertEqual(
            first_counts,
            (
                Specialty.objects.count(),
                Doctor.objects.count(),
                Patient.objects.count(),
                Appointment.objects.count(),
            ),
        )

    def test_doctor_login_logout_and_current_user(self):
        user_model = get_user_model()
        doctor_user = user_model.objects.create_user(
            username="doctor-user",
            password="test-password",
        )
        self.doctor.user = doctor_user
        self.doctor.save(update_fields=("user",))

        response = self.post_json(
            "/api/auth/login/",
            {
                "username": "doctor-user",
                "password": "test-password",
                "role": "doctor",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["redirect"], "/doctor/workspace.html")

        me = self.client.get("/api/auth/me/")
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.json()["role"], "doctor")
        self.assertEqual(me.json()["doctor_id"], self.doctor.pk)

        logout_resp = self.post_json("/api/auth/logout/", {})
        self.assertEqual(logout_resp.status_code, 200)
        self.assertEqual(self.client.get("/api/auth/me/").status_code, 401)

    def test_checkin_priority_rules_and_non_staff_forbidden(self):
        user_model = get_user_model()
        plain_user = user_model.objects.create_user(
            username="plain", password="pw"
        )
        staff_user = user_model.objects.create_user(
            username="staff-ci", password="pw", is_staff=True
        )
        now = timezone.now()
        pregnant = Patient.objects.create(
            name="Thai phụ", phone="0900000010", is_pregnant=True
        )
        child = Patient.objects.create(
            name="Trẻ em",
            phone="0900000011",
            date_of_birth=(timezone.localdate() - timedelta(days=365 * 4)),
        )
        adult = Patient.objects.create(
            name="Người lớn",
            phone="0900000012",
            date_of_birth=(timezone.localdate() - timedelta(days=365 * 30)),
        )
        apt_pregnant = self.create_appointment(
            patient=pregnant, scheduled_at=now + timedelta(minutes=5)
        )
        apt_child = self.create_appointment(
            patient=child, scheduled_at=now + timedelta(minutes=35)
        )
        apt_late = self.create_appointment(
            patient=adult, scheduled_at=now - timedelta(minutes=25)
        )
        apt_early = self.create_appointment(
            patient=adult, scheduled_at=now + timedelta(minutes=30)
        )
        apt_ontime = self.create_appointment(
            patient=adult, scheduled_at=now + timedelta(minutes=6)
        )

        self.client.force_login(plain_user)
        forbidden = self.post_json(
            "/api/check-in/",
            {
                "appointment_id": str(apt_ontime.public_id),
                "token": str(apt_ontime.qr_token),
            },
        )
        self.assertEqual(forbidden.status_code, 403)

        self.client.force_login(staff_user)
        expected = [
            (apt_pregnant, Appointment.Priority.EMERGENCY),
            (apt_child, Appointment.Priority.EMERGENCY),
            (apt_late, Appointment.Priority.LATE),
            (apt_early, Appointment.Priority.EARLY),
            (apt_ontime, Appointment.Priority.ON_TIME),
        ]
        for apt, expected_priority in expected:
            resp = self.post_json(
                "/api/check-in/",
                {"appointment_id": str(apt.public_id), "token": str(apt.qr_token)},
            )
            self.assertEqual(resp.status_code, 200)
            self.assertEqual(resp.json()["appointment"]["priority"], expected_priority)

    def test_queue_ordering_call_patient_and_priority_adjustment(self):
        user_model = get_user_model()
        staff = user_model.objects.create_user(username="recp-q", is_staff=True)
        doc_user = user_model.objects.create_user(username="doc-q")
        other_doc_user = user_model.objects.create_user(username="doc-other")
        self.doctor.user = doc_user
        self.doctor.save(update_fields=("user",))
        other_doctor = Doctor.objects.create(
            name="BS Khác",
            title="BS.",
            specialty=self.specialty,
            user=other_doc_user,
        )

        now = timezone.now()
        apt_late = self.create_appointment(
            scheduled_at=self.visit_at,
            status=Appointment.Status.CHECKED_IN,
            priority=Appointment.Priority.LATE,
            check_in_at=now - timedelta(minutes=10),
        )
        apt_ontime = self.create_appointment(
            scheduled_at=self.visit_at + timedelta(minutes=30),
            status=Appointment.Status.CHECKED_IN,
            priority=Appointment.Priority.ON_TIME,
            check_in_at=now - timedelta(minutes=5),
        )
        apt_emergency = self.create_appointment(
            scheduled_at=self.visit_at + timedelta(minutes=60),
            status=Appointment.Status.CHECKED_IN,
            priority=Appointment.Priority.EMERGENCY,
            check_in_at=now - timedelta(minutes=1),
        )
        other_apt = self.create_appointment(
            doctor=other_doctor,
            scheduled_at=self.visit_at,
            status=Appointment.Status.CHECKED_IN,
            priority=Appointment.Priority.ON_TIME,
            check_in_at=now,
        )

        self.client.force_login(doc_user)
        self.assertEqual(
            self.client.get(f"/api/queue/?doctor_id={other_doctor.pk}").status_code,
            403,
        )
        doc_queue = self.client.get("/api/queue/").json()["results"]
        self.assertEqual(
            [item["id"] for item in doc_queue],
            [
                str(apt_emergency.public_id),
                str(apt_ontime.public_id),
                str(apt_late.public_id),
            ],
        )
        self.assertEqual(
            self.post_json(f"/api/queue/{other_apt.public_id}/call/", {}).status_code,
            403,
        )
        self.assertEqual(
            self.post_json(
                f"/api/queue/{apt_emergency.public_id}/priority/",
                {"priority": "on_time", "reason": "Không đủ quyền"},
            ).status_code,
            403,
        )

        call_ok = self.post_json(f"/api/queue/{apt_emergency.public_id}/call/", {})
        self.assertEqual(call_ok.status_code, 200)
        self.assertEqual(
            call_ok.json()["appointment"]["status"],
            Appointment.Status.IN_CONSULTATION,
        )
        self.assertEqual(
            self.post_json(
                f"/api/queue/{apt_emergency.public_id}/call/", {}
            ).status_code,
            409,
        )

        self.client.force_login(staff)
        bad_reason = self.post_json(
            f"/api/queue/{apt_late.public_id}/priority/",
            {"priority": "emergency", "reason": "ngắn"},
        )
        self.assertEqual(bad_reason.status_code, 400)

        adjust_ok = self.post_json(
            f"/api/queue/{apt_late.public_id}/priority/",
            {"priority": "emergency", "reason": "Bệnh nhân có dấu hiệu sốt cao"},
        )
        self.assertEqual(adjust_ok.status_code, 200)
        self.assertEqual(
            adjust_ok.json()["appointment"]["priority"],
            Appointment.Priority.EMERGENCY,
        )
        log = PriorityAdjustmentLog.objects.get(appointment=apt_late)
        self.assertEqual(log.old_priority, Appointment.Priority.LATE)
        self.assertEqual(log.new_priority, Appointment.Priority.EMERGENCY)
        self.assertEqual(log.changed_by_id, staff.pk)

    @override_settings(DEBUG=True, OTP_DELIVERY_MODE="console")
    @patch("pages.api._deliver_patient_otp")
    def test_medical_record_detail_and_patient_records_logout(self, deliver_otp):
        user_model = get_user_model()
        doc_user = user_model.objects.create_user(username="doc-detail")
        other_doc_user = user_model.objects.create_user(username="doc-detail-2")
        self.doctor.user = doc_user
        self.doctor.save(update_fields=("user",))
        Doctor.objects.create(
            name="BS Khác",
            title="BS.",
            specialty=self.specialty,
            user=other_doc_user,
        )
        patient = Patient.objects.create(name="BN Test", phone="0900000055")
        apt = self.create_appointment(patient=patient)
        record = MedicalRecord.objects.create(appointment=apt, diagnosis="Viêm họng")

        self.client.force_login(doc_user)
        detail = self.client.get(f"/api/medical-records/{record.pk}/")
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.json()["record"]["diagnosis"], "Viêm họng")

        self.client.force_login(other_doc_user)
        self.assertEqual(
            self.client.get(f"/api/medical-records/{record.pk}/").status_code, 404
        )
        self.client.logout()

        self.post_json("/api/patient/records/request-otp/", {"phone": "0900000055"})
        code = deliver_otp.call_args.args[1]
        self.post_json(
            "/api/patient/records/verify-otp/",
            {"phone": "0900000055", "code": code},
        )
        self.assertEqual(self.client.get("/api/patient/records/").status_code, 200)
        self.assertEqual(
            self.post_json("/api/patient/records/logout/", {}).status_code, 200
        )
        self.assertEqual(self.client.get("/api/patient/records/").status_code, 401)

    def test_analytics_requires_staff_and_aggregates_clinic_metrics(self):
        self.assertEqual(self.client.get("/api/analytics/").status_code, 401)
        user_model = get_user_model()
        non_staff = user_model.objects.create_user(username="nonstaff-a")
        staff = user_model.objects.create_user(username="staff-a", is_staff=True)
        self.client.force_login(non_staff)
        self.assertEqual(self.client.get("/api/analytics/").status_code, 403)

        target_date = self.visit_at.date()
        checked_in_at = self.visit_at + timedelta(minutes=2)
        called_at = checked_in_at + timedelta(minutes=12)
        completed_apt = self.create_appointment(
            scheduled_at=self.visit_at,
            status=Appointment.Status.COMPLETED,
            check_in_at=checked_in_at,
            called_at=called_at,
        )
        record = MedicalRecord.objects.create(
            appointment=completed_apt,
            diagnosis="Khám tổng quát",
        )
        MedicalRecord.objects.filter(pk=record.pk).update(
            created_at=called_at + timedelta(minutes=18)
        )
        self.create_appointment(
            scheduled_at=self.visit_at + timedelta(hours=1),
            status=Appointment.Status.CONFIRMED,
        )
        self.create_appointment(
            scheduled_at=self.visit_at + timedelta(hours=2),
            status=Appointment.Status.CANCELLED,
        )

        self.client.force_login(staff)
        bad_view = self.client.get("/api/analytics/", {"view": "year"})
        self.assertEqual(bad_view.status_code, 400)

        resp = self.client.get(
            "/api/analytics/",
            {"view": "day", "date": target_date.isoformat()},
        )
        self.assertEqual(resp.status_code, 200)
        payload = resp.json()
        self.assertEqual(payload["summary"]["total_visits"], 2)
        self.assertEqual(payload["summary"]["avg_wait_minutes"], 12.0)
        self.assertEqual(payload["summary"]["avg_consultation_minutes"], 18.0)
        self.assertGreater(payload["summary"]["utilization_pct"], 0)
        self.assertEqual(len(payload["hourly_density"]["counts"]), 8)
        self.assertEqual(payload["hourly_density"]["counts"][1], 1)
        self.assertEqual(payload["hourly_density"]["counts"][2], 1)
        self.assertEqual(payload["doctor_comparison"]["datasets"][0]["doctor_id"], self.doctor.pk)
        self.assertGreater(payload["mm1"]["arrival_rate"], 0)

    def test_staff_calendar_appointments_list_create_reschedule_and_cancel(self):
        self.assertEqual(self.client.get("/api/staff/appointments/").status_code, 401)
        user_model = get_user_model()
        non_staff = user_model.objects.create_user(username="nonstaff-cal")
        staff = user_model.objects.create_user(username="staff-cal", is_staff=True)
        self.client.force_login(non_staff)
        self.assertEqual(self.client.get("/api/staff/appointments/").status_code, 403)

        self.client.force_login(staff)
        slot_one = self.visit_at
        slot_two = self.visit_at + timedelta(minutes=30)
        created = self.post_json(
            "/api/staff/appointments/",
            {
                "doctor_id": self.doctor.pk,
                "scheduled_at": slot_one.isoformat(),
                "patient": {
                    "name": "Trần Lễ Tân",
                    "phone": "0911223344",
                    "reason": "Đặt qua quầy lễ tân",
                },
            },
        )
        self.assertEqual(created.status_code, 201)
        apt_id = created.json()["appointment"]["id"]

        conflict = self.post_json(
            "/api/staff/appointments/",
            {
                "doctor_id": self.doctor.pk,
                "scheduled_at": slot_one.isoformat(),
                "patient": {
                    "name": "Người khác",
                    "phone": "0911223345",
                    "reason": "Trùng giờ",
                },
            },
        )
        self.assertEqual(conflict.status_code, 409)

        listed = self.client.get(
            "/api/staff/appointments/",
            {
                "start": self.visit_at.date().isoformat(),
                "end": self.visit_at.date().isoformat(),
            },
        )
        self.assertEqual(listed.status_code, 200)
        self.assertEqual(len(listed.json()["results"]), 1)
        self.assertEqual(listed.json()["results"][0]["id"], apt_id)

        occupied = self.create_appointment(scheduled_at=slot_two)
        move_conflict = self.post_json(
            f"/api/staff/appointments/{apt_id}/reschedule/",
            {"scheduled_at": occupied.scheduled_at.isoformat()},
        )
        self.assertEqual(move_conflict.status_code, 409)

        slot_three = self.visit_at + timedelta(hours=1)
        moved = self.post_json(
            f"/api/staff/appointments/{apt_id}/reschedule/",
            {"scheduled_at": slot_three.isoformat()},
        )
        self.assertEqual(moved.status_code, 200)
        self.assertEqual(
            datetime.fromisoformat(moved.json()["appointment"]["scheduled_at"]),
            slot_three,
        )

        cancelled = self.post_json(
            f"/api/staff/appointments/{apt_id}/cancel/", {}
        )
        self.assertEqual(cancelled.status_code, 200)
        self.assertEqual(
            cancelled.json()["appointment"]["status"],
            Appointment.Status.CANCELLED,
        )
        self.assertEqual(
            self.post_json(
                f"/api/staff/appointments/{apt_id}/cancel/", {}
            ).status_code,
            409,
        )

    def test_booking_with_priority_fields_triggers_emergency_checkin(self):
        invalid_dob = self.post_json(
            "/api/appointments/",
            {
                "doctor_id": self.doctor.pk,
                "scheduled_at": self.visit_at.isoformat(),
                "patient": {
                    "name": "Thai phụ A",
                    "phone": "0912345670",
                    "date_of_birth": (timezone.localdate() + timedelta(days=1)).isoformat(),
                    "is_pregnant": True,
                    "reason": "Khám thai",
                },
            },
        )
        self.assertEqual(invalid_dob.status_code, 400)

        created = self.post_json(
            "/api/appointments/",
            {
                "doctor_id": self.doctor.pk,
                "scheduled_at": self.visit_at.isoformat(),
                "patient": {
                    "name": "Thai phụ B",
                    "phone": "0912345671",
                    "date_of_birth": "1995-05-10",
                    "is_pregnant": True,
                    "reason": "Khám thai định kỳ",
                },
            },
        )
        self.assertEqual(created.status_code, 201)
        payload = created.json()

        staff = get_user_model().objects.create_user(
            username="recp-prio", is_staff=True
        )
        self.client.force_login(staff)
        checkin = self.post_json(
            "/api/check-in/",
            {
                "appointment_id": payload["appointment"]["id"],
                "token": payload["qr_token"],
            },
        )
        self.assertEqual(checkin.status_code, 200)
        self.assertEqual(
            checkin.json()["appointment"]["priority"],
            Appointment.Priority.EMERGENCY,
        )
        self.assertTrue(checkin.json()["is_pregnant"])

    @override_settings(DEBUG=True, OTP_DELIVERY_MODE="console")
    @patch("pages.api._deliver_patient_otp")
    def test_end_to_end_patient_receptionist_doctor_otp_lifecycle(self, deliver_otp):
        user_model = get_user_model()
        user_model.objects.create_user(
            username="e2e-recp", password="pw", is_staff=True
        )
        doc_user = user_model.objects.create_user(
            username="e2e-doc", password="pw"
        )
        self.doctor.user = doc_user
        self.doctor.save(update_fields=("user",))

        booked = self.post_json(
            "/api/appointments/",
            {
                "doctor_id": self.doctor.pk,
                "scheduled_at": self.visit_at.isoformat(),
                "patient": {
                    "name": "Bệnh nhân E2E",
                    "phone": "0988776655",
                    "date_of_birth": "1955-01-01",
                    "is_pregnant": False,
                    "reason": "Khám tim mạch",
                },
            },
        )
        self.assertEqual(booked.status_code, 201)
        apt_id = booked.json()["appointment"]["id"]
        qr_token = booked.json()["qr_token"]

        self.assertEqual(
            self.client.get(
                f"/api/appointments/qr/{apt_id}/", {"token": qr_token}
            ).status_code,
            200,
        )
        self.assertEqual(
            self.post_json(
                "/api/auth/login/",
                {"username": "e2e-recp", "password": "pw", "role": "receptionist"},
            ).status_code,
            200,
        )
        checked = self.post_json(
            "/api/check-in/", {"appointment_id": apt_id, "token": qr_token}
        )
        self.assertEqual(checked.status_code, 200)
        self.assertEqual(
            checked.json()["appointment"]["priority"],
            Appointment.Priority.EMERGENCY,
        )
        self.assertEqual(self.post_json("/api/auth/logout/", {}).status_code, 200)

        self.assertEqual(
            self.post_json(
                "/api/auth/login/",
                {"username": "e2e-doc", "password": "pw", "role": "doctor"},
            ).status_code,
            200,
        )
        self.assertEqual(
            self.post_json(f"/api/queue/{apt_id}/call/", {}).status_code, 200
        )
        finalized = self.post_json(
            "/api/medical-records/finalize/",
            {
                "appointment_id": apt_id,
                "symptoms": "Đau ngực nhẹ",
                "diagnosis": "Theo dõi thiếu máu cơ tim",
                "icd10_code": "I20",
                "clinical_notes": "Nghỉ ngơi",
                "prescriptions": [
                    {
                        "name": "Aspirin 81mg",
                        "dosage": "1 viên",
                        "frequency": "1 lần/ngày",
                        "duration": "14 ngày",
                        "instructions": "Sau ăn sáng",
                    }
                ],
            },
        )
        self.assertEqual(finalized.status_code, 200)
        self.assertEqual(self.post_json("/api/auth/logout/", {}).status_code, 200)

        self.assertEqual(
            self.post_json(
                "/api/patient/records/request-otp/", {"phone": "0988776655"}
            ).status_code,
            200,
        )
        code = deliver_otp.call_args.args[1]
        self.assertEqual(
            self.post_json(
                "/api/patient/records/verify-otp/",
                {"phone": "0988776655", "code": code},
            ).status_code,
            200,
        )
        records = self.client.get("/api/patient/records/").json()["results"]
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["icd10"], "I20")

    def test_seed_demo_with_demo_accounts_is_repeatable(self):
        call_command("seed_demo", with_demo_accounts=True, verbosity=0)
        user_model = get_user_model()
        self.assertTrue(
            user_model.objects.filter(username="letan1", is_staff=True).exists()
        )
        doc_user = user_model.objects.get(username="nguyenvana")
        self.assertEqual(doc_user.doctor_profile.name, "Nguyễn Văn A")
        for doctor in Doctor.objects.all():
            self.assertIsNotNone(doctor.user_id)
            self.assertTrue(doctor.user.check_password("bs123"))
        snapshot = (
            user_model.objects.count(),
            Appointment.objects.count(),
            MedicalRecord.objects.count(),
        )
        call_command("seed_demo", with_demo_accounts=True, verbosity=0)
        self.assertEqual(
            snapshot,
            (
                user_model.objects.count(),
                Appointment.objects.count(),
                MedicalRecord.objects.count(),
            ),
        )

    def test_create_demo_staff_accounts_command_sets_credentials_and_roles(self):
        call_command("seed_demo", verbosity=0)
        call_command("create_demo_staff_accounts", verbosity=0)
        user_model = get_user_model()
        doctor_user = user_model.objects.get(username="nguyenvana")
        receptionist = user_model.objects.get(username="letan1")

        self.assertTrue(doctor_user.check_password("bs123"))
        self.assertFalse(doctor_user.is_staff)
        self.assertEqual(doctor_user.doctor_profile.name, "Nguyễn Văn A")
        self.assertEqual(Doctor.objects.filter(user__isnull=False).count(), 7)
        self.assertTrue(
            user_model.objects.get(username="tranthib").check_password("bs123")
        )
        self.assertTrue(receptionist.check_password("lt123"))
        self.assertTrue(receptionist.is_staff)
        self.assertFalse(receptionist.is_superuser)

        call_command("create_demo_staff_accounts", verbosity=0)
        self.assertTrue(
            get_user_model().objects.get(username="nguyenvana").check_password("bs123")
        )

    @override_settings(DEBUG=True, OTP_DELIVERY_MODE="console")
    @patch("pages.api._deliver_patient_otp")
    def test_reschedule_supports_later_dates_and_other_same_specialty_doctor(
        self, deliver_otp
    ):
        appointment = self.create_appointment(scheduled_at=self.next_slot(days_ahead=1))
        later_slot = self.next_slot(days_ahead=5).replace(hour=15)
        alternate_doctor = Doctor.objects.create(
            name="Bác sĩ Cùng Khoa",
            title="BS.",
            specialty=self.specialty,
        )
        other_specialty = Specialty.objects.create(
            slug="dermatology-test",
            name="Da liễu test",
        )
        other_doctor = Doctor.objects.create(
            name="Bác sĩ Khác Khoa",
            title="BS.",
            specialty=other_specialty,
        )
        for doc in (alternate_doctor, other_doctor):
            for weekday in range(7):
                DoctorSchedule.objects.create(
                    doctor=doc,
                    weekday=weekday,
                    start_time=time(8),
                    end_time=time(18),
                    slot_duration_minutes=30,
                )

        self.post_json(
            "/api/patient/records/request-otp/",
            {"phone": appointment.patient.phone},
        )
        self.post_json(
            "/api/patient/records/verify-otp/",
            {
                "phone": appointment.patient.phone,
                "code": deliver_otp.call_args.args[1],
            },
        )

        # Reject beyond 30 days
        too_far = self.post_json(
            "/api/patient/appointments/check-reschedule/",
            {
                "appointment_id": str(appointment.public_id),
                "desired_at": (timezone.now() + timedelta(days=31)).isoformat(),
            },
        )
        self.assertEqual(too_far.status_code, 400)

        # Reject doctor from another specialty
        wrong_specialty = self.post_json(
            "/api/patient/appointments/check-reschedule/",
            {
                "appointment_id": str(appointment.public_id),
                "doctor_id": other_doctor.pk,
                "desired_at": later_slot.isoformat(),
            },
        )
        self.assertEqual(wrong_specialty.status_code, 400)

        # Reject identical doctor and time
        no_change = self.post_json(
            "/api/patient/appointments/check-reschedule/",
            {
                "appointment_id": str(appointment.public_id),
                "doctor_id": self.doctor.pk,
                "desired_at": appointment.scheduled_at.isoformat(),
            },
        )
        self.assertEqual(no_change.status_code, 400)

        # Allow checking a later date with another doctor in the same specialty
        check_later = self.post_json(
            "/api/patient/appointments/check-reschedule/",
            {
                "appointment_id": str(appointment.public_id),
                "doctor_id": alternate_doctor.pk,
                "desired_at": later_slot.isoformat(),
            },
        )
        self.assertEqual(check_later.status_code, 200)
        self.assertEqual(check_later.json()["result"], "AVAILABLE_SELECTED_DOCTOR")
        self.assertEqual(
            check_later.json()["desired"]["doctor_id"], alternate_doctor.pk
        )

        # Confirm first reschedule (later date + alternate doctor)
        confirm_first = self.post_json(
            "/api/patient/appointments/confirm-reschedule/",
            {
                "appointment_id": str(appointment.public_id),
                "doctor_id": alternate_doctor.pk,
                "scheduled_at": later_slot.isoformat(),
            },
        )
        self.assertEqual(confirm_first.status_code, 200)
        first_data = confirm_first.json()["appointment"]
        self.assertEqual(first_data["reschedule_count"], 1)
        self.assertEqual(first_data["doctor"]["id"], alternate_doctor.pk)
        self.assertEqual(
            first_data["doctor"]["specialty_slug"], self.specialty.slug
        )

        # Second reschedule back to an earlier date still succeeds (count=2)
        earlier_slot = self.next_slot(days_ahead=2).replace(hour=10)
        confirm_second = self.post_json(
            "/api/patient/appointments/confirm-reschedule/",
            {
                "appointment_id": first_data["id"],
                "doctor_id": self.doctor.pk,
                "scheduled_at": earlier_slot.isoformat(),
            },
        )
        self.assertEqual(confirm_second.status_code, 200)
        second_data = confirm_second.json()["appointment"]
        self.assertEqual(second_data["reschedule_count"], 2)

        # Third reschedule is blocked by the 2-change limit
        third_check = self.post_json(
            "/api/patient/appointments/check-reschedule/",
            {
                "appointment_id": second_data["id"],
                "doctor_id": self.doctor.pk,
                "desired_at": self.next_slot(days_ahead=3).isoformat(),
            },
        )
        self.assertEqual(third_check.status_code, 409)


class VietnameseDatabaseSchemaTests(TestCase):
    def test_clinic_tables_and_columns_use_ascii_vietnamese_names(self):
        expected_tables = {
            Specialty: "chuyen_khoa",
            Doctor: "bac_si",
            DoctorSchedule: "lich_lam_viec",
            Patient: "benh_nhan",
            Appointment: "lich_hen",
            MedicalRecord: "ho_so_benh_an",
            PrescriptionItem: "chi_tiet_don_thuoc",
            PriorityAdjustmentLog: "nhat_ky_dieu_chinh_uu_tien",
            PatientAccessOtp: "ma_xac_thuc_otp",
        }

        with connection.cursor() as cursor:
            for model, expected_table in expected_tables.items():
                self.assertEqual(model._meta.db_table, expected_table)
                self.assertTrue(expected_table.isascii())
                actual_columns = {
                    column.name
                    for column in connection.introspection.get_table_description(
                        cursor, expected_table
                    )
                }
                expected_columns = {
                    field.column for field in model._meta.local_fields
                }
                self.assertSetEqual(actual_columns, expected_columns)
                self.assertTrue(all(column.isascii() for column in actual_columns))
