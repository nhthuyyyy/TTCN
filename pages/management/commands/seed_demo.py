from datetime import datetime, time, timedelta

from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.utils import timezone

from pages.models import (
    Appointment,
    Doctor,
    DoctorSchedule,
    MedicalRecord,
    Patient,
    PrescriptionItem,
    Specialty,
)


SPECIALTIES = (
    ("cardiology", "Tim mạch"),
    ("dentistry", "Nha khoa"),
    ("orthopedics", "Chấn thương chỉnh hình"),
    ("pediatrics", "Nhi khoa"),
    ("dermatology", "Da liễu"),
    ("general", "Khám tổng quát"),
)

DOCTORS = (
    ("Nguyễn Văn A", "cardiology", 15, "4.5", 128, 12),
    ("Trần Thị B", "cardiology", 12, "5.0", 89, 47),
    ("Lê Văn C", "dentistry", 8, "4.2", 64, 33),
    ("Phạm Thị D", "orthopedics", 10, "4.7", 52, 12),
    ("Hoàng Minh E", "pediatrics", 9, "4.8", 73, 47),
    ("Võ Thị F", "dermatology", 7, "4.6", 41, 33),
    ("Đặng Quốc G", "general", 11, "4.4", 58, 68),
)


class Command(BaseCommand):
    help = "Create or update fake clinic catalog and a demo appointment."

    def add_arguments(self, parser):
        """Khai báo tùy chọn tạo thêm tài khoản và dữ liệu demo cho nhân viên."""
        parser.add_argument(
            "--with-demo-accounts",
            action="store_true",
            help="Also seed demo receptionist/doctor login accounts and sample queue/record data.",
        )

    def handle(self, *args, **options):
        """Tạo hoặc cập nhật chuyên khoa, bác sĩ, lịch làm việc và lịch mẫu."""
        specialties = {
            slug: Specialty.objects.update_or_create(
                slug=slug,
                defaults={"name": name, "is_active": True},
            )[0]
            for slug, name in SPECIALTIES
        }

        doctors = {}
        for name, specialty_slug, experience, rating, reviews, avatar in DOCTORS:
            doctor, _ = Doctor.objects.update_or_create(
                name=name,
                specialty=specialties[specialty_slug],
                defaults={
                    "title": "BS.",
                    "years_experience": experience,
                    "rating": rating,
                    "review_count": reviews,
                    "average_consultation_minutes": 30,
                    "avatar_url": f"https://i.pravatar.cc/100?img={avatar}",
                    "is_active": True,
                },
            )
            doctors[name] = doctor

            for weekday in range(6):
                for start_time, end_time in (
                    (time(8, 0), time(12, 0)),
                    (time(14, 0), time(18, 0)),
                ):
                    DoctorSchedule.objects.update_or_create(
                        doctor=doctor,
                        weekday=weekday,
                        start_time=start_time,
                        defaults={
                            "end_time": end_time,
                            "slot_duration_minutes": 30,
                            "is_active": True,
                        },
                    )

        patient, _ = Patient.objects.get_or_create(
            phone="0900000001",
            defaults={
                "name": "Nguyễn Văn Demo",
                "email": "demo.patient@example.test",
                "date_of_birth": datetime(1990, 1, 1).date(),
                "gender": Patient.Gender.MALE,
            },
        )
        doctor = doctors["Nguyễn Văn A"]
        now = timezone.localtime()
        appointment = (
            Appointment.objects.filter(
                patient=patient,
                doctor=doctor,
                status=Appointment.Status.CONFIRMED,
                scheduled_at__gte=now,
            )
            .order_by("scheduled_at")
            .first()
        )

        if appointment is None:
            visit_date = timezone.localdate() + timedelta(days=1)
            while visit_date.weekday() == 6:
                visit_date += timedelta(days=1)
            appointment = Appointment.objects.create(
                patient=patient,
                doctor=doctor,
                scheduled_at=timezone.make_aware(
                    datetime.combine(visit_date, time(9, 0))
                ),
                reason="Lịch hẹn mẫu để kiểm thử hệ thống.",
            )

        if options["with_demo_accounts"]:
            self._seed_demo_accounts_and_records(doctors, patient)

        self.stdout.write(
            self.style.SUCCESS(
                f"Demo data ready: {len(specialties)} specialties, "
                f"{len(doctors)} doctors, appointment {appointment.public_id}."
            )
        )

    def _seed_demo_accounts_and_records(self, doctors, patient):
        """Tạo tài khoản bác sĩ/lễ tân demo cùng dữ liệu hàng đợi và bệnh án mẫu."""
        lead_doctor = doctors["Nguyễn Văn A"]
        call_command("create_demo_staff_accounts", verbosity=0)

        now = timezone.localtime()
        visit_date = timezone.localdate() + timedelta(days=1)
        while visit_date.weekday() == 6:
            visit_date += timedelta(days=1)

        if not Appointment.objects.filter(
            doctor=lead_doctor,
            status=Appointment.Status.CHECKED_IN,
        ).exists():
            priority_patient, _ = Patient.objects.get_or_create(
                phone="0900000002",
                defaults={
                    "name": "Bé Trần Minh Demo",
                    "date_of_birth": timezone.localdate() - timedelta(days=365 * 4),
                    "gender": Patient.Gender.MALE,
                },
            )
            Appointment.objects.get_or_create(
                doctor=lead_doctor,
                scheduled_at=timezone.make_aware(
                    datetime.combine(visit_date, time(10, 0))
                ),
                defaults={
                    "patient": priority_patient,
                    "status": Appointment.Status.CHECKED_IN,
                    "priority": Appointment.Priority.EMERGENCY,
                    "reason": "Sốt nhẹ, cần khám ưu tiên trẻ em.",
                    "check_in_at": now - timedelta(minutes=8),
                },
            )

        completed_apt, _ = Appointment.objects.get_or_create(
            doctor=lead_doctor,
            scheduled_at=timezone.make_aware(
                datetime.combine(visit_date - timedelta(days=2), time(9, 30))
            ),
            defaults={
                "patient": patient,
                "status": Appointment.Status.COMPLETED,
                "priority": Appointment.Priority.ON_TIME,
                "reason": "Tái khám huyết áp định kỳ.",
                "check_in_at": now - timedelta(days=2, minutes=15),
                "called_at": now - timedelta(days=2, minutes=5),
            },
        )
        record, record_created = MedicalRecord.objects.get_or_create(
            appointment=completed_apt,
            defaults={
                "symptoms": "Hơi chóng mặt buổi sáng",
                "diagnosis": "Tăng huyết áp độ 1 ổn định",
                "icd10_code": "I10",
                "clinical_notes": "Tiếp tục theo dõi huyết áp tại nhà.",
            },
        )
        if record_created:
            PrescriptionItem.objects.create(
                medical_record=record,
                medication_name="Amlodipine 5mg",
                dosage="1 viên",
                frequency="1 lần/ngày",
                duration="30 ngày",
                instructions="Uống buổi sáng sau ăn",
            )

        self.stdout.write(
            self.style.WARNING(
                "Demo doctor and receptionist accounts are ready."
            )
        )
