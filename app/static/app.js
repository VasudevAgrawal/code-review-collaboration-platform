/* ============================================================
   Code Review & Collaboration Platform - Frontend Logic
   Plain JS (no build step) talking to the FastAPI backend
   served from the same origin.
   ============================================================ */

const STATUS_LABELS = {
  open: "Open",
  changes_requested: "Changes Requested",
  approved: "Approved",
  merged: "Merged",
  closed: "Closed",
  in_progress: "In Progress",
};

const PRIORITY_LABELS = { low: "Low", medium: "Medium", high: "High", critical: "Critical" };

let currentUser = null;
let currentProject = null;
let currentMembership = null; // { role: "owner" | "maintainer" | ... } or null

/* ---------------- API helper ---------------- */

async function api(path, { method = "GET", body = null, form = false } = {}) {
  const headers = {};
  const token = localStorage.getItem("token");
  if (token) headers["Authorization"] = `Bearer ${token}`;

  let fetchBody = body;
  if (body && !form) {
    headers["Content-Type"] = "application/json";
    fetchBody = JSON.stringify(body);
  }

  const res = await fetch(path, { method, headers, body: fetchBody });

  if (!res.ok) {
    let detail = res.statusText;
    try {
      const data = await res.json();
      if (data.detail) {
        detail = typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail);
      }
    } catch (_) {
      /* ignore parse errors */
    }
    const err = new Error(detail);
    err.status = res.status;
    throw err;
  }

  if (res.status === 204) return null;
  const text = await res.text();
  return text ? JSON.parse(text) : null;
}

/* ---------------- Toast ---------------- */

function toast(message, isError = false) {
  const el = document.getElementById("toast");
  el.textContent = message;
  el.classList.toggle("toast-error", isError);
  el.classList.remove("hidden");
  clearTimeout(toast._t);
  toast._t = setTimeout(() => el.classList.add("hidden"), 3000);
}

function escapeHtml(str) {
  if (str == null) return "";
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

/* ---------------- View switching ---------------- */

function showView(viewId) {
  document.querySelectorAll("#app > section").forEach((s) => s.classList.add("hidden"));
  document.getElementById(viewId).classList.remove("hidden");
}

function setupTabs(container) {
  const tabBtns = container.querySelectorAll(".tab-btn");
  tabBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      const tabName = btn.dataset.tab;
      container.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");

      // Sibling tab-panels: for auth form (panels are siblings of tabs container)
      const panels = container.parentElement.querySelectorAll(".tab-panel");
      panels.forEach((p) => p.classList.remove("active"));

      const target =
        document.getElementById(`${tabName}Form`) || document.getElementById(`panel-${tabName}`);
      if (target) {
        target.classList.add("active");
        if (tabName === "issues") loadIssues();
        if (tabName === "discussions") loadDiscussions();
        if (tabName === "members") loadMembers();
        if (tabName === "reviews") loadReviews();
      }
    });
  });
}

/* ---------------- Auth ---------------- */

document.getElementById("loginForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const username = document.getElementById("loginUsername").value.trim();
  const password = document.getElementById("loginPassword").value;
  const errEl = document.getElementById("loginError");
  errEl.textContent = "";

  try {
    const body = new URLSearchParams();
    body.append("username", username);
    body.append("password", password);
    const data = await api("/auth/login", { method: "POST", body, form: true });
    localStorage.setItem("token", data.access_token);
    await loadCurrentUser();
    await enterApp();
  } catch (err) {
    errEl.textContent = err.message || "Login failed";
  }
});

document.getElementById("registerForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const errEl = document.getElementById("registerError");
  const okEl = document.getElementById("registerSuccess");
  errEl.textContent = "";
  okEl.textContent = "";

  const payload = {
    username: document.getElementById("regUsername").value.trim(),
    email: document.getElementById("regEmail").value.trim(),
    full_name: document.getElementById("regFullName").value.trim() || null,
    password: document.getElementById("regPassword").value,
  };

  try {
    await api("/auth/register", { method: "POST", body: payload });
    okEl.textContent = "Account created! You can now log in.";
    document.querySelector('.tab-btn[data-tab="login"]').click();
    document.getElementById("loginUsername").value = payload.username;
  } catch (err) {
    errEl.textContent = err.message || "Registration failed";
  }
});

document.getElementById("logoutBtn").addEventListener("click", () => {
  localStorage.removeItem("token");
  currentUser = null;
  currentProject = null;
  document.getElementById("userBox").classList.add("hidden");
  showView("authView");
});

