const state = {
  student: null,
  courses: [],
  jobs: [],
  tests: {},
  recruiterShortlist: [],
  activeTest: null,
  theme: localStorage.getItem('techvault-theme') || 'dark'
};

const loginModal = document.getElementById('student-login-modal');
const testModal = document.getElementById('student-test-modal');
const toast = document.getElementById('toast');

document.documentElement.setAttribute('data-theme', state.theme);
wireEvents();
bootstrap(localStorage.getItem('techvault-student-email') || '');

async function bootstrap(email) {
  const data = await fetchJson(`/api/student/bootstrap?email=${encodeURIComponent(email)}`);
  state.student = data.student;
  state.courses = data.courses;
  state.jobs = data.jobs;
  state.tests = data.tests;
  state.recruiterShortlist = data.recruiter_shortlist;
  render();
}

function wireEvents() {
  document.getElementById('theme-toggle').addEventListener('click', toggleTheme);
  document.getElementById('open-student-login').addEventListener('click', () => openModal(loginModal));
  document.getElementById('student-logout').addEventListener('click', logoutStudent);
  document.querySelectorAll('[data-close="student-login"]').forEach((node) => node.addEventListener('click', () => closeModal(loginModal)));
  document.querySelectorAll('[data-close="student-test"]').forEach((node) => node.addEventListener('click', () => closeModal(testModal)));

  document.getElementById('student-login-form').addEventListener('submit', async (event) => {
    event.preventDefault();
    const payload = Object.fromEntries(new FormData(event.currentTarget).entries());
    const data = await postJson('/api/student/login', payload);
    state.student = data.student;
    localStorage.setItem('techvault-student-email', state.student.email);
    closeModal(loginModal);
    showToast('Student profile saved.');
    render();
  });

  document.getElementById('resume-form').addEventListener('submit', async (event) => {
    event.preventDefault();
    if (!state.student) {
      showToast('Please register as a student first.');
      return;
    }
    const formData = new FormData(event.currentTarget);
    formData.append('email', state.student.email);
    const response = await fetch('/api/student/upload-resume', { method: 'POST', body: formData });
    const data = await response.json();
    if (!response.ok) {
      showToast(data.message || 'Resume upload failed.');
      return;
    }
    state.student = data.student;
    showToast('Resume uploaded.');
    renderProfile();
  });

  document.getElementById('student-test-form').addEventListener('submit', submitStudentTest);
}

function render() {
  renderProfile();
  renderCourses();
  renderJobs();
  renderRecruiter();
}

function renderProfile() {
  const panel = document.getElementById('student-profile-panel');
  const resumeStatus = document.getElementById('resume-status');
  if (!state.student) {
    panel.innerHTML = '<h3>No student logged in</h3><p class="subcopy">Use the Student Login button to register with your full details.</p>';
    resumeStatus.innerHTML = '<div class="simple-row"><strong>No resume uploaded</strong><p>Register and upload your resume to unlock job tests.</p></div>';
    return;
  }
  panel.innerHTML = `
    <p class="tag">${initials(state.student.name)}</p>
    <h3>Student profile active</h3>
    <p class="subcopy">Your profile is saved and ready for learning, tests, resume upload, and job applications.</p>
    <div class="simple-list">
      <div class="simple-row"><strong>Learning access enabled</strong><p>Registered successfully. Personal details are hidden from the dashboard view.</p></div>
      <div class="simple-row"><strong>${state.student.certificates.length} certificate(s)</strong><p>${state.student.certificates.length ? state.student.certificates.map((item) => item.title).join(', ') : 'No certificates yet'}</p></div>
    </div>`;
  resumeStatus.innerHTML = state.student.resume_name
    ? `<div class="simple-row"><strong>${state.student.resume_name}</strong><p>Resume saved for job applications.</p></div>`
    : '<div class="simple-row"><strong>No resume uploaded</strong><p>Please upload your resume before taking a job test.</p></div>';
}

function renderCourses() {
  const root = document.getElementById('student-courses');
  if (!state.courses.length) {
    root.innerHTML = '<article class="panel course-card"><h3>No published courses yet</h3><p class="subcopy">Courses will appear here only after the admin publishes them.</p></article>';
    return;
  }
  root.innerHTML = state.courses.map((course) => {
    const progress = state.student?.progress?.[course.track] || 0;
    const score = state.student?.checkpoint_scores?.[course.track] || 0;
    return `
      <article class="panel course-card">
        <p class="tag">${course.track}</p>
        <h3>${course.title}</h3>
        <p class="subcopy">${course.description}</p>
        <div class="card-meta">
          <span class="meta-chip">${course.level}</span>
          <span class="meta-chip">${course.videos} videos</span>
          <span class="meta-chip">Checkpoint after ${course.checkpoint_after}</span>
        </div>
        <div class="progress-bar"><span style="width:${progress}%"></span></div>
        <div class="simple-row"><strong>Progress ${progress}%</strong><p>Last checkpoint score ${score}%</p></div>
        <div class="job-actions">
          <button class="primary-btn" type="button" onclick="advanceTrack('${course.track}')">Complete Next Lesson</button>
          <button class="ghost-btn" type="button" onclick="openTestModal('${course.track}', '')">Take Checkpoint Test</button>
          ${course.video_path ? `<a class="ghost-btn" href="${course.video_path}" target="_blank" rel="noreferrer">Open Video</a>` : ''}
        </div>
      </article>`;
  }).join('');
}

