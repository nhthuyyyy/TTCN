(function () {
  const appointmentList = document.getElementById('appointment-list');
  const emptyState = document.getElementById('empty-state');
  const feedback = document.getElementById('feedback');
  const accessCard = document.getElementById('appointment-access-card');
  const phoneForm = document.getElementById('appointment-phone-form');
  const otpForm = document.getElementById('appointment-otp-form');
  const phoneInput = document.getElementById('appointment-phone');
  const otpInput = document.getElementById('appointment-otp');
  const sessionActions = document.getElementById('appointment-session-actions');
  let verifiedPhone = '';
  let resendTimer = null;

  function showMessage(message, type) {
    feedback.className = 'alert alert-' + (type || 'info');
    feedback.textContent = message;
  }

  function clearMessage() {
    feedback.className = 'alert d-none';
    feedback.textContent = '';
  }

  function showSessionExpired() {
    appointmentList.replaceChildren();
    emptyState.classList.add('d-none');
    sessionActions.classList.add('d-none');
    accessCard.classList.remove('d-none');
    phoneForm.classList.remove('d-none');
    otpForm.classList.add('d-none');
    verifiedPhone = '';
    showMessage('Phiên tra cứu đã hết hạn. Hãy xác thực lại số điện thoại.', 'warning');
  }

  function makeElement(tag, className, text) {
    const element = document.createElement(tag);
    if (className) element.className = className;
    if (text !== undefined) element.textContent = text;
    return element;
  }

  function localDateValue(date) {
    return [
      date.getFullYear(),
      String(date.getMonth() + 1).padStart(2, '0'),
      String(date.getDate()).padStart(2, '0')
    ].join('-');
  }

  function statusLabel(status) {
    return {
      confirmed: 'Đã xác nhận',
      checked_in: 'Đã check-in',
      in_consultation: 'Đang khám',
      completed: 'Đã hoàn tất',
      cancelled: 'Đã hủy',
      rescheduled: 'Đã đổi lịch'
    }[status] || 'Không xác định';
  }

  async function loadSameSpecialtyDoctors(appointment, doctorSelect) {
    if (!appointment.doctor.specialty_slug) {
      throw new Error('Thiếu thông tin chuyên khoa của lịch hẹn.');
    }
    const currentSelection = doctorSelect.value || String(appointment.doctor.id);
    const query = new URLSearchParams({
      specialty: appointment.doctor.specialty_slug
    });
    const response = await clinicApi.get('/api/doctors/?' + query.toString());
    if (!response.results || !response.results.length) {
      throw new Error('Không có bác sĩ hoạt động trong chuyên khoa này.');
    }
    doctorSelect.replaceChildren();
    response.results.forEach((doctor) => {
      const option = new Option(
        doctor.id === appointment.doctor.id
          ? doctor.name + ' (Hiện tại)'
          : doctor.name,
        String(doctor.id)
      );
      doctorSelect.add(option);
    });
    const hasPrevious = Array.from(doctorSelect.options).some(
      (opt) => opt.value === currentSelection
    );
    doctorSelect.value = hasPrevious
      ? currentSelection
      : String(appointment.doctor.id);
  }

  async function findAvailableSlots(
    appointment,
    doctorSelect,
    dateInput,
    select,
    message
  ) {
    select.replaceChildren(new Option('Đang tải khung giờ...', ''));
    select.disabled = true;
    message.textContent = '';
    message.className = 'small mt-2 mb-0';
    try {
      const date = dateInput.value;
      const doctorId = doctorSelect.value || String(appointment.doctor.id);
      if (!date) throw new Error('Vui lòng chọn ngày muốn đổi.');
      const query = new URLSearchParams({
        start_date: date,
        end_date: date
      });
      const response = await clinicApi.get(
        '/api/doctors/' + encodeURIComponent(doctorId) + '/slots/?' + query.toString()
      );
      const nowMs = Date.now();
      const currentMs = new Date(appointment.scheduled_at).getTime();
      const isSameDoctor = String(appointment.doctor.id) === String(doctorId);
      const slots = response.results.filter((slot) => {
        const slotMs = new Date(slot.start).getTime();
        if (slotMs <= nowMs) return false;
        if (isSameDoctor && slotMs === currentMs) return false;
        return slot.extendedProps.available;
      });
      select.replaceChildren(new Option(
        slots.length
          ? 'Chọn một giờ còn trống'
          : 'Không còn giờ trống trong ngày này',
        ''
      ));
      slots.forEach((slot) => {
        const time = new Date(slot.start).toLocaleTimeString('vi-VN', {
          hour: '2-digit',
          minute: '2-digit'
        });
        select.add(new Option(time, slot.start));
      });
      select.disabled = slots.length === 0;
      if (!slots.length) {
        message.textContent =
          'Hãy chọn ngày khác (trong 30 ngày tới) hoặc đổi sang bác sĩ khác cùng chuyên khoa.';
      }
    } catch (error) {
      select.replaceChildren(new Option('Không tải được khung giờ', ''));
      message.textContent = error.message;
    }
  }

  function appendRescheduleOption(
    container,
    appointmentId,
    candidate,
    label,
    onSelect
  ) {
    const option = makeElement(
      'label',
      'list-group-item d-flex align-items-start gap-2 py-3'
    );
    const radio = makeElement('input', 'form-check-input mt-1 flex-shrink-0');
    radio.type = 'radio';
    radio.name = 'reschedule-choice-' + appointmentId;
    radio.value = candidate.doctor_id + '|' + candidate.scheduled_at;
    radio.addEventListener('change', () => onSelect(candidate));
    option.append(
      radio,
      makeElement('span', '', label)
    );
    container.append(option);
  }

  function renderAppointment(appointment, access) {
    const card = makeElement('article', 'card appointment-card shadow-sm');
    const body = makeElement('div', 'card-body');
    const headingRow = makeElement(
      'div',
      'd-flex flex-wrap justify-content-between align-items-start gap-2'
    );
    const titleGroup = makeElement('div');
    titleGroup.append(
      makeElement('h2', 'h5 mb-1', appointment.doctor.name),
      makeElement('p', 'text-muted mb-2', appointment.doctor.specialty)
    );
    const status = makeElement(
      'span',
      'badge ' + (appointment.status === 'confirmed' ? 'text-bg-success' : 'text-bg-secondary'),
      statusLabel(appointment.status)
    );
    headingRow.append(titleGroup, status);

    const scheduledAt = new Date(appointment.scheduled_at);
    const rescheduleLimitReached = (appointment.reschedule_count || 0) >= 2;
    const details = makeElement('dl', 'row mb-3');
    details.append(
      makeElement('dt', 'col-sm-3', 'Ngày giờ'),
      makeElement('dd', 'col-sm-9', scheduledAt.toLocaleString('vi-VN')),
      makeElement('dt', 'col-sm-3', 'Lý do khám'),
      makeElement('dd', 'col-sm-9', appointment.reason)
    );
    const actions = makeElement(
      'div',
      'appointment-actions d-flex flex-wrap gap-2'
    );
    const cardFeedback = makeElement('p', 'small mt-2 mb-0');
    cardFeedback.classList.add('d-none');

    if (appointment.status === 'confirmed' && scheduledAt.getTime() > Date.now()) {
      if (rescheduleLimitReached) {
        cardFeedback.className = 'small mt-2 mb-0 text-muted';
        cardFeedback.textContent = 'Lịch hẹn đã đạt giới hạn đổi lịch.';
      }
      const qrButton = makeElement('button', 'btn btn-outline-primary');
      qrButton.type = 'button';
      qrButton.append(
        makeElement('i', 'bi bi-qr-code me-1'),
        document.createTextNode('Mở mã QR')
      );
      qrButton.addEventListener('click', () => {
        const query = new URLSearchParams({
          appointment_id: access.id,
          verified: '1'
        });
        window.location.href = 'qr-code.html?' + query.toString();
      });

      const rescheduleButton = makeElement('button', 'btn btn-outline-primary');
      rescheduleButton.type = 'button';
      rescheduleButton.textContent = 'Đổi ngày/giờ';
      rescheduleButton.disabled = rescheduleLimitReached;
      rescheduleButton.setAttribute('aria-expanded', 'false');
      const cancelButton = makeElement('button', 'btn btn-outline-danger');
      cancelButton.type = 'button';
      cancelButton.textContent = 'Hủy lịch';

      const panel = makeElement(
        'section',
        'reschedule-panel p-3 mt-3 d-none'
      );
      panel.id = 'reschedule-' + access.id;
      panel.setAttribute('aria-label', 'Chọn bác sĩ và khung giờ khám mới');
      rescheduleButton.setAttribute('aria-controls', panel.id);
      const panelTitle = makeElement(
        'h3',
        'h6',
        'Chọn bác sĩ và ngày/giờ mới (trong 30 ngày tới)'
      );
      const quickSearchHelp = makeElement(
        'p',
        'small text-muted mb-2',
        'Tìm tự động các khung giờ sớm nhất còn trống với bác sĩ hiện tại và bác sĩ cùng chuyên khoa. Lịch cũ chỉ đổi sau khi bạn xác nhận.'
      );
      const quickSearchButton = makeElement(
        'button',
        'btn btn-outline-success w-100'
      );
      quickSearchButton.type = 'button';
      quickSearchButton.textContent = 'Tìm giờ trống sớm nhất';
      const quickSearchFeedback = makeElement('p', 'small mt-2 mb-0');
      quickSearchFeedback.setAttribute('aria-live', 'polite');
      const quickResults = makeElement('div', 'list-group mt-2');
      quickResults.setAttribute('aria-live', 'polite');
      const doctorLabel = makeElement(
        'label',
        'form-label mt-2',
        'Bác sĩ (' + appointment.doctor.specialty + ')'
      );
      const doctorSelect = makeElement('select', 'form-select');
      doctorSelect.add(
        new Option(appointment.doctor.name + ' (Hiện tại)', String(appointment.doctor.id))
      );
      doctorLabel.appendChild(doctorSelect);

      const dateLabel = makeElement('label', 'form-label mt-3', 'Ngày khám mới');
      const dateInput = makeElement('input', 'form-control');
      dateInput.type = 'date';
      dateInput.min = localDateValue(new Date());
      const maxDate = new Date();
      maxDate.setDate(maxDate.getDate() + 30);
      dateInput.max = localDateValue(maxDate);
      const initialDate = localDateValue(scheduledAt);
      dateInput.value = initialDate > dateInput.max ? dateInput.max : initialDate;
      dateLabel.appendChild(dateInput);

      const slotLabel = makeElement(
        'label',
        'form-label mt-3',
        'Khung giờ mong muốn'
      );
      const slotSelect = makeElement('select', 'form-select');
      slotSelect.disabled = true;
      slotSelect.add(new Option('Đang chuẩn bị khung giờ...', ''));
      slotLabel.appendChild(slotSelect);
      const panelFeedback = makeElement('p', 'small mt-2 mb-0');
      panelFeedback.setAttribute('aria-live', 'polite');
      const confirmButton = makeElement('button', 'btn btn-primary mt-3');
      confirmButton.type = 'button';
      confirmButton.disabled = true;
      confirmButton.textContent = 'Xác nhận đổi lịch';
      panel.append(
        panelTitle,
        quickSearchHelp,
        quickSearchButton,
        quickSearchFeedback,
        quickResults,
        makeElement(
          'h4',
          'h6 border-top pt-3 mt-3',
          'Hoặc tự chọn bác sĩ, ngày và giờ'
        ),
        doctorLabel,
        dateLabel
      );
      panel.append(
        slotLabel,
        panelFeedback,
        confirmButton
      );

      let selectedCandidate = null;
      let doctorsLoaded = false;
      const resetSuggestions = () => {
        selectedCandidate = null;
        quickResults.replaceChildren();
        quickSearchFeedback.textContent = '';
        confirmButton.disabled = true;
      };

      const runQuickSearch = async () => {
        resetSuggestions();
        quickSearchButton.disabled = true;
        quickSearchFeedback.className = 'small mt-2 mb-0';
        quickSearchFeedback.textContent = 'Đang tìm giờ còn trống trong 30 ngày tới...';
        try {
          const searchBody = { appointment_id: access.id };
          const response = await clinicApi.post(
            '/api/patient/appointments/search-reschedule/',
            searchBody
          );
          if (!response.results.length) {
            quickSearchFeedback.textContent =
              'Chưa có giờ trống phù hợp trong 30 ngày tới. Lịch hiện tại vẫn được giữ.';
            return;
          }
          quickSearchFeedback.textContent =
            'Các giờ còn trống sớm nhất — chọn một phương án rồi xác nhận:';
          response.results.forEach((candidate) => {
            appendRescheduleOption(
              quickResults,
              access.id,
              candidate,
              new Date(candidate.scheduled_at).toLocaleString('vi-VN') +
                ' · ' + candidate.doctor_name,
              (choice) => {
                selectedCandidate = choice;
                confirmButton.disabled = false;
                quickSearchFeedback.textContent =
                  'Đã chọn giờ mới. Lịch cũ vẫn còn hiệu lực đến khi xác nhận đổi.';
              }
            );
          });
        } catch (error) {
          if (error.status === 401) {
            showSessionExpired();
            return;
          }
          quickSearchFeedback.className = 'small mt-2 mb-0 text-danger';
          quickSearchFeedback.textContent = error.message;
        } finally {
          quickSearchButton.disabled = false;
        }
      };

      const reloadSlots = () => {
        resetSuggestions();
        panelFeedback.className = 'small mt-2 mb-0';
        findAvailableSlots(
          appointment,
          doctorSelect,
          dateInput,
          slotSelect,
          panelFeedback
        );
      };

      rescheduleButton.addEventListener('click', async () => {
        const isHidden = panel.classList.toggle('d-none');
        rescheduleButton.setAttribute('aria-expanded', String(!isHidden));
        if (!isHidden) {
          if (!doctorsLoaded) {
            doctorsLoaded = true;
            try {
              await loadSameSpecialtyDoctors(appointment, doctorSelect);
            } catch (error) {
              showMessage(
                'Không tải được danh sách bác sĩ cùng chuyên khoa: ' + error.message,
                'warning'
              );
            }
          }
          reloadSlots();
        }
      });
      quickSearchButton.addEventListener('click', runQuickSearch);
      doctorSelect.addEventListener('change', reloadSlots);
      dateInput.addEventListener('change', reloadSlots);
      slotSelect.addEventListener('change', () => {
        resetSuggestions();
        if (!slotSelect.value) {
          panelFeedback.textContent = '';
          return;
        }
        selectedCandidate = {
          doctor_id: Number(doctorSelect.value),
          doctor_name: doctorSelect.selectedOptions[0].textContent,
          scheduled_at: slotSelect.value
        };
        confirmButton.disabled = false;
        panelFeedback.textContent =
          'Đã chọn giờ còn trống. Máy chủ sẽ kiểm tra lại khi bạn xác nhận.';
      });
      confirmButton.addEventListener('click', async () => {
        if (!selectedCandidate) return;
        confirmButton.disabled = true;
        panelFeedback.textContent = 'Đang xác nhận và cập nhật lịch...';
        try {
          const confirmBody = {
            appointment_id: access.id,
            doctor_id: selectedCandidate.doctor_id,
            scheduled_at: selectedCandidate.scheduled_at
          };
          const response = await clinicApi.post(
            '/api/patient/appointments/confirm-reschedule/',
            confirmBody
          );
          access.id = response.appointment.id;
          showMessage('Đã đổi lịch thành công.', 'success');
          await loadAppointments();
        } catch (error) {
          if (error.status === 401) {
            showSessionExpired();
            return;
          }
          panelFeedback.textContent = error.message;
          panelFeedback.className = 'small mt-2 mb-0 text-danger';
          confirmButton.disabled = false;
        }
      });

      cancelButton.addEventListener('click', async () => {
        if (!window.confirm('Bạn có chắc muốn hủy lịch hẹn này không?')) return;
        cancelButton.disabled = true;
        try {
          await clinicApi.post(
            '/api/patient/appointments/' + encodeURIComponent(access.id) + '/cancel/',
            {}
          );
          card.remove();
          showMessage(
            'Đã hủy lịch hẹn. Mã QR cũ không còn sử dụng được.',
            'success'
          );
          if (!appointmentList.children.length) emptyState.classList.remove('d-none');
        } catch (error) {
          cancelButton.disabled = false;
          if (error.status === 401) {
            showSessionExpired();
            return;
          }
          setCardFeedback(cardFeedback, error.message, 'danger');
          cardFeedback.classList.remove('d-none');
        }
      });

      actions.append(qrButton, rescheduleButton, cancelButton);
      body.append(panel);
    }

    body.prepend(headingRow, details);
    body.append(actions, cardFeedback);
    card.appendChild(body);
    return card;
  }

  function renderVerifiedAppointments(appointments) {
    appointmentList.replaceChildren();
    sessionActions.classList.remove('d-none');
    accessCard.classList.add('d-none');
    emptyState.classList.toggle('d-none', appointments.length > 0);
    appointments.forEach((appointment) => {
      appointmentList.appendChild(
        renderAppointment(appointment, {
          id: appointment.id,
          mode: 'session'
        })
      );
    });
  }

  async function loadAppointments() {
    try {
      const response = await clinicApi.get('/api/patient/appointments/');
      renderVerifiedAppointments(response.results);
      return;
    } catch (error) {
      if (error.status !== 401) {
        showMessage(error.message, 'danger');
      }
    }

    appointmentList.replaceChildren();
    accessCard.classList.remove('d-none');
    phoneForm.classList.remove('d-none');
    otpForm.classList.add('d-none');
    sessionActions.classList.add('d-none');
    emptyState.classList.add('d-none');
  }

  function beginResendCooldown(seconds) {
    const button = document.getElementById('appointment-resend-otp');
    if (resendTimer) window.clearInterval(resendTimer);
    const expiresAt = Date.now() + seconds * 1000;
    const updateButton = () => {
      const remaining = Math.max(0, Math.ceil((expiresAt - Date.now()) / 1000));
      button.disabled = remaining > 0;
      button.textContent = remaining
        ? 'Gửi lại mã sau ' + remaining + ' giây'
        : 'Gửi lại mã';
      if (!remaining && resendTimer) {
        window.clearInterval(resendTimer);
        resendTimer = null;
      }
    };
    updateButton();
    resendTimer = window.setInterval(updateButton, 1000);
  }

  async function requestOtp(phone, isResend) {
    const sendButton = document.getElementById('appointment-send-otp');
    const resendButton = document.getElementById('appointment-resend-otp');
    sendButton.disabled = true;
    if (isResend) resendButton.disabled = true;
    clearMessage();
    try {
      const response = await clinicApi.post(
        '/api/patient/records/request-otp/',
        { phone }
      );
      verifiedPhone = phone;
      phoneForm.classList.add('d-none');
      otpForm.classList.remove('d-none');
      otpInput.value = '';
      otpInput.focus();
      showMessage(response.message, 'success');
      beginResendCooldown(response.retry_after || 60);
    } catch (error) {
      showMessage(error.message, 'danger');
      if (isResend && error.status === 429) {
        beginResendCooldown(60);
      } else if (isResend) {
        resendButton.disabled = false;
      }
    } finally {
      sendButton.disabled = false;
    }
  }

  phoneForm.addEventListener('submit', (event) => {
    event.preventDefault();
    requestOtp(phoneInput.value.trim(), false);
  });

  otpForm.addEventListener('submit', async (event) => {
    event.preventDefault();
    const verifyButton = document.getElementById('appointment-verify-otp');
    verifyButton.disabled = true;
    clearMessage();
    try {
      await clinicApi.post('/api/patient/records/verify-otp/', {
        phone: verifiedPhone,
        code: otpInput.value.trim()
      });
      otpInput.value = '';
      const response = await clinicApi.get('/api/patient/appointments/');
      renderVerifiedAppointments(response.results);
      verifiedPhone = '';
    } catch (error) {
      showMessage(error.message, 'danger');
    } finally {
      verifyButton.disabled = false;
    }
  });

  document.getElementById('appointment-resend-otp').addEventListener(
    'click',
    () => requestOtp(verifiedPhone, true)
  );

  document.getElementById('appointment-change-phone').addEventListener(
    'click',
    () => {
      if (resendTimer) window.clearInterval(resendTimer);
      resendTimer = null;
      verifiedPhone = '';
      otpInput.value = '';
      otpForm.classList.add('d-none');
      phoneForm.classList.remove('d-none');
      phoneInput.focus();
      clearMessage();
    }
  );

  document.getElementById('appointment-end-session').addEventListener(
    'click',
    async (event) => {
      const button = event.currentTarget;
      button.disabled = true;
      try {
        await clinicApi.post('/api/patient/records/logout/', {});
        appointmentList.replaceChildren();
        sessionActions.classList.add('d-none');
        accessCard.classList.remove('d-none');
        phoneForm.classList.remove('d-none');
        otpForm.classList.add('d-none');
        phoneInput.value = '';
        otpInput.value = '';
        verifiedPhone = '';
        clearMessage();
        await loadAppointments();
      } catch (error) {
        showMessage(error.message, 'danger');
      } finally {
        button.disabled = false;
      }
    }
  );

  document.addEventListener('DOMContentLoaded', loadAppointments);
})();