async function loadCurrentUser() {
  currentUser = await api("/users/me");
  document.getElementById("userLabel").textContent = `${currentUser.username} (${currentUser.role})`;
  document.getElementById("userBox").classList.remove("hidden");
}

async function enterApp() {
  showView("projectsView");
  await loadProjects();
}

/* ---------------- Projects ---------------- */

document.getElementById("newProjectBtn").addEventListener("click", () => {
  document.getElementById("newProjectForm").classList.toggle("hidden");
});

document.getElementById("cancelNewProject").addEventListener("click", () => {
  document.getElementById("newProjectForm").classList.add("hidden");
});

document.getElementById("newProjectForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const errEl = document.getElementById("newProjectError");
  errEl.textContent = "";
  const payload = {
    name: document.getElementById("newProjectName").value.trim(),
    description: document.getElementById("newProjectDescription").value.trim() || null,
  };
  try {
    await api("/projects/", { method: "POST", body: payload });
    document.getElementById("newProjectForm").reset();
    document.getElementById("newProjectForm").classList.add("hidden");
    toast("Project created");
    await loadProjects();
  } catch (err) {
    errEl.textContent = err.message || "Could not create project";
  }
});

let projectSearchTimer;
document.getElementById("projectSearch").addEventListener("input", () => {
  clearTimeout(projectSearchTimer);
  projectSearchTimer = setTimeout(loadProjects, 300);
});

async function loadProjects() {
  const search = document.getElementById("projectSearch").value.trim();
  const params = new URLSearchParams();
  if (search) params.set("search", search);
  params.set("limit", "50");

  const listEl = document.getElementById("projectsList");
  try {
    const projects = await api(`/projects/?${params.toString()}`);
    if (!projects.length) {
      listEl.innerHTML = `<div class="empty-state">No projects yet. Create your first one!</div>`;
      return;
    }
    listEl.innerHTML = projects
      .map(
        (p) => `
        <div class="project-card" data-id="${p.id}">
          <h3>${escapeHtml(p.name)}</h3>
          <p>${escapeHtml(p.description || "No description")}</p>
        </div>`
      )
      .join("");
    listEl.querySelectorAll(".project-card").forEach((card) => {
      card.addEventListener("click", () => openProject(Number(card.dataset.id)));
    });
  } catch (err) {
    toast(err.message || "Could not load projects", true);
  }
}

document.getElementById("backToProjects").addEventListener("click", () => {
  showView("projectsView");
  loadProjects();
});

/* ---------------- Project Detail ---------------- */

async function openProject(projectId) {
  try {
    currentProject = await api(`/projects/${projectId}`);
  } catch (err) {
    toast(err.message || "Could not load project", true);
    return;
  }

  document.getElementById("projectTitle").textContent = currentProject.name;
  document.getElementById("projectDescription").textContent =
    currentProject.description || "No description provided.";

  // Reset to "reviews" tab
  const tabsContainer = document.getElementById("projectTabs");
  tabsContainer.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
  tabsContainer.querySelector('.tab-btn[data-tab="reviews"]').classList.add("active");
  document.querySelectorAll("#projectDetailView .tab-panel").forEach((p) => p.classList.remove("active"));
  document.getElementById("panel-reviews").classList.add("active");

  showView("projectDetailView");
  await determineMembership();
  await loadReviews();
}

async function determineMembership() {
  currentMembership = null;
  if (currentUser.role === "admin") {
    currentMembership = { role: "owner" }; // admins act as owners everywhere
    return;
  }
  try {
    const members = await api(`/projects/${currentProject.id}/members`);
    const mine = members.find((m) => m.user_id === currentUser.id);
    if (mine) currentMembership = mine;
  } catch (_) {
    /* ignore */
  }
}

function canManageProject() {
  return currentMembership && ["owner", "maintainer"].includes(currentMembership.role);
}

/* ---------------- Code Reviews ---------------- */

document.getElementById("newReviewBtn").addEventListener("click", () => {
  document.getElementById("newReviewForm").classList.toggle("hidden");
});

document.getElementById("newReviewForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const errEl = document.getElementById("newReviewError");
  errEl.textContent = "";
  const payload = {
    title: document.getElementById("reviewTitle").value.trim(),
    description: document.getElementById("reviewDescription").value.trim() || null,
    source_branch: document.getElementById("reviewSourceBranch").value.trim() || null,
    target_branch: document.getElementById("reviewTargetBranch").value.trim() || "main",
  };
  try {
    await api(`/projects/${currentProject.id}/reviews/`, { method: "POST", body: payload });
    document.getElementById("newReviewForm").reset();
    document.getElementById("reviewTargetBranch").value = "main";
    document.getElementById("newReviewForm").classList.add("hidden");
    toast("Code review created");
    await loadReviews();
  } catch (err) {
    errEl.textContent = err.message || "Could not create review";
  }
});

