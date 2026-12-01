import hashlib
import hmac
import json
import secrets
import uuid
from datetime import datetime, time, timedelta
from json import JSONDecodeError

from django.contrib.auth import authenticate, login, logout
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import IntegrityError, transaction
from django.db.models import Case, IntegerField, Value, When
from django.http import JsonResponse
from django.utils import timezone
from django.utils.dateparse import parse_date, parse_datetime
from django.views.decorators.http import require_GET, require_POST, require_http_methods

from .models import (
    Appointment,
    Doctor,
    DoctorSchedule,
    MedicalRecord,
    Patient,
    PatientAccessOtp,
    PrescriptionItem,
    PriorityAdjustmentLog,
    Specialty,
)
from .phone_numbers import normalize_vietnamese_phone
from .services import (
    ACTIVE_APPOINTMENT_STATUSES,
    RescheduleError,
    build_clinic_analytics,
    check_and_suggest_reschedule,
    execute_reschedule,
    search_reschedule_options,
)


def _error(message, status=400):
    """Tạo phản hồi JSON chứa thông báo lỗi và mã trạng thái HTTP."""
    return JsonResponse({"error": message}, status=status)


def _body(request):
    """Đọc nội dung JSON của yêu cầu, chỉ chấp nhận đối tượng."""
    try:
        value = json.loads(request.body)
    except (JSONDecodeError, UnicodeDecodeError):
        return None
    return value if isinstance(value, dict) else None


def _otp_hash(phone, code):
    """Tạo mã băm HMAC cho OTP gắn với số điện thoại."""
    message = f"{phone}:{code}".encode("utf-8")
    return hmac.new(
        settings.SECRET_KEY.encode("utf-8"),
        message,
        hashlib.sha256,
    ).hexdigest()


def _deliver_patient_otp(phone, code):
    """In OTP ra terminal trong môi trường phát triển."""
    print(f"[DEV ONLY] Patient access OTP for {phone}: {code}", flush=True)


def _appointment_data(appointment):
    """Chuyển lịch hẹn thành dữ liệu JSON dùng chung cho các API."""
    return {
        "id": str(appointment.public_id),
        "status": appointment.status,
        "priority": appointment.priority,
        "scheduled_at": appointment.scheduled_at.isoformat(),
        "reschedule_count": appointment.reschedule_count,
        "previous_appointment_id": (
            str(appointment.previous_appointment.public_id)
            if appointment.previous_appointment_id
            else None
        ),
        "patient": {"name": appointment.patient.name},
        "doctor": {
            "id": appointment.doctor_id,
            "name": str(appointment.doctor),
            "specialty": appointment.doctor.specialty.name,
            "specialty_slug": appointment.doctor.specialty.slug,
        },
        "reason": appointment.reason,
    }


def _patient_age(patient, at_date=None):
    """Tính tuổi bệnh nhân tại ngày được chỉ định hoặc ngày hiện tại."""
    if patient.date_of_birth is None:
        return None
    at_date = at_date or timezone.localdate()
    return (
        at_date.year
        - patient.date_of_birth.year
        - ((at_date.month, at_date.day) < (patient.date_of_birth.month, patient.date_of_birth.day))
    )


def _slot_schedule(doctor, scheduled_at):
    """Tìm lịch làm việc của bác sĩ chứa khung giờ bắt đầu đã chọn."""
    local_start = timezone.localtime(scheduled_at)
    if local_start.second or local_start.microsecond:
        return None
    slot_time = local_start.time().replace(second=0, microsecond=0)
    schedules = DoctorSchedule.objects.filter(
        doctor=doctor,
        weekday=local_start.weekday(),
        is_active=True,
        start_time__lte=slot_time,
        end_time__gt=slot_time,
    )
    for schedule in schedules:
        offset_minutes = (
            slot_time.hour * 60
            + slot_time.minute
            - schedule.start_time.hour * 60
            - schedule.start_time.minute
        )
        slot_end_minutes = (
            slot_time.hour * 60 + slot_time.minute + schedule.slot_duration_minutes
        )
        schedule_end_minutes = schedule.end_time.hour * 60 + schedule.end_time.minute
        if (
            offset_minutes >= 0
            and offset_minutes % schedule.slot_duration_minutes == 0
            and slot_end_minutes <= schedule_end_minutes
        ):
            return schedule
    return None


def _require_staff(request):
    """Kiểm tra yêu cầu có được gửi bởi tài khoản lễ tân hay không."""
    if not request.user.is_authenticated:
        return _error("Cần đăng nhập tài khoản nhân viên.", 401)
    if not request.user.is_staff:
        return _error("Bạn không có quyền thực hiện thao tác này.", 403)
    return None


def _require_queue_access(request):
    """Cho phép lễ tân hoặc bác sĩ đã liên kết truy cập hàng đợi."""
    if not request.user.is_authenticated:
        return _error("Cần đăng nhập tài khoản nhân viên.", 401)
    if not request.user.is_staff and getattr(
        request.user, "doctor_profile", None
    ) is None:
        return _error("Bạn không có quyền truy cập hàng đợi.", 403)
    return None


def _priority_for(appointment, now):
    """Xác định mức ưu tiên dựa trên độ tuổi, thai kỳ và giờ hẹn."""
    age = _patient_age(appointment.patient, timezone.localtime(now).date())
    if appointment.patient.is_pregnant or (age is not None and (age < 6 or age >= 65)):
        return Appointment.Priority.EMERGENCY
    difference = (now - appointment.scheduled_at).total_seconds() / 60
    if difference > 15:
        return Appointment.Priority.LATE
    if difference < -15:
        return Appointment.Priority.EARLY
    return Appointment.Priority.ON_TIME


def _record_data(record):
    """Chuyển bệnh án và đơn thuốc thành dữ liệu JSON."""
    return {
        "id": record.pk,
        "appointment_id": str(record.appointment.public_id),
        "date": timezone.localtime(record.appointment.scheduled_at).date().isoformat(),
        "time": timezone.localtime(record.appointment.scheduled_at).strftime("%H:%M"),
        "doctor": str(record.appointment.doctor),
        "specialty": record.appointment.doctor.specialty.name,
        "symptoms": record.symptoms,
        "diagnosis": record.diagnosis,
        "icd10": record.icd10_code,
        "notes": record.clinical_notes,
        "prescriptions": [
            {
                "name": item.medication_name,
                "dosage": item.dosage,
                "frequency": item.frequency,
                "duration": item.duration,
                "instructions": item.instructions,
            }
            for item in record.prescriptions.all()
        ],
    }


@require_GET
def specialties(_request):
    """Trả về danh sách chuyên khoa đang hoạt động."""
    data = [
        {"id": item.pk, "slug": item.slug, "name": item.name}
        for item in Specialty.objects.filter(is_active=True)
    ]
    return JsonResponse({"results": data})


