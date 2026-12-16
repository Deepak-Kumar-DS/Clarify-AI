/* Admin control centre — role-protected overview, users, coins, tickets, audit. */
(function () {
  const pages = (window.PandaPages = window.PandaPages || {});

  pages.admin = {
    async render(container, params, addCleanup) {
      if (!store.isAuthed()) { location.hash = "#/login"; return; }
      if (!store.user || store.user.role !== "admin") {
        container.innerHTML = ui.empty("🛡️", "Admin access required",
          "This area is restricted to administrator accounts.",
          `<a class="btn" href="#/home">Back to Home</a>`);
        return;
      }

      let ov, users, tickets, audit, content;
      try {
        [ov, users, tickets, audit, content] = await Promise.all([
          api.get("/admin/overview"), api.get("/admin/users?limit=50"),
          api.get("/admin/tickets"), api.get("/admin/audit?limit=25"),
          api.get("/admin/content"),
        ]);
      } catch (err) {
        container.innerHTML = ui.empty("⚠️", "Admin load failed", err.message);
        return;
      }

      container.innerHTML = `
        <div class="row between">
          <h1 class="page-title">🛠️ Admin control centre</h1>
          <span class="badge">${ui.esc(ov.env)}${ov.llm_configured ? " · AI on" : ""}</span>
        </div>

        <div class="admin-grid">
          ${[
            ["Users (real)", ov.users_real], ["Total incl. fixtures", ov.users_total],
            ["New this week", ov.new_users_7d], ["Lessons completed", ov.lessons_completed],
            ["Coins issued", ov.coins_issued], ["Chat messages", ov.chat_messages],
            ["Speaking sessions", ov.speaking_sessions], ["Open tickets", ov.open_tickets],
          ].map(([l, v]) => `<div class="card stat"><div class="num">${v}</div>
            <div class="lbl">${l}</div></div>`).join("")}
        </div>

        <div class="pill-tabs mt4" id="atabs">
          <button data-t="users" class="active">Users</button>
          <button data-t="tickets">Support tickets</button>
          <button data-t="coins">Coin adjustment</button>
          <button data-t="content">Content</button>
          <button data-t="audit">Audit log</button>
        </div>
        <div class="card" id="apanel"></div>`;

      const panel = container.querySelector("#apanel");

      const tabs = {
        users() {
          panel.innerHTML = `
            <div class="row mb2">
              <input id="usearch" placeholder="Search email or name…"
                style="padding:9px 13px;border-radius:11px;border:1.5px solid var(--line);
                       background:var(--bg);color:var(--ink);flex:1;max-width:320px">
              <button class="btn sm soft" id="ugo">Search</button>
            </div>
            <div class="table-wrap"><table class="data">
              <thead><tr><th>ID</th><th>Name</th><th>Email</th><th>Stage</th><th>XP</th>
                <th>Coins</th><th>Status</th><th></th></tr></thead>
              <tbody id="utbody"></tbody>
            </table></div>`;
          async function load(q) {
            const data = await api.get(`/admin/users?search=${encodeURIComponent(q || "")}`);
            panel.querySelector("#utbody").innerHTML = data.users.map(u => `
              <tr>
                <td>${u.id}</td>
                <td>${ui.esc(u.display_name)} ${u.is_demo ? '<span class="badge demo">demo</span>' : ""}</td>
                <td class="muted">${ui.esc(u.email)}</td>
                <td>${u.stage_id}</td><td>${u.xp}</td><td>${u.coins}</td>
                <td>${u.is_banned ? '<span class="badge bad">banned</span>'
                  : u.role === "admin" ? '<span class="role-chip">admin</span>'
                  : '<span class="badge ok">active</span>'}</td>
                <td>${u.role !== "admin" ? `<button class="btn sm ${u.is_banned ? "soft" : "danger"}"
                  data-ban="${u.id}" data-val="${u.is_banned}">${u.is_banned ? "Unban" : "Ban"}</button>` : ""}</td>
              </tr>`).join("");
            panel.querySelectorAll("[data-ban]").forEach(b =>
              b.addEventListener("click", async () => {
                try {
                  await api.post(`/admin/users/${b.dataset.ban}/ban`,
                    { banned: b.dataset.val !== "true" });
                  ui.toast("Updated", "ok");
                  load(panel.querySelector("#usearch").value);
                } catch (err) { ui.toast(err.message, "bad"); }
              }));
          }
          load("");
          panel.querySelector("#ugo").addEventListener("click", () =>
            load(panel.querySelector("#usearch").value));
        },

        tickets() {
          if (!tickets.tickets.length) {
            panel.innerHTML = ui.empty("🎧", "No tickets", "The support queue is empty.");
            return;
          }
          panel.innerHTML = `<div class="table-wrap"><table class="data">
            <thead><tr><th>#</th><th>User</th><th>Type</th><th>Subject</th><th>Body</th>
              <th>Status</th><th></th></tr></thead>
            <tbody>${tickets.tickets.map(t => `
              <tr><td>${t.id}</td><td>${t.user_id}</td><td>${ui.esc(t.kind)}</td>
                <td>${ui.esc(t.subject)}</td>
                <td class="tiny muted" style="max-width:260px">${ui.esc((t.body || "").slice(0, 120))}</td>
                <td>${t.status}</td>
                <td>${t.status === "open"
                  ? `<button class="btn sm soft" data-res="${t.id}">Resolve</button>` : ""}</td>
              </tr>`).join("")}</tbody></table></div>`;
          panel.querySelectorAll("[data-res]").forEach(b =>
            b.addEventListener("click", async () => {
              try {
                await api.patch(`/admin/tickets/${b.dataset.res}`, { status: "resolved" });
                ui.toast("Ticket resolved", "ok");
                tabs.tickets();
              } catch (err) { ui.toast(err.message, "bad"); }
            }));
        },

        coins() {
          panel.innerHTML = `
            <p class="card-title">Manual coin adjustment (audited)</p>
            <p class="card-sub">Every adjustment is recorded in the audit log with your
              admin identity and reason.</p>
            <div class="grid grid-3 mt3">
              <div class="field"><label>User ID</label><input id="cid" type="number" min="1"></div>
              <div class="field"><label>Amount (+ earn / − deduct)</label>
                <input id="camount" type="number" step="1"></div>
              <div class="field"><label>Reason</label>
                <input id="creason" placeholder="e.g. support goodwill"></div>
            </div>
            <button class="btn" id="cgo">Apply adjustment</button>`;
          panel.querySelector("#cgo").addEventListener("click", async () => {
            try {
              const res = await api.post("/admin/coins/adjust", {
                user_id: parseInt(panel.querySelector("#cid").value, 10),
                amount: parseInt(panel.querySelector("#camount").value, 10),
                reason: panel.querySelector("#creason").value.trim(),
              });
              ui.toast(`Done — new balance ${res.balance}`, "ok");
            } catch (err) { ui.toast(err.message, "bad"); }
          });
        },

        content() {
          panel.innerHTML = `
            <p class="card-title">Curriculum content</p>
            <div class="table-wrap mt2"><table class="data">
              <thead><tr><th>Stage</th><th>Lessons</th></tr></thead>
              <tbody>${content.lessons_by_stage.map(r =>
                `<tr><td>${r.stage}</td><td>${r.count}</td></tr>`).join("")}
                <tr><td><strong>Total</strong></td><td><strong>${content.total}</strong></td></tr>
              </tbody></table></div>
            <p class="tiny muted mt2">${ui.esc(content.note)}</p>`;
        },

        audit() {
          panel.innerHTML = `
            <p class="card-title">Admin activity log</p>
            <div class="table-wrap mt2"><table class="data">
              <thead><tr><th>Time</th><th>Actor</th><th>Action</th><th>Detail</th></tr></thead>
              <tbody>${audit.entries.length ? audit.entries.map(a => `
                <tr><td class="muted">${ui.esc(ui.fmtDateTime(a.created_at))}</td>
                  <td>${ui.esc(a.actor)}</td><td><code>${ui.esc(a.action)}</code></td>
                  <td class="tiny muted">${ui.esc(a.detail)}</td></tr>`).join("")
                : `<tr><td colspan="4" class="muted">No privileged actions recorded yet.</td></tr>`}
              </tbody></table></div>`;
        },
      };

      container.querySelectorAll("#atabs button").forEach(b =>
        b.addEventListener("click", () => {
          container.querySelectorAll("#atabs button").forEach(x => x.classList.remove("active"));
          b.classList.add("active");
          tabs[b.dataset.t]();
        }));
      tabs.users();
    },
  };
})();