let reviewSearchTimer;
document.getElementById("reviewSearch").addEventListener("input", () => {
  clearTimeout(reviewSearchTimer);
  reviewSearchTimer = setTimeout(loadReviews, 300);
});
document.getElementById("reviewStatusFilter").addEventListener("change", loadReviews);

async function loadReviews() {
  if (!currentProject) return;
  const params = new URLSearchParams();
  const search = document.getElementById("reviewSearch").value.trim();
  const status = document.getElementById("reviewStatusFilter").value;
  if (search) params.set("search", search);
  if (status) params.set("status", status);
  params.set("limit", "50");

  const listEl = document.getElementById("reviewsList");
  try {
    const reviews = await api(`/projects/${currentProject.id}/reviews/?${params.toString()}`);
    if (!reviews.length) {
      listEl.innerHTML = `<div class="empty-state">No code reviews found.</div>`;
      return;
    }
    listEl.innerHTML = reviews.map(renderReview).join("");
    attachReviewHandlers();
  } catch (err) {
    toast(err.message || "Could not load reviews", true);
  }
}

function renderReview(r) {
  const transitions = {
    open: ["changes_requested", "approved", "closed"],
    changes_requested: ["open", "approved", "closed"],
    approved: ["merged", "changes_requested", "closed"],
    merged: [],
    closed: ["open"],
  };
  const next = transitions[r.status] || [];
  const statusButtons = canManageProject()
    ? next
        .map(
          (s) =>
            `<button class="btn btn-secondary btn-sm review-status-btn" data-id="${r.id}" data-status="${s}">${STATUS_LABELS[s]}</button>`
        )
        .join("")
    : "";

  const comments = (r.comments || [])
    .map(
      (c) => `
      <div class="comment">
        <div class="comment-meta">User #${c.author_id}</div>
        ${escapeHtml(c.content)}
      </div>`
    )
    .join("");

  return `
    <div class="list-item" data-id="${r.id}">
      <div class="list-item-header">
        <h4>${escapeHtml(r.title)}</h4>
        <span class="badge badge-${r.status}">${STATUS_LABELS[r.status]}</span>
      </div>
      ${r.description ? `<p>${escapeHtml(r.description)}</p>` : ""}
      <div class="list-item-meta">
        ${escapeHtml(r.source_branch || "?")} &rarr; ${escapeHtml(r.target_branch)} &middot; opened by user #${r.author_id}
      </div>
      ${statusButtons ? `<div class="status-controls">${statusButtons}</div>` : ""}
      <div class="comments">
        ${comments}
        <form class="comment-form review-comment-form" data-id="${r.id}">
          <input type="text" placeholder="Add a comment..." required />
          <button type="submit" class="btn btn-secondary btn-sm">Comment</button>
        </form>
      </div>
    </div>`;
}

function attachReviewHandlers() {
  document.querySelectorAll(".review-status-btn").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const reviewId = btn.dataset.id;
      const status = btn.dataset.status;
      try {
        await api(`/projects/${currentProject.id}/reviews/${reviewId}/status`, {
          method: "PATCH",
          body: { status },
        });
        toast("Review status updated");
        await loadReviews();
      } catch (err) {
        toast(err.message || "Could not update status", true);
      }
    });
  });

  document.querySelectorAll(".review-comment-form").forEach((form) => {
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const reviewId = form.dataset.id;
      const input = form.querySelector("input");
      try {
        await api(`/projects/${currentProject.id}/reviews/${reviewId}/comments`, {
          method: "POST",
          body: { content: input.value.trim() },
        });
        input.value = "";
        await loadReviews();
      } catch (err) {
        toast(err.message || "Could not add comment", true);
      }
    });
  });
}

/* ---------------- Issues ---------------- */

document.getElementById("newIssueBtn").addEventListener("click", () => {
  document.getElementById("newIssueForm").classList.toggle("hidden");
});

