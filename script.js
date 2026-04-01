const state = {
  student: null,
  courses: [],
  jobs: [],
  tests: {},
  adminActivity: [],
  recruiterShortlist: [],
  activeTest: null,
  theme: localStorage.getItem("techvault-theme") || "dark",
  admin: null
};

const loginModal = document.getElementById("login-modal");
const testModal = document.getElementById("test-modal");
const adminLoginModal = document.getElementById("admin-login-modal");
const toast = document.getElementById("toast");

document.documentElement.setAttribute("data-theme", state.theme);
wireEvents();
bootstrap();

async function bootstrap(email = localStorage.getItem("techvault-email") || "akhil@student.com") {
  const data = await fetchJson(`/api/bootstrap?email=${encodeURIComponent(email)}`);
  state.student = data.student;
  state.courses = data.courses;
  state.jobs = data.jobs;
  state.tests = data.tests;
  state.adminActivity = data.admin_activity;
  state.recruiterShortlist = data.recruiter_shortlist;
  localStorage.setItem("techvault-email", state.student.email);
  render();
}

function wireEvents() {
  document.getElementById("open-login").addEventListener("click", () => openModal(loginModal));
  document.getElementById("open-admin-login").addEventListener("click", () => openModal(adminLoginModal));
  document.getElementById("open-admin-login-inline").addEventListener("click", () => openModal(adminLoginModal));
  document.getElementById("theme-toggle").addEventListener("click", toggleTheme);
  document.querySelectorAll("[data-close='login']").forEach((node) => node.addEventListener("click", () => closeModal(loginModal)));
  document.querySelectorAll("[data-close='test']").forEach((node) => node.addEventListener("click", () => closeModal(testModal)));
  document.querySelectorAll("[data-close='admin']").forEach((node) => node.addEventListener("click", () => closeModal(adminLoginModal)));

  document.getElementById("login-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const payload = Object.fromEntries(new FormData(event.currentTarget).entries());
    const data = await postJson("/api/login", payload);
    state.student = data.student;
    localStorage.setItem("techvault-email", state.student.email);
    closeModal(loginModal);
    showToast("Student profile connected.");
    render();
  });

  document.getElementById("admin-login-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const payload = Object.fromEntries(new FormData(event.currentTarget).entries());
    const data = await postJson("/api/admin/login", payload);
    state.admin = data.admin;
    closeModal(adminLoginModal);
    showToast("Admin login successful.");
    renderAdminAccess();
  });

  document.getElementById("course-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const payload = Object.fromEntries(new FormData(event.currentTarget).entries());
    const data = await postJson("/api/admin/course", payload);
    state.courses = data.courses;
    state.adminActivity = data.admin_activity;
    event.currentTarget.reset();
    showToast("Course added.");
    render();
  });

  document.getElementById("job-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const payload = Object.fromEntries(new FormData(event.currentTarget).entries());
    const data = await postJson("/api/admin/job", payload);
    state.jobs = data.jobs;
    state.adminActivity = data.admin_activity;
    event.currentTarget.reset();
    showToast("Job posted.");
    render();
  });

  document.getElementById("test-rule-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const payload = Object.fromEntries(new FormData(event.currentTarget).entries());
    const data = await postJson("/api/admin/test-rule", payload);
    state.tests = data.tests;
    state.adminActivity = data.admin_activity;
    event.currentTarget.reset();
    showToast("Test rule updated.");
    renderAdminActivity();
  });

  document.getElementById("test-form").addEventListener("submit", submitActiveTest);
}

function render() {
  renderStudent();
  renderCourses();
  renderJobs();
  renderAdminActivity();
  renderRecruiter();
  renderHeroStats();
  renderAdminAccess();
}