@require_GET
def doctors(request):
    """Trả về bác sĩ đang hoạt động, có thể lọc theo chuyên khoa và tên."""
    queryset = Doctor.objects.filter(is_active=True, specialty__is_active=True).select_related(
        "specialty"
    )
    specialty = request.GET.get("specialty")
    search = request.GET.get("search", "").strip()
    if specialty:
        queryset = queryset.filter(specialty__slug=specialty)
    if search:
        queryset = queryset.filter(name__icontains=search)

    return JsonResponse(
        {
            "results": [
                {
                    "id": doctor.pk,
                    "name": str(doctor),
                    "specialty": doctor.specialty.name,
                    "specialty_slug": doctor.specialty.slug,
                    "rating": float(doctor.rating),
                    "review_count": doctor.review_count,
                    "years_experience": doctor.years_experience,
                    "avatar_url": doctor.avatar_url,
                }
                for doctor in queryset
            ]
        }
    )


@require_GET
def doctor_slots(request, doctor_id):
    """Liệt kê các khung giờ của bác sĩ và đánh dấu giờ còn trống."""
    try:
        doctor = Doctor.objects.select_related("specialty").get(
            pk=doctor_id, is_active=True
        )
    except Doctor.DoesNotExist:
        return _error("Không tìm thấy bác sĩ.", 404)

    start_text = request.GET.get("start_date")
    end_text = request.GET.get("end_date")
    start_date = parse_date(start_text) if start_text else timezone.localdate()
    if start_date is None:
        return _error("start_date phải có định dạng YYYY-MM-DD.")
    end_date = parse_date(end_text) if end_text else start_date + timedelta(days=30)
    if end_date is None:
        return _error("end_date phải có định dạng YYYY-MM-DD.")
    if end_date < start_date or (end_date - start_date).days > 30:
        return _error("Khoảng ngày phải nằm trong 30 ngày.")

    start_at = timezone.make_aware(datetime.combine(start_date, time.min))
    end_at = timezone.make_aware(datetime.combine(end_date + timedelta(days=1), time.min))
    booked = set(
        Appointment.objects.filter(
            doctor=doctor,
            scheduled_at__gte=start_at,
            scheduled_at__lt=end_at,
            status__in=ACTIVE_APPOINTMENT_STATUSES,
        )
        .values_list("scheduled_at", flat=True)
    )
    booked = {timezone.localtime(value) for value in booked}

    events = []
    current_date = start_date
    now = timezone.localtime()
    schedules = list(doctor.schedules.filter(is_active=True))
    while current_date <= end_date:
        for schedule in schedules:
            if schedule.weekday != current_date.weekday():
                continue
            start_minutes = schedule.start_time.hour * 60 + schedule.start_time.minute
            end_minutes = schedule.end_time.hour * 60 + schedule.end_time.minute
            slot_start = start_minutes
            while slot_start + schedule.slot_duration_minutes <= end_minutes:
                local_start = timezone.make_aware(
                    datetime.combine(
                        current_date,
                        time(slot_start // 60, slot_start % 60),
                    )
                )
                local_end = local_start + timedelta(
                    minutes=schedule.slot_duration_minutes
                )
                available = local_start > now and local_start not in booked
                events.append(
                    {
                        "id": f"{doctor.pk}-{local_start.isoformat()}",
                        "title": "Có thể đặt" if available else "Đã đặt",
                        "start": local_start.isoformat(),
                        "end": local_end.isoformat(),
                        "backgroundColor": "#198754" if available else "#dc3545",
                        "borderColor": "#198754" if available else "#dc3545",
                        "extendedProps": {
                            "available": available,
                            "doctorId": doctor.pk,
                        },
                    }
                )
                slot_start += schedule.slot_duration_minutes
        current_date += timedelta(days=1)
    return JsonResponse({"results": events})


def _create_appointment_from_payload(data):
    """Kiểm tra dữ liệu đặt khám và tạo bệnh nhân cùng lịch hẹn."""
    patient_data = data.get("patient")
    if not isinstance(patient_data, dict):
        return None, _error("Thiếu thông tin bệnh nhân.")
    name = str(patient_data.get("name", "")).strip()
    phone = str(patient_data.get("phone", "")).strip()
    normalized_phone = normalize_vietnamese_phone(phone)
    reason = str(patient_data.get("reason", "")).strip()
    email = str(patient_data.get("email", "")).strip()
    dob_raw = str(patient_data.get("date_of_birth") or "").strip()
    gender = str(patient_data.get("gender") or "").strip()
    is_pregnant_raw = patient_data.get("is_pregnant", False)
    if not name or not phone or not reason:
        return None, _error("Họ tên, số điện thoại và lý do khám là bắt buộc.")
    if normalized_phone is None:
        return None, _error("Số điện thoại phải là số Việt Nam hợp lệ.")
    if len(phone) > 20 or len(name) > 150 or len(reason) > 5000:
        return None, _error("Thông tin gửi lên vượt quá độ dài cho phép.")
    if email:
        try:
            validate_email(email)
        except ValidationError:
            return None, _error("Email không hợp lệ.")
    date_of_birth = None
    if dob_raw:
        date_of_birth = parse_date(dob_raw)
        if date_of_birth is None or date_of_birth > timezone.localdate():
            return None, _error("Ngày sinh không hợp lệ.")
    if gender and gender not in {
        Patient.Gender.MALE,
        Patient.Gender.FEMALE,
        Patient.Gender.OTHER,
    }:
        return None, _error("Giới tính không hợp lệ.")
    if not isinstance(is_pregnant_raw, bool):
        return None, _error("is_pregnant phải là giá trị boolean.")
    try:
        doctor_id = int(data.get("doctor_id"))
    except (TypeError, ValueError):
        return None, _error("doctor_id không hợp lệ.")
    scheduled_at = parse_datetime(str(data.get("scheduled_at", "")))
    if scheduled_at is None:
        return None, _error("scheduled_at phải là thời gian ISO hợp lệ.")
    if timezone.is_naive(scheduled_at):
        scheduled_at = timezone.make_aware(scheduled_at)
    now = timezone.now()
    if scheduled_at <= now or scheduled_at > now + timedelta(days=30):
        return None, _error("Chỉ nhận lịch hẹn trong 30 ngày tới.")

    try:
        with transaction.atomic():
            doctor = Doctor.objects.select_for_update().select_related("specialty").get(
                pk=doctor_id, is_active=True, specialty__is_active=True
            )
            if _slot_schedule(doctor, scheduled_at) is None:
                return None, _error("Khung giờ này không nằm trong lịch làm việc của bác sĩ.")
            if Appointment.objects.filter(
                doctor=doctor,
                scheduled_at=scheduled_at,
                status__in=ACTIVE_APPOINTMENT_STATUSES,
            ).exists():
                return None, _error("Khung giờ này vừa được đặt. Vui lòng chọn giờ khác.", 409)

            patient = Patient.objects.create(
                name=name,
                phone=normalized_phone,
                email=email,
                date_of_birth=date_of_birth,
                gender=gender,
                is_pregnant=is_pregnant_raw,
            )
            appointment = Appointment.objects.create(
                patient=patient,
                doctor=doctor,
                scheduled_at=scheduled_at,
                reason=reason,
            )
    except Doctor.DoesNotExist:
        return None, _error("Không tìm thấy bác sĩ.", 404)
    except IntegrityError:
        return None, _error("Khung giờ này vừa được đặt. Vui lòng chọn giờ khác.", 409)

    return (
        {
            "appointment": _appointment_data(appointment),
            "qr_token": str(appointment.qr_token),
            "manage_token": str(appointment.manage_token),
            "booking_code": str(appointment.manage_token),
        },
        None,
    )


@require_POST
def create_appointment(request):
    """API tiếp nhận yêu cầu đặt lịch khám mới."""
    data = _body(request)
    if data is None:
        return _error("Nội dung JSON không hợp lệ.")
    payload, error_response = _create_appointment_from_payload(data)
    if error_response:
        return error_response
    return JsonResponse(payload, status=201)


@require_GET
def manage_appointment_details(request, public_id):
    """Trả thông tin lịch hẹn khi mã quản lý hợp lệ."""
    token = request.headers.get("X-Appointment-Token", "")
    try:
        appointment = Appointment.objects.select_related(
            "patient", "doctor__specialty"
        ).get(public_id=public_id, manage_token=token)
    except (Appointment.DoesNotExist, ValidationError, ValueError):
        return _error("Không tìm thấy lịch hẹn hoặc mã quản lý không hợp lệ.", 404)
    return JsonResponse(
        {
            "appointment": _appointment_data(appointment),
            "qr_token": str(appointment.qr_token),
        }
    )


@require_POST
def cancel_appointment(request, public_id):
    """Hủy lịch hẹn bằng mã quản lý và làm mới các mã truy cập cũ."""
    data = _body(request)
    if data is None:
        return _error("Nội dung JSON không hợp lệ.")
    token = str(data.get("token", ""))
    try:
        with transaction.atomic():
            appointment = Appointment.objects.select_for_update().get(
                public_id=public_id,
                manage_token=token,
            )
            if appointment.status != Appointment.Status.CONFIRMED:
                return _error("Chỉ có thể hủy lịch hẹn đã xác nhận.", 409)
            if appointment.scheduled_at <= timezone.now():
                return _error("Không thể hủy lịch hẹn đã đến giờ khám.", 409)
            appointment.status = Appointment.Status.CANCELLED
            appointment.manage_token = uuid.uuid4()
            appointment.qr_token = uuid.uuid4()
            appointment.save(
                update_fields=("status", "manage_token", "qr_token", "updated_at")
            )
    except (Appointment.DoesNotExist, ValidationError, ValueError):
        return _error("Không tìm thấy lịch hẹn hoặc mã quản lý không hợp lệ.", 404)
    appointment = Appointment.objects.select_related(
        "patient", "doctor__specialty"
    ).get(pk=appointment.pk)
    return JsonResponse({"appointment": _appointment_data(appointment)})


@require_POST
def reschedule_appointment(request, public_id):
    """Đổi lịch hẹn hiện có sang thời gian mới bằng mã quản lý."""
    data = _body(request)
    if data is None:
        return _error("Nội dung JSON không hợp lệ.")
    token = str(data.get("token", data.get("booking_code", "")))
    scheduled_at = parse_datetime(str(data.get("scheduled_at", "")))
    if scheduled_at is None:
        return _error("scheduled_at phải là thời gian ISO hợp lệ.")
    if timezone.is_naive(scheduled_at):
        scheduled_at = timezone.make_aware(scheduled_at)
    try:
        appointment = execute_reschedule(
            appointment_id=public_id,
            phone=None,
            booking_code=token,
            new_doctor_id=None,
            desired_at=scheduled_at,
        )
    except RescheduleError as error:
        return _error(str(error), error.status)
    except IntegrityError:
        return _error("Khung giờ này vừa được đặt. Vui lòng chọn giờ khác.", 409)

    appointment = Appointment.objects.select_related(
        "patient", "doctor__specialty", "previous_appointment"
    ).get(pk=appointment.pk)
    return JsonResponse(
        {
            "appointment": _appointment_data(appointment),
            "manage_token": str(appointment.manage_token),
            "booking_code": str(appointment.manage_token),
            "qr_token": str(appointment.qr_token),
        }
    )


def _optional_doctor_id(data):
    """Đọc doctor_id tùy chọn và trả lỗi nếu giá trị không hợp lệ."""
    raw = data.get("doctor_id")
    if raw in (None, ""):
        return None, None
    try:
        return int(raw), None
    except (TypeError, ValueError):
        return None, _error("doctor_id không hợp lệ.")


@require_POST
def search_reschedule_slots(request):
    """Tìm các khung giờ đổi lịch phù hợp với lịch hẹn và bác sĩ chọn."""
    data = _body(request)
    if data is None:
        return _error("Nội dung JSON không hợp lệ.")
    doctor_id, doctor_error = _optional_doctor_id(data)
    if doctor_error:
        return doctor_error

    try:
        results = search_reschedule_options(
            appointment_id=data.get("appointment_id"),
            phone=str(data.get("phone", "")),
            booking_code=str(data.get("booking_code", "")),
            doctor_id=doctor_id,
        )
    except RescheduleError as error:
        return _error(str(error), error.status)
    return JsonResponse({"results": results})


@require_POST
def check_reschedule(request):
    """Kiểm tra giờ đổi lịch mong muốn và trả về các phương án phù hợp."""
    data = _body(request)
    if data is None:
        return _error("Nội dung JSON không hợp lệ.")
    desired_at = parse_datetime(str(data.get("desired_at", "")))
    if desired_at is None:
        return _error("desired_at phải là thời gian ISO hợp lệ.")
    if timezone.is_naive(desired_at):
        desired_at = timezone.make_aware(desired_at)
    doctor_id, doctor_error = _optional_doctor_id(data)
    if doctor_error:
        return doctor_error

    try:
        result = check_and_suggest_reschedule(
            appointment_id=data.get("appointment_id"),
            phone=str(data.get("phone", "")),
            booking_code=str(data.get("booking_code", "")),
            desired_at=desired_at,
            desired_doctor_id=doctor_id,
        )
    except RescheduleError as error:
        return _error(str(error), error.status)
    return JsonResponse(result)


@require_POST
def confirm_reschedule(request):
    """Xác nhận đổi lịch và xử lý xung đột khi khung giờ vừa được đặt."""
    data = _body(request)
    if data is None:
        return _error("Nội dung JSON không hợp lệ.")
    scheduled_at = parse_datetime(str(data.get("scheduled_at", "")))
    if scheduled_at is None:
        return _error("scheduled_at phải là thời gian ISO hợp lệ.")
    if timezone.is_naive(scheduled_at):
        scheduled_at = timezone.make_aware(scheduled_at)
    try:
        doctor_id = int(data.get("doctor_id"))
    except (TypeError, ValueError):
        return _error("doctor_id không hợp lệ.")

    try:
        appointment = execute_reschedule(
            appointment_id=data.get("appointment_id"),
            phone=str(data.get("phone", "")),
            booking_code=str(data.get("booking_code", "")),
            new_doctor_id=doctor_id,
            desired_at=scheduled_at,
        )
    except RescheduleError as error:
        return _error(str(error), error.status)
    except IntegrityError:
        return _error("Khung giờ này vừa được người khác đặt. Hãy chọn lại.", 409)

    appointment = Appointment.objects.select_related(
        "patient", "doctor__specialty", "previous_appointment"
    ).get(pk=appointment.pk)
    return JsonResponse(
        {
            "appointment": _appointment_data(appointment),
            "manage_token": str(appointment.manage_token),
            "booking_code": str(appointment.manage_token),
            "qr_token": str(appointment.qr_token),
        }
    )


@require_GET
def appointment_qr_details(request, public_id):
    """Trả thông tin và nội dung QR khi mã QR của lịch hẹn hợp lệ."""
    token = request.GET.get("token", "")
    try:
        appointment = Appointment.objects.select_related(
            "patient", "doctor__specialty"
        ).get(public_id=public_id, qr_token=token)
    except (Appointment.DoesNotExist, ValidationError, ValueError):
        return _error("Không tìm thấy lịch hẹn hoặc mã QR không hợp lệ.", 404)
    if appointment.status == Appointment.Status.CANCELLED:
        return _error("Lịch hẹn này đã bị hủy.", 410)

    return JsonResponse(
        {
            "appointment": _appointment_data(appointment),
            "qr_payload": json.dumps(
                {
                    "appointment_id": str(appointment.public_id),
                    "token": str(appointment.qr_token),
                }
            ),
        }
    )


@require_POST
def staff_login(request):
    """Đăng nhập nhân viên và điều hướng theo vai trò đã chọn."""
    data = _body(request)
    if data is None:
        return _error("Nội dung JSON không hợp lệ.")
    username = str(data.get("username", "")).strip()
    password = str(data.get("password", ""))
    role = data.get("role")
    if role not in ("doctor", "receptionist") or not username or not password:
        return _error("Vai trò và thông tin đăng nhập là bắt buộc.")

    user = authenticate(request, username=username, password=password)
    if user is None:
        return _error("Tên đăng nhập hoặc mật khẩu không đúng.", 401)
    if role == "doctor":
        if not Doctor.objects.filter(user=user, is_active=True).exists():
            return _error("Tài khoản chưa được liên kết với hồ sơ bác sĩ.", 403)
        destination = "/doctor/workspace.html"
    else:
        if not user.is_staff:
            return _error("Tài khoản không có quyền lễ tân.", 403)
        destination = "/receptionist/qr-scanner.html"

    login(request, user)
    request.session.set_expiry(1800)
    return JsonResponse({"redirect": destination})


@require_POST
def staff_logout(request):
    """Đăng xuất tài khoản nhân viên hiện tại."""
    logout(request)
    return JsonResponse({"ok": True})


@require_GET
def current_user(request):
    """Trả thông tin tài khoản và vai trò đang đăng nhập."""
    if not request.user.is_authenticated:
        return _error("Chưa đăng nhập.", 401)
    doctor = getattr(request.user, "doctor_profile", None)
    if doctor is not None:
        role = "doctor"
        doctor_id = doctor.pk
        display_name = str(doctor)
    elif request.user.is_staff:
        role = "receptionist"
        doctor_id = None
        display_name = request.user.get_username()
    else:
        role = "user"
        doctor_id = None
        display_name = request.user.get_username()
    return JsonResponse(
        {
            "username": request.user.get_username(),
            "role": role,
            "doctor_id": doctor_id,
            "display_name": display_name,
        }
    )


@require_POST
def check_in(request):
    """Xác nhận bệnh nhân đến khám bằng mã QR hợp lệ."""
    permission_error = _require_staff(request)
    if permission_error:
        return permission_error
    data = _body(request)
    if data is None:
        return _error("Nội dung JSON không hợp lệ.")
    try:
        public_id = data.get("appointment_id")
        with transaction.atomic():
            appointment = Appointment.objects.select_for_update().select_related(
                "patient", "doctor__specialty"
            ).get(public_id=public_id, qr_token=data.get("token"))
            if appointment.status != Appointment.Status.CONFIRMED:
                return _error("Lịch hẹn không ở trạng thái có thể check-in.", 409)

            now = timezone.now()
            appointment.status = Appointment.Status.CHECKED_IN
            appointment.check_in_at = now
            appointment.priority = _priority_for(appointment, now)
            appointment.save(
                update_fields=("status", "check_in_at", "priority", "updated_at")
            )
    except (Appointment.DoesNotExist, ValidationError, ValueError, TypeError):
        return _error("Mã QR không hợp lệ hoặc không tồn tại.", 404)
    return JsonResponse(
        {
            "appointment": _appointment_data(appointment),
            "check_in_at": appointment.check_in_at.isoformat(),
            "age": _patient_age(appointment.patient),
            "gender": appointment.patient.get_gender_display(),
            "is_pregnant": appointment.patient.is_pregnant,
        }
    )


@require_GET
def queue(request):
    """Trả danh sách bệnh nhân đang chờ theo quyền và bác sĩ được chọn."""
    permission_error = _require_queue_access(request)
    if permission_error:
        return permission_error
    queryset = Appointment.objects.filter(
        status=Appointment.Status.CHECKED_IN
    ).select_related("patient", "doctor__specialty")
    doctor_id = request.GET.get("doctor_id")
    current_doctor = getattr(request.user, "doctor_profile", None)
    if current_doctor is not None and not request.user.is_staff:
        if doctor_id and doctor_id != str(current_doctor.pk):
            return _error("Bác sĩ chỉ được xem hàng đợi của mình.", 403)
        doctor_id = str(current_doctor.pk)
    if doctor_id and doctor_id != "all":
        if not doctor_id.isdigit():
            return _error("doctor_id không hợp lệ.")
        queryset = queryset.filter(doctor_id=doctor_id)

    priority_order = {
        Appointment.Priority.EMERGENCY: 0,
        Appointment.Priority.ON_TIME: 1,
        Appointment.Priority.LATE: 2,
        Appointment.Priority.EARLY: 3,
    }
    appointments = queryset.order_by(
        Case(
            *[
                When(priority=priority, then=Value(order))
                for priority, order in priority_order.items()
            ],
            output_field=IntegerField(),
        ),
        "check_in_at",
    )
    results = []
    for index, appointment in enumerate(appointments):
        results.append(
            {
                **_appointment_data(appointment),
                "patient": {
                    "name": appointment.patient.name,
                    "age": _patient_age(appointment.patient),
                    "gender": appointment.patient.get_gender_display(),
                    "phone": appointment.patient.phone,
                },
                "doctor": {
                    "id": appointment.doctor_id,
                    "name": str(appointment.doctor),
                    "specialty": appointment.doctor.specialty.name,
                },
                "check_in_at": appointment.check_in_at.isoformat()
                if appointment.check_in_at
                else None,
                "wait_minutes": int(
                    (timezone.now() - appointment.check_in_at).total_seconds() // 60
                )
                if appointment.check_in_at
                else 0,
                "queue_position": index + 1,
            }
        )
    return JsonResponse({"results": results})


@require_POST
def call_patient(request, public_id):
    """Gọi bệnh nhân trong hàng đợi vào khám."""
    permission_error = _require_queue_access(request)
    if permission_error:
        return permission_error
    doctor = getattr(request.user, "doctor_profile", None)
    try:
        with transaction.atomic():
            appointment = (
                Appointment.objects.select_for_update()
                .select_related("patient", "doctor__specialty")
                .get(public_id=public_id)
            )
            if (
                doctor is not None
                and not request.user.is_staff
                and appointment.doctor_id != doctor.pk
            ):
                return _error(
                    "Bác sĩ chỉ được gọi bệnh nhân thuộc hàng đợi của mình.", 403
                )
            if appointment.status != Appointment.Status.CHECKED_IN:
                return _error("Bệnh nhân không ở trạng thái đang chờ gọi.", 409)
            appointment.status = Appointment.Status.IN_CONSULTATION
            appointment.called_at = timezone.now()
            appointment.save(update_fields=("status", "called_at", "updated_at"))
    except Appointment.DoesNotExist:
        return _error("Không tìm thấy bệnh nhân đang chờ.", 404)
    return JsonResponse({"appointment": _appointment_data(appointment)})


@require_POST
def adjust_priority(request, public_id):
    """Điều chỉnh mức ưu tiên của bệnh nhân và ghi lại lịch sử thay đổi."""
    permission_error = _require_staff(request)
    if permission_error:
        return permission_error
    data = _body(request)
    if data is None:
        return _error("Nội dung JSON không hợp lệ.")
    new_priority = data.get("priority")
    reason = str(data.get("reason", "")).strip()
    allowed = {
        Appointment.Priority.EMERGENCY,
        Appointment.Priority.ON_TIME,
        Appointment.Priority.LATE,
    }
    if new_priority not in allowed or len(reason) < 5:
        return _error("Mức ưu tiên hợp lệ và lý do tối thiểu 5 ký tự là bắt buộc.")
    try:
        with transaction.atomic():
            appointment = (
                Appointment.objects.select_for_update()
                .select_related("patient", "doctor__specialty")
                .get(public_id=public_id)
            )
            if appointment.status != Appointment.Status.CHECKED_IN:
                return _error("Chỉ có thể điều chỉnh ưu tiên cho bệnh nhân đang chờ.", 409)
            old_priority = appointment.priority
            appointment.priority = new_priority
            appointment.priority_reason = reason
            appointment.save(update_fields=("priority", "priority_reason", "updated_at"))
            PriorityAdjustmentLog.objects.create(
                appointment=appointment,
                old_priority=old_priority,
                new_priority=new_priority,
                reason=reason,
                changed_by=request.user,
            )
    except Appointment.DoesNotExist:
        return _error("Không tìm thấy bệnh nhân đang chờ.", 404)
    return JsonResponse({"appointment": _appointment_data(appointment)})


def _parse_bound_datetime(raw_value, end_of_day=False):
    """Chuyển ngày hoặc thời điểm lọc lịch thành mốc thời gian có múi giờ."""
    if not raw_value:
        return None
    parsed_date = parse_date(raw_value)
    if parsed_date is not None:
        boundary = time.max if end_of_day else time.min
        return timezone.make_aware(datetime.combine(parsed_date, boundary))
    parsed = parse_datetime(raw_value)
    if parsed is not None:
        return timezone.make_aware(parsed) if timezone.is_naive(parsed) else parsed
    return False


def _calendar_event_data(appointment):
    """Chuyển lịch hẹn thành sự kiện dùng trong lịch nhân viên."""
    colors = {
        Appointment.Status.CONFIRMED: "#198754",
        Appointment.Status.CHECKED_IN: "#ffc107",
        Appointment.Status.IN_CONSULTATION: "#0dcaf0",
        Appointment.Status.COMPLETED: "#0d6efd",
        Appointment.Status.CANCELLED: "#6c757d",
    }
    color = colors.get(appointment.status, "#6c757d")
    start_at = timezone.localtime(appointment.scheduled_at)
    end_at = start_at + timedelta(minutes=30)
    return {
        "id": str(appointment.public_id),
        "title": f"{appointment.doctor} - {appointment.patient.name}",
        "start": start_at.isoformat(),
        "end": end_at.isoformat(),
        "backgroundColor": color,
        "borderColor": color,
        "editable": appointment.status == Appointment.Status.CONFIRMED,
        "extendedProps": {
            "status": appointment.status,
            "status_label": appointment.get_status_display(),
            "priority": appointment.priority,
            "doctor_id": appointment.doctor_id,
            "doctor_name": str(appointment.doctor),
            "patient_name": appointment.patient.name,
            "patient_phone": appointment.patient.phone,
            "reason": appointment.reason,
        },
    }


@require_GET
def analytics(request):
    """Trả số liệu tổng quan theo ngày, tuần hoặc tháng."""
    permission_error = _require_staff(request)
    if permission_error:
        return permission_error
    view = request.GET.get("view", "day")
    if view not in ("day", "week", "month"):
        return _error("view phải là day, week hoặc month.")
    date_text = request.GET.get("date")
    target_date = parse_date(date_text) if date_text else timezone.localdate()
    if target_date is None:
        return _error("date phải có định dạng YYYY-MM-DD.")
    return JsonResponse(build_clinic_analytics(view, target_date))


@require_http_methods(["GET", "POST"])
def staff_appointments(request):
    """Liệt kê lịch hẹn theo bộ lọc hoặc tạo lịch hẹn với quyền nhân viên."""
    permission_error = _require_staff(request)
    if permission_error:
        return permission_error
    if request.method == "POST":
        data = _body(request)
        if data is None:
            return _error("Nội dung JSON không hợp lệ.")
        payload, error_response = _create_appointment_from_payload(data)
        if error_response:
            return error_response
        return JsonResponse(payload, status=201)

    start_at = _parse_bound_datetime(request.GET.get("start"))
    end_at = _parse_bound_datetime(request.GET.get("end"), end_of_day=True)
    if start_at is False or end_at is False:
        return _error("start và end phải là ngày hoặc thời gian ISO hợp lệ.")
    if start_at is None:
        start_at = timezone.make_aware(
            datetime.combine(timezone.localdate() - timedelta(days=7), time.min)
        )
    if end_at is None:
        end_at = timezone.make_aware(
            datetime.combine(timezone.localdate() + timedelta(days=30), time.max)
        )

    queryset = (
        Appointment.objects.filter(scheduled_at__gte=start_at, scheduled_at__lte=end_at)
        .exclude(status=Appointment.Status.RESCHEDULED)
        .select_related("patient", "doctor__specialty")
    )
    doctor_id = request.GET.get("doctor_id")
    if doctor_id and doctor_id != "all":
        if not doctor_id.isdigit():
            return _error("doctor_id không hợp lệ.")
        queryset = queryset.filter(doctor_id=doctor_id)
    return JsonResponse(
        {"results": [_calendar_event_data(item) for item in queryset]}
    )


@require_POST
def staff_reschedule_appointment(request, public_id):
    """Đổi ngày giờ hoặc bác sĩ của lịch hẹn do nhân viên quản lý."""
    permission_error = _require_staff(request)
    if permission_error:
        return permission_error
    data = _body(request)
    if data is None:
        return _error("Nội dung JSON không hợp lệ.")
    scheduled_at = parse_datetime(str(data.get("scheduled_at", "")))
    if scheduled_at is None:
        return _error("scheduled_at phải là thời gian ISO hợp lệ.")
    if timezone.is_naive(scheduled_at):
        scheduled_at = timezone.make_aware(scheduled_at)
    if scheduled_at <= timezone.now():
        return _error("Thời gian hẹn mới phải ở tương lai.")

    doctor_raw = data.get("doctor_id")
    try:
        with transaction.atomic():
            appointment = (
                Appointment.objects.select_for_update()
                .select_related("patient", "doctor__specialty")
                .get(public_id=public_id)
            )
            if appointment.status != Appointment.Status.CONFIRMED:
                return _error("Chỉ có thể đổi lịch hẹn đang ở trạng thái đã xác nhận.", 409)
            target_doctor_id = (
                int(doctor_raw) if doctor_raw is not None else appointment.doctor_id
            )
            doctor = Doctor.objects.select_for_update().select_related("specialty").get(
                pk=target_doctor_id, is_active=True, specialty__is_active=True
            )
            if _slot_schedule(doctor, scheduled_at) is None:
                return _error("Khung giờ này không nằm trong lịch làm việc của bác sĩ.")
            if (
                Appointment.objects.filter(
                    doctor=doctor,
                    scheduled_at=scheduled_at,
                    status__in=ACTIVE_APPOINTMENT_STATUSES,
                )
                .exclude(pk=appointment.pk)
                .exists()
            ):
                return _error("Khung giờ này đã có lịch hẹn khác.", 409)
            appointment.doctor = doctor
            appointment.scheduled_at = scheduled_at
            appointment.save(update_fields=("doctor", "scheduled_at", "updated_at"))
    except (Appointment.DoesNotExist, Doctor.DoesNotExist, ValueError, TypeError):
        return _error("Không tìm thấy lịch hẹn hoặc bác sĩ hợp lệ.", 404)
    except IntegrityError:
        return _error("Khung giờ này đã có lịch hẹn khác.", 409)

    return JsonResponse({"appointment": _appointment_data(appointment)})


@require_POST
def staff_cancel_appointment(request, public_id):
    """Hủy lịch hẹn đã xác nhận theo yêu cầu của nhân viên."""
    permission_error = _require_staff(request)
    if permission_error:
        return permission_error
    try:
        with transaction.atomic():
            appointment = (
                Appointment.objects.select_for_update()
                .select_related("patient", "doctor__specialty")
                .get(public_id=public_id)
            )
            if appointment.status != Appointment.Status.CONFIRMED:
                return _error("Chỉ có thể hủy lịch hẹn đang ở trạng thái đã xác nhận.", 409)
            appointment.status = Appointment.Status.CANCELLED
            appointment.manage_token = uuid.uuid4()
            appointment.qr_token = uuid.uuid4()
            appointment.save(
                update_fields=("status", "manage_token", "qr_token", "updated_at")
            )
    except Appointment.DoesNotExist:
        return _error("Không tìm thấy lịch hẹn.", 404)
    return JsonResponse({"appointment": _appointment_data(appointment)})


def _record_access_queryset(request):
    """Lọc bệnh án theo hồ sơ bệnh nhân hoặc bác sĩ đang đăng nhập."""
    if not request.user.is_authenticated:
        return None
    patient_profile = getattr(request.user, "patient_profile", None)
    if patient_profile is not None:
        return MedicalRecord.objects.filter(appointment__patient=patient_profile)
    doctor_profile = getattr(request.user, "doctor_profile", None)
    if doctor_profile is not None:
        return MedicalRecord.objects.filter(appointment__doctor=doctor_profile)
    return MedicalRecord.objects.none()


@require_GET
def medical_records(request):
    """Trả danh sách bệnh án mà tài khoản hiện tại được phép xem."""
    records = _record_access_queryset(request)
    if records is None:
        return _error("Cần đăng nhập để xem bệnh án.", 401)
    if not records.exists() and not (
        hasattr(request.user, "patient_profile")
        or hasattr(request.user, "doctor_profile")
    ):
        return _error("Tài khoản không có quyền xem bệnh án.", 403)
    return JsonResponse(
        {"results": [_record_data(record) for record in records.select_related(
            "appointment__patient",
            "appointment__doctor__specialty",
        ).prefetch_related("prescriptions")]}
    )


@require_GET
def medical_record_detail(request, record_id):
    """Trả chi tiết bệnh án thuộc phạm vi truy cập của tài khoản."""
    records = _record_access_queryset(request)
    if records is None:
        return _error("Cần đăng nhập để xem bệnh án.", 401)
    try:
        record = records.select_related(
            "appointment__patient",
            "appointment__doctor__specialty",
        ).prefetch_related("prescriptions").get(pk=record_id)
    except MedicalRecord.DoesNotExist:
        return _error("Không tìm thấy bệnh án.", 404)
    return JsonResponse({"record": _record_data(record)})


@require_POST
def request_patient_records_otp(request):
    """Tạo OTP để bệnh nhân xác thực truy cập bệnh án và lịch hẹn."""
    data = _body(request)
    if data is None:
        return _error("Nội dung JSON không hợp lệ.")
    phone = normalize_vietnamese_phone(str(data.get("phone", "")))
    if phone is None:
        return _error("Nhập số điện thoại Việt Nam hợp lệ.")
    if not settings.DEBUG or settings.OTP_DELIVERY_MODE != "console":
        return _error("Kênh gửi OTP chưa được cấu hình.", 503)

    now = timezone.now()
    client_ip = request.META.get("REMOTE_ADDR")
    recent = PatientAccessOtp.objects.filter(
        created_at__gte=now - timedelta(hours=1)
    )
    last_phone_otp = (
        PatientAccessOtp.objects.filter(phone_normalized=phone)
        .order_by("-created_at")
        .first()
    )
    if last_phone_otp and last_phone_otp.created_at > now - timedelta(seconds=60):
        return _error("Vui lòng đợi 60 giây trước khi yêu cầu mã mới.", 429)
    if client_ip and recent.filter(request_ip=client_ip).count() >= 10:
        return _error("Đã gửi quá nhiều yêu cầu. Vui lòng thử lại sau.", 429)

    PatientAccessOtp.objects.filter(
        phone_normalized=phone,
        consumed_at__isnull=True,
    ).update(consumed_at=now)
    PatientAccessOtp.objects.filter(
        created_at__lt=now - timedelta(days=1)
    ).delete()

    code = f"{secrets.randbelow(1_000_000):06d}"
    PatientAccessOtp.objects.create(
        phone_normalized=phone,
        code_hash=_otp_hash(phone, code),
        expires_at=now + timedelta(minutes=5),
        request_ip=client_ip,
    )
    _deliver_patient_otp(phone, code)
    return JsonResponse(
        {
            "message": "Mã xác thực sẽ hiển thị trong terminal Django đang chạy.",
            "retry_after": 60,
        }
    )


@require_POST
def verify_patient_records_otp(request):
    """Kiểm tra OTP và tạo phiên xác thực cho số điện thoại bệnh nhân."""
    data = _body(request)
    if data is None:
        return _error("Nội dung JSON không hợp lệ.")
    phone = normalize_vietnamese_phone(str(data.get("phone", "")))
    code = str(data.get("code", "")).strip()
    if phone is None or len(code) != 6 or not code.isdigit():
        return _error("Số điện thoại hoặc mã xác thực không hợp lệ.")

    now = timezone.now()
    with transaction.atomic():
        otp = (
            PatientAccessOtp.objects.select_for_update()
            .filter(phone_normalized=phone, consumed_at__isnull=True)
            .order_by("-created_at")
            .first()
        )
        if otp is None:
            return _error("Mã xác thực không hợp lệ hoặc đã hết hạn.", 400)
        if otp.expires_at <= now:
            otp.consumed_at = now
            otp.save(update_fields=("consumed_at",))
            return _error("Mã xác thực không hợp lệ hoặc đã hết hạn.", 400)
        if otp.attempts >= 5:
            return _error("Bạn đã nhập sai quá số lần cho phép. Hãy yêu cầu mã mới.", 429)

        otp.attempts += 1
        is_valid = hmac.compare_digest(otp.code_hash, _otp_hash(phone, code))
        if is_valid or otp.attempts >= 5:
            otp.consumed_at = now
        otp.save(update_fields=("attempts", "consumed_at"))
        if not is_valid:
            return _error("Mã xác thực không hợp lệ hoặc đã hết hạn.", 400)

    request.session.cycle_key()
    request.session["verified_patient_records_phone"] = phone
    request.session.set_expiry(15 * 60)
    return JsonResponse({"ok": True})


def _verified_phone_records(request):
    """Lấy các bệnh án thuộc số điện thoại đã xác thực trong phiên."""
    phone = request.session.get("verified_patient_records_phone")
    if not phone:
        return None
    return MedicalRecord.objects.filter(
        appointment__patient__phone_normalized=phone
    ).select_related(
        "appointment__patient",
        "appointment__doctor__specialty",
    ).prefetch_related("prescriptions")


@require_GET
def patient_records(request):
    """Trả danh sách bệnh án sau khi xác thực số điện thoại."""
    records = _verified_phone_records(request)
    if records is None:
        return _error("Vui lòng xác thực số điện thoại để xem bệnh án.", 401)
    return JsonResponse({"results": [_record_data(record) for record in records]})


@require_GET
def patient_record_detail(request, record_id):
    """Trả chi tiết bệnh án thuộc số điện thoại đã xác thực."""
    records = _verified_phone_records(request)
    if records is None:
        return _error("Vui lòng xác thực số điện thoại để xem bệnh án.", 401)
    try:
        record = records.get(pk=record_id)
    except MedicalRecord.DoesNotExist:
        return _error("Không tìm thấy bệnh án.", 404)
    return JsonResponse({"record": _record_data(record)})


@require_POST
def patient_records_logout(request):
    """Xóa thông tin xác thực bệnh nhân khỏi phiên hiện tại."""
    request.session.pop("verified_patient_records_phone", None)
    return JsonResponse({"ok": True})


def _verified_patient_phone(request):
    """Lấy số điện thoại bệnh nhân đã xác thực trong phiên."""
    return request.session.get("verified_patient_records_phone")


def _patient_appointment_for_verified_phone(request, public_id):
    """Tìm lịch hẹn chỉ khi thuộc số điện thoại đã xác thực."""
    phone = _verified_patient_phone(request)
    if not phone:
        return None, _error("Vui lòng xác thực số điện thoại để xem lịch hẹn.", 401)
    try:
        appointment = Appointment.objects.select_related(
            "patient", "doctor__specialty", "previous_appointment"
        ).get(
            public_id=public_id,
            patient__phone_normalized=phone,
        )
    except (Appointment.DoesNotExist, ValidationError, ValueError):
        return None, _error("Không tìm thấy lịch hẹn.", 404)
    return appointment, None


@require_GET
def patient_appointments(request):
    """Trả danh sách lịch hẹn thuộc số điện thoại đã xác thực."""
    phone = _verified_patient_phone(request)
    if not phone:
        return _error("Vui lòng xác thực số điện thoại để xem lịch hẹn.", 401)

    appointments = (
        Appointment.objects.filter(patient__phone_normalized=phone)
        .select_related("patient", "doctor__specialty", "previous_appointment")
        .order_by("-scheduled_at", "-created_at")
    )
    return JsonResponse(
        {"results": [_appointment_data(item) for item in appointments]}
    )


@require_GET
def patient_appointment_qr_details(request, public_id):
    """Trả thông tin QR của lịch hẹn thuộc bệnh nhân đã xác thực."""
    appointment, error_response = _patient_appointment_for_verified_phone(
        request, public_id
    )
    if error_response:
        return error_response
    if appointment.status == Appointment.Status.CANCELLED:
        return _error("Lịch hẹn này đã bị hủy.", 410)

    return JsonResponse(
        {
            "appointment": _appointment_data(appointment),
            "qr_payload": json.dumps(
                {
                    "appointment_id": str(appointment.public_id),
                    "token": str(appointment.qr_token),
                }
            ),
        }
    )


@require_POST
def patient_cancel_appointment(request, public_id):
    """Hủy lịch hẹn của bệnh nhân đã xác thực qua OTP."""
    if _body(request) is None:
        return _error("Nội dung JSON không hợp lệ.")
    phone = _verified_patient_phone(request)
    if not phone:
        return _error("Vui lòng xác thực số điện thoại để quản lý lịch hẹn.", 401)

    try:
        with transaction.atomic():
            appointment = Appointment.objects.select_for_update().get(
                public_id=public_id,
                patient__phone_normalized=phone,
            )
            if appointment.status != Appointment.Status.CONFIRMED:
                return _error("Chỉ có thể hủy lịch hẹn đã xác nhận.", 409)
            if appointment.scheduled_at <= timezone.now():
                return _error("Không thể hủy lịch hẹn đã đến giờ khám.", 409)
            appointment.status = Appointment.Status.CANCELLED
            appointment.manage_token = uuid.uuid4()
            appointment.qr_token = uuid.uuid4()
            appointment.save(
                update_fields=("status", "manage_token", "qr_token", "updated_at")
            )
    except (Appointment.DoesNotExist, ValidationError, ValueError):
        return _error("Không tìm thấy lịch hẹn.", 404)

    appointment = Appointment.objects.select_related(
        "patient", "doctor__specialty", "previous_appointment"
    ).get(pk=appointment.pk)
    return JsonResponse({"appointment": _appointment_data(appointment)})


@require_POST
def patient_check_reschedule(request):
    """Kiểm tra yêu cầu đổi lịch của bệnh nhân đã xác thực."""
    data = _body(request)
    if data is None:
        return _error("Nội dung JSON không hợp lệ.")
    desired_at = parse_datetime(str(data.get("desired_at", "")))
    if desired_at is None:
        return _error("desired_at phải là thời gian ISO hợp lệ.")
    if timezone.is_naive(desired_at):
        desired_at = timezone.make_aware(desired_at)
    doctor_id, doctor_error = _optional_doctor_id(data)
    if doctor_error:
        return doctor_error

    appointment, error_response = _patient_appointment_for_verified_phone(
        request, data.get("appointment_id")
    )
    if error_response:
        return error_response
    try:
        result = check_and_suggest_reschedule(
            appointment_id=appointment.public_id,
            phone=appointment.patient.phone,
            booking_code=str(appointment.manage_token),
            desired_at=desired_at,
            desired_doctor_id=doctor_id,
        )
    except RescheduleError as error:
        return _error(str(error), error.status)
    return JsonResponse(result)


@require_POST
def patient_search_reschedule_slots(request):
    """Tìm giờ trống đổi lịch cho bệnh nhân đã xác thực."""
    data = _body(request)
    if data is None:
        return _error("Nội dung JSON không hợp lệ.")
    doctor_id, doctor_error = _optional_doctor_id(data)
    if doctor_error:
        return doctor_error

    appointment, error_response = _patient_appointment_for_verified_phone(
        request, data.get("appointment_id")
    )
    if error_response:
        return error_response
    try:
        results = search_reschedule_options(
            appointment_id=appointment.public_id,
            phone=None,
            booking_code=str(appointment.manage_token),
            doctor_id=doctor_id,
        )
    except RescheduleError as error:
        return _error(str(error), error.status)
    return JsonResponse({"results": results})


@require_POST
def patient_confirm_reschedule(request):
    """Xác nhận đổi lịch cho bệnh nhân đã xác thực qua OTP."""
    data = _body(request)
    if data is None:
        return _error("Nội dung JSON không hợp lệ.")
    scheduled_at = parse_datetime(str(data.get("scheduled_at", "")))
    if scheduled_at is None:
        return _error("scheduled_at phải là thời gian ISO hợp lệ.")
    if timezone.is_naive(scheduled_at):
        scheduled_at = timezone.make_aware(scheduled_at)
    try:
        doctor_id = int(data.get("doctor_id"))
    except (TypeError, ValueError):
        return _error("doctor_id không hợp lệ.")

    appointment, error_response = _patient_appointment_for_verified_phone(
        request, data.get("appointment_id")
    )
    if error_response:
        return error_response
    try:
        replacement = execute_reschedule(
            appointment_id=appointment.public_id,
            phone=appointment.patient.phone,
            booking_code=str(appointment.manage_token),
            new_doctor_id=doctor_id,
            desired_at=scheduled_at,
        )
    except RescheduleError as error:
        return _error(str(error), error.status)
    except IntegrityError:
        return _error("Khung giờ này vừa được người khác đặt. Hãy chọn lại.", 409)

    replacement = Appointment.objects.select_related(
        "patient", "doctor__specialty", "previous_appointment"
    ).get(pk=replacement.pk)
    return JsonResponse({"appointment": _appointment_data(replacement)})


@require_POST
def save_medical_record(request):
    """Lưu bệnh án và đơn thuốc cho lượt khám bác sĩ đang xử lý."""
    if not request.user.is_authenticated:
        return _error("Cần đăng nhập tài khoản bác sĩ.", 401)
    doctor = getattr(request.user, "doctor_profile", None)
    if doctor is None or not doctor.is_active:
        return _error("Tài khoản chưa được liên kết với hồ sơ bác sĩ.", 403)
    data = _body(request)
    if data is None:
        return _error("Nội dung JSON không hợp lệ.")
    diagnosis = str(data.get("diagnosis", "")).strip()
    symptoms = str(data.get("symptoms", "")).strip()
    icd10_code = str(data.get("icd10_code", "")).strip()
    clinical_notes = str(data.get("clinical_notes", "")).strip()
    prescriptions = data.get("prescriptions", [])
    if not diagnosis or not isinstance(prescriptions, list):
        return _error("Chẩn đoán và danh sách đơn thuốc hợp lệ là bắt buộc.")
    if len(diagnosis) > 10000 or len(symptoms) > 10000 or len(clinical_notes) > 20000:
        return _error("Nội dung bệnh án vượt quá độ dài cho phép.")
    if len(prescriptions) > 30:
        return _error("Mỗi bệnh án chỉ hỗ trợ tối đa 30 loại thuốc.")
    validated_prescriptions = []
    for item in prescriptions:
        if not isinstance(item, dict):
            return _error("Mỗi đơn thuốc phải là một đối tượng JSON.")
        values = {
            "medication_name": str(item.get("name", "")).strip(),
            "dosage": str(item.get("dosage", "")).strip(),
            "frequency": str(item.get("frequency", "")).strip(),
            "duration": str(item.get("duration", "")).strip(),
            "instructions": str(item.get("instructions", "")).strip(),
        }
        if (
            not values["medication_name"]
            or not values["dosage"]
            or not values["frequency"]
            or not values["duration"]
        ):
            return _error(
                "Tên thuốc, liều lượng, tần suất và thời gian dùng là bắt buộc."
            )
        if (
            len(values["medication_name"]) > 255
            or len(values["dosage"]) > 100
            or len(values["frequency"]) > 100
            or len(values["duration"]) > 100
        ):
            return _error("Thông tin thuốc vượt quá độ dài cho phép.")
        validated_prescriptions.append(values)
    try:
        public_id = data.get("appointment_id")
        with transaction.atomic():
            appointment = Appointment.objects.select_for_update().get(
                public_id=public_id,
                doctor=doctor,
                status=Appointment.Status.IN_CONSULTATION,
            )
            record, _ = MedicalRecord.objects.update_or_create(
                appointment=appointment,
                defaults={
                    "symptoms": symptoms,
                    "diagnosis": diagnosis,
                    "icd10_code": icd10_code,
                    "clinical_notes": clinical_notes,
                },
            )
            record.prescriptions.all().delete()
            for item in validated_prescriptions:
                PrescriptionItem.objects.create(
                    medical_record=record,
                    medication_name=item["medication_name"],
                    dosage=item["dosage"],
                    frequency=str(item.get("frequency", "")).strip(),
                    duration=item["duration"],
                    instructions=item["instructions"],
                )
            appointment.status = Appointment.Status.COMPLETED
            appointment.save(update_fields=("status", "updated_at"))
    except (Appointment.DoesNotExist, ValidationError, ValueError, TypeError):
        return _error("Không tìm thấy lượt khám đang được bác sĩ xử lý.", 404)
    return JsonResponse({"record": _record_data(record)})
