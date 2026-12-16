/* Home dashboard — greeting, Panda hero, continue lesson, daily goal, quick actions. */
(function () {
  const pages = (window.PandaPages = window.PandaPages || {});

  pages.home = {
    async render(container, params, addCleanup) {
      const user = store.user || {};
      let s;
      try { s = await api.get("/learning/summary"); }
      catch (err) {
        container.innerHTML = ui.empty("⚠️", "Could not load your dashboard", err.message,
          `<a class="btn" href="#/home">Retry</a>`);
        return;
      }

      const first = (user.display_name || "").split(" ")[0];
      const stage = s.current_stage || {};
      const goal = s.daily_goal || {};
      const goalPct = Math.round(100 * (goal.progress || 0) / Math.max(goal.target || 1, 1));

      container.innerHTML = `
        <section class="hero">
          <div class="hero-copy">
            <span class="badge gold">Stage ${stage.id || 1} · ${ui.esc(stage.short || "")}</span>
            <h1>${ui.greeting()}${first ? ", " + ui.esc(first) : ""}! 👋</h1>
            <p>Ready for a little English today? Even five minutes counts.</p>
            <div class="row">
              <a class="btn" href="#/panda">🐼 ${ui.t("talkToPanda")}</a>
              ${s.next_lesson
                ? `<a class="btn soft" href="#/lesson/${s.next_lesson.id}">${ui.t("continueLesson")}</a>` : ""}
            </div>
          </div>
          <div class="hero-panda" id="hero-panda"></div>
        </section>

        <div class="grid grid-2 mt3">
          <div class="card">
            <div class="row between">
              <div>
                <p class="card-title">📈 ${ui.t("continueLesson")}</p>
                <p class="card-sub">${ui.esc(stage.name || "")}</p>
              </div>
              <span class="badge">${s.lessons_total} lessons done</span>
            </div>
            <div class="progress-track mt2">
              <div class="progress-fill" style="width:${Math.min(100, (s.lessons_total / 22) * 100)}%"></div>
            </div>
            <p class="tiny muted mt2">${s.next_lesson
              ? `Next: <strong>${ui.esc(s.next_lesson.title)}</strong>`
              : "All unlocked lessons complete — keep practicing!"}</p>
            ${s.next_lesson ? `<a class="btn sm mt2" href="#/lesson/${s.next_lesson.id}">Continue →</a>` : ""}
          </div>

          <div class="card">
            <div class="row between">
              <div><p class="card-title">🎯 ${ui.t("dailyGoal")}</p>
                <p class="card-sub">${goal.claimed ? "Claimed today ✓" : "1 verified activity"}</p></div>
              <span class="badge gold">🔥 ${s.streak_days} ${ui.t("streak")}</span>
            </div>
            <div class="progress-track mt2">
              <div class="progress-fill gold" style="width:${goalPct}%"></div>
            </div>
            <div class="row mt2">
              <span class="small muted">${goal.progress}/${goal.target} today</span>
              <span class="spacer"></span>
              <button class="btn sm gold" id="claim" ${goal.claimed || goal.progress < 1 ? "disabled" : ""}>
                ${goal.claimed ? "Claimed ✓" : "Claim 20 🪙"}
              </button>
            </div>
          </div>
        </div>

        <h2 class="section-title">Quick actions</h2>
        <div class="quick-grid">
          <a class="quick-action" href="#/practice/speaking"><span class="qa-ic">🎙️</span>Speak</a>
          <a class="quick-action" href="#/practice/words"><span class="qa-ic">🃏</span>Learn words</a>
          <a class="quick-action" href="#/learn"><span class="qa-ic">📖</span>Grammar</a>
          <a class="quick-action" href="#/practice/roleplay"><span class="qa-ic">🎭</span>Roleplay</a>
          <a class="quick-action" href="#/practice/listening"><span class="qa-ic">🎧</span>Listening</a>
          <a class="quick-action" href="#/practice/games"><span class="qa-ic">🎮</span>Games</a>
        </div>

        <div class="grid grid-3 mt3">
          <div class="card stat"><div class="num">${s.xp}</div><div class="lbl">Total XP</div></div>
          <div class="card stat"><div class="num">${s.coins} 🪙</div><div class="lbl">Panda Coins</div></div>
          <div class="card stat"><div class="num">${s.speaking_sessions}</div><div class="lbl">Speaking sessions</div></div>
        </div>

        <div class="grid grid-2 mt3">
          <div class="card">
            <p class="card-title">🏆 Achievements</p>
            <div class="row mt2">
              ${s.achievements.map(a => `
                <span class="badge ${a.earned ? "gold" : ""}" title="${ui.esc(a.desc)}"
                      style="opacity:${a.earned ? 1 : .45}">
                  ${a.earned ? "★" : "☆"} ${ui.esc(a.name)}</span>`).join("")}
            </div>
          </div>
          <div class="card" id="global-preview">
            <p class="card-title">🌍 Global preview</p>
            <div class="small muted">Loading…</div>
          </div>
        </div>`;

      const heroPanda = mascot.mountPanda(container.querySelector("#hero-panda"),
        { size: 175, label: "Panda teacher" });
      mascot.setState(heroPanda, s.streak_days > 0 ? "encourage" : "idle");
      addCleanup(() => mascot.broadcast("idle"));

      const claimBtn = container.querySelector("#claim");
      if (claimBtn) claimBtn.addEventListener("click", async () => {
        claimBtn.disabled = true;
        try {
          const res = await api.post("/economy/claim", { kind: "daily_goal" });
          ui.coinToast(res.claimed, "Daily goal!");
          mascot.broadcast("celebrate");
          setTimeout(() => pages.home.render(container, params, addCleanup), 900);
        } catch (err) {
          ui.toast(err.message, "bad");
          claimBtn.disabled = false;
        }
      });

      /* Global preview — only if the learner opted into public ranking */
      const gp = container.querySelector("#global-preview");
      try {
        if (user.leaderboard_public === false) {
          gp.innerHTML = `<p class="card-title">🌍 Global preview</p>
            <p class="small muted">Public ranking is off. Turn it on in Profile → Privacy
              to see your world rank.</p>
            <a class="btn sm ghost mt2" href="#/privacy">Open privacy settings</a>`;
        } else {
          const board = await api.get("/global/leaderboard?category=learning&period=all&level=world");
          const me = board.me;
          gp.innerHTML = `<p class="card-title">🌍 Global preview</p>` +
            (me && me.rank
              ? `<p class="small">Your world rank: <strong>#${me.rank}</strong>
                   <span class="muted">(${me.value} XP)</span></p>
                 <p class="tiny muted">Formula: ${ui.esc(board.formula)}</p>
                 <a class="btn sm ghost mt2" href="#/global">Open Panda World →</a>`
              : `<p class="small muted">No ranked activity yet — complete lessons to enter
                   the world ranking.</p>
                 <a class="btn sm ghost mt2" href="#/global">Open Panda World →</a>`);
          if (board.demo_data_included) {
            gp.innerHTML += `<div class="mt2"><span class="badge demo">Demo fixtures</span></div>`;
          }
        }
      } catch (err) {
        gp.innerHTML = `<p class="card-title">🌍 Global preview</p>
          <p class="small muted">Unavailable right now (${ui.esc(err.message)}).</p>`;
      }
    },
  };
})();