document.getElementById("newIssueForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const errEl = document.getElementById("newIssueError");
  errEl.textContent = "";
  const payload = {
    title: document.getElementById("issueTitle").value.trim(),
    description: document.getElementById("issueDescription").value.trim() || null,
    priority: document.getElementById("issuePriority").value,
  };
  try {
    await api(`/projects/${currentProject.id}/issues/`, { method: "POST", body: payload });
    document.getElementById("newIssueForm").reset();
    document.getElementById("newIssueForm").classList.add("hidden");
    toast("Issue created");
    await loadIssues();
  } catch (err) {
    errEl.textContent = err.message || "Could not create issue";
  }
});

let issueSearchTimer;
document.getElementById("issueSearch").addEventListener("input", () => {
  clearTimeout(issueSearchTimer);
  issueSearchTimer = setTimeout(loadIssues, 300);
});
document.getElementById("issueStatusFilter").addEventListener("change", loadIssues);
document.getElementById("issuePriorityFilter").addEventListener("change", loadIssues);

async function loadIssues() {
  if (!currentProject) return;
  const params = new URLSearchParams();
  const search = document.getElementById("issueSearch").value.trim();
  const status = document.getElementById("issueStatusFilter").value;
  const priority = document.getElementById("issuePriorityFilter").value;
  if (search) params.set("search", search);
  if (status) params.set("status", status);
  if (priority) params.set("priority", priority);
  params.set("limit", "50");

  const listEl = document.getElementById("issuesList");
  try {
    const issues = await api(`/projects/${currentProject.id}/issues/?${params.toString()}`);
    if (!issues.length) {
      listEl.innerHTML = `<div class="empty-state">No issues found.</div>`;
      return;
    }
    listEl.innerHTML = issues.map(renderIssue).join("");
    attachIssueHandlers();
  } catch (err) {
    toast(err.message || "Could not load issues", true);
  }
}

