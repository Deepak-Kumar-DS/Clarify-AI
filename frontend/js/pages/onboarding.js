/* Onboarding — 3 slides introducing LINGORA AI. */
(function () {
  const pages = (window.PandaPages = window.PandaPages || {});

  const SLIDES = [
    { state: "celebrate", title: "Learn English step by step",
      text: "From your very first ABC to confident advanced English — ten stages, real lessons, real progress." },
    { state: "speak", title: "Speak with a friendly Panda teacher",
      text: "Practice conversations, pronunciation and real-life roleplay. Panda never mocks you — every correction is gentle." },
    { state: "encourage", title: "Grow with a worldwide community",
      text: "Earn Panda Coins, climb honest leaderboards and learn alongside learners across seven continents." },
  ];

  pages.onboarding = {
    render(container, params, addCleanup) {
      let idx = 0;
      container.innerHTML = `
        <div class="onboard">
          <div class="mt3" id="ob-panda"></div>
          <div class="dots" id="ob-dots" aria-hidden="true"></div>
          <div id="ob-slides"></div>
          <div class="mt4 row" style="justify-content:center">
            <button class="btn ghost" id="ob-skip">Skip</button>
            <button class="btn" id="ob-next">Next</button>
          </div>
          <p class="tiny muted mt3">Learn Globally. Speak Confidently. Grow Together.</p>
        </div>`;

      const pandaHost = container.querySelector("#ob-panda");
      const slidesHost = container.querySelector("#ob-slides");
      const dots = container.querySelector("#ob-dots");
      mascot.mountPanda(pandaHost, { size: 168, label: "Panda teacher" });

      function paint() {
        const s = SLIDES[idx];
        mascot.setState(pandaHost.querySelector(".panda-wrap"), s.state);
        slidesHost.innerHTML = `
          <div class="slide active">
            <h1 class="page-title">${ui.esc(s.title)}</h1>
            <p class="muted">${ui.esc(s.text)}</p>
          </div>`;
        dots.innerHTML = SLIDES.map((_, i) =>
          `<span class="${i === idx ? "on" : ""}"></span>`).join("");
        container.querySelector("#ob-next").textContent =
          idx === SLIDES.length - 1 ? "Get started" : "Next";
      }

      function finish() {
        localStorage.setItem("panda_onboarded", "1");
        location.hash = store.isAuthed() ? "#/home" : "#/signup";
      }

      container.querySelector("#ob-next").addEventListener("click", () => {
        if (idx === SLIDES.length - 1) finish();
        else { idx++; paint(); }
      });
      container.querySelector("#ob-skip").addEventListener("click", finish);

      paint();
      addCleanup(() => mascot.broadcast("idle"));
    },
  };
})();
