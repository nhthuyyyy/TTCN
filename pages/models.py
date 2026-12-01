import uuid

from django.conf import settings
from django.db import models
from django.db.models import F, Q

from .phone_numbers import normalize_vietnamese_phone


class Specialty(models.Model):
    id = models.BigAutoField(primary_key=True, db_column="ma")
    slug = models.SlugField(unique=True, db_column="ma_slug")
    name = models.CharField(max_length=100, unique=True, db_column="ten")
    is_active = models.BooleanField(default=True, db_column="dang_hoat_dong")

    class Meta:
        ordering = ["name"]
        db_table = "chuyen_khoa"

    def __str__(self):
        """Trả tên chuyên khoa để hiển thị trong admin và giao diện."""
        return self.name


class Doctor(models.Model):
    id = models.BigAutoField(primary_key=True, db_column="ma")
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="doctor_profile",
        db_column="tai_khoan_id",
    )
    specialty = models.ForeignKey(
        Specialty,
        on_delete=models.PROTECT,
        related_name="doctors",
        db_column="chuyen_khoa_id",
    )
    name = models.CharField(max_length=150, db_column="ho_ten")
    title = models.CharField(max_length=50, blank=True, db_column="hoc_vi")
    years_experience = models.PositiveSmallIntegerField(
        default=0, db_column="so_nam_kinh_nghiem"
    )
    rating = models.DecimalField(
        max_digits=2, decimal_places=1, default=0, db_column="diem_danh_gia"
    )
    review_count = models.PositiveIntegerField(default=0, db_column="so_luot_danh_gia")
    average_consultation_minutes = models.PositiveSmallIntegerField(
        default=15, db_column="thoi_luong_kham_trung_binh_phut"
    )
    avatar_url = models.URLField(blank=True, db_column="duong_dan_anh_dai_dien")
    is_active = models.BooleanField(default=True, db_column="dang_hoat_dong")

    class Meta:
        ordering = ["name"]
        db_table = "bac_si"

    def __str__(self):
        """Trả chức danh và tên bác sĩ dưới dạng chuỗi hiển thị."""
        return f"{self.title} {self.name}".strip()


class DoctorSchedule(models.Model):
    id = models.BigAutoField(primary_key=True, db_column="ma")

    class Weekday(models.IntegerChoices):
        MONDAY = 0, "Thứ Hai"
        TUESDAY = 1, "Thứ Ba"
        WEDNESDAY = 2, "Thứ Tư"
        THURSDAY = 3, "Thứ Năm"
        FRIDAY = 4, "Thứ Sáu"
        SATURDAY = 5, "Thứ Bảy"
        SUNDAY = 6, "Chủ Nhật"

    doctor = models.ForeignKey(
        Doctor,
        on_delete=models.CASCADE,
        related_name="schedules",
        db_column="bac_si_id",
    )
    weekday = models.PositiveSmallIntegerField(
        choices=Weekday.choices, db_column="thu_trong_tuan"
    )
    start_time = models.TimeField(db_column="gio_bat_dau")
    end_time = models.TimeField(db_column="gio_ket_thuc")
    slot_duration_minutes = models.PositiveSmallIntegerField(
        default=30, db_column="thoi_luong_khung_phut"
    )
    is_active = models.BooleanField(default=True, db_column="dang_hoat_dong")

    class Meta:
        ordering = ["weekday", "start_time"]
        db_table = "lich_lam_viec"
        constraints = [
            models.UniqueConstraint(
                fields=["doctor", "weekday", "start_time"],
                name="unique_doctor_schedule_start",
            ),
            models.CheckConstraint(
                condition=Q(end_time__gt=F("start_time")),
                name="schedule_end_after_start",
            ),
            models.CheckConstraint(
                condition=Q(slot_duration_minutes__gt=0),
                name="schedule_slot_duration_positive",
            ),
        ]

    def __str__(self):
        """Trả tên bác sĩ và thứ làm việc của lịch."""
        return f"{self.doctor} - {self.get_weekday_display()}"


