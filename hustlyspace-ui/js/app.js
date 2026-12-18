// Hustlyspace UI + Hustly Showcase & Talent Interactive Prototype
function showToast(msg) {
  let toast = document.getElementById('toast');
  if (!toast) {
    toast = document.createElement('div');
    toast.id = 'toast';
    toast.className = 'toast';
    document.body.appendChild(toast);
  }
  toast.textContent = msg;
  toast.classList.add('show');
  clearTimeout(window.__toastTimer);
  window.__toastTimer = setTimeout(() => toast.classList.remove('show'), 3200);
}

/* Competition Filtering + Slide-Over Drawer (index.html) */
function initCompetitionsPage() {
  const listEl = document.getElementById('compList');
  if (!listEl) return;

  const searchInput = document.getElementById('compSearch');
  const checkboxes = document.querySelectorAll('.comp-filter');
  const clearBtn = document.getElementById('clearFilters');
  const countEl = document.getElementById('compCount');

  function applyFilters() {
    const q = (searchInput?.value || '').trim().toLowerCase();
    const activeStatuses = [...document.querySelectorAll('.comp-filter[data-group="status"]:checked')].map(i => i.value);
    const activeCats = [...document.querySelectorAll('.comp-filter[data-group="cat"]:checked')].map(i => i.value);

    let visible = 0;
    document.querySelectorAll('.comp-card').forEach(card => {
      const title = card.dataset.title.toLowerCase();
      const status = card.dataset.status;
      const cat = card.dataset.cat;
      const matchQ = !q || title.includes(q);
      const matchStatus = activeStatuses.length === 0 || activeStatuses.includes(status);
      const matchCat = activeCats.length === 0 || activeCats.includes(cat);
      const show = matchQ && matchStatus && matchCat;
      card.style.display = show ? '' : 'none';
      if (show) visible++;
    });
    if (countEl) countEl.textContent = visible;
  }

  searchInput?.addEventListener('input', applyFilters);
  checkboxes.forEach(cb => cb.addEventListener('change', applyFilters));
  clearBtn?.addEventListener('click', () => {
    checkboxes.forEach(cb => (cb.checked = false));
    if (searchInput) searchInput.value = '';
    applyFilters();
  });

  // Slide-over Drawer
  const backdrop = document.getElementById('compDrawer');
  document.querySelectorAll('.comp-card').forEach(card => {
    card.addEventListener('click', () => {
      document.getElementById('drawerTitle').textContent = card.dataset.title;
      document.getElementById('drawerOrg').textContent = card.dataset.org;
      document.getElementById('drawerDesc').textContent = card.dataset.desc;
      document.getElementById('drawerImg').src = card.dataset.img;
      document.getElementById('drawerStatus').textContent = card.dataset.statusLabel;
      document.getElementById('drawerProjects').textContent = card.dataset.projects + ' bài nộp đã lưu trong Showcase';
      backdrop.classList.add('open');
    });
  });

  document.getElementById('closeDrawer')?.addEventListener('click', () => backdrop.classList.remove('open'));
  backdrop?.addEventListener('click', e => {
    if (e.target === backdrop) backdrop.classList.remove('open');
  });
}

/* Showcase Page (showcase.html) */
function initShowcasePage() {
  const grid = document.getElementById('showcaseGrid');
  if (!grid) return;

  // View Switcher (Chi tiết / Thu gọn / Lưới)
  document.querySelectorAll('.view-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('.view-btn').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      const mode = btn.dataset.view;
      grid.classList.remove('view-list', 'view-compact');
      if (mode === 'list') grid.classList.add('view-list');
      if (mode === 'compact') grid.classList.add('view-list', 'view-compact');
    });
  });

  // Filters
  const search = document.getElementById('showcaseSearch');
  const checks = document.querySelectorAll('.showcase-filter');
  function filterProjects() {
    const q = (search?.value || '').trim().toLowerCase();
    const onlyWinner = document.getElementById('fWinner')?.checked;
    const onlyDemo = document.getElementById('fDemo')?.checked;
    const onlyHiring = document.getElementById('fHiring')?.checked;

    document.querySelectorAll('.project-card').forEach(card => {
      const text = card.dataset.search.toLowerCase();
      const okQ = !q || text.includes(q);
      const okW = !onlyWinner || card.dataset.winner === 'true';
      const okD = !onlyDemo || card.dataset.demo === 'true';
      const okH = !onlyHiring || card.dataset.hiring === 'true';
      card.style.display = (okQ && okW && okD && okH) ? '' : 'none';
    });
  }
  search?.addEventListener('input', filterProjects);
  checks.forEach(c => c.addEventListener('change', filterProjects));

  // AI Auto-Fill Showcase Modal
  const modal = document.getElementById('submitModal');
  document.getElementById('openSubmitModal')?.addEventListener('click', () => modal.classList.add('open'));
  document.getElementById('closeSubmitModal')?.addEventListener('click', () => modal.classList.remove('open'));
  modal?.addEventListener('click', e => { if (e.target === modal) modal.classList.remove('open'); });

  document.getElementById('aiExtractBtn')?.addEventListener('click', () => {
    const link = document.getElementById('repoLinkInput').value.trim();
    if (!link) {
      document.getElementById('repoLinkInput').value = 'https://github.com/team-alpha/hustly-showcase-ai';
    }
    document.getElementById('aiProblem').value = '165 cuộc thi kết thúc trên hustlyspace khiến toàn bộ bài nộp biến mất; mục /projects tách rời khỏi cuộc thi.';
    document.getElementById('aiSolution').value = 'Hợp nhất bài nộp vào Hustly Showcase chuẩn hóa schema, tự động ánh xạ sang Portfolio cá nhân có ruy-băng WINNER và cổng AI lọc ứng viên B2B.';
    document.getElementById('aiTags').value = '#ProductStrategy, #Python, #UXAudit, #AISearch, #B2BSaaS';
    showToast('AI đã trích xuất tóm tắt dự án và 5 thẻ kỹ năng từ repo!');
  });

  document.getElementById('confirmSubmitBtn')?.addEventListener('click', () => {
    modal.classList.remove('open');
    showToast('Đã xuất bản dự án lên Hustly Showcase & ánh xạ vào Portfolio!');
  });
}

