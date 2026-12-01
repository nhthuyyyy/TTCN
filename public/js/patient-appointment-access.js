(function () {
  const storageKey = 'patientAppointmentAccess';

  function read() {
    const raw = sessionStorage.getItem(storageKey);
    if (!raw) return [];

    const entries = JSON.parse(raw);
    if (!Array.isArray(entries)) {
      throw new Error('Không đọc được danh sách lịch hẹn trong phiên này.');
    }
    return entries;
  }

  function save(id, manageToken, qrToken) {
    if (!id || !manageToken || !qrToken) {
      throw new Error('Thiếu thông tin bảo mật để lưu lịch hẹn.');
    }
    const entries = read().filter((entry) => entry.id !== id);
    entries.push({ id, manageToken, qrToken });
    sessionStorage.setItem(storageKey, JSON.stringify(entries));
  }

  function replace(oldId, id, manageToken, qrToken) {
    if (!oldId || !id || !manageToken || !qrToken) {
      throw new Error('Thiếu thông tin bảo mật để cập nhật lịch hẹn.');
    }
    const entries = read().filter(
      (entry) => entry.id !== oldId && entry.id !== id
    );
    entries.push({ id, manageToken, qrToken });
    sessionStorage.setItem(storageKey, JSON.stringify(entries));
  }

  function remove(id) {
    const entries = read().filter((entry) => entry.id !== id);
    sessionStorage.setItem(storageKey, JSON.stringify(entries));
  }

  function clear() {
    sessionStorage.removeItem(storageKey);
  }

  window.patientAppointmentAccess = { list: read, save, replace, remove, clear };
})();
