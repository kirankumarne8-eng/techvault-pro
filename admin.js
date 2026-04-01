const state = {
  admin: null,
  courses: [],
  jobs: [],
  tests: {},
  adminActivity: [],
  theme: localStorage.getItem('techvault-theme') || 'dark',
  editingCourse: null,
  editingJob: null
};

const loginModal = document.getElementById('admin-login-modal');
const toast = document.getElementById('toast');

document.documentElement.setAttribute('data-theme', state.theme);
wireEvents();
bootstrapAdmin();

async function bootstrapAdmin() {
  const data = await fetchJson('/api/admin/bootstrap');
  state.courses = data.courses;
  state.jobs = data.jobs;
  state.tests = data.tests;
  state.adminActivity = data.admin_activity;
  render();
}

function wireEvents() {
  document.getElementById('theme-toggle').addEventListener('click', toggleTheme);
  document.getElementById('open-admin-login').addEventListener('click', () => openModal(loginModal));
  document.getElementById('admin-logout').addEventListener('click', logoutAdmin);
  document.querySelectorAll('[data-close="admin-login"]').forEach((node) => node.addEventListener('click', () => closeModal(loginModal)));
  document.getElementById('course-cancel-edit').addEventListener('click', resetCourseForm);
  document.getElementById('job-cancel-edit').addEventListener('click', resetJobForm);

  document.getElementById('admin-login-form').addEventListener('submit', async (event) => {
    event.preventDefault();
    const payload = Object.fromEntries(new FormData(event.currentTarget).entries());
    const data = await postJson('/api/admin/login', payload);
    state.admin = data.admin;
    closeModal(loginModal);
    showToast('Admin login successful.');
    renderGate();
  });

  document.getElementById('admin-course-form').addEventListener('submit', async (event) => {
    event.preventDefault();
    ensureAdmin();
    const formData = new FormData(event.currentTarget);
    const response = await fetch('/api/admin/course', { method: 'POST', body: formData });
    const data = await response.json();
    if (!response.ok) {
      showToast(data.message || 'Course publish failed.');
      return;
    }
    state.courses = data.courses;
    state.adminActivity = data.admin_activity;
    event.currentTarget.reset();
    showToast('Course published.');
    render();
  });

  document.getElementById('admin-job-form').addEventListener('submit', async (event) => {
    event.preventDefault();
    ensureAdmin();
    const payload = Object.fromEntries(new FormData(event.currentTarget).entries());
    const data = await postJson('/api/admin/job', payload);
    state.jobs = data.jobs;
    state.adminActivity = data.admin_activity;
    event.currentTarget.reset();
    showToast('Job published.');
    render();
  });

  document.getElementById('admin-test-form').addEventListener('submit', async (event) => {
    event.preventDefault();
    ensureAdmin();
    const payload = Object.fromEntries(new FormData(event.currentTarget).entries());
    const data = await postJson('/api/admin/test-rule', payload);
    state.tests = data.tests;
    state.adminActivity = data.admin_activity;
    event.currentTarget.reset();
    showToast('Pass rule updated.');
    renderActivity();
  });
}

function render() {
  renderCourses();
  renderJobs();
  renderActivity();
  renderGate();
}

function renderCourses() {
  document.getElementById('admin-courses').innerHTML = state.courses.length
    ? state.courses.map((course) => `<div class="simple-row"><strong>${course.title}</strong><p>${course.track} - ${course.level} - ${course.published ? 'Published' : 'Hidden'}</p><p>${course.video_name || 'No video uploaded'}</p><div class="job-actions"><button class="ghost-btn" type="button" onclick="editCourse('${course.slug}')">Edit</button><button class="ghost-btn" type="button" onclick="deleteCourse('${course.slug}')">Delete</button></div></div>`).join('')
    : '<div class="simple-row"><strong>No courses yet</strong></div>';
}

function renderJobs() {
  document.getElementById('admin-jobs').innerHTML = state.jobs.length
    ? state.jobs.map((job) => `<div class="simple-row"><strong>${job.title}</strong><p>${job.company} - ${job.track} - ${job.published ? 'Published' : 'Hidden'}</p><p>${job.location} - ${job.salary}</p><div class="job-actions"><button class="ghost-btn" type="button" onclick="editJob('${job.slug}')">Edit</button><button class="ghost-btn" type="button" onclick="deleteJob('${job.slug}')">Delete</button></div></div>`).join('')
    : '<div class="simple-row"><strong>No jobs yet</strong></div>';
}

