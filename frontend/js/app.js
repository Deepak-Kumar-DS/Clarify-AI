/* LINGORA AI — application shell: hash router, navigation, top bar, boot. */
(function () {
  const pages = (window.PandaPages = window.PandaPages || {});
  const view = document.getElementById("view");

  /* -------- Route table -------- */
  const routes = {
    "":            { page: "onboarding", public: true },
    "onboarding":  { page: "onboarding", public: true },
    "login":       { page: "auth", public: true, mode: "login" },
    "signup":      { page: "auth", public: true, mode: "signup" },
    "forgot":      { page: "auth", public: true, mode: "forgot" },
    "verify":      { page: "auth", public: true, mode: "verify" },
    "home":        { page: "home", nav: "home" },
    "learn":       { page: "learn", nav: "learn" },
    "lesson":      { page: "lesson", nav: "learn" },
    "placement":   { page: "auth", mode: "placement", nav: "learn" },
    "practice":    { page: "practice", nav: "practice" },
    "panda":       { page: "panda", nav: "panda" },
    "global":      { page: "global", nav: "global" },
    "wallet":      { page: "wallet", nav: "wallet" },
    "profile":     { page: "profile", nav: "profile" },
    "settings":    { page: "profile", nav: "profile", sub: "settings" },
    "more":        { page: "more", nav: "more" },
    "community":   { page: "community", nav: "more" },
    "career":      { page: "career", nav: "more" },
    "ads":         { page: "ads", nav: "more" },
    "admin":       { page: "admin", nav: "more" },
    "privacy":     { page: "profile", nav: "profile", sub: "privacy" },
    "support":     { page: "profile", nav: "profile", sub: "support" },
  };

  let cleanups = [];
  function addCleanup(fn) { cleanups.push(fn); }
  function runCleanups() {
    cleanups.forEach(fn => { try { fn(); } catch (e) {} });
    cleanups = [];
  }

  function parseHash() {
    const raw = location.hash.replace(/^#\/?/, "");
    const parts = raw.split("/").filter(Boolean).map(decodeURIComponent);
    return { name: parts[0] || "", params: parts.slice(1) };
  }

  function setActiveNav(navKey) {
    document.querySelectorAll("#app-nav a").forEach(a => {
      a.classList.toggle("active", a.dataset.nav === navKey);
      if (a.dataset.nav === navKey) a.setAttribute("aria-current", "page");
      else a.removeAttribute("aria-current");
    });
  }

  async function render() {
    const { name, params } = parseHash();
    const route = routes[name];

    if (!route) {
      view.innerHTML = `<div class="empty"><div class="big">🧭</div>
        <strong>Page not found</strong>
        <div class="mt3"><a class="btn" href="#/home">Back to Home</a></div></div>`;
      setActiveNav(null);
      return;
    }

    if (!route.public && !store.isAuthed()) {
      location.hash = "#/login";
      return;
    }
    if (route.public && store.isAuthed() &&
        (name === "login" || name === "signup")) {
      location.hash = "#/home";
      return;
    }

    runCleanups();
    const page = pages[route.page];
    if (!page) { console.error("Missing page module:", route.page); return; }

    setActiveNav(route.nav || null);
    document.getElementById("search-panel").hidden = true;
    document.getElementById("notif-panel").hidden = true;
    view.innerHTML = ui.loading();

    try {
      await page.render(view, Object.assign({ mode: route.mode, sub: route.sub }, {
        p: params,
      }), addCleanup);
      view.focus({ preventScroll: true });
      window.scrollTo({ top: 0 });
    } catch (err) {
      console.error(err);
      view.innerHTML = ui.empty("⚠️", "Something went wrong",
        ui.esc(err.message || "Unexpected error"),
        `<a class="btn" href="#/home">Back to Home</a>`);
    }
  }

  /* -------- Top bar -------- */
  function wireTopbar() {
    const avatar = document.getElementById("avatar-initials");
    function refreshAvatar() {
      const u = store.user;
      avatar.textContent = u
        ? (u.display_name || "?").trim().split(/\s+/).slice(0, 2).map(w => w[0].toUpperCase()).join("")
        : "?";
    }
    window.addEventListener("panda:user", refreshAvatar);

    // Search
    const panel = document.getElementById("search-panel");
    const input = document.getElementById("search-input");
    const results = document.getElementById("search-results");
    let lessonCache = null;

    document.getElementById("btn-search").addEventListener("click", async () => {
      panel.hidden = !panel.hidden;
      if (!panel.hidden) {
        input.focus();
        if (!lessonCache && store.isAuthed()) {
          try { lessonCache = (await api.get("/learning/lessons")).lessons; }
          catch (e) { lessonCache = []; }
        }
      }
    });
    input.addEventListener("input", () => {
      const q = input.value.trim().toLowerCase();
      if (!q || !lessonCache) { results.innerHTML = ""; return; }
      const hits = lessonCache.filter(l =>
        l.title.toLowerCase().includes(q) || (l.objective || "").toLowerCase().includes(q)
      ).slice(0, 8);
      results.innerHTML = hits.length
        ? hits.map(l => `<a href="#/lesson/${l.id}"><span class="stage-tag">Stage ${l.stage}</span>${ui.esc(l.title)}${l.completed ? " ✓" : ""}</a>`).join("")
        : `<div class="small muted" style="padding:8px 12px">No lessons match “${ui.esc(q)}”.</div>`;
    });
    results.addEventListener("click", () => { panel.hidden = true; input.value = ""; });

    // Notifications (real records only — no fabricated activity)
    const notifPanel = document.getElementById("notif-panel");
    document.getElementById("btn-notify").addEventListener("click", async () => {
      notifPanel.hidden = !notifPanel.hidden;
      if (!notifPanel.hidden) {
        notifPanel.innerHTML = `<h4>Notifications</h4><div class="small muted">Loading…</div>`;
        if (!store.isAuthed()) {
          notifPanel.innerHTML = `<h4>Notifications</h4><div class="small muted">Log in to see notifications.</div>`;
          return;
        }
        try {
          const data = await api.get("/account/notifications");
          const dot = document.getElementById("notif-dot");
          dot.hidden = data.notifications.length === 0;
          notifPanel.innerHTML = `<h4>Notifications</h4>` +
            (data.notifications.length
              ? data.notifications.map(n =>
                  `<div class="small" style="padding:7px 0;border-bottom:1px solid var(--line)">${ui.esc(n.text)}</div>`).join("")
              : `<div class="small muted">No notifications yet.</div>`) +
            `<div class="tiny muted mt2">${ui.esc(data.note || "")}</div>`;
        } catch (e) {
          notifPanel.innerHTML = `<h4>Notifications</h4><div class="small muted">${ui.esc(e.message)}</div>`;
        }
      }
    });

    document.getElementById("btn-profile").addEventListener("click", () => {
      location.hash = store.isAuthed() ? "#/profile" : "#/login";
    });

    document.addEventListener("click", (e) => {
      if (!notifPanel.hidden && !notifPanel.contains(e.target) &&
          !e.target.closest("#btn-notify")) notifPanel.hidden = true;
      if (!panel.hidden && !panel.contains(e.target) &&
          !e.target.closest("#btn-search")) panel.hidden = true;
    });
  }

  /* -------- Boot -------- */
  async function boot() {
    store.load();
    wireTopbar();

    if (store.isAuthed()) {
      try {
        store.user = await api.get("/auth/me");
      } catch (e) {
        store.logout();
      }
      window.dispatchEvent(new Event("panda:user"));
    }

    if (!store.isAuthed() && !localStorage.getItem("panda_onboarded")) {
      location.hash = "#/onboarding";
    } else if (!location.hash) {
      location.hash = store.isAuthed() ? "#/home" : "#/login";
    }

    window.addEventListener("hashchange", render);
    render();
  }

  window.pandaApp = { addCleanup, render };
  document.addEventListener("DOMContentLoaded", boot);
})();
