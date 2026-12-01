import uuid
from datetime import datetime, time, timedelta

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from .models import Appointment, Doctor, DoctorSchedule
from .phone_numbers import normalize_vietnamese_phone


ACTIVE_APPOINTMENT_STATUSES = (
    Appointment.Status.CONFIRMED,
    Appointment.Status.CHECKED_IN,
    Appointment.Status.IN_CONSULTATION,
)
SLOT_DURATION_MINUTES = 30


class RescheduleError(Exception):
    def __init__(self, message, status=400):
        """Tạo lỗi nghiệp vụ đổi lịch kèm mã trạng thái HTTP."""
        super().__init__(message)
        self.status = status


def _authorized_appointment(appointment_id, phone, booking_code, lock=False):
    """Lấy lịch hẹn theo mã quản lý và kiểm tra số điện thoại nếu được cung cấp."""
    normalized_phone = None
    if phone is not None:
        normalized_phone = normalize_vietnamese_phone(phone)
        if normalized_phone is None:
            raise RescheduleError("Số điện thoại không hợp lệ.")
    if not booking_code:
        raise RescheduleError("Thiếu mã đặt lịch.", 404)

    queryset = Appointment.objects.select_related("patient", "doctor__specialty")
    if lock:
        queryset = queryset.select_for_update(of=("self",))
    filters = {
        "public_id": appointment_id,
        "manage_token": booking_code,
    }
    if normalized_phone:
        filters["patient__phone_normalized"] = normalized_phone
    try:
        return queryset.get(**filters)
    except (Appointment.DoesNotExist, ValidationError, ValueError):
        raise RescheduleError(
            "Không tìm thấy lịch hẹn hoặc thông tin xác thực không hợp lệ.",
            404,
        ) from None


def _validate_reschedule_request(appointment, desired_at, now):
    """Kiểm tra trạng thái, giới hạn và thời điểm yêu cầu đổi lịch."""
    if appointment.status != Appointment.Status.CONFIRMED:
        raise RescheduleError("Chỉ có thể đổi lịch hẹn đã xác nhận.", 409)
    if appointment.scheduled_at <= now:
        raise RescheduleError("Không thể đổi lịch hẹn đã đến giờ khám.", 409)
    if appointment.reschedule_count >= 2:
        raise RescheduleError("Lịch hẹn đã đạt giới hạn 2 lần đổi.", 409)
    if timezone.is_naive(desired_at):
        desired_at = timezone.make_aware(desired_at)
    if desired_at <= now or desired_at > now + timedelta(days=30):
        raise RescheduleError("Thời gian mới phải nằm trong 30 ngày tới.")
    return desired_at


def _schedule_for_slot(doctor, scheduled_at):
    """Tìm lịch làm việc có chứa slot 30 phút bắt đầu tại thời điểm đã chọn."""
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
        slot_duration_minutes=SLOT_DURATION_MINUTES,
    )
    for schedule in schedules:
        offset_minutes = (
            slot_time.hour * 60
            + slot_time.minute
            - schedule.start_time.hour * 60
            - schedule.start_time.minute
        )
        slot_end_minutes = (
            slot_time.hour * 60 + slot_time.minute + SLOT_DURATION_MINUTES
        )
        schedule_end_minutes = schedule.end_time.hour * 60 + schedule.end_time.minute
        if (
            offset_minutes >= 0
            and offset_minutes % SLOT_DURATION_MINUTES == 0
            and slot_end_minutes <= schedule_end_minutes
        ):
            return schedule
    return None


def _slot_is_available(doctor, scheduled_at, exclude_appointment_id=None):
    """Kiểm tra slot của bác sĩ chưa bị lịch hẹn đang hoạt động chiếm."""
    booked = Appointment.objects.filter(
        doctor=doctor,
        scheduled_at=scheduled_at,
        status__in=ACTIVE_APPOINTMENT_STATUSES,
    )
    if exclude_appointment_id is not None:
        booked = booked.exclude(pk=exclude_appointment_id)
    return not booked.exists()


