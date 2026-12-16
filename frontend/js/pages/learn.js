/* Learn — 10-stage learning path, stage detail, lesson list. */
(function () {
  const pages = (window.PandaPages = window.PandaPages || {});

  const STAGE_ICONS = ["🔤", "💬", "🧱", "☕", "📐", "🗣️", "🎙️", "💼", "🧠", "🏆"];

  pages.learn = {
    async render(container, params, addCleanup) {
      const stageParam = params.p && params.p[0] ? parseInt(params.p[0], 10) : null;
      if (stageParam) return renderStage(container, stageParam);

      let data;
      try { data = await api.get("/learning/stages"); }
      catch (err) {
        container.innerHTML = ui.empty("⚠️", "Could not load stages", err.message);
        return;
      }

      container.innerHTML = `
        <h1 class="page-title">Your learning path</h1>
        <p class="muted small">Stages unlock through demonstrated mastery — complete 60% of a
          stage's lessons to open the next one. You can always review unlocked stages.</p>
        <div class="mt3" id="stage-list"></div>
        <div class="card mt3 row between">
          <div><p class="card-title">📍 Placement test</p>
            <p class="card-sub">Not sure where to start? Let the test suggest a stage.</p></div>
          <a class="btn soft sm" href="#/placement">Take test</a>
        </div>`;

      const list = container.querySelector("#stage-list");
      data.stages.forEach(s => {
        const icon = STAGE_ICONS[s.id - 1] || "📘";
        const card = ui.el(`
          <div class="card stage-card ${s.unlocked ? "" : "locked"}" style="margin-bottom:12px;cursor:${s.unlocked ? "pointer" : "default"}">
            <div class="stage-num">${s.unlocked ? icon : "🔒"}</div>
            <div style="flex:1">
              <div class="row between">
                <strong>Stage ${s.id} · ${ui.esc(s.name)}</strong>
                ${s.completion === 100 ? `<span class="lesson-check">Complete ✓</span>` :
                  s.unlocked && s.lessons_done ? `<span class="badge">${s.completion}%</span>` : ""}
              </div>
              <p class="card-sub">${ui.esc(s.desc)}</p>
              <div class="progress-track mt2" style="max-width:340px">
                <div class="progress-fill" style="width:${s.completion}%"></div>
              </div>
              <p class="tiny muted mt2">${s.lessons_done}/${s.lessons_total} lessons ·
                ${s.unlocked ? "Unlocked" : "Locked — finish earlier stages (60% mastery)"}</p>
            </div>
          </div>`);
        if (s.unlocked) card.addEventListener("click", () => { location.hash = `#/learn/${s.id}`; });
        list.appendChild(card);
      });
    },
  };

  async function renderStage(container, stageId) {
    let data, lessons;
    try {
      [data, lessons] = await Promise.all([
        api.get("/learning/stages"),
        api.get(`/learning/lessons?stage=${stageId}`),
      ]);
    } catch (err) {
      container.innerHTML = ui.empty("⚠️", "Could not load stage", err.message);
      return;
    }
    const stage = data.stages.find(s => s.id === stageId);
    if (!stage) { location.hash = "#/learn"; return; }
    if (!stage.unlocked) {
      container.innerHTML = ui.empty("🔒", "Stage locked",
        "Complete at least 60% of the previous stage's lessons to unlock this stage.",
        `<a class="btn" href="#/learn">Back to path</a>`);
      return;
    }

    container.innerHTML = `
      <div class="breadcrumb"><a href="#/learn">← Learning path</a><span>/</span>
        <span>Stage ${stage.id}</span></div>
      <h1 class="page-title">${ui.esc(stage.name)}</h1>
      <p class="muted">${ui.esc(stage.desc)}</p>
      <div class="progress-track mt2" style="max-width:420px">
        <div class="progress-fill" style="width:${stage.completion}%"></div>
      </div>
      <p class="tiny muted">${stage.lessons_done}/${stage.lessons_total} completed</p>
      <div class="mt3" id="lesson-list"></div>`;

    const host = container.querySelector("#lesson-list");
    if (!lessons.lessons.length) {
      host.innerHTML = ui.empty("📭", "No lessons here yet",
        "This stage's content is being prepared. Lessons for stages 1–10 ship in the seed curriculum.");
      return;
    }
    lessons.lessons.forEach(l => {
      host.appendChild(ui.el(`
        <a class="lesson-row ${l.unlocked ? "" : "locked"}" href="#/lesson/${l.id}">
          <span class="lesson-status">${l.completed ? "✅" : l.unlocked ? "📘" : "🔒"}</span>
          <span style="flex:1">
            <strong>${ui.esc(l.title)}</strong>
            <div class="tiny muted">${ui.esc(l.objective || "")}</div>
          </span>
          ${l.best_score != null ? `<span class="badge">${l.best_score}%</span>` : ""}
          <span class="muted">→</span>
        </a>`));
    });
  }
})();
