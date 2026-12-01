from django.contrib import admin

from .models import (
    Appointment,
    Doctor,
    DoctorSchedule,
    MedicalRecord,
    Patient,
    PrescriptionItem,
    PriorityAdjustmentLog,
    Specialty,
)


@admin.register(Specialty)
class SpecialtyAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}


class DoctorScheduleInline(admin.TabularInline):
    model = DoctorSchedule
    extra = 0


@admin.register(Doctor)
class DoctorAdmin(admin.ModelAdmin):
    list_display = ("name", "title", "specialty", "rating", "is_active")
    list_filter = ("specialty", "is_active")
    search_fields = ("name", "specialty__name")
    inlines = (DoctorScheduleInline,)


@admin.register(Patient)
class PatientAdmin(admin.ModelAdmin):
    list_display = ("name", "phone", "email", "created_at")
    search_fields = ("name", "phone", "email")


class PrescriptionItemInline(admin.TabularInline):
    model = PrescriptionItem
    extra = 0


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = (
        "public_id",
        "patient",
        "doctor",
        "scheduled_at",
        "status",
        "priority",
    )
    list_filter = ("status", "priority", "doctor__specialty")
    search_fields = ("patient__name", "patient__phone", "public_id")
    readonly_fields = ("public_id", "qr_token", "created_at", "updated_at")
    date_hierarchy = "scheduled_at"


@admin.register(MedicalRecord)
class MedicalRecordAdmin(admin.ModelAdmin):
    list_display = ("appointment", "diagnosis", "icd10_code", "created_at")
    search_fields = (
        "appointment__patient__name",
        "appointment__doctor__name",
        "diagnosis",
        "icd10_code",
    )
    inlines = (PrescriptionItemInline,)


@admin.register(PriorityAdjustmentLog)
class PriorityAdjustmentLogAdmin(admin.ModelAdmin):
    list_display = (
        "appointment",
        "old_priority",
        "new_priority",
        "changed_by",
        "created_at",
    )
    readonly_fields = (
        "appointment",
        "old_priority",
        "new_priority",
        "reason",
        "changed_by",
        "created_at",
    )

    def has_add_permission(self, request):
        """Không cho tạo nhật ký điều chỉnh ưu tiên thủ công trong admin."""
        return False

    def has_change_permission(self, request, obj=None):
        """Không cho sửa nhật ký điều chỉnh ưu tiên sau khi đã ghi."""
        return False
