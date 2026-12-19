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

    // Student Profile Editor (/me/vault)
    var profileEditor = document.getElementById("studentProfileEditor");
    if (profileEditor) {
      // Live char counters
      document.querySelectorAll("[data-counter-target]").forEach(function (input) {
        var targetId = input.getAttribute("data-counter-target");
        var maxLen = parseInt(input.getAttribute("maxlength") || "0", 10);
        var counterEl = document.getElementById(targetId);
        if (!counterEl || !maxLen) return;
        var update = function () {
          counterEl.textContent = input.value.length + "/" + maxLen;
        };
        input.addEventListener("input", update);
        update();
      });

      // Tribe selector
      var tribeInput = document.getElementById("peTribeInput");
      var tribeCards = profileEditor.querySelectorAll("[data-tribe]");
      tribeCards.forEach(function (card) {
        card.addEventListener("click", function () {
          var key = card.getAttribute("data-tribe") || "";
          var isSame = tribeInput && tribeInput.value === key;
          tribeCards.forEach(function (c) { c.classList.remove("active"); });
          if (tribeInput) tribeInput.value = isSame ? "" : key;
          if (!isSame) card.classList.add("active");
        });
      });

      // Sub-fields multi-select chips
      var subFieldsDataEl = document.getElementById("fieldsSubfieldsData");
      var primaryFieldSel = document.getElementById("pePrimaryField");
      var subFieldsInput = document.getElementById("peSubFieldsInput");
      var subFieldCloud = document.getElementById("peSubFieldCloud");
      var fieldsMap = {};
      if (subFieldsDataEl) {
        try { fieldsMap = JSON.parse(subFieldsDataEl.textContent || "{}"); } catch (e) {}
      }
      var selectedSubFields = [];
      if (subFieldsInput) {
        try { selectedSubFields = JSON.parse(subFieldsInput.value || "[]"); } catch (e) { selectedSubFields = []; }
      }
      function syncSubFieldsInput() {
        if (subFieldsInput) subFieldsInput.value = JSON.stringify(selectedSubFields);
      }
      function renderSubFieldChips() {
        if (!subFieldCloud || !primaryFieldSel) return;
        var field = primaryFieldSel.value;
        var options = fieldsMap[field] || [];
        var merged = options.slice();
        selectedSubFields.forEach(function (sf) {
          if (options.indexOf(sf) === -1 && merged.indexOf(sf) === -1 && field === "Công nghệ") {
            return;
          }
        });
        subFieldCloud.innerHTML = "";
        merged.forEach(function (label) {
          var isSelected = selectedSubFields.indexOf(label) !== -1;
          var btn = document.createElement("button");
          btn.type = "button";
          btn.className = "pe-chip" + (isSelected ? " selected" : "");
          btn.textContent = label;
          if (isSelected) {
            var xSpan = document.createElement("span");
            xSpan.className = "pe-chip-x";
            xSpan.textContent = "×";
            btn.appendChild(xSpan);
          }
          btn.addEventListener("click", function () {
            var idx = selectedSubFields.indexOf(label);
            if (idx === -1) selectedSubFields.push(label);
            else selectedSubFields.splice(idx, 1);
            syncSubFieldsInput();
            renderSubFieldChips();
          });
          subFieldCloud.appendChild(btn);
        });
      }
      if (primaryFieldSel) {
        primaryFieldSel.addEventListener("change", renderSubFieldChips);
        renderSubFieldChips();
      }

      // Skills search + max 5 selector
      var maxSkills = parseInt(profileEditor.getAttribute("data-max-skills") || "5", 10);
      var skillsInput = document.getElementById("peSelectedSkillsInput");
      var skillsSearch = document.getElementById("peSkillSearch");
      var skillsCounter = document.getElementById("peSkillsCounter");
      var selectedSkillsRow = document.getElementById("peSelectedSkillsRow");
      var skillPoolCloud = document.getElementById("peSkillPoolCloud");
      var popularSkillsEl = document.getElementById("allSkillsData");
      var allSkills = [];
      if (popularSkillsEl) {
        try { allSkills = JSON.parse(popularSkillsEl.textContent || "[]"); } catch (e) {}
      }
      var selectedSkills = [];
      if (skillsInput) {
        try { selectedSkills = JSON.parse(skillsInput.value || "[]"); } catch (e) { selectedSkills = []; }
      }
      function syncSkillsInput() {
        if (skillsInput) skillsInput.value = JSON.stringify(selectedSkills);
      }
      function toggleSkill(name) {
        var clean = (name || "").trim();
        if (!clean) return;
        var idx = selectedSkills.indexOf(clean);
        if (idx !== -1) {
          selectedSkills.splice(idx, 1);
        } else if (selectedSkills.length < maxSkills) {
          selectedSkills.push(clean);
        } else if (window.showToast) {
          window.showToast("Chỉ được chọn tối đa " + maxSkills + " kỹ năng.");
        }
        syncSkillsInput();
        renderSkillsUI();
      }
      function renderSkillsUI() {
        if (skillsCounter) {
          skillsCounter.textContent = "Đã chọn " + selectedSkills.length + "/" + maxSkills + " kỹ năng";
        }
        if (selectedSkillsRow) {
          selectedSkillsRow.innerHTML = "";
          if (selectedSkills.length === 0) {
            var hint = document.createElement("span");
            hint.className = "muted small";
            hint.textContent = "Chưa chọn kỹ năng nào.";
            selectedSkillsRow.appendChild(hint);
          } else {
            selectedSkills.forEach(function (sk) {
              var chip = document.createElement("button");
              chip.type = "button";
              chip.className = "pe-chip selected";
              chip.textContent = sk;
              var x = document.createElement("span");
              x.className = "pe-chip-x";
              x.textContent = "×";
              chip.appendChild(x);
              chip.addEventListener("click", function () { toggleSkill(sk); });
              selectedSkillsRow.appendChild(chip);
            });
          }
        }
        if (skillPoolCloud) {
          var q = skillsSearch ? skillsSearch.value.trim().toLowerCase() : "";
          var list = q
            ? allSkills.filter(function (s) { return s.toLowerCase().indexOf(q) !== -1; })
            : allSkills.slice(0, 12);
          skillPoolCloud.innerHTML = "";
          list.forEach(function (sk) {
            var isSelected = selectedSkills.indexOf(sk) !== -1;
            var atCap = !isSelected && selectedSkills.length >= maxSkills;
            var btn = document.createElement("button");
            btn.type = "button";
            btn.className = "pe-chip" + (isSelected ? " selected" : "") + (atCap ? " disabled-cap" : "");
            btn.textContent = sk;
            btn.addEventListener("click", function () { toggleSkill(sk); });
            skillPoolCloud.appendChild(btn);
          });
          if (q && list.length === 0) {
            var addCustom = document.createElement("button");
            addCustom.type = "button";
            addCustom.className = "pe-chip";
            addCustom.textContent = "+ Thêm \"" + skillsSearch.value.trim() + "\"";
            addCustom.addEventListener("click", function () {
              toggleSkill(skillsSearch.value.trim());
              skillsSearch.value = "";
              renderSkillsUI();
            });
            skillPoolCloud.appendChild(addCustom);
          }
        }
      }
      if (skillsSearch) {
        skillsSearch.addEventListener("input", renderSkillsUI);
        skillsSearch.addEventListener("keydown", function (e) {
          if (e.key === "Enter") {
            e.preventDefault();
            var val = skillsSearch.value.trim();
            if (val) {
              toggleSkill(val);
              skillsSearch.value = "";
              renderSkillsUI();
            }
          }
        });
      }
      renderSkillsUI();

      // Add Project & Add Contest modals
      var addProjectModal = document.getElementById("addProjectModal");
      var addContestModal = document.getElementById("addContestModal");
      document.querySelectorAll("[data-open-modal]").forEach(function (btn) {
        btn.addEventListener("click", function () {
          var target = document.getElementById(btn.getAttribute("data-open-modal"));
          if (target) target.classList.add("open");
        });
      });
      if (addProjectModal || addContestModal) {
        // already handled by closeAllModals / [data-modal-close]
      }

      // CV file upload auto-display name & submit button enable
      var cvFileInput = document.getElementById("peCvFileInput");
      var cvFileLabel = document.getElementById("peCvFileLabel");
      var cvUploadBtn = document.getElementById("peCvUploadBtn");
      if (cvFileInput && cvFileLabel) {
        cvFileInput.addEventListener("change", function () {
          if (cvFileInput.files && cvFileInput.files.length > 0) {
            cvFileLabel.textContent = cvFileInput.files[0].name;
            if (cvUploadBtn) cvUploadBtn.style.display = "inline-flex";
          }
        });
      }
    }
  });
})();