class Patient(models.Model):
    id = models.BigAutoField(primary_key=True, db_column="ma")

    class Gender(models.TextChoices):
        MALE = "male", "Nam"
        FEMALE = "female", "Nữ"
        OTHER = "other", "Khác"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="patient_profile",
        db_column="tai_khoan_id",
    )
    name = models.CharField(max_length=150, db_column="ho_ten")
    date_of_birth = models.DateField(
        null=True, blank=True, db_column="ngay_sinh"
    )
    gender = models.CharField(
        max_length=10, choices=Gender.choices, blank=True, db_column="gioi_tinh"
    )
    phone = models.CharField(max_length=20, db_index=True, db_column="so_dien_thoai")
    phone_normalized = models.CharField(
        max_length=20,
        blank=True,
        default="",
        db_index=True,
        db_column="so_dien_thoai_chuan_hoa",
    )
    email = models.EmailField(blank=True, db_column="email")
    address = models.TextField(blank=True, db_column="dia_chi")
    is_pregnant = models.BooleanField(default=False, db_column="dang_mang_thai")
    created_at = models.DateTimeField(auto_now_add=True, db_column="tao_luc")

    class Meta:
        ordering = ["name", "id"]
        db_table = "benh_nhan"

    def save(self, *args, **kwargs):
        """Chuẩn hóa số điện thoại trước khi lưu bệnh nhân."""
        self.phone_normalized = normalize_vietnamese_phone(self.phone) or ""
        update_fields = kwargs.get("update_fields")
        if update_fields is not None:
            kwargs["update_fields"] = set(update_fields) | {"phone_normalized"}
        super().save(*args, **kwargs)

    def __str__(self):
        """Trả tên và số điện thoại bệnh nhân để nhận diện bản ghi."""
        return f"{self.name} ({self.phone})"


class Appointment(models.Model):
    id = models.BigAutoField(primary_key=True, db_column="ma")

    class Status(models.TextChoices):
        CONFIRMED = "confirmed", "Đã xác nhận"
        CHECKED_IN = "checked_in", "Đã check-in"
        IN_CONSULTATION = "in_consultation", "Đang khám"
        COMPLETED = "completed", "Hoàn tất"
        CANCELLED = "cancelled", "Đã hủy"
        RESCHEDULED = "rescheduled", "Đã đổi lịch"

    class Priority(models.TextChoices):
        EMERGENCY = "emergency", "Ưu tiên"
        ON_TIME = "on_time", "Đúng giờ"
        LATE = "late", "Trễ giờ"
        EARLY = "early", "Đến sớm"

    public_id = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False,
        db_column="ma_cong_khai",
    )
    qr_token = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False,
        db_column="ma_bi_mat_qr",
    )
    manage_token = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False,
        db_column="ma_bi_mat_quan_ly",
    )
    reschedule_count = models.PositiveSmallIntegerField(
        default=0, db_column="so_lan_doi_lich"
    )
    previous_appointment = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="rescheduled_appointments",
        db_column="lich_hen_truoc_id",
    )
    patient = models.ForeignKey(
        Patient,
        on_delete=models.PROTECT,
        related_name="appointments",
        db_column="benh_nhan_id",
    )
    doctor = models.ForeignKey(
        Doctor,
        on_delete=models.PROTECT,
        related_name="appointments",
        db_column="bac_si_id",
    )
    scheduled_at = models.DateTimeField(db_index=True, db_column="thoi_gian_hen")
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.CONFIRMED,
        db_index=True,
        db_column="trang_thai",
    )
    priority = models.CharField(
        max_length=12,
        choices=Priority.choices,
        default=Priority.ON_TIME,
        db_column="muc_uu_tien",
    )
    priority_reason = models.CharField(
        max_length=255, blank=True, db_column="ly_do_uu_tien"
    )
    reason = models.TextField(db_column="ly_do_kham")
    check_in_at = models.DateTimeField(
        null=True, blank=True, db_column="thoi_gian_check_in"
    )
    called_at = models.DateTimeField(
        null=True, blank=True, db_column="thoi_gian_goi"
    )
    created_at = models.DateTimeField(auto_now_add=True, db_column="tao_luc")
    updated_at = models.DateTimeField(auto_now=True, db_column="cap_nhat_luc")

    class Meta:
        ordering = ["scheduled_at"]
        db_table = "lich_hen"
        constraints = [
            models.UniqueConstraint(
                fields=["doctor", "scheduled_at"],
                condition=~Q(
                    status__in=[
                        "cancelled",
                        "rescheduled",
                        "completed",
                    ]
                ),
                name="unique_active_doctor_appointment_slot",
            ),
        ]

    def __str__(self):
        """Trả mã công khai, bệnh nhân và thời điểm của lịch hẹn."""
        return f"{self.public_id} - {self.patient.name} - {self.scheduled_at}"


