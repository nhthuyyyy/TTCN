(function () {
  function getCookie(name) {
    const cookie = document.cookie
      .split('; ')
      .find((item) => item.startsWith(name + '='));
    return cookie ? decodeURIComponent(cookie.substring(name.length + 1)) : '';
  }

  async function request(url, options) {
    const requestOptions = Object.assign(
      { credentials: 'same-origin' },
      options || {}
    );
    const headers = new Headers(requestOptions.headers || {});
    headers.set('Accept', 'application/json');

    if (requestOptions.body && typeof requestOptions.body !== 'string') {
      requestOptions.body = JSON.stringify(requestOptions.body);
    }
    if (requestOptions.body) {
      headers.set('Content-Type', 'application/json');
    }
    if (requestOptions.method && requestOptions.method !== 'GET') {
      const csrfToken = getCookie('csrftoken');
      if (csrfToken) headers.set('X-CSRFToken', csrfToken);
    }
    requestOptions.headers = headers;

    const response = await fetch(url, requestOptions);
    let data;
    try {
      data = await response.json();
    } catch (error) {
      data = {};
    }
    if (!response.ok) {
      const error = new Error(data.error || 'Không thể kết nối máy chủ.');
      error.status = response.status;
      throw error;
    }
    return data;
  }

  window.clinicApi = {
    get: (url, options) => request(
      url,
      Object.assign({ method: 'GET' }, options || {})
    ),
    post: (url, body) => request(url, { method: 'POST', body }),
  };
})();
