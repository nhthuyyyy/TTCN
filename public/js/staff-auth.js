(function () {
  async function requireRole(expectedRole, onReady) {
    try {
      const user = await window.clinicApi.get('/api/auth/me/');
      if (expectedRole && user.role !== expectedRole) {
        window.location.href = '../login.html';
        return null;
      }
      if (typeof onReady === 'function') {
        await onReady(user);
      }
      return user;
    } catch (error) {
      window.location.href = '../login.html';
      return null;
    }
  }

  function bindLogout() {
    document.querySelectorAll('a[href="../login.html"]').forEach((link) => {
      if (link.dataset.logoutBound === 'true') return;
      link.dataset.logoutBound = 'true';
      link.addEventListener('click', async (event) => {
        event.preventDefault();
        try {
          await window.clinicApi.post('/api/auth/logout/', {});
        } catch (error) {
          // Redirect to login even if the session already expired.
        }
        window.location.href = '../login.html';
      });
    });
  }

  document.addEventListener('DOMContentLoaded', bindLogout);

  window.clinicStaffAuth = {
    requireRole,
    bindLogout,
  };
})();
