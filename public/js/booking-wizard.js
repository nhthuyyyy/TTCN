/**
 * Booking Wizard JavaScript - Patient Portal
 * Manages 3-step appointment booking flow
 * Fixed version - all template literals restored correctly
 */

// Wizard state
const wizardState = {
  currentStep: 1,
  selectedSpecialty: null,
  selectedDoctor: null,
  selectedSlot: null,
  calendar: null
};

// DOM elements (assigned after DOMContentLoaded)
let steps, progressSteps, specialtyButtons, doctorCards, loadingOverlay;

// Initialize on page load
document.addEventListener('DOMContentLoaded', () => {
  steps          = document.querySelectorAll('.wizard-step');
  progressSteps  = document.querySelectorAll('.progress-step .step');
  specialtyButtons = document.querySelectorAll('.specialty-btn');
  doctorCards    = document.querySelectorAll('.doctor-card');
  loadingOverlay = document.getElementById('loading-overlay');

  initSpecialtySelection();
  initDoctorSelection();
  initBookingConfirmation();
  initNavigationButtons();

  // Pre-fill from URL params (coming from doctor-search.html)
  const params = new URLSearchParams(window.location.search);
  if (params.get('doctor_id') && params.get('datetime')) {
    prefillFromParams(params);
  }
});

/* ─────────────────────────────────────────────
   STEP 1: Specialty Selection
───────────────────────────────────────────── */
function initSpecialtySelection() {
  specialtyButtons.forEach(btn => {
    btn.addEventListener('click', () => {
      specialtyButtons.forEach(b => b.classList.remove('active'));
      btn.classList.add('active');

      wizardState.selectedSpecialty = {
        id: btn.dataset.specialty,
        name: btn.querySelector('span').textContent.trim()
      };

      document.getElementById('next-step-1').disabled = false;
    });
  });

  document.getElementById('next-step-1').addEventListener('click', () => {
    if (wizardState.selectedSpecialty) {
      goToStep(2);
      loadDoctorsBySpecialty(wizardState.selectedSpecialty.id);
    }
  });
}

/* ─────────────────────────────────────────────
   STEP 2: Doctor & Calendar Selection
───────────────────────────────────────────── */
function initDoctorSelection() {
  // Delegate clicks on the doctor list (supports dynamically added cards)
  const doctorList = document.getElementById('doctor-list');
  if (!doctorList) return;

  doctorList.addEventListener('click', (e) => {
    const card = e.target.closest('.doctor-card');
    if (!card) return;

    // Highlight selected card
    document.querySelectorAll('.doctor-card').forEach(c => c.classList.remove('border-primary'));
    card.classList.add('border-primary');

    wizardState.selectedDoctor = {
      id: card.dataset.doctorId,
      name: card.querySelector('h6').textContent.trim(),
      specialty: wizardState.selectedSpecialty ? wizardState.selectedSpecialty.name : ''
    };
    wizardState.selectedSlot = null;
    document.getElementById('next-step-2').disabled = true;

    // Show calendar
    showCalendar(wizardState.selectedDoctor.id);
  });

  // Doctor search filter
  const searchInput = document.getElementById('doctor-search');
  if (searchInput) {
    searchInput.addEventListener('input', (e) => {
      const term = e.target.value.toLowerCase();
      document.querySelectorAll('.doctor-card').forEach(card => {
        const name = card.querySelector('h6') ? card.querySelector('h6').textContent.toLowerCase() : '';
        card.classList.toggle('d-none', !name.includes(term));
      });
    });
  }
}

