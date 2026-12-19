(function () {
  function showToast(msg) {
    var existing = document.getElementById('proto-toast');
    if (existing) existing.remove();
    var el = document.createElement('div');
    el.id = 'proto-toast';
    el.textContent = msg;
    el.style.cssText = [
      'position:fixed', 'left:50%', 'bottom:24px', 'transform:translateX(-50%)',
      'z-index:10000', 'max-width:92vw', 'padding:10px 16px', 'border-radius:10px',
      'background:#0f172a', 'color:#f8fafc', 'font:500 13px/1.45 "Be Vietnam Pro",system-ui,sans-serif',
      'box-shadow:0 12px 32px rgba(15,23,42,.28)', 'border:1px solid rgba(255,255,255,.14)'
    ].join(';');
    document.body.appendChild(el);
    setTimeout(function () { if (el.parentNode) el.remove(); }, 3400);
  }

  // Intercept non-GET forms so static Vercel deploy doesn't show 405 errors
  document.addEventListener('submit', function (e) {
    var form = e.target;
    if (!form || form.tagName !== 'FORM') return;
    var method = (form.getAttribute('method') || 'get').toLowerCase();
    if (method === 'get') return;
    e.preventDefault();
    var action = form.getAttribute('action') || '';
    if (action.indexOf('/admin/login') !== -1) {
      window.location.href = '/admin';
      return;
    }
    if (action.indexOf('/login') !== -1) {
      window.location.href = '/me/vault';
      return;
    }
    showToast('Bản Prototype tĩnh (HTML/CSS/JS) — thao tác ghi dữ liệu cần backend FastAPI.');
  }, true);

  // Floating Prototype Switcher
  function mountSwitcher() {
    if (document.getElementById('proto-switcher')) return;
    var wrap = document.createElement('div');
    wrap.id = 'proto-switcher';
    wrap.style.cssText = 'position:fixed;right:16px;bottom:16px;z-index:9999;font-family:"Be Vietnam Pro",system-ui,sans-serif;';

    var btn = document.createElement('button');
    btn.type = 'button';
    btn.textContent = 'Prototype ▾';
    btn.setAttribute('aria-label', 'Mở danh sách trang Prototype');
    btn.style.cssText = [
      'padding:8px 14px', 'border-radius:999px', 'border:1px solid rgba(99,102,241,.35)',
      'background:linear-gradient(135deg,#2563eb,#4f46e5)', 'color:#fff',
      'font:600 12px/1 "Be Vietnam Pro",system-ui,sans-serif', 'cursor:pointer',
      'box-shadow:0 8px 24px rgba(37,99,235,.32)'
    ].join(';');

    var panel = document.createElement('div');
    panel.style.cssText = [
      'display:none', 'position:absolute', 'right:0', 'bottom:42px', 'width:268px',
      'max-height:70vh', 'overflow:auto', 'padding:10px', 'border-radius:14px',
      'background:#ffffff', 'color:#0f172a', 'border:1px solid #e2e8f0',
      'box-shadow:0 18px 40px rgba(15,23,42,.22)'
    ].join(';');

    if (document.documentElement.classList.contains('dark')) {
      panel.style.background = '#0f172a';
      panel.style.color = '#f1f5f9';
      panel.style.borderColor = '#334155';
    }

    var groups = [
      ['Khách / Công khai', [
        ['Trang chủ', '/'],
        ['Danh sách cuộc thi', '/contests'],
        ['Chi tiết cuộc thi #1', '/contests/1'],
        ['Hồ sơ công khai sv1', '/u/6'],
        ['Đăng nhập', '/login'],
        ['Đăng ký', '/register'],
        ['Cổng Admin Login', '/admin/login']
      ]],
      ['Sinh viên (sv1)', [
        ['Kho thành tích', '/me/vault'],
        ['Tổng hợp CV', '/me/cv'],
        ['Gợi ý việc làm', '/me/jobs'],
        ['DN đã mở khóa', '/me/unlocks']
      ]],
      ['Doanh nghiệp (Pro)', [
        ['Tổng quan B2B', '/buyer/overview'],
        ['Tìm nhân tài', '/buyer/search'],
        ['Hồ sơ đã mở khóa', '/buyer/unlocked'],
        ['Chi tiết ứng viên sv1', '/buyer/candidates/6'],
        ['Shortlist', '/buyer/shortlist'],
        ['So sánh ứng viên', '/buyer/compare'],
        ['Phỏng vấn', '/buyer/interviews'],
        ['Tin tuyển dụng', '/buyer/jobs'],
        ['Gói & Thanh toán', '/billing'],
        ['Màn hình Paywall', '/buyer/upgrade-required']
      ]],
      ['Admin · Hustlyspace', [
        ['Bảng điều khiển Admin', '/admin'],
        ['Quản lý cuộc thi', '/admin/contests'],
        ['Chi tiết cuộc thi #1', '/admin/contests/1']
      ]]
    ];

    var path = window.location.pathname.replace(/\/index\.html$/, '') || '/';
    groups.forEach(function (g) {
      var title = document.createElement('div');
      title.textContent = g[0];
      title.style.cssText = 'font:700 10px/1.2 "Be Vietnam Pro",system-ui,sans-serif;text-transform:uppercase;letter-spacing:.06em;opacity:.65;margin:8px 6px 4px;';
      panel.appendChild(title);
      g[1].forEach(function (item) {
        var a = document.createElement('a');
        a.href = item[1];
        a.textContent = item[0];
        var active = path === item[1];
        a.style.cssText = [
          'display:block', 'padding:6px 8px', 'border-radius:8px', 'font-size:12.5px',
          'text-decoration:none', 'color:inherit',
          active ? 'background:rgba(37,99,235,.14);color:#2563eb;font-weight:600;' : ''
        ].join(';');
        panel.appendChild(a);
      });
    });

    btn.addEventListener('click', function () {
      var isDark = document.documentElement.classList.contains('dark');
      panel.style.background = isDark ? '#0f172a' : '#ffffff';
      panel.style.color = isDark ? '#f1f5f9' : '#0f172a';
      panel.style.borderColor = isDark ? '#334155' : '#e2e8f0';
      panel.style.display = panel.style.display === 'none' ? 'block' : 'none';
    });

    document.addEventListener('click', function (ev) {
      if (!wrap.contains(ev.target)) panel.style.display = 'none';
    });

    wrap.appendChild(panel);
    wrap.appendChild(btn);
    document.body.appendChild(wrap);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', mountSwitcher);
  } else {
    mountSwitcher();
  }
})();
