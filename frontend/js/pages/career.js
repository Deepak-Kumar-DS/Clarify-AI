/* Career academy — professional tracks and assessment-based certificates. */
(function () {
  const pages = (window.PandaPages = window.PandaPages || {});

  pages.career = {
    async render(container, params, addCleanup) {
      let stages;
      try { stages = (await api.get("/learning/stages")).stages; }
      catch (err) { container.innerHTML = ui.empty("⚠️", "Unavailable", err.message); return; }

      const professional = stages.find(s => s.id === 8);
      const advanced = stages.find(s => s.id === 9);
      const fluent = stages.find(s => s.id === 10);
      const certEligible = professional && professional.completion >= 80;

      container.innerHTML = `
        <h1 class="page-title">💼 Career academy</h1>
        <p class="muted">Business English, interviews, emails, presentations and leadership
          communication — built on your learning path.</p>

        <div class="grid grid-3 mt3">
          <div class="card">
            <span class="qa-ic" style="font-size:1.6rem">📧</span>
            <p class="card-title">Workplace emails</p>
            <p class="card-sub">Structure, tone and clarity for professional writing.</p>
            <a class="btn sm soft mt2" href="#/learn/8">Open Stage 8 lessons</a>
          </div>
          <div class="card">
            <span class="qa-ic" style="font-size:1.6rem">🎤</span>
            <p class="card-title">Interview practice</p>
            <p class="card-sub">Roleplay an HR interview with Panda as the interviewer.</p>
            <a class="btn sm soft mt2" href="#/panda/interview">Start interview roleplay</a>
          </div>
          <div class="card">
            <span class="qa-ic" style="font-size:1.6rem">📊</span>
            <p class="card-title">Presentations & debate</p>
            <p class="card-sub">Advanced discussion and sustained speaking.</p>
            <a class="btn sm soft mt2" href="#/learn/10">Open Stage 10</a>
          </div>
        </div>

        <h2 class="section-title">Certificate of completion</h2>
        <div class="card">
          ${certEligible ? `
            <p class="card-sub">You've completed ≥80% of Stage 8 — you qualify for a
              course certificate.</p>
            <button class="btn gold mt2" id="gen">Generate certificate</button>
            <div id="cert" class="mt3"></div>
          ` : `
            <div class="empty">
              <div class="big">📜</div>
              <strong>Not yet eligible</strong>
              <div class="small mt2">Complete at least 80% of Stage 8 (Professional English)
                with passed quizzes to earn a certificate.</div>
              <div class="tiny muted mt2">
                ${professional ? `Stage 8 progress: ${professional.completion}%` : ""}
                ${advanced ? ` · Stage 9: ${advanced.completion}%` : ""}
                ${fluent ? ` · Stage 10: ${fluent.completion}%` : ""}
              </div>
            </div>
          `}
          <p class="tiny muted mt3">Certificates state exactly what was completed and
            assessed. LINGORA AI certificates are <strong>not accredited</strong> or officially
            recognised unless formally obtained — we will never claim otherwise.</p>
        </div>`;

      const gen = container.querySelector("#gen");
      if (gen) gen.addEventListener("click", () => {
        const name = (store.user && store.user.display_name) || "Learner";
        container.querySelector("#cert").innerHTML = `
          <div class="certificate" id="cert-sheet">
            <div style="font-size:2rem">🐼</div>
            <h2>Certificate of Completion</h2>
            <div class="tiny muted">LINGORA AI · Stage 8 Professional English</div>
            <div class="cert-name">${ui.esc(name)}</div>
            <div class="small">has completed the Professional English track<br>
              with ≥80% lesson mastery and passed assessments</div>
            <div class="cert-crit">Criteria: 80%+ of Stage 8 lessons completed, each quiz
              passed at 70%+, progress verified server-side. This certificate is course-specific
              and not an accredited language certification.</div>
            <div class="tiny muted mt3">Issued ${ui.esc(new Date().toDateString())} ·
              Developed by Deepak Kumar</div>
            <div class="row mt3" style="justify-content:center">
              <button class="btn sm soft" onclick="window.print()">🖨️ Print / save PDF</button>
            </div>
          </div>`;
        ui.toast("Certificate generated", "ok");
      });
    },
  };
})();
