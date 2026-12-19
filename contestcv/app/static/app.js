// ContestCV offline client interactions (theme switcher, nav, alerts, register form)

(function () {
  var STORAGE_KEY = "cv-theme";
  var root = document.documentElement;
  var media = window.matchMedia ? window.matchMedia("(prefers-color-scheme: dark)") : null;

  function savedTheme() {
    try {
      var t = localStorage.getItem(STORAGE_KEY);
      return t === "light" || t === "dark" ? t : null;
    } catch (e) {
      return null;
    }
  }

  function applyTheme(theme) {
    root.classList.toggle("dark", theme === "dark");
    var btn = document.getElementById("themeToggle");
    if (btn) {
      var label = theme === "dark" ? "Chuyển sang chế độ sáng" : "Chuyển sang chế độ tối";
      btn.setAttribute("aria-label", label);
      btn.setAttribute("title", label);
      btn.setAttribute("aria-pressed", theme === "dark" ? "true" : "false");
    }
  }

  // Follow OS changes only while the user has not picked a theme explicitly.
  if (media) {
    var onChange = function (e) {
      if (!savedTheme()) applyTheme(e.matches ? "dark" : "light");
    };
    if (media.addEventListener) media.addEventListener("change", onChange);
    else if (media.addListener) media.addListener(onChange);
  }

  window.ContestCVTheme = {
    current: function () { return root.classList.contains("dark") ? "dark" : "light"; },
    set: function (theme) {
      try { localStorage.setItem(STORAGE_KEY, theme); } catch (e) {}
      applyTheme(theme);
    },
    toggle: function () { this.set(this.current() === "dark" ? "light" : "dark"); }
  };

  document.addEventListener("DOMContentLoaded", function () {
    applyTheme(window.ContestCVTheme.current());

    var themeToggle = document.getElementById("themeToggle");
    if (themeToggle) {
      themeToggle.addEventListener("click", function () {
        window.ContestCVTheme.toggle();
      });
    }

    var navToggle = document.getElementById("navToggle");
    var navLinks = document.getElementById("navLinks");
    if (navToggle && navLinks) {
      navToggle.addEventListener("click", function () {
        navLinks.classList.toggle("open");
      });
    }

    document.querySelectorAll(".alert-close").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var alert = btn.closest(".alert");
        if (alert) alert.remove();
      });
    });

    // Toggle candidate-only fields on registration form
    var roleSelect = document.getElementById("registerRole");
    var candidateFields = document.getElementById("candidateFields");
    var orgFields = document.getElementById("orgFields");
    if (roleSelect && candidateFields) {
      var syncRoleFields = function () {
        var role = roleSelect.value;
        candidateFields.style.display = role === "candidate" ? "" : "none";
        if (orgFields) {
          orgFields.style.display = role === "recruiter" ? "" : "none";
        }
      };
      roleSelect.addEventListener("change", syncRoleFields);
      syncRoleFields();
    }

    // Header scroll elevation on home-surface (mirrors hustlyspace.com)
    var navbar = document.querySelector(".navbar");
    if (navbar) {
      var syncScroll = function () {
        if (window.scrollY > 12) navbar.setAttribute("data-scrolled", "");
        else navbar.removeAttribute("data-scrolled");
      };
      window.addEventListener("scroll", syncScroll, { passive: true });
      syncScroll();
    }

    // Clickable cards: any element with data-href navigates (links inside still work).
    document.querySelectorAll("[data-href]").forEach(function (el) {
      el.addEventListener("click", function (e) {
        if (e.target.closest("a, button, input, select, textarea, label, form")) return;
        window.location.href = el.getAttribute("data-href");
      });
    });

    // Reusable toast helper
    window.showToast = function (msg) {
      var toast = document.getElementById("toast");
      if (!toast) {
        toast = document.createElement("div");
        toast.id = "toast";
        toast.className = "toast";
        document.body.appendChild(toast);
      }
      toast.textContent = msg;
      toast.classList.add("show");
      clearTimeout(window.__toastTimer);
      window.__toastTimer = setTimeout(function () { toast.classList.remove("show"); }, 3000);
    };

    // Quick-view slide-over drawer (hustlyspace-ui/index.html)
    var drawerBackdrop = document.getElementById("compDrawer");
    if (drawerBackdrop) {
      var closeDrawer = function () { drawerBackdrop.classList.remove("open"); };
      document.querySelectorAll("[data-drawer-open]").forEach(function (btn) {
        btn.addEventListener("click", function (e) {
          e.preventDefault();
          e.stopPropagation();
          var card = btn.closest("[data-title]");
          if (!card) return;
          var setText = function (id, val) {
            var node = document.getElementById(id);
            if (node) node.textContent = val || "";
          };
          setText("drawerTitle", card.dataset.title);
          setText("drawerOrg", card.dataset.org);
          setText("drawerDesc", card.dataset.desc);
          setText("drawerStatus", card.dataset.statusLabel);
          setText("drawerField", card.dataset.field);
          setText("drawerEntries", card.dataset.entries + " thí sinh đã ghi nhận kết quả");
          setText("drawerDates", card.dataset.dates);
          var badge = document.getElementById("drawerStatus");
          if (badge) {
            badge.className = "badge " + (card.dataset.status === "open" ? "badge-status-open" : "badge-closed");
          }
          var cover = document.getElementById("drawerCover");
          if (cover) {
            cover.className = "drawer-cover " + (card.dataset.gradient || "g1");
          }
          var link = document.getElementById("drawerLink");
          if (link && card.dataset.url) link.setAttribute("href", card.dataset.url);
          var pinNote = document.getElementById("drawerPinNote");
          if (pinNote) {
            pinNote.textContent = card.dataset.allowPin === "1"
              ? "Thí sinh có thể ghim kết quả và sản phẩm của cuộc thi này lên hồ sơ công khai & CV."
              : "Cuộc thi nội bộ: Hustlyspace tạm tắt quyền ghim công khai lên hồ sơ.";
          }
          drawerBackdrop.classList.add("open");
        });
      });
      var closeBtn = document.getElementById("closeDrawer");
      if (closeBtn) closeBtn.addEventListener("click", closeDrawer);
      document.querySelectorAll("[data-drawer-close]").forEach(function (btn) {
        btn.addEventListener("click", closeDrawer);
      });
      drawerBackdrop.addEventListener("click", function (e) {
        if (e.target === drawerBackdrop) closeDrawer();
      });
      document.addEventListener("keydown", function (e) {
        if (e.key === "Escape") closeDrawer();
      });
    }

    // Tabs (hustlyspace-ui/project-detail.html & recruiter.html)
    document.querySelectorAll(".tab-btn[data-tab]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var group = btn.closest(".tabs");
        if (!group) return;
        group.querySelectorAll(".tab-btn").forEach(function (b) { b.classList.remove("active"); });
        btn.classList.add("active");
        var scope = group.parentElement || document;
        var target = btn.dataset.tab;
        scope.querySelectorAll(".tab-panel").forEach(function (p) {
          p.classList.toggle("active", p.id === target);
        });
      });
    });

    // View switcher (Lưới / Chi tiết / Thu gọn)
    var showcaseGrid = document.querySelector("[data-view-grid]");
    if (showcaseGrid) {
      document.querySelectorAll(".view-btn[data-view]").forEach(function (btn) {
        btn.addEventListener("click", function () {
          document.querySelectorAll(".view-btn").forEach(function (b) { b.classList.remove("active"); });
          btn.classList.add("active");
          var mode = btn.dataset.view;
          showcaseGrid.classList.remove("view-list", "view-compact");
          if (mode === "list") showcaseGrid.classList.add("view-list");
          if (mode === "compact") showcaseGrid.classList.add("view-list", "view-compact");
        });
      });
    }

    // Demo account quick-fill chips on login page
    document.querySelectorAll(".demo-chip[data-demo-email]").forEach(function (chip) {
      chip.addEventListener("click", function () {
        var emailEl = document.getElementById("email");
        var pwEl = document.getElementById("password");
        if (emailEl) emailEl.value = chip.dataset.demoEmail || "";
        if (pwEl) pwEl.value = chip.dataset.demoPassword || "demo1234";
        if (window.showToast) window.showToast("Đã điền tài khoản demo: " + chip.dataset.demoEmail);
      });
    });

    // Copy profile share link
    document.querySelectorAll("[data-copy-url]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var url = window.location.origin + btn.getAttribute("data-copy-url");
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(url).then(function () {
            window.showToast("Đã sao chép link hồ sơ vào bộ nhớ tạm!");
          }).catch(function () {
            window.showToast(url);
          });
        } else {
          window.showToast(url);
        }
      });
    });
  });
})();


