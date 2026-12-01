(function () {
  const phoneForm = document.getElementById('phone-form');
  const otpForm = document.getElementById('otp-form');
  const phoneInput = document.getElementById('patient-phone');
  const otpInput = document.getElementById('otp-code');
  const accessCard = document.getElementById('access-card');
  const resultsView = document.getElementById('results-view');
  const recordsList = document.getElementById('records-list');
  const recordsEmpty = document.getElementById('records-empty');
  const recordsSummary = document.getElementById('records-summary');
  const feedback = document.getElementById('feedback');
  let verifiedPhone = '';
  let resendTimer = null;
  let sessionVerified = false;

  function showMessage(message, type) {
    feedback.className = 'alert alert-' + (type || 'info');
    feedback.textContent = message;
  }

  function clearMessage() {
    feedback.className = 'alert d-none';
    feedback.textContent = '';
  }

  function element(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function appendRecordSection(container, title, text) {
    const section = element('section', 'record-section');
    section.append(element('h3', 'h6', title));
    section.append(element('p', 'mb-0 text-break', text || 'Chưa ghi nhận.'));
    container.append(section);
  }

  function renderRecord(record) {
    const card = element('article', 'card record-card');
    const body = element('div', 'card-body p-4');
    const title = element('h3', 'h5 mb-1', record.doctor);
    const specialty = element('p', 'text-muted mb-2', record.specialty);
    const visitDate = new Date(record.date + 'T' + record.time);
    const dateLine = element(
      'p',
      'small text-muted mb-3',
      visitDate.toLocaleString('vi-VN')
    );
    const diagnosis = element('p', 'mb-3');
    diagnosis.append(
      element('strong', '', 'Chẩn đoán: '),
      document.createTextNode(record.diagnosis || 'Chưa ghi nhận.')
    );

    const details = document.createElement('details');
    const summary = element('summary', '', 'Xem chi tiết bệnh án và đơn thuốc');
    const detailsBody = element('div', 'pt-2');
    details.append(summary, detailsBody);
    appendRecordSection(detailsBody, 'Triệu chứng', record.symptoms);
    appendRecordSection(detailsBody, 'Mã ICD-10', record.icd10);
    appendRecordSection(detailsBody, 'Ghi chú lâm sàng', record.notes);

    const prescriptions = element('section', 'record-section');
    prescriptions.append(element('h4', 'h6', 'Đơn thuốc'));
    if (!record.prescriptions.length) {
      prescriptions.append(element('p', 'mb-0', 'Không có đơn thuốc.'));
    } else {
      const list = element('ul', 'list-group list-group-flush');
      record.prescriptions.forEach((item) => {
        const row = element('li', 'list-group-item px-0');
        row.append(
          element('strong', 'd-block', item.name),
          element(
            'span',
            'd-block small text-muted',
            'Liều dùng: ' + item.dosage + ' · Tần suất: ' + item.frequency
          ),
          element(
            'span',
            'd-block small text-muted',
            'Thời gian: ' + item.duration
          ),
          element(
            'span',
            'd-block small',
            'Hướng dẫn: ' + (item.instructions || 'Không có')
          )
        );
        list.append(row);
      });
      prescriptions.append(list);
    }
    detailsBody.append(prescriptions);
    body.append(title, specialty, dateLine, diagnosis, details);
    card.append(body);
    return card;
  }

  function renderRecords(records) {
    accessCard.classList.add('d-none');
    resultsView.classList.remove('d-none');
    recordsList.replaceChildren();
    recordsSummary.textContent =
      records.length + (records.length === 1 ? ' kết quả khám' : ' kết quả khám');
    recordsEmpty.classList.toggle('d-none', records.length > 0);
    records.forEach((record) => recordsList.append(renderRecord(record)));
  }

  async function loadRecords() {
    const response = await clinicApi.get('/api/patient/records/');
    renderRecords(response.results);
  }

  function beginResendCooldown(seconds) {
    const button = document.getElementById('resend-otp');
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
    const sendButton = document.getElementById('send-otp');
    const resendButton = document.getElementById('resend-otp');
    sessionVerified = false;
    document.getElementById('verify-otp').textContent =
      'Xác thực và xem kết quả';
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
      if (isResend && error.status === 429) beginResendCooldown(60);
    } finally {
      sendButton.disabled = false;
      if (!isResend && !resendButton.disabled) resendButton.disabled = false;
    }
  }

  phoneForm.addEventListener('submit', (event) => {
    event.preventDefault();
    requestOtp(phoneInput.value.trim(), false);
  });

  otpForm.addEventListener('submit', async (event) => {
    event.preventDefault();
    const verifyButton = document.getElementById('verify-otp');
    verifyButton.disabled = true;
    clearMessage();
    try {
      if (!sessionVerified) {
        await clinicApi.post('/api/patient/records/verify-otp/', {
          phone: verifiedPhone,
          code: otpInput.value.trim()
        });
        sessionVerified = true;
        otpInput.value = '';
        verifyButton.textContent = 'Tải lại kết quả';
      }
      await loadRecords();
      clearMessage();
    } catch (error) {
      if (error.status === 401 && sessionVerified) {
        sessionVerified = false;
        resultsView.classList.add('d-none');
        otpForm.classList.add('d-none');
        phoneForm.classList.remove('d-none');
        verifiedPhone = '';
        document.getElementById('verify-otp').textContent =
          'Xác thực và xem kết quả';
        showMessage('Phiên tra cứu đã hết hạn. Hãy xác thực lại số điện thoại.', 'warning');
      } else {
        showMessage(error.message, 'danger');
      }
    } finally {
      verifyButton.disabled = false;
    }
  });

  document.getElementById('resend-otp').addEventListener('click', () => {
    requestOtp(verifiedPhone, true);
  });

  document.getElementById('change-phone').addEventListener('click', async (event) => {
    const button = event.currentTarget;
    button.disabled = true;
    try {
      if (sessionVerified) {
        await clinicApi.post('/api/patient/records/logout/', {});
      }
      sessionVerified = false;
      verifiedPhone = '';
      otpForm.classList.add('d-none');
      phoneForm.classList.remove('d-none');
      document.getElementById('verify-otp').textContent =
        'Xác thực và xem kết quả';
      otpInput.value = '';
      phoneInput.focus();
      clearMessage();
    } catch (error) {
      showMessage(error.message, 'danger');
    } finally {
      button.disabled = false;
    }
  });

  document.getElementById('end-session').addEventListener('click', async () => {
    const button = document.getElementById('end-session');
    button.disabled = true;
    try {
      await clinicApi.post('/api/patient/records/logout/', {});
      verifiedPhone = '';
      sessionVerified = false;
      document.getElementById('verify-otp').textContent =
        'Xác thực và xem kết quả';
      recordsList.replaceChildren();
      resultsView.classList.add('d-none');
      accessCard.classList.remove('d-none');
      phoneForm.classList.remove('d-none');
      otpForm.classList.add('d-none');
      phoneInput.value = '';
      otpInput.value = '';
      clearMessage();
    } catch (error) {
      showMessage(error.message, 'danger');
    } finally {
      button.disabled = false;
    }
  });

  document.addEventListener('DOMContentLoaded', async () => {
    try {
      await loadRecords();
    } catch (error) {
      if (error.status === 401) return;
      showMessage(error.message, 'danger');
    }
  });
})();