/* Show FullCalendar with available slots */
function showCalendar(doctorId) {
  const calendarSection = document.getElementById('calendar-section');
  const calendarEl      = document.getElementById('calendar');
  if (!calendarSection || !calendarEl) return;

  calendarSection.classList.remove('d-none');

  if (wizardState.calendar) {
    wizardState.calendar.destroy();
    wizardState.calendar = null;
  }

  wizardState.calendar = new FullCalendar.Calendar(calendarEl, {
    initialView: 'timeGridWeek',
    locale: 'vi',
    headerToolbar: {
      left:  'prev,next today',
      center:'title',
      right: 'timeGridWeek,timeGridDay'
    },
    slotMinTime: '08:00:00',
    slotMaxTime: '18:00:00',
    allDaySlot:  false,
    slotDuration:'00:30:00',
    height:      'auto',
    events: async function(info, successCallback, failureCallback) {
      try {
        const endDateValue = new Date(info.endStr.slice(0, 10) + 'T00:00:00Z');
        endDateValue.setUTCDate(endDateValue.getUTCDate() - 1);
        const endDate = endDateValue.toISOString().slice(0, 10);
        const query = new URLSearchParams({
          start_date: info.startStr.slice(0, 10),
          end_date: endDate
        });
        const response = await clinicApi.get(
          '/api/doctors/' + doctorId + '/slots/?' + query.toString()
        );
        successCallback(response.results);
      } catch (error) {
        failureCallback(error);
        alert(error.message);
      }
    },

    eventClick: function(info) {
      const isAvailable = info.event.extendedProps.available;

      if (!isAvailable) {
        alert('Khung giờ này đã được đặt. Vui lòng chọn khung giờ khác.');
        return;
      }

      // Store selection
      wizardState.selectedSlot = {
        datetime: info.event.start,
        title:    info.event.title
      };

      // Reset highlight then mark selected
      document.querySelectorAll('.fc-event').forEach(el => {
        el.style.borderWidth = '1px';
        el.style.boxShadow   = '';
      });
      info.el.style.borderWidth = '3px';
      info.el.style.boxShadow   = '0 0 0 2px #0d6efd';

      document.getElementById('next-step-2').disabled = false;
    }
  });

  wizardState.calendar.render();
  calendarSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

/* ─────────────────────────────────────────────
   STEP 3: Confirmation & Booking
───────────────────────────────────────────── */
function initBookingConfirmation() {
  const form = document.getElementById('patient-info-form');
  if (!form) return;

  form.addEventListener('submit', (e) => {
    e.preventDefault();
    if (form.checkValidity()) submitBooking();
    else form.classList.add('was-validated');
  });

  document.getElementById('confirm-booking').addEventListener('click', () => {
    if (form.checkValidity()) {
      submitBooking();
    } else {
      form.classList.add('was-validated');
    }
  });
}

async function submitBooking() {
  if (!wizardState.selectedDoctor || !wizardState.selectedSlot) {
    alert('Vui lòng chọn bác sĩ và khung giờ khám.');
    return;
  }
  showLoading();

  try {
    const response = await clinicApi.post('/api/appointments/', {
      doctor_id: wizardState.selectedDoctor.id,
      scheduled_at: new Date(wizardState.selectedSlot.datetime).toISOString(),
      patient: {
        name: document.getElementById('patient-name').value.trim(),
        phone: document.getElementById('patient-phone').value.trim(),
        email: document.getElementById('patient-email').value.trim(),
        date_of_birth: document.getElementById('patient-dob').value || null,
        is_pregnant: document.getElementById('patient-pregnant').checked,
        reason: document.getElementById('appointment-reason').value.trim()
      }
    });
    let qrTokenSaved = false;
    try {
      sessionStorage.setItem('appointmentQrToken', response.qr_token);
      qrTokenSaved = true;
      patientAppointmentAccess.save(
        response.appointment.id,
        response.manage_token,
        response.qr_token
      );
    } catch (storageError) {
      console.error('Appointment access storage error:', storageError);
      if (qrTokenSaved) {
        alert(
          'Lịch đã được đặt. Trình duyệt không lưu được quyền quản lý lịch; ' +
          'hãy giữ mã QR xác nhận này.'
        );
        window.location.href =
          'qr-code.html?appointment_id=' +
          encodeURIComponent(response.appointment.id);
        return;
      }
      alert(
        'Lịch đã được đặt nhưng trình duyệt không lưu được mã QR. ' +
        'Mã lịch hẹn của bạn: ' + response.appointment.id
      );
      window.location.href = 'index.html';
      return;
    }
    window.location.href =
      'qr-code.html?appointment_id=' + encodeURIComponent(response.appointment.id);

  } catch (error) {
    console.error('Booking error:', error);
    alert(error.message || 'Có lỗi xảy ra khi đặt lịch. Vui lòng thử lại.');
  } finally {
    hideLoading();
  }
}

/* ─────────────────────────────────────────────
   Navigation
───────────────────────────────────────────── */
function initNavigationButtons() {
  document.getElementById('back-step-2').addEventListener('click', () => goToStep(1));
  document.getElementById('back-step-3').addEventListener('click', () => goToStep(2));

  document.getElementById('next-step-2').addEventListener('click', () => {
    if (wizardState.selectedSlot) {
      updateSummary();
      goToStep(3);
    } else {
      alert('Vui lòng chọn một khung giờ khám.');
    }
  });
}

function goToStep(stepNumber) {
  // Hide all steps
  steps.forEach(step => step.classList.remove('active'));

  // Show target step
  const targetStep = document.getElementById('step-' + stepNumber);
  if (targetStep) targetStep.classList.add('active');

  // Update progress bar
  progressSteps.forEach((step, index) => {
    step.classList.remove('active', 'completed');
    if (index < stepNumber - 1)      step.classList.add('completed');
    else if (index === stepNumber - 1) step.classList.add('active');
  });

  wizardState.currentStep = stepNumber;
  window.scrollTo({ top: 0, behavior: 'smooth' });
}

function updateSummary() {
  const specialtyEl = document.getElementById('summary-specialty');
  const doctorEl    = document.getElementById('summary-doctor');
  const datetimeEl  = document.getElementById('summary-datetime');

  if (specialtyEl) specialtyEl.textContent = wizardState.selectedSpecialty ? wizardState.selectedSpecialty.name : '-';
  if (doctorEl)    doctorEl.textContent    = wizardState.selectedDoctor    ? wizardState.selectedDoctor.name    : '-';
  if (datetimeEl)  datetimeEl.textContent  = wizardState.selectedSlot      ? formatDateTime(wizardState.selectedSlot.datetime) : '-';
}

/* Pre-fill from URL params (doctor-search.html redirect) */
async function prefillFromParams(params) {
  const doctorId = params.get('doctor_id');
  const datetime = new Date(params.get('datetime'));

  if (Number.isNaN(datetime.getTime())) return;
  try {
    const response = await clinicApi.get('/api/doctors/');
    const doctor = response.results.find((item) => String(item.id) === doctorId);
    if (!doctor) return;
    wizardState.selectedSpecialty = {
      id: doctor.specialty_slug,
      name: doctor.specialty
    };
    specialtyButtons.forEach((button) => {
      button.classList.toggle(
        'active',
        button.dataset.specialty === doctor.specialty_slug
      );
    });
    goToStep(2);
    await loadDoctorsBySpecialty(doctor.specialty_slug);
    const card = document.querySelector(
      '.doctor-card[data-doctor-id="' + doctor.id + '"]'
    );
    if (!card) return;
    card.click();
    wizardState.selectedSlot = { datetime, title: 'Đã chọn từ tìm kiếm' };
    document.getElementById('next-step-2').disabled = false;
    updateSummary();
    goToStep(3);
  } catch (error) {
    alert(error.message);
  }
}

/* ─────────────────────────────────────────────
   Load doctors (mock)
───────────────────────────────────────────── */
async function loadDoctorsBySpecialty(specialtyId) {
  showLoading();
  try {
    const query = new URLSearchParams({ specialty: specialtyId });
    const response = await clinicApi.get('/api/doctors/?' + query.toString());
    const doctorList = document.getElementById('doctor-list');
    doctorList.replaceChildren();

    response.results.forEach((doctor) => {
      const card = document.createElement('div');
      card.className = 'card doctor-card mb-3';
      card.dataset.doctorId = doctor.id;
      card.setAttribute('role', 'listitem');
      card.innerHTML = `
        <div class="card-body">
          <div class="d-flex gap-3 align-items-center">
            <div class="doctor-avatar bg-light rounded-circle d-flex align-items-center justify-content-center"
                 aria-hidden="true"><i class="bi bi-person-badge fs-3 text-primary"></i></div>
            <div class="flex-grow-1">
              <h6 class="mb-1"></h6>
              <p class="text-muted small mb-1"></p>
              <p class="text-muted small mb-0"></p>
            </div>
            <button type="button" class="btn btn-sm btn-outline-primary"
                    aria-label="Xem lịch bác sĩ">
              <i class="bi bi-calendar3"></i>
            </button>
          </div>
        </div>`;
      card.querySelector('h6').textContent = doctor.name;
      card.querySelectorAll('.text-muted')[0].textContent = doctor.specialty;
      card.querySelectorAll('.text-muted')[1].textContent =
        doctor.years_experience + ' năm kinh nghiệm · ' +
        doctor.rating + ' (' + doctor.review_count + ' đánh giá)';
      card.querySelector('button').setAttribute(
        'aria-label',
        'Xem lịch bác sĩ ' + doctor.name
      );
      doctorList.appendChild(card);
    });
  } catch (error) {
    alert(error.message);
  } finally {
    hideLoading();
  }
}

/* ─────────────────────────────────────────────
   Helpers
───────────────────────────────────────────── */
function formatDateTime(date) {
  const d       = new Date(date);
  const day     = String(d.getDate()).padStart(2, '0');
  const month   = String(d.getMonth() + 1).padStart(2, '0');
  const year    = d.getFullYear();
  const hours   = String(d.getHours()).padStart(2, '0');
  const minutes = String(d.getMinutes()).padStart(2, '0');
  return day + '/' + month + '/' + year + ' - ' + hours + ':' + minutes;
}

function showLoading() {
  if (loadingOverlay) loadingOverlay.classList.remove('d-none');
}

function hideLoading() {
  if (loadingOverlay) loadingOverlay.classList.add('d-none');
}
