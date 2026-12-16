/* Profile — account, settings, privacy centre, support, data export, deletion. */
(function () {
  const pages = (window.PandaPages = window.PandaPages || {});

  pages.profile = {
    async render(container, params, addCleanup) {
      if (!store.isAuthed()) { location.hash = "#/login"; return; }
      const sub = params.sub || "main";

      let profile, tickets;
      try {
        profile = await api.get("/account/profile");
        tickets = await api.get("/account/support/tickets");
      } catch (err) {
        container.innerHTML = ui.empty("⚠️", "Could not load profile", err.message);
        return;
      }
      store.user = profile;

      if (sub === "settings") return renderSettings(container, profile, addCleanup);
      if (sub === "privacy") return renderPrivacy(container, profile, tickets, addCleanup);
      if (sub === "support") return renderSupport(container, profile, tickets, addCleanup);
      return renderMain(container, profile, tickets, addCleanup);
    },
  };

  function renderMain(container, p, tickets, addCleanup) {
    container.innerHTML = `
      <div class="card">
        <div class="row">
          <div class="avatar-btn" style="width:64px;height:64px;font-size:1.3rem">
            ${ui.esc((p.display_name || "?").split(/\s+/).map(w => w[0]).slice(0, 2).join("").toUpperCase())}
          </div>
          <div style="flex:1">
            <h1 class="page-title" style="margin:0">${ui.esc(p.display_name)}</h1>
            <div class="small muted">${ui.esc(p.email)}</div>
            <div class="row mt2">
              <span class="badge">Stage ${p.stage_id}</span>
              <span class="badge">${p.xp} XP</span>
              <span class="badge gold">🔥 ${p.streak_days} days</span>
              ${p.role === "admin" ? `<span class="role-chip">admin</span>` : ""}
              ${p.is_demo ? `<span class="badge demo">demo</span>` : ""}
            </div>
          </div>
        </div>
        <p class="tiny muted mt2">Learning since ${ui.esc(ui.fmtDate(p.created_at))} ·
          Native language: ${ui.esc(p.native_language || "—")} ·
          Goal: ${ui.esc(p.learning_goal || "not set")}</p>
      </div>

      <div class="grid grid-2 mt3">
        <div class="card">
          <p class="card-title">✏️ Edit profile</p>
          <form id="pf">
            <div class="field"><label>Name</label>
              <input id="name" value="${ui.esc(p.display_name)}" maxlength="80"></div>
            <div class="field"><label>Learning goal</label>
              <input id="goal" value="${ui.esc(p.learning_goal || "")}"
                     placeholder="e.g. Clear a job interview in English"></div>
            <div class="field"><label>Native language</label>
              <input id="lang" value="${ui.esc(p.native_language || "")}"></div>
            <button class="btn sm" type="submit">Save profile</button>
          </form>
        </div>

        <div class="card">
          <p class="card-title">⚙️ Quick links</p>
          <div class="more-list mt2">
            <a href="#/settings"><span class="mi">⚙️</span> Settings (theme, text, voice)</a>
            <a href="#/privacy"><span class="mi">🔒</span> Privacy centre</a>
            <a href="#/support"><span class="mi">🎧</span> Help, feedback & support</a>
            <a href="#/community"><span class="mi">👥</span> Community</a>
            <a href="#/career"><span class="mi">💼</span> Career academy</a>
            <a href="#/ads"><span class="mi">📢</span> Advertising & partnerships</a>
            ${p.role === "admin" ? `<a href="#/admin"><span class="mi">🛠️</span> Admin control centre</a>` : ""}
          </div>
        </div>
      </div>

      <div class="card mt3 row between">
        <div><p class="card-title">Support tickets</p>
          <p class="card-sub">${tickets.tickets.length} total ·
            ${tickets.tickets.filter(t => t.status === "open").length} open</p></div>
        <a class="btn soft sm" href="#/support">Open support</a>
      </div>

      <div class="row mt3">
        <button class="btn soft" id="logout">Log out</button>
        <a class="btn ghost" href="#/placement">Retake placement</a>
      </div>`;

    container.querySelector("#pf").addEventListener("submit", async (e) => {
      e.preventDefault();
      try {
        await api.put("/account/profile", {
          display_name: container.querySelector("#name").value.trim(),
          learning_goal: container.querySelector("#goal").value.trim(),
          native_language: container.querySelector("#lang").value.trim(),
        });
        ui.toast("Profile saved", "ok");
      } catch (err) { ui.toast(err.message, "bad"); }
    });
    container.querySelector("#logout").addEventListener("click", async () => {
      try { await api.post("/auth/logout", {}); } catch (e) {}
      store.logout();
      window.dispatchEvent(new Event("panda:user"));
      ui.toast("Logged out", "ok");
      location.hash = "#/login";
    });
  }

  function renderSettings(container, p, addCleanup) {
    const s = store.settings;
    container.innerHTML = `
      <div class="breadcrumb"><a href="#/profile">← Profile</a><span>/</span><span>Settings</span></div>
      <h1 class="page-title">⚙️ Settings</h1>
      <div class="card">
        <div class="setting-row">
          <div><div class="s-label">Theme</div><div class="s-desc">Light or dark</div></div>
          <div class="seg" id="theme">
            <button data-v="light" class="${s.theme === "light" ? "active" : ""}">☀️ Light</button>
            <button data-v="dark" class="${s.theme === "dark" ? "active" : ""}">🌙 Dark</button>
          </div>
        </div>
        <div class="setting-row">
          <div><div class="s-label">Text size</div><div class="s-desc">Scalable for accessibility</div></div>
          <div class="seg" id="font">
            ${[[0.9, "S"], [1, "M"], [1.15, "L"], [1.3, "XL"]].map(([v, l]) =>
              `<button data-v="${v}" class="${s.fontScale == v ? "active" : ""}">${l}</button>`).join("")}
          </div>
        </div>
        <div class="setting-row">
          <div><div class="s-label">Speech speed</div><div class="s-desc">How fast Panda speaks replies</div></div>
          <div class="seg" id="rate">
            ${[[0.7, "0.7×"], [0.85, "0.85×"], [1, "1×"], [1.15, "1.15×"]].map(([v, l]) =>
              `<button data-v="${v}" class="${s.speechRate == v ? "active" : ""}">${l}</button>`).join("")}
          </div>
        </div>
        <div class="setting-row">
          <div><div class="s-label">Speak Panda's replies aloud</div>
            <div class="s-desc">Uses your browser's built-in voice</div></div>
          <label class="switch"><input type="checkbox" id="tts" ${s.tts ? "checked" : ""}>
            <span class="track"></span></label>
        </div>
        <div class="setting-row">
          <div><div class="s-label">Reduced motion</div>
            <div class="s-desc">Minimise animations (also honours system setting)</div></div>
          <label class="switch"><input type="checkbox" id="rm" ${s.reducedMotion ? "checked" : ""}>
            <span class="track"></span></label>
        </div>
        <div class="setting-row">
          <div><div class="s-label">Interface language</div>
            <div class="s-desc">Hindi bridge labels for key navigation</div></div>
          <div class="seg" id="lang">
            <button data-v="en" class="${s.uiLang === "en" ? "active" : ""}">English</button>
            <button data-v="hi" class="${s.uiLang === "hi" ? "active" : ""}">हिन्दी</button>
          </div>
        </div>
      </div>
      <p class="tiny muted mt3">Settings are stored on this device. Sign-in syncs your
        learning progress, not device preferences (a known limitation — see README).</p>
      <a class="btn soft mt3" href="#/profile">← Back to profile</a>`;

    function seg(id, apply) {
      container.querySelectorAll(`#${id} button`).forEach(b =>
        b.addEventListener("click", () => {
          container.querySelectorAll(`#${id} button`).forEach(x => x.classList.remove("active"));
          b.classList.add("active");
          apply(b.dataset.v);
          store.saveSettings();
        }));
    }
    seg("theme", v => { s.theme = v; });
    seg("font", v => { s.fontScale = parseFloat(v); });
    seg("rate", v => { s.speechRate = parseFloat(v); });
    seg("lang", v => { s.uiLang = v; });
    container.querySelector("#tts").addEventListener("change", e => { s.tts = e.target.checked; store.saveSettings(); });
    container.querySelector("#rm").addEventListener("change", e => { s.reducedMotion = e.target.checked; store.saveSettings(); });
  }

  function renderPrivacy(container, p, tickets, addCleanup) {
    container.innerHTML = `
      <div class="breadcrumb"><a href="#/profile">← Profile</a><span>/</span><span>Privacy</span></div>
      <h1 class="page-title">🔒 Privacy centre</h1>

      <div class="card">
        <p class="card-title">Location (manual only — never GPS)</p>
        <p class="card-sub">Used only for geographic leaderboards if you choose to share it.</p>
        <div class="grid grid-2 mt3">
          <div class="field"><label>Continent</label>
            <select id="continent">
              <option value="">— private —</option>
              ${["Asia", "Africa", "North America", "South America", "Europe", "Oceania", "Antarctica"]
                .map(c => `<option ${p.continent === c ? "selected" : ""}>${c}</option>`).join("")}
            </select></div>
          <div class="field"><label>Country</label>
            <input id="country" value="${ui.esc(p.country || "")}" placeholder="e.g. India"></div>
          <div class="field"><label>State / region</label>
            <input id="subdiv" value="${ui.esc(p.subdivision || "")}" placeholder="e.g. Uttar Pradesh"></div>
          <div class="field"><label>City</label>
            <input id="city" value="${ui.esc(p.city || "")}" placeholder="e.g. Ghaziabad"></div>
        </div>
        <div class="setting-row">
          <div><div class="s-label">Share my location on geographic boards</div>
            <div class="s-desc">City-level visibility is opt-in. Others never see your address.</div></div>
          <label class="switch"><input type="checkbox" id="locpub" ${p.location_public ? "checked" : ""}>
            <span class="track"></span></label>
        </div>
        <div class="setting-row">
          <div><div class="s-label">Appear on public leaderboards</div>
            <div class="s-desc">Turn off to hide from all public rankings</div></div>
          <label class="switch"><input type="checkbox" id="lbpub" ${p.leaderboard_public ? "checked" : ""}>
            <span class="track"></span></label>
        </div>
        <button class="btn sm mt2" id="save-loc">Save privacy settings</button>
      </div>

      <div class="card mt3">
        <p class="card-title">Your data</p>
        <div class="row mt2">
          <button class="btn soft" id="export">⬇️ Export my data (JSON)</button>
          <button class="btn ghost" id="tos">View Terms</button>
          <button class="btn ghost" id="priv">View Privacy Policy</button>
        </div>
        <p class="tiny muted mt2">We collect only what the app needs. Microphone audio is
          processed by your browser and never recorded in the background.</p>
      </div>

      <div class="danger-zone mt3">
        <p class="card-title" style="color:var(--bad)">Danger zone</p>
        <p class="small">Deleting your account removes your profile, progress, chat
          transcripts, speaking sessions, words and posts. The anonymised coin ledger is
          retained for integrity (it contains no personal details).</p>
        <button class="btn danger sm" id="del">Delete my account…</button>
        <div id="del-form" hidden class="mt2">
          <div class="field"><label>Type your password to confirm</label>
            <input type="password" id="del-pw" autocomplete="current-password"></div>
          <button class="btn danger sm" id="del-go">Permanently delete</button>
        </div>
      </div>
      <a class="btn soft mt3" href="#/profile">← Back to profile</a>`;

    container.querySelector("#save-loc").addEventListener("click", async () => {
      try {
        await api.put("/account/profile", {
          continent: container.querySelector("#continent").value,
          country: container.querySelector("#country").value.trim(),
          subdivision: container.querySelector("#subdiv").value.trim(),
          city: container.querySelector("#city").value.trim(),
          location_public: container.querySelector("#locpub").checked,
          leaderboard_public: container.querySelector("#lbpub").checked,
        });
        ui.toast("Privacy settings saved", "ok");
      } catch (err) { ui.toast(err.message, "bad"); }
    });

    container.querySelector("#export").addEventListener("click", async () => {
      try {
        const data = await api.get("/account/export");
        const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
        const a = document.createElement("a");
        a.href = URL.createObjectURL(blob);
        a.download = "panda-ai-data-export.json";
        a.click();
        URL.revokeObjectURL(a.href);
        ui.toast("Export downloaded", "ok");
      } catch (err) { ui.toast(err.message, "bad"); }
    });

    /* Policy documents are served from docs/ (downloadable from the ZIP). */
    container.querySelector("#tos").addEventListener("click", () =>
      ui.toast("Full Terms ship in docs/TERMS.md of the source package", ""));
    container.querySelector("#priv").addEventListener("click", () =>
      ui.toast("Full Privacy Policy ships in docs/PRIVACY_POLICY.md", ""));

    container.querySelector("#del").addEventListener("click", () => {
      container.querySelector("#del-form").hidden = false;
    });
    container.querySelector("#del-go").addEventListener("click", async () => {
      const pw = container.querySelector("#del-pw").value;
      if (!pw) { ui.toast("Enter your password", "bad"); return; }
      try {
        await api.post("/account/delete-account", { password: pw });
        store.logout();
        window.dispatchEvent(new Event("panda:user"));
        ui.toast("Account deleted. We're sorry to see you go.", "ok");
        location.hash = "#/signup";
      } catch (err) { ui.toast(err.message, "bad"); }
    });
  }

  function renderSupport(container, p, tickets, addCleanup) {
    const KINDS = [["help", "🙋 Help request"], ["feedback", "💬 Feedback"],
      ["bug", "🐛 Report a problem"], ["suggest", "💡 Suggest a feature"],
      ["rate", "⭐ Rate the app"], ["report", "🚩 Report content"]];
    container.innerHTML = `
      <div class="breadcrumb"><a href="#/profile">← Profile</a><span>/</span><span>Support</span></div>
      <h1 class="page-title">🎧 Help & support</h1>
      <div class="card">
        <p class="card-title">Send a message</p>
        <div class="field mt2"><label>Type</label>
          <select id="kind">${KINDS.map(([k, l]) => `<option value="${k}">${l}</option>`).join("")}</select></div>
        <div class="field"><label>Subject</label><input id="subj" maxlength="200"></div>
        <div class="field"><label>Message</label><textarea id="body" rows="4" required></textarea></div>
        <button class="btn" id="send">Submit</button>
      </div>
      <h2 class="section-title">Your tickets</h2>
      <div class="table-wrap">
        <table class="data">
          <thead><tr><th>#</th><th>Type</th><th>Subject</th><th>Status</th><th>Date</th></tr></thead>
          <tbody>
            ${tickets.tickets.length ? tickets.tickets.map(t => `
              <tr><td>${t.id}</td><td>${ui.esc(t.kind)}</td><td>${ui.esc(t.subject)}</td>
              <td>${t.status === "open"
                ? `<span class="badge warn">open</span>`
                : `<span class="badge ok">resolved</span>`}</td>
              <td class="muted">${ui.esc(ui.fmtDate(t.created_at))}</td></tr>`).join("")
              : `<tr><td colspan="5" class="muted">No tickets yet.</td></tr>`}
          </tbody>
        </table>
      </div>
      <a class="btn soft mt3" href="#/profile">← Back to profile</a>`;

    container.querySelector("#send").addEventListener("click", async () => {
      try {
        await api.post("/account/support/tickets", {
          kind: container.querySelector("#kind").value,
          subject: container.querySelector("#subj").value.trim(),
          body: container.querySelector("#body").value.trim(),
        });
        ui.toast("Ticket submitted — thank you!", "ok");
        pages.profile.render(container, { sub: "support" }, addCleanup);
      } catch (err) { ui.toast(err.message, "bad"); }
    });
  }
})();
