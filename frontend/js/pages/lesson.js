/* Lesson player — sections, vocab, exercises, quiz with server-side scoring. */
(function () {
  const pages = (window.PandaPages = window.PandaPages || {});

  pages.lesson = {
    async render(container, params, addCleanup) {
      const id = params.p && params.p[0];
      if (!id) { location.hash = "#/learn"; return; }

      let lesson;
      try { lesson = await api.get(`/learning/lessons/${id}`); }
      catch (err) {
        container.innerHTML = ui.empty(
          err.status === 403 ? "🔒" : "⚠️",
          err.status === 403 ? "Lesson locked" : "Could not load lesson",
          err.message,
          `<a class="btn" href="#/learn">Back to learning path</a>`);
        return;
      }

      const stageBadge = `<span class="badge">Stage ${lesson.stage}</span>`;
      container.innerHTML = `
        <div class="breadcrumb"><a href="#/learn">← Path</a><span>/</span>
          <a href="#/learn/${lesson.stage}">Stage ${lesson.stage}</a></div>
        <div class="row"><h1 class="page-title" style="margin-bottom:8px">${ui.esc(lesson.title)}</h1>
          ${lesson.completed ? `<span class="badge ok">Completed ✓ ${lesson.best_score != null ? lesson.best_score + "%" : ""}</span>` : ""}
        </div>
        <p class="muted">${ui.esc(lesson.objective || "")}</p>
        <div class="row mt2">${stageBadge}
          <button class="btn sm soft" id="listen-read">🔊 Listen to lesson</button></div>
        <div class="mt3" id="sections"></div>
        <div class="card mt4" id="quiz-card">
          <p class="card-title">✏️ Lesson quiz</p>
          <p class="card-sub">Pass mark ${70}% — answers are checked on the server.</p>
          <div class="mt3" id="quiz-host"></div>
          <button class="btn mt3" id="quiz-submit">Submit answers</button>
          <div id="quiz-result" class="mt3"></div>
        </div>
        <div class="row mt3" id="after-quiz"></div>`;

      /* ---- Sections ---- */
      const host = container.querySelector("#sections");
      (lesson.sections || []).forEach(sec => {
        if (sec.type === "text") {
          host.appendChild(ui.el(`<section class="lesson-section card">
            <h3>${ui.esc(sec.heading)}</h3>
            <p style="margin:0">${ui.esc(sec.body)}</p></section>`));
        } else if (sec.type === "vocab") {
          const grid = ui.el(`<section class="lesson-section">
            <h3>🗂️ Key words</h3><div class="vocab-grid"></div></section>`);
          const g = grid.querySelector(".vocab-grid");
          sec.items.forEach(v => {
            const card = ui.el(`<div class="vocab-card">
              <button class="save-w" title="Save word" aria-label="Save ${ui.esc(v.w)}">☆</button>
              <div class="w">${ui.esc(v.w)}</div>
              <div class="m">${ui.esc(v.m)}</div>
              <div class="ex">${ui.esc(v.ex || "")}</div>
            </div>`);
            card.querySelector(".save-w").addEventListener("click", async (e) => {
              e.currentTarget.textContent = "★";
              try {
                await api.post("/learning/saved-words",
                  { word: v.w, meaning: v.m, example: v.ex || "" });
                ui.toast(`Saved “${v.w}” to your words`, "ok");
              } catch (err) { ui.toast(err.message, "bad"); }
            });
            g.appendChild(card);
          });
          host.appendChild(grid);
        } else if (sec.type === "tip") {
          host.appendChild(ui.el(`<div class="lesson-section tip-box">💡 ${ui.esc(sec.body)}</div>`));
        } else if (sec.type === "exercise") {
          const box = ui.el(`<section class="lesson-section exercise-box">
            <strong>🧪 ${ui.esc(sec.instruction)}</strong>
            <div class="mt2"></div></section>`);
          const list = box.querySelector("div");
          (sec.items || []).forEach(it => {
            const row = ui.el(`<div class="exercise-item">
              <span>${ui.esc(it.p)}</span>
              <span class="reveal-slot"></span></div>`);
            const slot = row.querySelector(".reveal-slot");
            const btn = ui.el(`<button class="reveal-btn">Reveal</button>`);
            btn.addEventListener("click", () => {
              slot.innerHTML = `<span class="reveal-a">${ui.esc(it.a)}</span>`;
            });
            slot.appendChild(btn);
            list.appendChild(row);
          });
          host.appendChild(box);
        }
      });

      /* ---- Listen aloud (browser TTS) ---- */
      container.querySelector("#listen-read").addEventListener("click", () => {
        const text = (lesson.sections || []).map(sec => {
          if (sec.type === "text") return sec.heading + ". " + sec.body;
          if (sec.type === "vocab") return sec.items.map(v => v.w + ": " + v.m).join(". ");
          if (sec.type === "tip") return sec.body;
          return "";
        }).filter(Boolean).join(" ");
        mascot.speakWithAnimation(text.slice(0, 900), store.settings.speechRate);
      });

      /* ---- Quiz ---- */
      const quiz = ui.quiz(lesson.quiz);
      container.querySelector("#quiz-host").appendChild(quiz.root);
      const submitBtn = container.querySelector("#quiz-submit");
      const resultHost = container.querySelector("#quiz-result");
      const afterHost = container.querySelector("#after-quiz");

      if (lesson.completed) {
        submitBtn.textContent = "Retake quiz";
      }

      submitBtn.addEventListener("click", async () => {
        if (!quiz.allAnswered()) {
          ui.toast("Please answer every question first", "bad");
          return;
        }
        submitBtn.disabled = true;
        try {
          const res = await api.post(`/learning/lessons/${lesson.id}/quiz`,
            { answers: quiz.getAnswers() });
          quiz.showReview(res.review);
          const coinsDelta = Object.values(res.awarded || {}).filter(Boolean).length;
          resultHost.innerHTML = `
            <div class="center">
              <div class="score-ring" style="color:${res.passed ? "var(--ok)" : "var(--bad)"}">
                ${res.score}%</div>
              <p class="small">${res.correct}/${res.total} correct · pass mark ${res.pass_mark}%
                ${res.passed ? "— well done! 🎉" : "— review the explanations above and try again."}</p>
            </div>`;
          if (coinsDelta) {
            ui.coinToast(
              (res.awarded.quiz_pass ? 5 : 0) + (res.awarded.quiz_perfect ? 10 : 0),
              res.awarded.quiz_perfect ? "Perfect score!" : "Quiz passed!");
            mascot.broadcast("celebrate");
          } else if (res.passed) {
            ui.toast("Nice work! (Coins for this quiz were already claimed)", "ok");
          } else {
            mascot.broadcast("encourage");
          }

          submitBtn.disabled = false;
          submitBtn.textContent = "Retake quiz";

          if (res.passed) {
            afterHost.innerHTML = `<button class="btn gold" id="complete">✅ Complete lesson (+10 🪙)</button>
              <a class="btn soft" href="#/learn/${lesson.stage}">Back to stage</a>`;
            container.querySelector("#complete").addEventListener("click", async (e) => {
              e.target.disabled = true;
              try {
                const done = await api.post(`/learning/lessons/${lesson.id}/complete`);
                if (done.lesson_awarded) ui.coinToast(10, "Lesson complete!");
                if (done.stage_up) ui.toast(`🎉 Stage ${done.stage_reached} unlocked!`, "gold");
                ui.toast(`Saved! ${done.xp} XP total`, "ok");
                e.target.textContent = "Completed ✓";
                mascot.broadcast("celebrate");
                setTimeout(() => { location.hash = `#/learn/${lesson.stage}`; }, 1400);
              } catch (err) {
                ui.toast(err.message, "bad");
                e.target.disabled = false;
              }
            });
          }
        } catch (err) {
          ui.toast(err.message, "bad");
          submitBtn.disabled = false;
        }
      });

      addCleanup(() => { if ("speechSynthesis" in window) window.speechSynthesis.cancel(); });
    },
  };
})();