// BlueKode Recruiter Portal interactions (Unlock Modal, Interview Modal, Mobile Filter Drawer)
(function () {
  document.addEventListener("DOMContentLoaded", function () {
    function closeAllModals() {
      document.querySelectorAll(".modal-backdrop.open").forEach(function (m) {
        m.classList.remove("open");
      });
    }

    // Unlock Contact Confirmation Modal
    var unlockModal = document.getElementById("unlockConfirmModal");
    var unlockName = document.getElementById("unlockModalName");
    var unlockForm = document.getElementById("unlockModalForm");
    if (unlockModal && unlockForm) {
      document.querySelectorAll("[data-open-unlock]").forEach(function (btn) {
        btn.addEventListener("click", function () {
          var cid = btn.getAttribute("data-candidate-id");
          var cname = btn.getAttribute("data-candidate-name") || "ứng viên";
          if (unlockName) unlockName.textContent = cname;
          unlockForm.setAttribute("action", "/buyer/unlock/" + cid);
          unlockModal.classList.add("open");
        });
      });
    }

    // Send Interview Invitation Modal (per-candidate trigger)
    var inviteModal = document.getElementById("inviteInterviewModal");
    var inviteCandId = document.getElementById("inviteModalCandidateId");
    var inviteCandName = document.getElementById("inviteModalCandidateName");
    var inviteNextUrl = document.getElementById("inviteModalNextUrl");
    if (inviteModal && inviteCandId) {
      document.querySelectorAll("[data-open-invite]").forEach(function (btn) {
        btn.addEventListener("click", function () {
          inviteCandId.value = btn.getAttribute("data-candidate-id") || "";
          if (inviteCandName) inviteCandName.textContent = btn.getAttribute("data-candidate-name") || "—";
          if (inviteNextUrl) inviteNextUrl.value = btn.getAttribute("data-next-url") || "/buyer/interviews";
          inviteModal.classList.add("open");
        });
      });
    }

    // New Interview Modal on /buyer/interviews
    var newInterviewModal = document.getElementById("newInterviewModal");
    var openNewInterviewBtn = document.getElementById("openNewInterviewBtn");
    if (newInterviewModal) {
      if (openNewInterviewBtn) {
        openNewInterviewBtn.addEventListener("click", function () {
          newInterviewModal.classList.add("open");
        });
      }
      document.querySelectorAll("[data-trigger-new-interview]").forEach(function (btn) {
        btn.addEventListener("click", function () {
          newInterviewModal.classList.add("open");
        });
      });
    }

    // Close modals via button, backdrop click, or Escape key
    document.querySelectorAll("[data-modal-close]").forEach(function (btn) {
      btn.addEventListener("click", closeAllModals);
    });
    document.querySelectorAll(".modal-backdrop").forEach(function (backdrop) {
      backdrop.addEventListener("click", function (e) {
        if (e.target === backdrop) closeAllModals();
      });
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape") closeAllModals();
    });

    // Mobile Filter Drawer toggle on Discover Talent
    var openFilterBtn = document.getElementById("openFilterDrawer");
    var closeFilterBtn = document.getElementById("closeFilterDrawer");
    var filterPanel = document.getElementById("discoverFilterPanel");
    if (openFilterBtn && filterPanel) {
      openFilterBtn.addEventListener("click", function () {
        filterPanel.classList.toggle("open");
      });
    }
    if (closeFilterBtn && filterPanel) {
      closeFilterBtn.addEventListener("click", function () {
        filterPanel.classList.remove("open");
      });
    }
  });
})();
