// ContestCV minimal offline client interactions

document.addEventListener("DOMContentLoaded", () => {
  const navToggle = document.getElementById("navToggle");
  const navLinks = document.getElementById("navLinks");
  if (navToggle && navLinks) {
    navToggle.addEventListener("click", () => {
      navLinks.classList.toggle("open");
    });
  }

  document.querySelectorAll(".alert-close").forEach((btn) => {
    btn.addEventListener("click", () => {
      const alert = btn.closest(".alert");
      if (alert) alert.remove();
    });
  });

  // Toggle candidate-only fields on registration form
  const roleSelect = document.getElementById("registerRole");
  const candidateFields = document.getElementById("candidateFields");
  const orgFields = document.getElementById("orgFields");
  if (roleSelect && candidateFields) {
    const syncRoleFields = () => {
      const role = roleSelect.value;
      candidateFields.style.display = role === "candidate" ? "" : "none";
      if (orgFields) {
        orgFields.style.display = role === "organizer" || role === "recruiter" ? "" : "none";
      }
    };
    roleSelect.addEventListener("change", syncRoleFields);
    syncRoleFields();
  }
});
