import unicodedata

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from pages.models import Doctor


DEMO_DOCTOR_PASSWORD = "bs123"


def _doctor_username(name):
    """Chuyển tên bác sĩ thành tên đăng nhập chữ thường, không dấu, không khoảng trắng."""
    normalized_name = unicodedata.normalize(
        "NFKD",
        name.replace("Đ", "D").replace("đ", "d"),
    )
    return "".join(
        character.lower()
        for character in normalized_name
        if not unicodedata.combining(character) and character.isalnum()
    )


class Command(BaseCommand):
    help = "Create or reset a demo login account for every doctor profile."

    @transaction.atomic
    def handle(self, *args, **options):
        """Tạo hoặc cập nhật tài khoản cho từng bác sĩ và liên kết đúng hồ sơ."""
        doctors = list(
            Doctor.objects.select_related("specialty").order_by("pk")
        )
        if not doctors:
            raise CommandError(
                "Chưa có hồ sơ bác sĩ. Hãy chạy `python manage.py seed_demo` trước."
            )

        usernames_by_doctor = {
            doctor.pk: _doctor_username(doctor.name)
            for doctor in doctors
        }
        if any(not username for username in usernames_by_doctor.values()):
            raise CommandError(
                "Có tên bác sĩ không tạo được tên đăng nhập hợp lệ."
            )

        doctors_by_username = {}
        for doctor in doctors:
            username = usernames_by_doctor[doctor.pk]
            if username in doctors_by_username:
                other_doctor = doctors_by_username[username]
                raise CommandError(
                    "Tên đăng nhập bị trùng sau khi bỏ dấu: "
                    f"{other_doctor.name} và {doctor.name} -> {username}."
                )
            doctors_by_username[username] = doctor

        user_model = get_user_model()
        accounts = []
        for doctor in doctors:
            username = usernames_by_doctor[doctor.pk]
            user = user_model.objects.filter(username=username).first()
            if user is not None:
                linked_doctor = Doctor.objects.filter(user=user).first()
                if linked_doctor is None or linked_doctor.pk != doctor.pk:
                    raise CommandError(
                        f"Tên đăng nhập `{username}` đã được tài khoản khác sử dụng."
                    )
            else:
                user = user_model.objects.create_user(username=username)

            user.is_active = doctor.is_active and doctor.specialty.is_active
            user.is_staff = False
            user.is_superuser = False
            user.set_password(DEMO_DOCTOR_PASSWORD)
            user.save(
                update_fields=(
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "password",
                )
            )

            if doctor.user_id != user.pk:
                doctor.user = user
                doctor.save(update_fields=("user",))
            accounts.append(username)

        self.stdout.write(
            self.style.SUCCESS(
                f"Doctor accounts ready: {len(accounts)} account(s) "
                f"({', '.join(accounts)})."
            )
        )
