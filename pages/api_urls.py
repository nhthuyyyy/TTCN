from django.urls import path

from . import api


urlpatterns = [
    path("specialties/", api.specialties, name="api-specialties"),
    path("doctors/", api.doctors, name="api-doctors"),
    path("doctors/<int:doctor_id>/slots/", api.doctor_slots, name="api-doctor-slots"),
    path("appointments/", api.create_appointment, name="api-create-appointment"),
    path(
        "appointments/manage/<uuid:public_id>/",
        api.manage_appointment_details,
        name="api-manage-appointment-details",
    ),
    path(
        "appointments/manage/<uuid:public_id>/cancel/",
        api.cancel_appointment,
        name="api-cancel-appointment",
    ),
    path(
        "appointments/manage/<uuid:public_id>/reschedule/",
        api.reschedule_appointment,
        name="api-reschedule-appointment",
    ),
    path(
        "appointments/check-reschedule/",
        api.check_reschedule,
        name="api-check-reschedule",
    ),
    path(
        "appointments/search-reschedule/",
        api.search_reschedule_slots,
        name="api-search-reschedule",
    ),
    path(
        "appointments/confirm-reschedule/",
        api.confirm_reschedule,
        name="api-confirm-reschedule",
    ),
    path(
        "appointments/qr/<uuid:public_id>/",
        api.appointment_qr_details,
        name="api-appointment-qr",
    ),
    path("check-in/", api.check_in, name="api-check-in"),
    path("auth/login/", api.staff_login, name="api-staff-login"),
    path("auth/logout/", api.staff_logout, name="api-staff-logout"),
    path("auth/me/", api.current_user, name="api-current-user"),
    path("queue/", api.queue, name="api-queue"),
    path("analytics/", api.analytics, name="api-analytics"),
    path(
        "staff/appointments/",
        api.staff_appointments,
        name="api-staff-appointments",
    ),
    path(
        "staff/appointments/<uuid:public_id>/reschedule/",
        api.staff_reschedule_appointment,
        name="api-staff-reschedule-appointment",
    ),
    path(
        "staff/appointments/<uuid:public_id>/cancel/",
        api.staff_cancel_appointment,
        name="api-staff-cancel-appointment",
    ),
    path(
        "queue/<uuid:public_id>/call/",
        api.call_patient,
        name="api-call-patient",
    ),
    path(
        "queue/<uuid:public_id>/priority/",
        api.adjust_priority,
        name="api-adjust-priority",
    ),
    path("medical-records/", api.medical_records, name="api-medical-records"),
    path(
        "medical-records/<int:record_id>/",
        api.medical_record_detail,
        name="api-medical-record-detail",
    ),
    path(
        "medical-records/finalize/",
        api.save_medical_record,
        name="api-save-medical-record",
    ),
    path(
        "patient/records/request-otp/",
        api.request_patient_records_otp,
        name="api-patient-records-request-otp",
    ),
    path(
        "patient/records/verify-otp/",
        api.verify_patient_records_otp,
        name="api-patient-records-verify-otp",
    ),
    path("patient/records/", api.patient_records, name="api-patient-records"),
    path(
        "patient/records/<int:record_id>/",
        api.patient_record_detail,
        name="api-patient-record-detail",
    ),
    path(
        "patient/records/logout/",
        api.patient_records_logout,
        name="api-patient-records-logout",
    ),
    path(
        "patient/appointments/",
        api.patient_appointments,
        name="api-patient-appointments",
    ),
    path(
        "patient/appointments/<uuid:public_id>/qr/",
        api.patient_appointment_qr_details,
        name="api-patient-appointment-qr",
    ),
    path(
        "patient/appointments/<uuid:public_id>/cancel/",
        api.patient_cancel_appointment,
        name="api-patient-appointment-cancel",
    ),
    path(
        "patient/appointments/check-reschedule/",
        api.patient_check_reschedule,
        name="api-patient-check-reschedule",
    ),
    path(
        "patient/appointments/search-reschedule/",
        api.patient_search_reschedule_slots,
        name="api-patient-search-reschedule",
    ),
    path(
        "patient/appointments/confirm-reschedule/",
        api.patient_confirm_reschedule,
        name="api-patient-confirm-reschedule",
    ),
]