function renderIssue(issue) {
  const statusOptions = ["open", "in_progress", "closed"]
    .map((s) => `<option value="${s}" ${s === issue.status ? "selected" : ""}>${STATUS_LABELS[s]}</option>`)
    .join("");
  const priorityOptions = Object.keys(PRIORITY_LABELS)
    .map((p) => `<option value="${p}" ${p === issue.priority ? "selected" : ""}>${PRIORITY_LABELS[p]}</option>`)
    .join("");

  return `
    <div class="list-item" data-id="${issue.id}">
      <div class="list-item-header">
        <h4>${escapeHtml(issue.title)}</h4>
        <span class="badge badge-${issue.priority}">${PRIORITY_LABELS[issue.priority]}</span>
      </div>
      ${issue.description ? `<p>${escapeHtml(issue.description)}</p>` : ""}
      <div class="list-item-meta">
        Reported by user #${issue.reporter_id}${issue.assignee_id ? ` &middot; assigned to user #${issue.assignee_id}` : ""}
      </div>
      <div class="status-controls">
        <label style="margin:0;">Status
          <select class="issue-status-select" data-id="${issue.id}">${statusOptions}</select>
        </label>
        <label style="margin:0;">Priority
          <select class="issue-priority-select" data-id="${issue.id}">${priorityOptions}</select>
        </label>
      </div>
    </div>`;
}

function attachIssueHandlers() {
  document.querySelectorAll(".issue-status-select").forEach((sel) => {
    sel.addEventListener("change", async () => {
      try {
        await api(`/projects/${currentProject.id}/issues/${sel.dataset.id}`, {
          method: "PATCH",
          body: { status: sel.value },
        });
        toast("Issue updated");
        await loadIssues();
      } catch (err) {
        toast(err.message || "Could not update issue", true);
      }
    });
  });

  document.querySelectorAll(".issue-priority-select").forEach((sel) => {
    sel.addEventListener("change", async () => {
      try {
        await api(`/projects/${currentProject.id}/issues/${sel.dataset.id}`, {
          method: "PATCH",
          body: { priority: sel.value },
        });
        toast("Issue updated");
        await loadIssues();
      } catch (err) {
        toast(err.message || "Could not update issue", true);
      }
    });
  });
}

/* ---------------- Discussions ---------------- */

document.getElementById("newDiscussionBtn").addEventListener("click", () => {
  document.getElementById("newDiscussionForm").classList.toggle("hidden");
});

document.getElementById("newDiscussionForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const errEl = document.getElementById("newDiscussionError");
  errEl.textContent = "";
  const payload = {
    title: document.getElementById("discussionTitle").value.trim(),
    content: document.getElementById("discussionContent").value.trim() || null,
  };
  try {
    await api(`/projects/${currentProject.id}/discussions/`, { method: "POST", body: payload });
    document.getElementById("newDiscussionForm").reset();
    document.getElementById("newDiscussionForm").classList.add("hidden");
    toast("Discussion created");
    await loadDiscussions();
  } catch (err) {
    errEl.textContent = err.message || "Could not create discussion";
  }
});

let discussionSearchTimer;
document.getElementById("discussionSearch").addEventListener("input", () => {
  clearTimeout(discussionSearchTimer);
  discussionSearchTimer = setTimeout(loadDiscussions, 300);
});

async function loadDiscussions() {
  if (!currentProject) return;
  const params = new URLSearchParams();
  const search = document.getElementById("discussionSearch").value.trim();
  if (search) params.set("search", search);
  params.set("limit", "50");

  const listEl = document.getElementById("discussionsList");
  try {
    const discussions = await api(`/projects/${currentProject.id}/discussions/?${params.toString()}`);
    if (!discussions.length) {
      listEl.innerHTML = `<div class="empty-state">No discussions yet.</div>`;
      return;
    }
    listEl.innerHTML = discussions.map(renderDiscussion).join("");
    attachDiscussionHandlers();
  } catch (err) {
    toast(err.message || "Could not load discussions", true);
  }
}

function renderDiscussion(d) {
  const comments = (d.comments || [])
    .map(
      (c) => `
      <div class="comment">
        <div class="comment-meta">User #${c.author_id}</div>
        ${escapeHtml(c.content)}
      </div>`
    )
    .join("");

  return `
    <div class="list-item" data-id="${d.id}">
      <div class="list-item-header">
        <h4>${escapeHtml(d.title)}</h4>
      </div>
      ${d.content ? `<p>${escapeHtml(d.content)}</p>` : ""}
      <div class="list-item-meta">Started by user #${d.author_id}</div>
      <div class="comments">
        ${comments}
        <form class="comment-form discussion-comment-form" data-id="${d.id}">
          <input type="text" placeholder="Reply..." required />
          <button type="submit" class="btn btn-secondary btn-sm">Reply</button>
        </form>
      </div>
    </div>`;
}

function attachDiscussionHandlers() {
  document.querySelectorAll(".discussion-comment-form").forEach((form) => {
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const discussionId = form.dataset.id;
      const input = form.querySelector("input");
      try {
        await api(`/projects/${currentProject.id}/discussions/${discussionId}/comments`, {
          method: "POST",
          body: { content: input.value.trim() },
        });
        input.value = "";
        await loadDiscussions();
      } catch (err) {
        toast(err.message || "Could not add reply", true);
      }
    });
  });
}

/* ---------------- Members ---------------- */

document.getElementById("addMemberForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const errEl = document.getElementById("addMemberError");
  errEl.textContent = "";
  const payload = {
    user_id: Number(document.getElementById("memberUserId").value),
    role: document.getElementById("memberRole").value,
  };
  try {
    await api(`/projects/${currentProject.id}/members`, { method: "POST", body: payload });
    document.getElementById("addMemberForm").reset();
    document.getElementById("memberRole").value = "developer";
    toast("Member added");
    await loadMembers();
  } catch (err) {
    errEl.textContent = err.message || "Could not add member";
  }
});

async function loadMembers() {
  if (!currentProject) return;
  const listEl = document.getElementById("membersList");
  try {
    const members = await api(`/projects/${currentProject.id}/members`);
    if (!members.length) {
      listEl.innerHTML = `<div class="empty-state">No members found.</div>`;
      return;
    }
    listEl.innerHTML = members
      .map(
        (m) => `
        <div class="list-item">
          <div class="list-item-header">
            <h4>User #${m.user_id}</h4>
            <span class="badge badge-open">${m.role}</span>
          </div>
        </div>`
      )
      .join("");
  } catch (err) {
    toast(err.message || "Could not load members", true);
  }
}

/* ---------------- Init ---------------- */

setupTabs(document.querySelector("#authView .tabs"));
setupTabs(document.getElementById("projectTabs"));

// Generic cancel buttons for review/issue/discussion create forms
document.querySelectorAll(".cancel-form").forEach((btn) => {
  btn.addEventListener("click", () => {
    btn.closest("form").classList.add("hidden");
    btn.closest("form").reset();
  });
});

(async function init() {
  const token = localStorage.getItem("token");
  if (!token) {
    showView("authView");
    return;
  }
  try {
    await loadCurrentUser();
    await enterApp();
  } catch (_) {
    localStorage.removeItem("token");
    showView("authView");
  }
})();