function renderStudent() {
  const student = state.student;
  const overallProgress = average(Object.values(student.progress));
  const averageScore = average(Object.values(student.checkpoint_scores));

  document.getElementById("student-name").textContent = student.name;
  document.getElementById("student-email").textContent = student.email;
  document.getElementById("overall-progress").textContent = `${overallProgress}%`;
  document.getElementById("average-score").textContent = `${averageScore}%`;
  document.getElementById("certificate-count").textContent = `${student.certificates.length} Certificate${student.certificates.length === 1 ? "" : "s"}`;
  document.getElementById("avatar").textContent = initials(student.name);
  document.getElementById("student-profile-details").innerHTML = `
    <div class="simple-row"><strong>${student.qualification || "Qualification pending"}</strong><p>${student.branch || "Branch pending"}</p></div>
    <div class="simple-row"><strong>${student.college_name || "College pending"}</strong><p>${student.city || "City pending"} - ${student.graduation_year || "Year pending"}</p></div>
    <div class="simple-row"><strong>${student.phone || "Phone pending"}</strong><p>Saved student profile details</p></div>
  `;

  document.getElementById("progress-list").innerHTML = state.courses.length ? state.courses.map((course) => {
    const track = course.id.includes("python") ? "python" : "java";
    const progress = student.progress[track] || 0;
    return `
      <div class="progress-item">
        <div class="progress-row">
          <strong>${course.title}</strong>
          <span>${progress}%</span>
        </div>
        <div class="progress-bar"><span style="width:${progress}%"></span></div>
        <div class="job-actions" style="margin-top:12px;">
          <button class="primary-btn" type="button" onclick="advanceTrack('${track}')">Complete Next Lesson</button>
          <button class="ghost-btn" type="button" onclick="openCheckpointTest('${track}')">Take Checkpoint</button>
        </div>
      </div>`;
  }).join("") : `<div class="simple-row"><strong>No published courses yet</strong><p>Once the admin adds and publishes courses, they will appear here.</p></div>`;

  document.getElementById("certificate-list").innerHTML = student.certificates.length
    ? student.certificates.map((cert) => `<div class="simple-row"><strong>${cert.title}</strong><p>Issued on ${cert.issued_on}</p></div>`).join("")
    : `<div class="simple-row"><strong>No certificates yet</strong><p>Pass a test with a strong score to generate one.</p></div>`;
}

function renderCourses() {
  document.getElementById("courses-grid").innerHTML = state.courses.length ? state.courses.map((course) => {
    const track = course.id.includes("python") ? "python" : "java";
    const progress = state.student.progress[track] || 0;
    const score = state.student.checkpoint_scores[track] || 0;
    return `
      <article class="course-card">
        <p class="section-tag">${course.level}</p>
        <h3>${course.title}</h3>
        <p>${course.description}</p>
        <div class="card-meta">
          <span class="meta-chip">${course.videos} videos</span>
          <span class="meta-chip">Checkpoint after ${course.checkpoint_after}</span>
          ${course.topics.map((topic) => `<span class="meta-chip">${topic}</span>`).join("")}
        </div>
        <div class="progress-bar"><span style="width:${progress}%"></span></div>
        <div class="simple-row">
          <strong>Last checkpoint score: ${score}%</strong>
          <p>Sequential release flow remains built into this path.</p>
        </div>
      </article>`;
  }).join("") : `<article class="course-card"><h3>No courses published yet</h3><p>Only admin-published courses appear on the website. Please add a course from the admin panel.</p></article>`;
}

function renderJobs() {
  document.getElementById("jobs-grid").innerHTML = state.jobs.length ? state.jobs.map((job) => {
    const eligible = state.student.job_eligibility[job.id];
    return `
      <article class="job-card">
        <p class="section-tag">${job.type}</p>
        <h3>${job.title}</h3>
        <p>${job.company} - ${job.location} - ${job.salary}</p>
        <div class="skill-row">${job.skills.map((skill) => `<span class="meta-chip">${skill}</span>`).join("")}</div>
        <div class="job-actions">
          <button class="primary-btn" type="button" onclick="openJobTest('${job.id}', '${job.track}')">Take ${job.track} Test</button>
          <a class="apply-link ${eligible ? '' : 'locked'}" href="${job.apply_url}" target="_blank" rel="noreferrer">Apply Now</a>
        </div>
      </article>`;
  }).join("") : `<article class="job-card"><h3>No jobs published yet</h3><p>Admin must publish job openings first. They will show here automatically after publishing.</p></article>`;
}

function renderAdminActivity() {
  document.getElementById("admin-activity-list").innerHTML = state.adminActivity.length
    ? state.adminActivity.map((item) => `<div class="simple-row"><strong>${item}</strong></div>`).join("")
    : `<div class="simple-row"><strong>No activity yet</strong></div>`;
}

function renderRecruiter() {
  document.getElementById("recruiter-list").innerHTML = state.recruiterShortlist.length
    ? state.recruiterShortlist.map((candidate) => `
      <div class="simple-row">
        <div class="simple-row-head"><strong>${candidate.name}</strong></div>
        <p>${candidate.email}</p>
        <p>Average score ${candidate.average_score}% - Progress ${candidate.progress}% - ${candidate.certified ? 'Certified' : 'Needs review'}</p>
      </div>`).join("")
    : `<div class="simple-row"><strong>No qualified candidates yet</strong></div>`;
}

