/* Auth pages: login, signup, forgot password, email verification, placement test. */
(function () {
  const pages = (window.PandaPages = window.PandaPages || {});

  function shell(inner) {
    return `
      <div style="max-width:440px;margin:0 auto">
        <div class="center mt3" id="auth-panda" style="display:flex;justify-content:center"></div>
        <div class="card">
          ${inner}
        </div>
        <p class="tiny muted center mt3">Your progress is saved to your account.</p>
      </div>`;
  }

  const authPage = {
    render(container, params, addCleanup) {
      const mode = params.mode || "login";
      if (mode === "placement") return renderPlacement(container, addCleanup);

      if (mode === "login") return renderLogin(container, addCleanup);
      if (mode === "signup") return renderSignup(container, addCleanup);
      if (mode === "forgot") return renderForgot(container, addCleanup);
      if (mode === "verify") return renderVerify(container, addCleanup);
    },
  };

  function mountPanda(container, state) {
    const host = container.querySelector("#auth-panda");
    if (host) mascot.mountPanda(host, { size: 130, label: "Panda" });
    if (host) mascot.setState(host.querySelector(".panda-wrap"), state || "idle");
  }

  function renderLogin(container, addCleanup) {
    container.innerHTML = shell(`
      <h1 class="page-title center">Welcome back 🐼</h1>
      <div id="err" hidden class="form-error"></div>
      <form id="f" novalidate>
        <div class="field"><label for="email">Email</label>
          <input id="email" type="email" autocomplete="email" required placeholder="you@example.com"></div>
        <div class="field"><label for="password">Password</label>
          <input id="password" type="password" autocomplete="current-password" required placeholder="••••••••"></div>
        <div class="policy-consent mt3">
          <label style="display:flex;gap:10px;align-items:flex-start;font-size:.88rem">
            <input id="policy-accept" type="checkbox" required style="margin-top:4px">
            <span>I have read and agree to the
              <a href="/user-policy.html" target="_blank" rel="noopener">Clarify AI User Policy</a>.
              <span class="muted">Required to log in.</span>
            </span>
          </label>
        </div>
        <button class="btn block" type="submit">Log in</button>
      </form>
      <div class="row between mt3 small">
        <a href="#/forgot">Forgot password?</a>
        <a href="#/signup">Create account</a>
      </div>
      <div class="tip-box mt3 tiny">
        <strong>Demo mode:</strong> sample learners <code>demo.aarav@panda.ai</code> /
        <code>demo-pass-123</code> · admin <code>admin@panda.ai</code> (see README).
      </div>`);
    mountPanda(container, "encourage");

    container.querySelector("#f").addEventListener("submit", async (e) => {
      e.preventDefault();
      const errBox = container.querySelector("#err");
      errBox.hidden = true;
      if (!container.querySelector("#policy-accept").checked) {
        errBox.hidden = false;
        errBox.textContent = "Please read and accept the Clarify AI User Policy before logging in.";
        return;
      }
      const btn = e.target.querySelector("button[type=submit]");
      btn.disabled = true; btn.textContent = "Logging in…";
      try {
        const data = await api.post("/auth/login", {
          email: container.querySelector("#email").value.trim(),
          password: container.querySelector("#password").value,
          policy_accepted: true,
          policy_version: "1.0",
        });
        store.setSession(data.token, data.user);
        window.dispatchEvent(new Event("panda:user"));
        ui.toast(`Welcome back, ${data.user.display_name}!`, "ok");
        location.hash = data.user.placement_done ? "#/home" : "#/placement";
      } catch (err) {
        errBox.hidden = false;
        errBox.textContent = err.message;
        btn.disabled = false; btn.textContent = "Log in";
        mascot.broadcast("think");
      }
    });
  }

  function renderSignup(container, addCleanup) {
    container.innerHTML = shell(`
      <h1 class="page-title center">Create your account</h1>
      <div id="err" hidden class="form-error"></div>
      <form id="f" novalidate>
        <div class="field"><label for="name">Your name</label>
          <input id="name" required maxlength="80" placeholder="e.g. Priya" autocomplete="name"></div>
        <div class="field"><label for="email">Email</label>
          <input id="email" type="email" required placeholder="you@example.com" autocomplete="email"></div>
        <div class="field"><label for="lang">Language you speak now</label>
          <select id="lang">
            <option>Hindi</option><option>English</option><option>Urdu</option>
            <option>Bengali</option><option>Tamil</option><option>Marathi</option>
            <option>Gujarati</option><option>Punjabi</option><option>Kannada</option>
            <option>Telugu</option><option>Malayalam</option><option>Other</option>
          </select></div>
        <div class="field"><label for="password">Password</label>
          <input id="password" type="password" required minlength="6"
                 autocomplete="new-password" placeholder="At least 6 characters">
          <div class="hint">We never store plain passwords — they are salted and hashed (PBKDF2).</div></div>
        <div class="policy-consent mt3">
          <label style="display:flex;gap:10px;align-items:flex-start;font-size:.88rem">
            <input id="policy-accept" type="checkbox" required style="margin-top:4px">
            <span>I have read and agree to the
              <a href="/user-policy.html" target="_blank" rel="noopener">Clarify AI User Policy</a>.
              <span class="muted">Required to create an account.</span>
            </span>
          </label>
        </div>
        <button class="btn block" type="submit">Sign up free</button>
      </form>
      <p class="small center mt3">Already have an account? <a href="#/login">Log in</a></p>`);
    mountPanda(container, "celebrate");

    container.querySelector("#f").addEventListener("submit", async (e) => {
      e.preventDefault();
      const errBox = container.querySelector("#err");
      errBox.hidden = true;
      if (!container.querySelector("#policy-accept").checked) {
        errBox.hidden = false;
        errBox.textContent = "Please read and accept the Clarify AI User Policy before signing up.";
        return;
      }
      const btn = e.target.querySelector("button[type=submit]");
      btn.disabled = true; btn.textContent = "Creating…";
      try {
        const data = await api.post("/auth/register", {
          display_name: container.querySelector("#name").value.trim(),
          email: container.querySelector("#email").value.trim(),
          password: container.querySelector("#password").value,
          native_language: container.querySelector("#lang").value,
          policy_accepted: true,
          policy_version: "1.0",
        });
        store.setSession(data.token, data.user);
        window.dispatchEvent(new Event("panda:user"));
        if (data.verification_code) {
          sessionStorage.setItem("panda_vcode", data.verification_code);
          sessionStorage.setItem("panda_vemail", data.user.email);
          ui.toast("Account created — verify your email", "ok");
          location.hash = "#/verify";
          return;
        }
        ui.toast("Account created! Let's place your level.", "ok");
        location.hash = "#/placement";
      } catch (err) {
        errBox.hidden = false; errBox.textContent = err.message;
        btn.disabled = false; btn.textContent = "Sign up free";
      }
    });
  }

  function renderForgot(container) {
    container.innerHTML = shell(`
      <h1 class="page-title center">Reset password</h1>
      <div id="msg"></div>
      <form id="f">
        <div class="field"><label for="email">Email</label>
          <input id="email" type="email" required placeholder="you@example.com"></div>
        <button class="btn block" type="submit">Send reset link</button>
      </form>
      <p class="small center mt3"><a href="#/login">← Back to login</a></p>`);
    mountPanda(container, "think");
    container.querySelector("#f").addEventListener("submit", async (e) => {
      e.preventDefault();
      const msg = container.querySelector("#msg");
      try {
        await api.post("/auth/forgot-password", {});
        msg.innerHTML = `<div class="form-ok">If that account exists, a reset email will be sent.</div>`;
      } catch (err) {
        // Honest failure: email provider not configured in this build.
        msg.innerHTML = `<div class="form-error">${ui.esc(err.message)}</div>`;
      }
    });
  }

  function renderVerify(container) {
    const devCode = sessionStorage.getItem("panda_vcode");
    container.innerHTML = shell(`
      <h1 class="page-title center">Verify email</h1>
      <p class="small muted center">Enter the 6-digit code for your email.</p>
      ${devCode ? `<div class="tip-box tiny mt2"><strong>Development mode:</strong>
        no email provider is configured, so your code is
        <strong>${ui.esc(devCode)}</strong>.</div>` : ""}
      <div id="err" hidden class="form-error mt2"></div>
      <form id="f" class="mt2">
        <div class="field"><label for="code">Code</label>
          <input id="code" required maxlength="6" placeholder="ABC123" style="text-transform:uppercase"></div>
        <button class="btn block" type="submit">Verify</button>
      </form>
      <p class="small center mt3"><a href="#/home">Skip for now</a></p>`);
    mountPanda(container, "think");
    container.querySelector("#f").addEventListener("submit", async (e) => {
      e.preventDefault();
      try {
        await api.post("/auth/verify-email", {
          email: sessionStorage.getItem("panda_vemail") || store.user?.email || "",
          code: container.querySelector("#code").value,
        });
        sessionStorage.removeItem("panda_vcode");
        ui.toast("Email verified!", "ok");
        location.hash = "#/placement";
      } catch (err) {
        const b = container.querySelector("#err");
        b.hidden = false; b.textContent = err.message;
      }
    });
  }

  /* ---------- Placement test ---------- */
  async function renderPlacement(container, addCleanup) {
    if (!store.isAuthed()) { location.hash = "#/login"; return; }
    container.innerHTML = `<div style="max-width:560px;margin:0 auto">${ui.loading()}</div>`;
    let data;
    try { data = await api.get("/learning/placement"); }
    catch (err) { container.innerHTML = ui.empty("⚠️", "Could not load test", err.message); return; }

    if (data.done) {
      container.innerHTML = `<div style="max-width:560px;margin:0 auto">
        <div class="card center mt3">
          <div style="display:flex;justify-content:center" id="pp"></div>
          <h1 class="page-title">You already took the placement test</h1>
          <p class="muted">Your score: <strong>${data.score}/${data.questions.length}</strong></p>
          <div class="row" style="justify-content:center">
            <a class="btn ghost" href="#/placement" id="retake">Retake test</a>
            <a class="btn" href="#/home">Go to Home</a>
          </div>
        </div></div>`;
      mascot.mountPanda(container.querySelector("#pp"), { size: 120 });
      container.querySelector("#retake").addEventListener("click", async (e) => {
        e.preventDefault();
        location.hash = "#/home";
        setTimeout(() => { sessionStorage.setItem("panda_force_placement", "1"); }, 0);
      });
      return;
    }

    let answers = new Array(data.questions.length).fill(null);
    container.innerHTML = `<div style="max-width:560px;margin:0 auto">
      <h1 class="page-title">Quick placement test</h1>
      <p class="muted small">${data.questions.length} questions — pick the best answer.
        This sets your starting stage (you can review any earlier stage).</p>
      <div id="pq"></div>
      <button class="btn block mt3" id="submit" disabled>See my level</button>
    </div>`;

    const host = container.querySelector("#pq");
    data.questions.forEach((q, qi) => {
      const block = ui.el(`<div class="quiz-q card mb2" style="margin-bottom:12px">
        <div class="q-text"><span class="badge">${qi + 1}</span> ${ui.esc(q.q)}</div></div>`);
      q.options.forEach((opt, oi) => {
        const lab = ui.el(`<label class="quiz-opt"><input type="radio" name="pq${qi}" value="${oi}">
          <span>${ui.esc(opt)}</span></label>`);
        lab.querySelector("input").addEventListener("change", () => {
          answers[qi] = oi;
          block.querySelectorAll(".quiz-opt").forEach(x => x.classList.remove("selected"));
          lab.classList.add("selected");
          container.querySelector("#submit").disabled = !answers.every(a => a !== null);
        });
        block.appendChild(lab);
      });
      host.appendChild(block);
    });

    container.querySelector("#submit").addEventListener("click", async (e) => {
      e.target.disabled = true; e.target.textContent = "Scoring…";
      try {
        const res = await api.post("/learning/placement", { answers });
        store.user.placement_done = true;
        ui.toast(res.message, "gold");
        container.innerHTML = `<div style="max-width:560px;margin:0 auto">
          <div class="card center mt3">
            <div style="display:flex;justify-content:center" id="pp2"></div>
            <h1 class="page-title">${res.score}/${res.total} — ${ui.esc(res.stage.name)}</h1>
            <p class="muted">${ui.esc(res.message)}</p>
            <a class="btn" href="#/home">Start learning</a>
          </div></div>`;
        const w = mascot.mountPanda(container.querySelector("#pp2"), { size: 130 });
        mascot.setState(w, "celebrate");
      } catch (err) {
        ui.toast(err.message, "bad");
        e.target.disabled = false; e.target.textContent = "See my level";
      }
    });
  }

  pages.auth = authPage;
})();