/* Tabs (project-detail.html & recruiter.html) */
function initTabs() {
  document.querySelectorAll('.tab-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      const group = btn.closest('.tabs');
      group.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      const target = btn.dataset.tab;
      document.querySelectorAll('.tab-panel').forEach(p => {
        p.classList.toggle('active', p.id === target);
      });
    });
  });
}

/* Portfolio Open-to-Work Toggle (portfolio.html) */
function initPortfolioPage() {
  const toggle = document.getElementById('openToWorkToggle');
  if (!toggle) return;
  const badge = document.getElementById('openWorkStatusBadge');
  toggle.addEventListener('click', () => {
    const track = toggle.querySelector('.switch-track');
    const isOn = track.classList.toggle('on');
    badge.textContent = isOn ? 'Open to Work · Đang nhận lời mời B2B' : 'Đang ẩn với nhà tuyển dụng';
    badge.className = isOn ? 'badge badge-openwork' : 'badge badge-closed';
    showToast(isOn ? 'Đã bật trạng thái Open to Work trên Portfolio!' : 'Đã tạm ẩn trạng thái tìm việc.');
  });
}

/* Recruiter AI Search & Invite Modal (recruiter.html) */
function initRecruiterPage() {
  const aiInput = document.getElementById('recruiterAiQuery');
  const aiBtn = document.getElementById('runAiSearch');
  if (!aiInput) return;

  function filterCandidates() {
    const q = aiInput.value.trim().toLowerCase();
    const isWinner = document.getElementById('recWinner')?.checked;
    const hasDemo = document.getElementById('recDemo')?.checked;
    let count = 0;

    document.querySelectorAll('.candidate-card').forEach(card => {
      const hay = card.dataset.profile.toLowerCase();
      const words = q.split(/\s+/).filter(w => w.length > 2);
      const matchQ = !q || words.some(w => hay.includes(w));
      const matchW = !isWinner || card.dataset.winner === 'true';
      const matchD = !hasDemo || card.dataset.demo === 'true';
      const show = matchQ && matchW && matchD;
      card.style.display = show ? '' : 'none';
      if (show) count++;
    });
    const el = document.getElementById('candidateCount');
    if (el) el.textContent = count;
  }

  aiBtn?.addEventListener('click', () => {
    filterCandidates();
    showToast('AI đã xếp hạng ứng viên theo bằng chứng dự án thực chiến!');
  });
  aiInput.addEventListener('keydown', e => { if (e.key === 'Enter') filterCandidates(); });
  document.querySelectorAll('.rec-filter').forEach(cb => cb.addEventListener('change', filterCandidates));

  // Prompt chips
  document.querySelectorAll('.ai-prompt-chip').forEach(chip => {
    chip.addEventListener('click', () => {
      aiInput.value = chip.textContent.trim();
      filterCandidates();
    });
  });

  // Invite modal
  const inviteModal = document.getElementById('inviteModal');
  document.querySelectorAll('.invite-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      document.getElementById('inviteCandidateName').textContent = btn.dataset.name;
      inviteModal.classList.add('open');
    });
  });
  document.getElementById('closeInviteModal')?.addEventListener('click', () => inviteModal.classList.remove('open'));
  document.getElementById('sendInviteConfirm')?.addEventListener('click', () => {
    inviteModal.classList.remove('open');
    showToast('Đã gửi lời mời phỏng vấn qua hộp thư opt-in của ứng viên!');
  });
}

document.addEventListener('DOMContentLoaded', () => {
  initCompetitionsPage();
  initShowcasePage();
  initTabs();
  initPortfolioPage();
  initRecruiterPage();
});