function renderActivity() {
  document.getElementById('admin-activity').innerHTML = state.adminActivity.length
    ? state.adminActivity.map((item) => `<div class="simple-row"><strong>${item}</strong></div>`).join('')
    : '<div class="simple-row"><strong>No activity yet</strong></div>';
}

function renderGate() {
  const hiddenBlocks = document.querySelectorAll('.admin-locked-block');
  const gate = document.getElementById('admin-gate-panel');
  if (state.admin) {
    hiddenBlocks.forEach((node) => node.classList.remove('hidden-admin'));
    gate.innerHTML = `<h3>Welcome, ${state.admin.name}</h3><p class="subcopy">You are logged in and can now publish courses, videos, jobs, and test rule changes.</p>`;
    return;
  }
  hiddenBlocks.forEach((node) => node.classList.add('hidden-admin'));
  gate.innerHTML = '<h3>Admin login required</h3><p class="subcopy">Log in to publish courses, upload videos, post jobs, and update test rules.</p>';
}

function ensureAdmin() {
  if (!state.admin) {
    showToast('Please log in as admin first.');
    throw new Error('Admin login required');
  }
}

function toggleTheme() {
  state.theme = state.theme === 'dark' ? 'light' : 'dark';
  document.documentElement.setAttribute('data-theme', state.theme);
  localStorage.setItem('techvault-theme', state.theme);
}

function logoutAdmin() {
  state.admin = null;
  renderGate();
  showToast('Admin logged out.');
}

function editCourse(slug) {
  const course = state.courses.find((item) => item.slug === slug);
  if (!course) return;
  state.editingCourse = slug;
  const form = document.getElementById('admin-course-form');
  form.elements.edit_slug.value = course.slug;
  form.elements.title.value = course.title;
  form.elements.track.value = course.track;
  form.elements.level.value = course.level;
  form.elements.videos.value = course.videos;
  form.elements.checkpoint_after.value = course.checkpoint_after;
  form.elements.topics.value = course.topics.join(', ');
  form.elements.description.value = course.description;
  form.querySelector('.primary-btn').textContent = 'Update Course';
}

async function deleteCourse(slug) {
  ensureAdmin();
  const data = await postJson('/api/admin/course/delete', { slug });
  state.courses = data.courses;
  state.adminActivity = data.admin_activity;
  resetCourseForm();
  render();
  showToast('Course deleted.');
}

function resetCourseForm() {
  state.editingCourse = null;
  const form = document.getElementById('admin-course-form');
  form.reset();
  form.elements.edit_slug.value = '';
  form.querySelector('.primary-btn').textContent = 'Publish Course';
}

function editJob(slug) {
  const job = state.jobs.find((item) => item.slug === slug);
  if (!job) return;
  state.editingJob = slug;
  const form = document.getElementById('admin-job-form');
  form.elements.edit_slug.value = job.slug;
  form.elements.title.value = job.title;
  form.elements.company.value = job.company;
  form.elements.location.value = job.location;
  form.elements.type.value = job.type;
  form.elements.track.value = job.track;
  form.elements.salary.value = job.salary;
  form.elements.skills.value = job.skills.join(', ');
  form.elements.apply_url.value = job.apply_url;
  form.querySelector('.primary-btn').textContent = 'Update Job';
}

async function deleteJob(slug) {
  ensureAdmin();
  const data = await postJson('/api/admin/job/delete', { slug });
  state.jobs = data.jobs;
  state.adminActivity = data.admin_activity;
  resetJobForm();
  render();
  showToast('Job deleted.');
}

function resetJobForm() {
  state.editingJob = null;
  const form = document.getElementById('admin-job-form');
  form.reset();
  form.elements.edit_slug.value = '';
  form.querySelector('.primary-btn').textContent = 'Publish Job';
}

function openModal(node) { node.classList.remove('hidden'); }
function closeModal(node) { node.classList.add('hidden'); }
function showToast(message) { toast.textContent = message; toast.classList.add('show'); clearTimeout(showToast.timer); showToast.timer = setTimeout(() => toast.classList.remove('show'), 2200); }
async function fetchJson(url) { const response = await fetch(url); return response.json(); }
async function postJson(url, payload) { const response = await fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) }); const data = await response.json(); if (!response.ok) { showToast(data.message || 'Request failed.'); throw new Error(data.message || 'Request failed.'); } return data; }
window.editCourse = editCourse;
window.deleteCourse = deleteCourse;
window.editJob = editJob;
window.deleteJob = deleteJob;