def _same_specialty_doctors(appointment, desired_at, exclude_doctor_id=None):
    """Tìm bác sĩ cùng chuyên khoa còn nhận lịch đúng thời điểm mong muốn."""
    occupied_doctor_ids = Appointment.objects.filter(
        scheduled_at=desired_at,
        status__in=ACTIVE_APPOINTMENT_STATUSES,
    ).values_list("doctor_id", flat=True)
    excluded_id = exclude_doctor_id or appointment.doctor_id
    doctors = (
        Doctor.objects.filter(
            specialty_id=appointment.doctor.specialty_id,
            specialty__is_active=True,
            is_active=True,
        )
        .exclude(pk=excluded_id)
        .exclude(pk__in=occupied_doctor_ids)
        .prefetch_related("schedules")
        .order_by("name", "pk")
    )
    return [
        {"id": doctor.pk, "name": str(doctor)}
        for doctor in doctors
        if _schedule_for_slot(doctor, desired_at) is not None
    ]


def _nearest_slots(doctor, around_at, limit=3, exclude_at=None):
    """Tìm các slot trống gần thời điểm yêu cầu nhất của một bác sĩ."""
    now = timezone.now()
    earliest = now + timedelta(hours=1)
    latest = now + timedelta(days=30)
    local_now = timezone.localtime(now)
    local_latest = timezone.localtime(latest)
    schedules = list(
        doctor.schedules.filter(
            is_active=True,
            slot_duration_minutes=SLOT_DURATION_MINUTES,
        )
    )
    if not schedules:
        return []

    occupied = set(
        Appointment.objects.filter(
            doctor=doctor,
            scheduled_at__gt=earliest,
            scheduled_at__lte=latest,
            status__in=ACTIVE_APPOINTMENT_STATUSES,
        ).values_list("scheduled_at", flat=True)
    )
    occupied = {timezone.localtime(value) for value in occupied}
    local_excluded = timezone.localtime(exclude_at) if exclude_at else None

    candidates = set()
    current_date = local_now.date()
    while current_date <= local_latest.date():
        for schedule in schedules:
            if schedule.weekday != current_date.weekday():
                continue
            start_minute = schedule.start_time.hour * 60 + schedule.start_time.minute
            end_minute = schedule.end_time.hour * 60 + schedule.end_time.minute
            slot_minute = start_minute
            while slot_minute + SLOT_DURATION_MINUTES <= end_minute:
                candidate = timezone.make_aware(
                    datetime.combine(
                        current_date,
                        time(slot_minute // 60, slot_minute % 60),
                    )
                )
                if earliest < candidate <= latest:
                    candidates.add(candidate)
                slot_minute += SLOT_DURATION_MINUTES
        current_date += timedelta(days=1)

    available = [
        candidate
        for candidate in candidates
        if timezone.localtime(candidate) not in occupied
        and (local_excluded is None or timezone.localtime(candidate) != local_excluded)
    ]
    closest = sorted(
        available,
        key=lambda candidate: (abs((candidate - around_at).total_seconds()), candidate),
    )[:limit]
    return [
        {
            "doctor_id": doctor.pk,
            "doctor_name": str(doctor),
            "scheduled_at": candidate.isoformat(),
        }
        for candidate in sorted(closest)
    ]


def search_reschedule_options(
    appointment_id,
    phone,
    booking_code,
    doctor_id=None,
    limit=6,
):
    """Tìm các slot sớm nhất còn trống trong chuyên khoa của lịch hẹn."""
    appointment = _authorized_appointment(appointment_id, phone, booking_code)
    now = timezone.now()
    if appointment.status != Appointment.Status.CONFIRMED:
        raise RescheduleError("Chỉ có thể đổi lịch hẹn đã xác nhận.", 409)
    if appointment.scheduled_at <= now:
        raise RescheduleError("Không thể đổi lịch hẹn đã đến giờ khám.", 409)
    if appointment.reschedule_count >= 2:
        raise RescheduleError("Lịch hẹn đã đạt giới hạn 2 lần đổi.", 409)

    earliest = now + timedelta(hours=1)
    latest = now + timedelta(days=30)
    doctors = Doctor.objects.filter(
        specialty_id=appointment.doctor.specialty_id,
        specialty__is_active=True,
        is_active=True,
    ).prefetch_related("schedules").order_by("name", "pk")
    if doctor_id is not None:
        doctors = doctors.filter(pk=doctor_id)
        if not doctors.exists():
            raise RescheduleError(
                "Chỉ có thể tìm giờ với bác sĩ đang hoạt động cùng chuyên khoa.",
                404,
            )
    doctors = list(doctors)
    if not doctors:
        return []

    occupied_by_doctor = {}
    occupied_slots = Appointment.objects.filter(
        doctor_id__in=[doctor.pk for doctor in doctors],
        scheduled_at__gt=earliest,
        scheduled_at__lte=latest,
        status__in=ACTIVE_APPOINTMENT_STATUSES,
    ).exclude(pk=appointment.pk)
    for doctor_id_value, scheduled_at in occupied_slots.values_list(
        "doctor_id", "scheduled_at"
    ):
        occupied_by_doctor.setdefault(doctor_id_value, set()).add(
            timezone.localtime(scheduled_at)
        )

    local_earliest = timezone.localtime(earliest)
    local_latest = timezone.localtime(latest)
    local_current_appointment = timezone.localtime(appointment.scheduled_at)
    results = []
    current_date = local_earliest.date()
    while current_date <= local_latest.date():
        for doctor in doctors:
            for schedule in doctor.schedules.all():
                if (
                    not schedule.is_active
                    or schedule.weekday != current_date.weekday()
                    or schedule.slot_duration_minutes != SLOT_DURATION_MINUTES
                ):
                    continue
                slot_minute = (
                    schedule.start_time.hour * 60 + schedule.start_time.minute
                )
                end_minute = schedule.end_time.hour * 60 + schedule.end_time.minute
                while slot_minute + SLOT_DURATION_MINUTES <= end_minute:
                    candidate = timezone.make_aware(
                        datetime.combine(
                            current_date,
                            time(slot_minute // 60, slot_minute % 60),
                        )
                    )
                    local_candidate = timezone.localtime(candidate)
                    if (
                        earliest < candidate <= latest
                        and not (
                            doctor.pk == appointment.doctor_id
                            and local_candidate == local_current_appointment
                        )
                        and local_candidate
                        not in occupied_by_doctor.get(doctor.pk, set())
                    ):
                        results.append(
                            {
                                "doctor_id": doctor.pk,
                                "doctor_name": str(doctor),
                                "scheduled_at": candidate.isoformat(),
                            }
                        )
                    slot_minute += SLOT_DURATION_MINUTES
        current_date += timedelta(days=1)

    results.sort(
        key=lambda item: (
            item["scheduled_at"],
            item["doctor_name"].casefold(),
            item["doctor_id"],
        )
    )
    return results[:limit]


def check_and_suggest_reschedule(
    appointment_id,
    phone,
    booking_code,
    desired_at,
    desired_doctor_id=None,
):
    """Kiểm tra slot mong muốn và gợi ý bác sĩ hoặc giờ trống thay thế."""
    appointment = _authorized_appointment(appointment_id, phone, booking_code)
    now = timezone.now()
    desired_at = _validate_reschedule_request(appointment, desired_at, now)

    if desired_doctor_id is None:
        target_doctor = appointment.doctor
    else:
        try:
            target_doctor = Doctor.objects.select_related("specialty").get(
                pk=desired_doctor_id,
                is_active=True,
                specialty__is_active=True,
            )
        except (Doctor.DoesNotExist, ValidationError, ValueError):
            raise RescheduleError("Không tìm thấy bác sĩ đang nhận lịch.", 404) from None
        if target_doctor.specialty_id != appointment.doctor.specialty_id:
            raise RescheduleError("Chỉ có thể chuyển sang bác sĩ cùng chuyên khoa.")

    if (
        target_doctor.pk == appointment.doctor_id
        and desired_at == appointment.scheduled_at
    ):
        raise RescheduleError("Hãy chọn bác sĩ hoặc khung giờ khác với lịch hẹn hiện tại.")

    if _schedule_for_slot(target_doctor, desired_at) is None:
        raise RescheduleError(
            "Khung giờ mong muốn không thuộc lịch làm việc 30 phút của bác sĩ."
        )

    if _slot_is_available(
        target_doctor,
        desired_at,
        exclude_appointment_id=appointment.pk,
    ):
        result_code = (
            "AVAILABLE_SAME_DOCTOR"
            if target_doctor.pk == appointment.doctor_id
            else "AVAILABLE_SELECTED_DOCTOR"
        )
        return {
            "result": result_code,
            "desired": {
                "doctor_id": target_doctor.pk,
                "doctor_name": str(target_doctor),
                "scheduled_at": desired_at.isoformat(),
            },
            "same_specialty_doctors": [],
            "nearest_slots": [],
        }

    return {
        "result": "SLOT_FULL",
        "desired": {
            "doctor_id": target_doctor.pk,
            "doctor_name": str(target_doctor),
            "scheduled_at": desired_at.isoformat(),
        },
        "same_specialty_doctors": _same_specialty_doctors(
            appointment,
            desired_at,
            exclude_doctor_id=target_doctor.pk,
        ),
        "nearest_slots": _nearest_slots(
            target_doctor,
            desired_at,
            exclude_at=(
                appointment.scheduled_at
                if target_doctor.pk == appointment.doctor_id
                else None
            ),
        ),
    }


@transaction.atomic
def execute_reschedule(
    appointment_id,
    phone,
    booking_code,
    new_doctor_id,
    desired_at,
):
    """Đổi lịch trong transaction, khóa dữ liệu và tạo lịch sử lịch cũ."""
    now = timezone.now()
    appointment = _authorized_appointment(
        appointment_id,
        phone,
        booking_code,
        lock=True,
    )
    desired_at = _validate_reschedule_request(appointment, desired_at, now)
    if new_doctor_id is None:
        new_doctor_id = appointment.doctor_id

    try:
        doctor = Doctor.objects.select_for_update(of=("self",)).select_related(
            "specialty"
        ).get(
            pk=new_doctor_id,
            is_active=True,
            specialty__is_active=True,
        )
    except (Doctor.DoesNotExist, ValidationError, ValueError):
        raise RescheduleError("Không tìm thấy bác sĩ đang nhận lịch.", 404) from None

    if doctor.specialty_id != appointment.doctor.specialty_id:
        raise RescheduleError(
            "Chỉ có thể chuyển sang bác sĩ cùng chuyên khoa."
        )
    if doctor.pk == appointment.doctor_id and desired_at == appointment.scheduled_at:
        raise RescheduleError("Hãy chọn bác sĩ hoặc khung giờ khác với lịch hẹn hiện tại.")
    if _schedule_for_slot(doctor, desired_at) is None:
        raise RescheduleError(
            "Khung giờ mới không thuộc lịch làm việc 30 phút của bác sĩ."
        )
    if not _slot_is_available(
        doctor,
        desired_at,
        exclude_appointment_id=appointment.pk,
    ):
        raise RescheduleError(
            "Khung giờ vừa được người khác đặt. Hãy kiểm tra lại các gợi ý.",
            409,
        )

    next_reschedule_count = appointment.reschedule_count + 1
    appointment.status = Appointment.Status.RESCHEDULED
    appointment.reschedule_count = next_reschedule_count
    appointment.manage_token = uuid.uuid4()
    appointment.qr_token = uuid.uuid4()
    appointment.save(
        update_fields=(
            "status",
            "reschedule_count",
            "manage_token",
            "qr_token",
            "updated_at",
        )
    )

    return Appointment.objects.create(
        patient=appointment.patient,
        doctor=doctor,
        scheduled_at=desired_at,
        status=Appointment.Status.CONFIRMED,
        reason=appointment.reason,
        reschedule_count=next_reschedule_count,
        previous_appointment=appointment,
    )


def _date_range_for_view(view, target_date):
    """Tính ngày bắt đầu và kết thúc theo chế độ xem ngày, tuần hoặc tháng."""
    if view == "week":
        start_date = target_date - timedelta(days=target_date.weekday())
        return start_date, start_date + timedelta(days=6)
    if view == "month":
        start_date = target_date.replace(day=1)
        if start_date.month == 12:
            next_month = start_date.replace(year=start_date.year + 1, month=1, day=1)
        else:
            next_month = start_date.replace(month=start_date.month + 1, day=1)
        return start_date, next_month - timedelta(days=1)
    return target_date, target_date


def _scheduled_capacity_and_hours(start_date, end_date):
    """Tính tổng số slot và số phút làm việc trong khoảng ngày."""
    schedules = list(
        DoctorSchedule.objects.filter(
            is_active=True,
            doctor__is_active=True,
            doctor__specialty__is_active=True,
        )
    )
    total_slots = 0
    total_minutes = 0
    current = start_date
    while current <= end_date:
        weekday = current.weekday()
        for schedule in schedules:
            if schedule.weekday != weekday:
                continue
            span = (
                schedule.end_time.hour * 60
                + schedule.end_time.minute
                - schedule.start_time.hour * 60
                - schedule.start_time.minute
            )
            if span > 0:
                total_minutes += span
                total_slots += span // schedule.slot_duration_minutes
        current += timedelta(days=1)
    return total_slots, total_minutes


def build_clinic_analytics(view, target_date):
    """Tổng hợp lượt khám, thời gian chờ, công suất và số liệu hàng đợi."""
    start_date, end_date = _date_range_for_view(view, target_date)
    start_at = timezone.make_aware(datetime.combine(start_date, time.min))
    end_at = timezone.make_aware(datetime.combine(end_date + timedelta(days=1), time.min))
    excluded_statuses = (
        Appointment.Status.CANCELLED,
        Appointment.Status.RESCHEDULED,
    )
    appointments = list(
        Appointment.objects.filter(
            scheduled_at__gte=start_at,
            scheduled_at__lt=end_at,
        )
        .exclude(status__in=excluded_statuses)
        .select_related("doctor", "medical_record")
    )

    total_visits = len(appointments)
    wait_samples = [
        (item.called_at - item.check_in_at).total_seconds() / 60
        for item in appointments
        if item.check_in_at and item.called_at and item.called_at >= item.check_in_at
    ]
    avg_wait_minutes = (
        round(sum(wait_samples) / len(wait_samples), 1) if wait_samples else 0.0
    )

    consult_samples = []
    for item in appointments:
        try:
            record = item.medical_record
        except item._meta.model.medical_record.RelatedObjectDoesNotExist:
            record = None
        if record is not None and item.called_at and record.created_at >= item.called_at:
            consult_samples.append((record.created_at - item.called_at).total_seconds() / 60)

    active_doctors = list(
        Doctor.objects.filter(is_active=True, specialty__is_active=True).order_by(
            "name", "pk"
        )
    )
    if consult_samples:
        avg_consult_minutes = round(sum(consult_samples) / len(consult_samples), 1)
    elif active_doctors:
        avg_consult_minutes = round(
            sum(doc.average_consultation_minutes for doc in active_doctors)
            / len(active_doctors),
            1,
        )
    else:
        avg_consult_minutes = 0.0

    total_capacity, total_schedule_minutes = _scheduled_capacity_and_hours(
        start_date, end_date
    )
    utilization_pct = (
        min(100.0, round((total_visits / total_capacity) * 100, 1))
        if total_capacity > 0
        else 0.0
    )

    hours = [8, 9, 10, 11, 14, 15, 16, 17]
    hour_counts = {hour: 0 for hour in hours}
    for item in appointments:
        hour = timezone.localtime(item.scheduled_at).hour
        if hour in hour_counts:
            hour_counts[hour] += 1

    doctor_counts = {doc.pk: [0] * 7 for doc in active_doctors[:5]}
    for item in appointments:
        if item.doctor_id in doctor_counts:
            doctor_counts[item.doctor_id][timezone.localtime(item.scheduled_at).weekday()] += 1

    operating_hours = max(1.0, total_schedule_minutes / 60) if total_schedule_minutes else max(
        1.0, ((end_date - start_date).days + 1) * 8.0
    )
    arrival_rate = round(total_visits / operating_hours, 2)
    service_minutes = avg_consult_minutes if avg_consult_minutes > 0 else 15.0
    service_rate = round(60.0 / service_minutes, 2)
    rho = round(arrival_rate / service_rate, 2) if service_rate > 0 else 0.0
    if 0 < rho < 1 and service_rate > arrival_rate:
        queue_length = round(rho / (1 - rho), 1)
        wait_time = round((1 / (service_rate - arrival_rate)) * 60, 1)
    elif rho == 0:
        queue_length = 0.0
        wait_time = 0.0
    else:
        queue_length = None
        wait_time = None

    return {
        "view": view,
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "summary": {
            "total_visits": total_visits,
            "avg_wait_minutes": avg_wait_minutes,
            "avg_consultation_minutes": avg_consult_minutes,
            "utilization_pct": utilization_pct,
        },
        "hourly_density": {
            "labels": [f"{hour}:00" for hour in hours],
            "counts": [hour_counts[hour] for hour in hours],
        },
        "doctor_comparison": {
            "labels": ["T2", "T3", "T4", "T5", "T6", "T7", "CN"],
            "datasets": [
                {
                    "doctor_id": doc.pk,
                    "label": str(doc),
                    "counts": doctor_counts[doc.pk],
                }
                for doc in active_doctors[:5]
            ],
        },
        "mm1": {
            "arrival_rate": arrival_rate,
            "service_rate": service_rate,
            "rho": rho,
            "queue_length": queue_length,
            "wait_minutes": wait_time,
            "high_utilization": rho >= 0.8 or utilization_pct >= 80,
        },
    }
