from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import transaction


class Command(BaseCommand):
    help = "Create or reset demo accounts for all doctors and a receptionist."

    @transaction.atomic
    def handle(self, *args, **options):
        """Tạo tài khoản cho mọi bác sĩ cùng tài khoản lễ tân demo."""
        user_model = get_user_model()
        receptionist, _ = user_model.objects.get_or_create(username="letan1")
        receptionist.is_active = True
        receptionist.is_staff = True
        receptionist.is_superuser = False
        receptionist.set_password("lt123")
        receptionist.save(
            update_fields=("is_active", "is_staff", "is_superuser", "password")
        )

        call_command("create_doctor_accounts", verbosity=0)

        self.stdout.write(
            self.style.SUCCESS(
                "Demo receptionist account ready: letan1."
            )
        )