function renderJobs() {
  const root = document.getElementById('student-jobs');
  if (!state.jobs.length) {
    root.innerHTML = '<article class="panel job-card"><h3>No jobs published yet</h3><p class="subcopy">Jobs will appear here only after the admin publishes them.</p></article>';
    return;
  }
  root.innerHTML = state.jobs.map((job) => {
    const eligible = state.student?.job_eligibility?.[job.slug];
    const score = state.student?.job_scores?.[job.slug] || 0;
    return `
      <article class="panel job-card">
        <p class="tag">${job.type}</p>
        <h3>${job.title}</h3>
        <p class="subcopy">${job.company} - ${job.location} - ${job.salary}</p>
        <div class="card-meta">${job.skills.map((skill) => `<span class="meta-chip">${skill}</span>`).join('')}</div>
        <div class="simple-row"><strong>Test track ${job.track}</strong><p>Last screening score ${score}%</p></div>
        <div class="job-actions">
          <button class="primary-btn" type="button" onclick="openTestModal('${job.track}', '${job.slug}')">Take ${job.track} test</button>
          <a class="ghost-btn ${eligible ? '' : 'locked-link'}" href="${job.apply_url}" target="_blank" rel="noreferrer">Apply Now</a>
        </div>
      </article>`;
  }).join('');
}

function renderRecruiter() {
  const root = document.getElementById('recruiter-list');
  root.innerHTML = state.recruiterShortlist.length
    ? state.recruiterShortlist.map((candidate) => `<div class="simple-row"><strong>${candidate.name}</strong><p>${candidate.college_name} - ${candidate.qualification}</p><p>Average score ${candidate.average_score}% - Progress ${candidate.progress}% - ${candidate.certified ? 'Certified' : 'Reviewing'}</p></div>`).join('')
    : '<div class="simple-row"><strong>No qualified candidates yet</strong></div>';
}

async function advanceTrack(track) {
  if (!state.student) {
    showToast('Please register first.');
    return;
  }
  const data = await postJson('/api/student/progress', { email: state.student.email, track, increment: 12 });
  state.student = data.student;
  showToast('Progress updated.');
  renderCourses();
  renderProfile();
}

function openTestModal(track, jobSlug) {
  if (!state.student) {
    showToast('Please register first.');
    return;
  }
  if (jobSlug && !state.student.resume_name) {
    showToast('Please upload your resume before taking a job test.');
    return;
  }
  const config = state.tests[track];
  state.activeTest = { track, jobSlug };
  document.getElementById('student-test-tag').textContent = config.label;
  document.getElementById('student-test-title').textContent = `Pass at least ${config.pass_mark} out of ${config.questions.length}`;
  document.getElementById('student-test-form').innerHTML = config.questions.map((question, index) => `
    <div class="simple-row">
      <strong>${index + 1}. ${question.question}</strong>
      <select name="q${index}" required>
        <option value="">Choose an answer</option>
        ${question.options.map((option) => `<option value="${escapeHtml(option)}">${escapeHtml(option)}</option>`).join('')}
      </select>
    </div>`).join('') + '<button class="primary-btn full-btn" type="submit">Submit Test</button>';
  openModal(testModal);
}

async function submitStudentTest(event) {
  event.preventDefault();
  const config = state.tests[state.activeTest.track];
  const formData = new FormData(event.currentTarget);
  const answers = config.questions.map((_, index) => formData.get(`q${index}`));
  const data = await postJson('/api/student/test', {
    email: state.student.email,
    test_key: state.activeTest.track,
    job_slug: state.activeTest.jobSlug,
    answers,
  });
  state.student = data.student;
  closeModal(testModal);
  document.getElementById('student-job-result').innerHTML = `<p class="tag">Application Status</p><h3>${data.passed ? 'Eligible to apply' : 'Not eligible yet'} - ${data.score}%</h3><p class="subcopy">${data.passed ? 'Required test cleared. Matching apply link is now active.' : 'Required score not cleared. Revise and try again.'}</p>`;
  showToast(data.passed ? 'Test cleared.' : 'Test not cleared.');
  render();
}

function toggleTheme() {
  state.theme = state.theme === 'dark' ? 'light' : 'dark';
  document.documentElement.setAttribute('data-theme', state.theme);
  localStorage.setItem('techvault-theme', state.theme);
}

function logoutStudent() {
  state.student = null;
  localStorage.removeItem('techvault-student-email');
  render();
  showToast('Student logged out.');
}

function openModal(node) { node.classList.remove('hidden'); }
function closeModal(node) { node.classList.add('hidden'); }
function initials(name) { return name.split(' ').slice(0, 2).map((item) => item[0] || '').join('').toUpperCase(); }
function escapeHtml(value) { return String(value).replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;').replaceAll('"', '&quot;').replaceAll("'", '&#39;'); }
function showToast(message) { toast.textContent = message; toast.classList.add('show'); clearTimeout(showToast.timer); showToast.timer = setTimeout(() => toast.classList.remove('show'), 2200); }
async function fetchJson(url) { const response = await fetch(url); return response.json(); }
async function postJson(url, payload) { const response = await fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) }); const data = await response.json(); if (!response.ok) { showToast(data.message || 'Request failed.'); throw new Error(data.message || 'Request failed.'); } return data; }
window.advanceTrack = advanceTrack;
window.openTestModal = openTestModal;