function renderHeroStats() {
  document.getElementById("hero-course-count").textContent = state.courses.length;
  document.getElementById("hero-job-count").textContent = state.jobs.length;
  document.getElementById("hero-candidate-count").textContent = state.recruiterShortlist.length;
}

function renderAdminAccess() {
  const adminGrid = document.querySelector(".admin-grid");
  const adminLockPanel = document.getElementById("admin-lock-panel");
  if (state.admin) {
    adminGrid.classList.remove("locked");
    adminLockPanel.classList.add("hidden-lock");
    return;
  }
  adminGrid.classList.add("locked");
  adminLockPanel.classList.remove("hidden-lock");
}

async function advanceTrack(track) {
  const data = await postJson("/api/progress", { email: state.student.email, name: state.student.name, track, increment: 12 });
  state.student = data.student;
  showToast(`${track.toUpperCase()} progress saved.`);
  renderStudent();
  renderCourses();
}

function openCheckpointTest(track) {
  openTest(track, null);
}

function openJobTest(jobId, track) {
  openTest(track, jobId);
}

function openTest(track, jobId) {
  const config = state.tests[track];
  state.activeTest = { track, jobId };
  document.getElementById("test-label").textContent = config.label;
  document.getElementById("test-title").textContent = `Pass at least ${config.pass_mark} out of ${config.questions.length}`;
  document.getElementById("test-form").innerHTML = `
    ${jobId ? `<input name="resume_name" placeholder="Resume file name" required>` : ""}
    ${config.questions.map((question, index) => `
      <div class="quiz-question">
        <label>${index + 1}. ${question.question}</label>
        <select name="q${index}" required>
          <option value="">Choose an answer</option>
          ${question.options.map((option) => `<option value="${escapeHtml(option)}">${escapeHtml(option)}</option>`).join("")}
        </select>
      </div>`).join("")}
    <button class="primary-btn full-btn" type="submit">Submit Test</button>`;
  openModal(testModal);
}

async function submitActiveTest(event) {
  event.preventDefault();
  const formData = new FormData(event.currentTarget);
  const config = state.tests[state.activeTest.track];
  const answers = config.questions.map((_, index) => formData.get(`q${index}`));
  const payload = {
    email: state.student.email,
    name: state.student.name,
    test_key: state.activeTest.track,
    job_id: state.activeTest.jobId,
    resume_name: formData.get("resume_name") || "",
    answers
  };
  const data = await postJson("/api/test", payload);
  state.student = data.student;
  closeModal(testModal);
  document.getElementById("job-result-panel").innerHTML = `
    <p class="section-tag">Application Status</p>
    <h3>${data.passed ? 'Eligible to apply' : 'Not eligible yet'} - ${data.score}%</h3>
    <p>${data.passed ? 'Required test cleared. Matching application link is now active.' : 'Required score not cleared. Revise the basics and try again.'}</p>`;
  showToast(data.passed ? "Test cleared." : "Test not cleared.");
  render();
}

function toggleTheme() {
  state.theme = state.theme === "dark" ? "light" : "dark";
  document.documentElement.setAttribute("data-theme", state.theme);
  localStorage.setItem("techvault-theme", state.theme);
}

function openModal(element) {
  element.classList.remove("hidden");
}

function closeModal(element) {
  element.classList.add("hidden");
}

function showToast(message) {
  toast.textContent = message;
  toast.classList.add("show");
  clearTimeout(showToast.timer);
  showToast.timer = setTimeout(() => toast.classList.remove("show"), 2200);
}

async function fetchJson(url) {
  const response = await fetch(url);
  if (!response.ok) {
    throw new Error(`Request failed: ${response.status}`);
  }
  return response.json();
}

async function postJson(url, payload) {
  const response = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload)
  });
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({ message: "Request failed." }));
    showToast(errorData.message || "Request failed.");
    throw new Error(errorData.message || "Request failed.");
  }
  return response.json();
}

function average(values) {
  return Math.round(values.reduce((sum, value) => sum + value, 0) / Math.max(values.length, 1));
}

function initials(name) {
  return name.split(" ").slice(0, 2).map((part) => part[0] || "").join("").toUpperCase();
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

window.advanceTrack = advanceTrack;
window.openCheckpointTest = openCheckpointTest;
window.openJobTest = openJobTest;
