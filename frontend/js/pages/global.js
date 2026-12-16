/* Panda World — real global stats, geographic drill-down, leaderboards, tournaments. */
(function () {
  const pages = (window.PandaPages = window.PandaPages || {});

  const CONT_ICONS = {
    "Asia": "🌏", "Africa": "🌍", "North America": "🌎", "South America": "🌎",
    "Europe": "🌍", "Oceania": "🌏", "Antarctica": "🧊",
  };
  const CATS = [
    ["coins", "🪙 Coins"], ["learning", "📈 XP"], ["consistency", "🔥 Consistency"],
    ["speaking", "🎙️ Speaking"], ["course", "📚 Courses"],
  ];
  const PERIODS = [["daily", "Today"], ["weekly", "Week"], ["monthly", "Month"],
    ["seasonal", "Season"], ["all", "All time"]];

  /* module state for drill-down */
  let drill = { continent: "", country: "", subdivision: "" };
  let category = "coins";
  let period = "all";

  pages.global = {
    async render(container, params, addCleanup) {
      drill = { continent: "", country: "", subdivision: "" };
      category = "coins"; period = "all";

      container.innerHTML = `
        <h1 class="page-title">🌍 Panda World</h1>
        <div id="stats" class="grid grid-4"></div>
        <div id="stats-note" class="tiny muted mt2"></div>

        <h2 class="section-title">Browse by geography</h2>
        <div class="breadcrumb" id="crumb"></div>
        <div id="places"></div>

        <h2 class="section-title">Leaderboards</h2>
        <div class="pill-tabs" id="cats">
          ${CATS.map(([k, label]) =>
            `<button data-c="${k}" class="${k === category ? "active" : ""}">${label}</button>`).join("")}
        </div>
        <div class="row mb2">
          <label class="tiny muted">Period
            <select id="period" style="border:1px solid var(--line);border-radius:8px;padding:5px 8px;background:var(--surface);color:var(--ink)">
              ${PERIODS.map(([k, l]) =>
                `<option value="${k}" ${k === period ? "selected" : ""}>${l}</option>`).join("")}
            </select></label>
          <span class="spacer"></span>
          <span class="badge" id="formula-badge" title="">ⓘ How scoring works</span>
        </div>
        <div class="table-wrap" id="board"><div class="small muted" style="padding:16px">Loading…</div></div>
        <p class="tiny muted mt2" id="board-note"></p>

        <h2 class="section-title">Tournaments & global events</h2>
        <div id="tournaments"></div>`;

      loadStats(container);
      loadPlaces(container, addCleanup);
      wireBoard(container, addCleanup);
      loadTournaments(container);

      container.querySelector("#formula-badge").addEventListener("click", async () => {
        const b = await api.get(`/global/leaderboard?category=${category}&period=${period}&level=world`);
        ui.toast(b.formula, "");
      });
    },
  };

  async function loadStats(container) {
    const host = container.querySelector("#stats");
    try {
      const s = await api.get("/global/stats");
      host.innerHTML = `
        <div class="card stat"><div class="num">${s.registered_learners}</div><div class="lbl">Registered learners</div></div>
        <div class="card stat"><div class="num">${s.active_learners_24h}</div><div class="lbl">Active last 24h</div></div>
        <div class="card stat"><div class="num">${s.countries_represented}</div><div class="lbl">Countries</div></div>
        <div class="card stat"><div class="num">${s.lessons_completed}</div><div class="lbl">Lessons completed</div></div>
        <div class="card stat"><div class="num">${s.speaking_sessions}</div><div class="lbl">Speaking sessions</div></div>
        <div class="card stat"><div class="num">${s.verified_learning_hours}</div><div class="lbl">Verified speaking hours</div></div>
        <div class="card stat"><div class="num">${s.aggregate_coins_earned}</div><div class="lbl">Coins earned (all)</div></div>
        <div class="card stat"><div class="num">${s.real_learner_count}</div><div class="lbl">Real learners</div></div>`;
      const note = container.querySelector("#stats-note");
      note.innerHTML = `
        <span class="badge ${s.demo_data_included ? "demo" : "ok"}">
          ${s.demo_data_included ? "Demo fixtures included (development)" : "Live database figures"}</span>
        Updated ${ui.esc(s.last_updated.replace("T", " ").slice(0, 16))} UTC · ${ui.esc(s.update_interval)}
        <div class="mt1">${ui.esc(s.notes)}</div>`;
      if (s.demo_data_included) {
        host.querySelectorAll(".card.stat").forEach(c =>
          c.insertAdjacentHTML("beforeend", `<div class="lbl" style="margin-top:4px"><span class="badge demo">demo</span></div>`));
      }
    } catch (err) {
      host.innerHTML = ui.empty("⚠️", "Statistics unavailable", err.message);
    }
  }

  async function loadPlaces(container, addCleanup) {
    let geo;
    try { geo = await api.get("/global/geography"); }
    catch (err) {
      container.querySelector("#places").innerHTML =
        ui.empty("🗺️", "Geography unavailable", err.message);
      return;
    }

    function crumb() {
      const parts = [`<a href="#" data-lvl="world">World</a>`];
      if (drill.continent) parts.push(`<span>/</span><a href="#" data-lvl="continent">${ui.esc(drill.continent)}</a>`);
      if (drill.country) parts.push(`<span>/</span><a href="#" data-lvl="country">${ui.esc(drill.country)}</a>`);
      if (drill.subdivision) parts.push(`<span>/</span><span>${ui.esc(drill.subdivision)}</span>`);
      const el = container.querySelector("#crumb");
      el.innerHTML = parts.join("");
      el.querySelectorAll("a").forEach(a => a.addEventListener("click", (e) => {
        e.preventDefault();
        const lvl = a.dataset.lvl;
        if (lvl === "world") drill = { continent: "", country: "", subdivision: "" };
        if (lvl === "continent") drill = { continent: drill.continent, country: "", subdivision: "" };
        if (lvl === "country") drill = { continent: drill.continent, country: drill.country, subdivision: "" };
        paint();
      }));
    }

    function level() {
      if (drill.subdivision) return "subdivision";
      if (drill.country) return "country";
      if (drill.continent) return "continent";
      return "world";
    }

    function paint() {
      crumb();
      const host = container.querySelector("#places");
      const lvl = level();

      if (lvl === "world") {
        host.innerHTML = `<div class="continent-grid">
          ${geo.continents.map(c => {
            const node = geo.tree[c] || { learners: 0, countries: {} };
            const hasData = node.learners > 0 || Object.values(node.countries).some(x => x.learners > 0);
            return `<button class="continent-card" data-c="${ui.esc(c)}">
              <span class="c-ic">${CONT_ICONS[c] || "🌐"}</span>
              <div class="c-name">${ui.esc(c)}</div>
              <div class="c-count">${hasData ? node.learners + " public learners" : "no activity yet"}</div>
            </button>`;
          }).join("")}</div>
          <p class="tiny muted mt2">Regions with no learners honestly show “no activity” —
            we never invent numbers. Antarctica has no data by design.</p>`;
        host.querySelectorAll(".continent-card").forEach(b =>
          b.addEventListener("click", () => {
            drill = { continent: b.dataset.c, country: "", subdivision: "" };
            paint();
          }));
      } else if (lvl === "continent") {
        const node = geo.tree[drill.continent] || { countries: {} };
        const list = Object.entries(node.countries)
          .sort((a, b) => b[1].learners - a[1].learners);
        host.innerHTML = `<div class="place-list">
          ${list.map(([c, v]) => `
            <button class="place-chip" data-c="${ui.esc(c)}">
              <span>${ui.esc(c)}</span>
              <span class="cnt">${v.learners ? v.learners + " 👤" : "—"}</span>
            </button>`).join("")}</div>
          ${list.every(([, v]) => !v.learners) ? `<div class="empty mt3"><div class="big">🫥</div>
            <strong>No public learners in ${ui.esc(drill.continent)} yet</strong>
            <div class="small">Share your location in Profile → Privacy to put your
              country on the map.</div></div>` : ""}`;
        host.querySelectorAll(".place-chip").forEach(b =>
          b.addEventListener("click", () => {
            drill.country = b.dataset.c; drill.subdivision = ""; paint();
          }));
      } else {
        const node = ((geo.tree[drill.continent] || {}).countries || {})[drill.country]
          || { subdivisions: {} };
        const subs = Object.entries(node.subdivisions || {});
        const hasSubs = subs.length > 0;
        host.innerHTML = hasSubs
          ? `<div class="place-list">
              ${subs.map(([s, v]) => `
                <button class="place-chip" data-s="${ui.esc(s)}">
                  <span>${ui.esc(s)}</span>
                  <span class="cnt">${v.learners ? v.learners + " 👤" : "—"}</span>
                </button>`).join("")}</div>`
          : `<div class="empty"><div class="big">📍</div>
              <strong>${ui.esc(drill.country)} has no state/province level in our dataset</strong>
              <div class="small">Showing country-level rankings instead — missing
                administrative levels are handled gracefully.</div></div>`;
        host.querySelectorAll(".place-chip").forEach(b =>
          b.addEventListener("click", () => { drill.subdivision = b.dataset.s; paint(); }));
      }
      loadBoard(container);
    }

    function loadBoard(container) {
      const board = container.querySelector("#board");
      const lvl = level();
      const qs = new URLSearchParams({ category, period, level: lvl });
      if (drill.continent) qs.set("continent", drill.continent);
      if (drill.country) qs.set("country", drill.country);
      if (drill.subdivision) qs.set("subdivision", drill.subdivision);
      board.innerHTML = `<div class="small muted" style="padding:16px">Loading rankings…</div>`;

      api.get("/global/leaderboard?" + qs.toString()).then(b => {
        const note = container.querySelector("#board-note");
        if (!b.rows.length) {
          board.innerHTML = ui.empty("🏆", "Nothing ranked here yet", b.empty_state || "");
          note.textContent = "Formula: " + b.formula;
          return;
        }
        board.innerHTML = `<table class="data">
          <thead><tr><th>Rank</th><th>Learner</th><th>Country</th><th>Score</th></tr></thead>
          <tbody>
            ${b.rows.map(r => `
              <tr class="${r.is_me ? "me" : ""}">
                <td>${r.rank === 1 ? "🥇" : r.rank === 2 ? "🥈" : r.rank === 3 ? "🥉" : "#" + r.rank}</td>
                <td>${ui.esc(r.name)} ${r.is_demo ? '<span class="badge demo">demo</span>' : ""}</td>
                <td class="muted">${ui.esc(r.country || "—")}</td>
                <td><strong>${r.value}</strong></td>
              </tr>`).join("")}
            ${b.me && b.me.rank && !b.rows.some(r => r.is_me) ? `
              <tr class="me"><td>#${b.me.rank}</td><td>${ui.esc(b.me.name)} (you)</td>
                <td class="muted">${ui.esc(b.me.country || "—")}</td><td><strong>${b.me.value}</strong></td></tr>` : ""}
          </tbody></table>`;
        note.innerHTML = `Formula: ${ui.esc(b.formula)}
          ${b.demo_data_included ? ' · <span class="badge demo">contains demo fixtures</span>' : ""}`;
      }).catch(err => {
        board.innerHTML = ui.empty("⚠️", "Leaderboard unavailable", err.message);
      });
    }

    window.__pandaLoadBoard = loadBoard;
    paint();
    addCleanup(() => { window.__pandaLoadBoard = null; });

    /* board controls live outside loadPlaces scope but need loadBoard */
    const catsHost = container.querySelector("#cats");
    catsHost.querySelectorAll("button").forEach(btn => {
      btn.addEventListener("click", () => {
        catsHost.querySelectorAll("button").forEach(x => x.classList.remove("active"));
        btn.classList.add("active");
        category = btn.dataset.c;
        loadBoard(container);
      });
    });
    container.querySelector("#period").addEventListener("change", (e) => {
      period = e.target.value;
      loadBoard(container);
    });
  }

  async function loadTournaments(container) {
    try {
      const t = await api.get("/global/tournaments");
      container.querySelector("#tournaments").innerHTML = `
        <div class="grid grid-3">
          ${t.events.map(e => `
            <div class="card">
              <div class="row between">
                <strong>${ui.esc(e.name)}</strong>
                <span class="badge warn">${ui.esc(e.status)}</span>
              </div>
              <p class="tiny muted mt2">Cadence: ${ui.esc(e.cadence)} · scoring: ${ui.esc(e.category)}</p>
            </div>`).join("")}
        </div>
        <div class="tip-box mt3 tiny">📌 ${ui.esc(t.note)}</div>`;
    } catch (err) {
      container.querySelector("#tournaments").innerHTML =
        `<div class="empty"><div class="big">📅</div><strong>Events unavailable</strong>
         <div class="small">${ui.esc(err.message)}</div></div>`;
    }
  }
})();