class MedicalRecord(models.Model):
    id = models.BigAutoField(primary_key=True, db_column="ma")

    appointment = models.OneToOneField(
        Appointment,
        on_delete=models.PROTECT,
        related_name="medical_record",
        db_column="lich_hen_id",
    )
    symptoms = models.TextField(blank=True, db_column="trieu_chung")
    diagnosis = models.TextField(db_column="chan_doan")
    icd10_code = models.CharField(max_length=10, blank=True, db_column="ma_icd10")
    clinical_notes = models.TextField(blank=True, db_column="ghi_chu_lam_sang")
    created_at = models.DateTimeField(auto_now_add=True, db_column="tao_luc")
    updated_at = models.DateTimeField(auto_now=True, db_column="cap_nhat_luc")

    class Meta:
        ordering = ["-appointment__scheduled_at"]
        db_table = "ho_so_benh_an"

    def __str__(self):
        """Trả tên bệnh nhân và phần đầu chẩn đoán của bệnh án."""
        return f"{self.appointment.patient.name} - {self.diagnosis[:60]}"


class PrescriptionItem(models.Model):
    id = models.BigAutoField(primary_key=True, db_column="ma")

    medical_record = models.ForeignKey(
        MedicalRecord,
        on_delete=models.CASCADE,
        related_name="prescriptions",
        db_column="ho_so_benh_an_id",
    )
    medication_name = models.CharField(max_length=255, db_column="ten_thuoc")
    dosage = models.CharField(max_length=100, db_column="lieu_dung")
    frequency = models.CharField(max_length=100, db_column="tan_suat")
    duration = models.CharField(max_length=100, db_column="thoi_gian_su_dung")
    instructions = models.TextField(blank=True, db_column="huong_dan_su_dung")

    class Meta:
        db_table = "chi_tiet_don_thuoc"

    def __str__(self):
        """Trả tên thuốc để hiển thị trong admin và giao diện."""
        return self.medication_name


class PriorityAdjustmentLog(models.Model):
    id = models.BigAutoField(primary_key=True, db_column="ma")

    appointment = models.ForeignKey(
        Appointment,
        on_delete=models.CASCADE,
        related_name="priority_logs",
        db_column="lich_hen_id",
    )
    old_priority = models.CharField(
        max_length=12,
        choices=Appointment.Priority.choices,
        db_column="muc_uu_tien_cu",
    )
    new_priority = models.CharField(
        max_length=12,
        choices=Appointment.Priority.choices,
        db_column="muc_uu_tien_moi",
    )
    reason = models.CharField(max_length=500, db_column="ly_do")
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        on_delete=models.SET_NULL,
        db_column="nguoi_dieu_chinh_id",
    )
    created_at = models.DateTimeField(auto_now_add=True, db_column="tao_luc")

    class Meta:
        ordering = ["-created_at"]
        db_table = "nhat_ky_dieu_chinh_uu_tien"

    def __str__(self):
        """Trả mã lịch hẹn cùng mức ưu tiên cũ và mới."""
        return f"{self.appointment_id}: {self.old_priority} -> {self.new_priority}"


class PatientAccessOtp(models.Model):
    id = models.BigAutoField(primary_key=True, db_column="ma")
    phone_normalized = models.CharField(
        max_length=20, db_index=True, db_column="so_dien_thoai_chuan_hoa"
    )
    code_hash = models.CharField(max_length=64, db_column="ma_bam")
    created_at = models.DateTimeField(auto_now_add=True, db_column="tao_luc")
    expires_at = models.DateTimeField(db_column="het_han_luc")
    attempts = models.PositiveSmallIntegerField(default=0, db_column="so_lan_thu")
    consumed_at = models.DateTimeField(
        null=True, blank=True, db_column="da_dung_luc"
    )
    request_ip = models.GenericIPAddressField(
        null=True, blank=True, db_column="dia_chi_ip"
    )

    class Meta:
        db_table = "ma_xac_thuc_otp"
        indexes = [
            models.Index(
                fields=["phone_normalized", "-created_at"],
                name="otp_phone_created_idx",
            ),
            models.Index(
                fields=["request_ip", "-created_at"],
                name="otp_ip_created_idx",
            ),
        ]
