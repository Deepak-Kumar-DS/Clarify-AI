/* Practice — speaking lab, listening lab, flashcards, roleplay, games, daily challenge. */
(function () {
  const pages = (window.PandaPages = window.PandaPages || {});
  const subs = ["menu", "speaking", "listening", "words", "roleplay", "games", "challenge"];

  pages.practice = {
    async render(container, params, addCleanup) {
      const sub = (params.p && params.p[0]) || "menu";
      if (!subs.includes(sub)) return renderMenu(container);

      container.innerHTML = `
        <div class="breadcrumb"><a href="#/practice">← Practice</a>
          ${sub !== "menu" ? `<span>/</span><span>${ui.esc(sub)}</span>` : ""}</div>
        <div id="practice-body"></div>`;
      const body = container.querySelector("#practice-body");

      if (sub === "menu") return renderMenu(container);
      if (sub === "speaking") return renderSpeaking(body, addCleanup);
      if (sub === "listening") return renderListening(body, addCleanup);
      if (sub === "words") return renderWords(body);
      if (sub === "roleplay") return renderRoleplay(body);
      if (sub === "games") return renderGames(body);
      if (sub === "challenge") return renderChallenge(body);
    },
  };

  function renderMenu(container) {
    container.innerHTML = `
      <h1 class="page-title">Practice lab</h1>
      <p class="muted">Real skills, real feedback. Voice features use your browser's built-in
        speech engine — the mic only turns on when you press it.</p>
      <div class="grid grid-3 mt3">
        <a class="card mode-card" href="#/practice/speaking">
          <span class="qa-ic">🎙️</span><p class="card-title">Speaking lab</p>
          <p class="card-sub">Record an answer, get honest feedback estimates.</p></a>
        <a class="card mode-card" href="#/practice/listening">
          <span class="qa-ic">🎧</span><p class="card-title">Listening lab</p>
          <p class="card-sub">Hear sentences, test comprehension, adjust speed.</p></a>
        <a class="card mode-card" href="#/practice/words">
          <span class="qa-ic">🃏</span><p class="card-title">Flashcards</p>
          <p class="card-sub">Vocabulary from your lessons with saved words.</p></a>
        <a class="card mode-card" href="#/practice/roleplay">
          <span class="qa-ic">🎭</span><p class="card-title">Real-life roleplay</p>
          <p class="card-sub">Restaurant, airport, interview — Panda plays the other role.</p></a>
        <a class="card mode-card" href="#/practice/games">
          <span class="qa-ic">🎮</span><p class="card-title">Mini games</p>
          <p class="card-sub">Word match, missing word, sentence scramble.</p></a>
        <a class="card mode-card" href="#/practice/challenge">
          <span class="qa-ic">⚡</span><p class="card-title">Daily challenge</p>
          <p class="card-sub">One random quiz from your unlocked lessons.</p></a>
      </div>`;
  }

  /* ---------------- Speaking lab ---------------- */
  function renderSpeaking(host, addCleanup) {
    const topics = ["My daily routine", "My family", "My hometown",
      "Why I am learning English", "My favourite food", "A happy memory"];
    host.innerHTML = `
      <h1 class="page-title">🎙️ Speaking lab</h1>
      <div class="card">
        <div class="field"><label for="topic">Topic</label>
          <select id="topic">${topics.map(t => `<option>${t}</option>`).join("")}</select></div>
        <div class="rec-controls">
          <button class="mic-btn" id="mic" aria-label="Start recording">🎙️</button>
          <div>
            <div class="mic-status" id="status">Press the mic and speak in English.</div>
            <div class="tiny muted" id="engine"></div>
          </div>
          <span class="spacer"></span>
          <button class="btn sm soft" id="play">▶️ Replay</button>
          <button class="btn sm" id="submit" disabled>Finish & get feedback</button>
        </div>
        <div class="transcript-box mt3" id="transcript" aria-live="polite">
          <span class="muted">Your transcript will appear here…</span></div>
        <div class="tiny muted mt2">Tip: if the mic is unavailable, type your answer instead —
          typed practice counts too.</div>
        <div class="mt2"><button class="btn sm ghost" id="type-toggle">Type instead</button></div>
        <div class="field mt2" id="type-area" hidden>
          <textarea id="typed" rows="4" placeholder="Type your spoken answer here…"></textarea>
        </div>
      </div>
      <div id="feedback" class="mt3"></div>`;

    const supported = ui.speechSupported();
    host.querySelector("#engine").textContent = supported
      ? "Voice engine: browser SpeechRecognition (Chrome/Edge). Nothing is recorded in the background."
      : "Speech recognition isn't available in this browser — use the typed alternative.";

    let transcript = "";
    let recorder = null;
    let recording = false;
    const mic = host.querySelector("#mic");
    const status = host.querySelector("#status");
    const tBox = host.querySelector("#transcript");
    const submitBtn = host.querySelector("#submit");

    function setTranscript(t) {
      transcript = t;
      tBox.textContent = t || "Your transcript will appear here…";
      tBox.classList.toggle("muted", !t);
      submitBtn.disabled = !t.trim();
    }

    host.querySelector("#type-toggle").addEventListener("click", () => {
      const area = host.querySelector("#type-area");
      area.hidden = !area.hidden;
      if (!area.hidden) { if (recording) mic.click(); host.querySelector("#typed").focus(); }
    });
    host.querySelector("#typed").addEventListener("input", (e) => setTranscript(e.target.value));

    if (supported) {
      mic.addEventListener("click", () => {
        if (recording) {
          recorder.stop(); recording = false;
          mic.classList.remove("recording"); mic.textContent = "🎙️";
          status.textContent = "Recording stopped.";
          return;
        }
        recorder = ui.makeRecognizer({
          onPartial: (t) => setTranscript(t),
          onFinal: () => { status.textContent = "Finished — you can edit by typing, then submit."; },
          onError: (e) => {
            status.textContent = e === "not-allowed"
              ? "Microphone permission denied. Allow the mic in your browser, or type instead."
              : "Voice input error (" + e + "). You can type instead.";
            recording = false; mic.classList.remove("recording"); mic.textContent = "🎙️";
          },
        });
        if (!recorder) { status.textContent = "Voice input unavailable — type instead."; return; }
        recorder.start();
        recording = true;
        mic.classList.add("recording"); mic.textContent = "⏹️";
        mascot.broadcast("listen");
        status.textContent = "Listening… speak clearly, then press stop.";
      });
      addCleanup(() => { if (recorder && recording) recorder.abort(); mascot.broadcast("idle"); });
    } else {
      mic.disabled = true;
      host.querySelector("#type-area").hidden = false;
    }

    host.querySelector("#play").addEventListener("click", () => {
      if (!transcript.trim()) { ui.toast("Nothing to replay yet", "bad"); return; }
      mascot.speakWithAnimation(transcript, store.settings.speechRate);
    });

    submitBtn.addEventListener("click", async () => {
      submitBtn.disabled = true; submitBtn.textContent = "Analysing…";
      try {
        const res = await api.post("/learning/speaking", {
          topic: host.querySelector("#topic").value,
          transcript,
          duration_sec: 45,
        });
        const fb = res.feedback;
        host.querySelector("#feedback").innerHTML = `
          <div class="card">
            <p class="card-title">📊 Feedback (estimates)</p>
            <div class="grid grid-3 mt2">
              <div class="stat"><div class="num">${fb.word_count}</div><div class="lbl">words</div></div>
              <div class="stat"><div class="num">${fb.filler_words}</div><div class="lbl">filler words (um/uh/like)</div></div>
              <div class="stat"><div class="num">${fb.estimated_wpm || "—"}</div><div class="lbl">words / minute</div></div>
            </div>
            ${fb.pace_hint ? `<p class="small mt2">Pace: ${ui.esc(fb.pace_hint)}</p>` : ""}
            <p class="tiny muted">${ui.esc(fb.note)}</p>
            ${res.coins_awarded ? `<p class="small pos">+12 🪙 earned for speaking practice!</p>` : ""}
            ${res.daily_cap_note ? `<p class="tiny warn">${ui.esc(res.daily_cap_note)}</p>` : ""}
            <div class="row mt2">
              <button class="btn sm soft" id="again">Record again</button>
              <a class="btn sm" href="#/practice/roleplay">Try a roleplay →</a>
            </div>
          </div>`;
        if (res.coins_awarded) { ui.coinToast(12, "Speaking practice"); mascot.broadcast("celebrate"); }
        else ui.toast("Session saved", "ok");
        host.querySelector("#again").addEventListener("click", () => {
          host.querySelector("#feedback").innerHTML = "";
          setTranscript("");
          submitBtn.disabled = false; submitBtn.textContent = "Finish & get feedback";
        });
        submitBtn.textContent = "Saved ✓";
      } catch (err) {
        ui.toast(err.message, "bad");
        submitBtn.disabled = false; submitBtn.textContent = "Finish & get feedback";
      }
    });
  }

  /* ---------------- Listening lab ---------------- */
  async function renderListening(host, addCleanup) {
    let vocab;
    try { vocab = (await api.get("/learning/vocabulary")).items; }
    catch (err) { host.innerHTML = ui.empty("⚠️", "Could not load audio items", err.message); return; }
    const pool = vocab.filter(v => v.example).slice(0, 40);
    if (!pool.length) {
      host.innerHTML = ui.empty("🎧", "No listening items yet", "Complete lessons to unlock listening content.");
      return;
    }
    let current = pool[Math.floor(Math.random() * pool.length)];
    let options = [];

    function pickQuestion() {
      current = pool[Math.floor(Math.random() * pool.length)];
      const wrongs = pool.filter(v => v.word !== current.word)
        .sort(() => Math.random() - .5).slice(0, 2);
      options = [current, ...wrongs].sort(() => Math.random() - .5);
      paint();
    }

    function paint() {
      host.innerHTML = `
        <h1 class="page-title">🎧 Listening lab</h1>
        <div class="card">
          <div class="row between">
            <p class="card-title">Listen and choose the right meaning</p>
            <div class="row">
              <label class="tiny muted">Speed
                <select id="rate" class="badge" style="border:1px solid var(--line)">
                  <option value="0.7">0.7×</option>
                  <option value="0.85">0.85×</option>
                  <option value="1" selected>1×</option>
                  <option value="1.15">1.15×</option>
                </select></label>
              <button class="btn sm soft" id="play">▶️ Play</button>
            </div>
          </div>
          <p class="small muted mt2">You'll hear a sentence. Pick the word it teaches.</p>
          <div class="game-board match-grid mt3" id="opts"></div>
          <div class="mt3" id="result"></div>
          <button class="btn ghost sm mt3" id="next">Next sentence →</button>
        </div>`;
      const opts = host.querySelector("#opts");
      options.forEach(v => {
        const b = ui.el(`<button class="game-tile">${ui.esc(v.word)}<div class="tiny muted">${ui.esc(v.meaning)}</div></button>`);
        b.addEventListener("click", () => {
          const right = v.word === current.word;
          b.classList.add(right ? "done" : "shake");
          host.querySelector("#result").innerHTML = right
            ? `<div class="form-ok">✓ Correct! “${ui.esc(current.example)}”</div>`
            : `<div class="form-error">Not quite — listen again, the answer teaches “${ui.esc(current.word)}”.</div>`;
          if (right) opts.querySelectorAll(".game-tile").forEach(x => x.disabled = true);
        });
        opts.appendChild(b);
      });
      host.querySelector("#play").addEventListener("click", () => {
        const rate = parseFloat(host.querySelector("#rate").value);
        mascot.speakWithAnimation(current.example, rate);
      });
      host.querySelector("#next").addEventListener("click", pickQuestion);
      setTimeout(() => mascot.speakWithAnimation(current.example, 1), 350);
    }

    pickQuestion();
    addCleanup(() => { if ("speechSynthesis" in window) window.speechSynthesis.cancel(); });
  }

  /* ---------------- Flashcards ---------------- */
  async function renderWords(host) {
    let vocab, saved;
    try {
      [vocab, saved] = await Promise.all([
        api.get("/learning/vocabulary"), api.get("/learning/saved-words"),
      ]);
    } catch (err) { host.innerHTML = ui.empty("⚠️", "Could not load words", err.message); return; }

    let idx = 0, flipped = false;
    host.innerHTML = `
      <h1 class="page-title">🃏 Vocabulary flashcards</h1>
      <div class="card center" style="min-height:190px;cursor:pointer" id="card">
        <div class="tiny muted" id="pos"></div>
        <div style="font-size:1.9rem;font-weight:850;margin:14px 0" id="fw"></div>
        <div class="muted" id="fm"></div>
        <div class="small muted mt2" id="fe" style="font-style:italic"></div>
        <div class="tiny muted mt3">Tap card to flip</div>
      </div>
      <div class="row mt3" style="justify-content:center">
        <button class="btn soft" id="prev">← Prev</button>
        <button class="btn gold" id="save">☆ Save word</button>
        <button class="btn soft" id="next">Next →</button>
      </div>
      <h2 class="section-title">Saved words (${saved.words.length})</h2>
      <div class="vocab-grid" id="saved-grid"></div>`;

    const items = vocab.items;
    function paint() {
      const v = items[idx];
      host.querySelector("#pos").textContent = `Card ${idx + 1} / ${items.length} · Stage ${v.stage}`;
      host.querySelector("#fw").textContent = flipped ? v.meaning : v.word;
      host.querySelector("#fm").textContent = flipped ? v.word : "Meaning hidden";
      host.querySelector("#fe").textContent = flipped ? (v.example || "") : "";
    }
    function paintSaved() {
      const g = host.querySelector("#saved-grid");
      g.innerHTML = saved.words.length ? "" :
        `<p class="small muted">No saved words yet — tap ☆ on a card or save words inside lessons.</p>`;
      saved.words.forEach(w => {
        const card = ui.el(`<div class="vocab-card">
          <button class="save-w" title="Remove">★</button>
          <div class="w">${ui.esc(w.word)}</div>
          <div class="m">${ui.esc(w.meaning)}</div></div>`);
        card.querySelector(".save-w").addEventListener("click", async () => {
          try {
            await api.del(`/learning/saved-words/${w.id}`);
            saved.words = saved.words.filter(x => x.id !== w.id);
            paintSaved(); ui.toast("Removed", "ok");
          } catch (err) { ui.toast(err.message, "bad"); }
        });
        g.appendChild(card);
      });
    }

    host.querySelector("#card").addEventListener("click", () => { flipped = !flipped; paint(); });
    host.querySelector("#next").addEventListener("click", () => { idx = (idx + 1) % items.length; flipped = false; paint(); });
    host.querySelector("#prev").addEventListener("click", () => { idx = (idx - 1 + items.length) % items.length; flipped = false; paint(); });
    host.querySelector("#save").addEventListener("click", async () => {
      const v = items[idx];
      try {
        await api.post("/learning/saved-words", { word: v.word, meaning: v.meaning, example: v.example });
        ui.toast(`Saved “${v.word}”`, "ok");
      } catch (err) { ui.toast(err.message, "bad"); }
    });
    paint(); paintSaved();
  }

  /* ---------------- Roleplay ---------------- */
  async function renderRoleplay(host) {
    let scenarios;
    try { scenarios = (await api.get("/panda/scenarios")).scenarios; }
    catch (err) { host.innerHTML = ui.empty("⚠️", "Could not load scenarios", err.message); return; }
    host.innerHTML = `
      <h1 class="page-title">🎭 Real-life roleplay</h1>
      <p class="muted">Panda plays the other role and gives you a post-session summary.
        Choose a situation you'll really face.</p>
      <div class="grid grid-3 mt3">
        ${scenarios.map(s => `
          <a class="card mode-card" href="#/panda/${encodeURIComponent(s.id)}">
            <span class="qa-ic">${scenarioIcon(s.id)}</span>
            <p class="card-title">${ui.esc(s.label.split("—")[0].trim())}</p>
            <p class="card-sub">${ui.esc(s.label.split("—")[1] || "")}</p>
          </a>`).join("")}
      </div>`;
  }

  function scenarioIcon(id) {
    return ({ restaurant: "🍽️", airport: "✈️", railway: "🚉", hotel: "🏨", shopping: "🛍️",
      hospital: "🏥", bank: "🏦", directions: "🧭", interview: "💼", presentation: "📊",
      doctor: "🩺", phone: "📞" })[id] || "🎭";
  }

  /* ---------------- Games ---------------- */
  async function renderGames(host) {
    let vocab;
    try { vocab = (await api.get("/learning/vocabulary")).items; }
    catch (err) { host.innerHTML = ui.empty("⚠️", "Could not load words", err.message); return; }

    host.innerHTML = `
      <h1 class="page-title">🎮 Mini games</h1>
      <div class="pill-tabs" id="tabs">
        <button data-g="match" class="active">Word match</button>
        <button data-g="missing">Missing word</button>
        <button data-g="scramble">Sentence scramble</button>
      </div>
      <div class="card" id="game"></div>
      <p class="tiny muted mt2">Games are practice-only — they don't mint coins (learning
        rewards come from verified lessons, quizzes and speaking).</p>`;

    const gameHost = host.querySelector("#game");
    host.querySelectorAll("#tabs button").forEach(b => {
      b.addEventListener("click", () => {
        host.querySelectorAll("#tabs button").forEach(x => x.classList.remove("active"));
        b.classList.add("active");
        ({ match: gameMatch, missing: gameMissing, scramble: gameScramble })[b.dataset.g](gameHost, vocab);
      });
    });
    gameMatch(gameHost, vocab);
  }

  function gameMatch(host, vocab) {
    const words = vocab.filter(v => v.meaning).sort(() => Math.random() - .5).slice(0, 5);
    const tiles = [];
    words.forEach(w => { tiles.push({ t: w.word, key: w.word, kind: "w" }); });
    words.forEach(w => { tiles.push({ t: w.meaning, key: w.word, kind: "m" }); });
    tiles.sort(() => Math.random() - .5);

    let first = null, matched = 0;
    host.innerHTML = `<p class="card-title">Match the word to its meaning</p>
      <div class="game-board match-grid mt3" id="board"></div>
      <p class="small mt2" id="mstat">0 / ${words.length} matched</p>`;
    const board = host.querySelector("#board");

    tiles.forEach(tile => {
      const b = ui.el(`<button class="game-tile">${ui.esc(tile.t)}</button>`);
      b.addEventListener("click", () => {
        if (b.classList.contains("done")) return;
        if (!first) { first = { b, tile }; b.classList.add("done"); return; }
        if (first.tile.key === tile.key && first.tile.kind !== tile.kind) {
          b.classList.add("done"); matched++;
          first = null;
          host.querySelector("#mstat").textContent = `${matched} / ${words.length} matched`;
          if (matched === words.length) {
            host.querySelector("#mstat").innerHTML =
              `<span class="pos">All matched! 🎉 Play again:</span> <button class="btn sm soft" id="again">New round</button>`;
            host.querySelector("#again").addEventListener("click", () => gameMatch(host, vocab));
          }
        } else {
          b.classList.add("shake"); first.b.classList.add("shake");
          const fb = first; first = null;
          setTimeout(() => {
            b.classList.remove("shake");
            if (!b.classList.contains("done")) b.classList.remove("done");
            fb.b.classList.remove("shake", "done");
          }, 550);
        }
      });
      board.appendChild(b);
    });
  }

  function gameMissing(host, vocab) {
    const withEx = vocab.filter(v => v.example && v.example.split(" ").length > 3);
    let score = 0, round = 0;
    function next() {
      if (round >= 5) {
        host.innerHTML = `<div class="center"><div class="score-ring">${score}/5</div>
          <p class="small">Missing-word round complete</p>
          <button class="btn soft" id="again">Play again</button></div>`;
        host.querySelector("#again").addEventListener("click", () => gameMissing(host, vocab));
        return;
      }
      const v = withEx[Math.floor(Math.random() * withEx.length)];
      const parts = v.example.split(" ");
      const wi = parts.findIndex(p => p.toLowerCase().replace(/[^a-z']/g, "") ===
        v.word.toLowerCase().replace(/[^a-z']/g, ""));
      const hideIdx = wi >= 0 ? wi : Math.floor(parts.length / 2);
      const answer = parts[hideIdx].replace(/[^A-Za-z']/g, "");
      const shown = parts.map((p, i) => i === hideIdx ? "_____" : p).join(" ");
      const distractors = vocab.filter(x => x.word !== v.word)
        .sort(() => Math.random() - .5).slice(0, 2).map(x => x.word);
      const opts = [answer, ...distractors].sort(() => Math.random() - .5);

      host.innerHTML = `
        <p class="card-title">Fill the missing word</p>
        <p class="tiny muted">Round ${round + 1} / 5 · score ${score}</p>
        <p style="font-size:1.15rem;margin:14px 0">${ui.esc(shown)}</p>
        <div class="row" id="opts"></div>
        <div class="mt2" id="fb"></div>`;
      opts.forEach(o => {
        const b = ui.el(`<button class="btn soft sm">${ui.esc(o)}</button>`);
        b.addEventListener("click", () => {
          if (o === answer) { score++; round++; ui.toast("Correct!", "ok"); setTimeout(next, 500); }
          else {
            b.disabled = true; b.classList.add("danger");
            host.querySelector("#fb").innerHTML =
              `<span class="tiny neg">Not that one — try again.</span>`;
          }
        });
        host.querySelector("#opts").appendChild(b);
      });
    }
    next();
  }

  function gameScramble(host, vocab) {
    const withEx = vocab.filter(v => v.example && v.example.split(" ").length >= 3 &&
      v.example.split(" ").length <= 8);
    let score = 0, round = 0;
    function next() {
      if (round >= 5 || !withEx.length) {
        host.innerHTML = `<div class="center"><div class="score-ring">${score}/5</div>
          <p class="small">Scramble round complete</p>
          <button class="btn soft" id="again">Play again</button></div>`;
        host.querySelector("#again").addEventListener("click", () => gameScramble(host, vocab));
        return;
      }
      const v = withEx[Math.floor(Math.random() * withEx.length)];
      const words = v.example.replace(/[!?.]$/, "").split(/\s+/);
      const shuffled = words.map(w => [Math.random(), w]).sort((a, b) => a[0] - b[0]).map(x => x[1]);
      let picked = [];

      host.innerHTML = `
        <p class="card-title">Put the sentence in order</p>
        <p class="tiny muted">Round ${round + 1} / 5 · score ${score}</p>
        <div class="scramble-words mt3" id="pool"></div>
        <div class="exercise-box mt3" id="slot" style="min-height:52px">
          <span class="muted small">Tap words below to build the sentence…</span></div>
        <div class="row mt3">
          <button class="btn" id="check">Check</button>
          <button class="btn soft sm" id="reset">Clear</button>
          <span class="tiny muted">Hint: it starts with “${ui.esc(shownFirst(shuffled))}”</span>
        </div>
        <div class="mt2" id="fb"></div>`;

      function shownFirst(arr) { return arr[0]; }
      function paintSlot() {
        host.querySelector("#slot").innerHTML = picked.length
          ? `<strong style="font-size:1.05rem">${ui.esc(picked.join(" "))}</strong>`
          : `<span class="muted small">Tap words below to build the sentence…</span>`;
      }
      shuffled.forEach(w => {
        const b = ui.el(`<button>${ui.esc(w)}</button>`);
        b.addEventListener("click", () => {
          if (b.disabled) return;
          b.disabled = true; b.classList.add("picked");
          picked.push(w); paintSlot();
        });
        host.querySelector("#pool").appendChild(b);
      });
      host.querySelector("#reset").addEventListener("click", () => {
        picked = [];
        host.querySelectorAll("#pool button").forEach(b => { b.disabled = false; b.classList.remove("picked"); });
        paintSlot();
      });
      host.querySelector("#check").addEventListener("click", () => {
        if (picked.join(" ") === words.join(" ")) {
          score++; round++;
          host.querySelector("#fb").innerHTML = `<span class="pos">✓ Perfect!</span>`;
          setTimeout(next, 600);
        } else {
          host.querySelector("#fb").innerHTML =
            `<span class="neg small">Not yet — check the order and try again.</span>`;
        }
      });
      paintSlot();
    }
    next();
  }

  /* ---------------- Daily challenge ---------------- */
  async function renderChallenge(host) {
    let data;
    try { data = await api.get("/learning/daily-challenge"); }
    catch (err) { host.innerHTML = ui.empty("⚡", "No challenge available", err.message); return; }

    host.innerHTML = `
      <h1 class="page-title">⚡ Daily challenge</h1>
      <div class="card">
        <p class="card-title">${ui.esc(data.title)}</p>
        <p class="card-sub">Stage ${data.stage} · scored by the server · coins if you pass</p>
        <div class="mt3" id="qz"></div>
        <button class="btn mt3" id="go">Submit challenge</button>
        <div class="mt3" id="res"></div>
      </div>`;

    const quiz = ui.quiz(data.quiz);
    host.querySelector("#qz").appendChild(quiz.root);
    host.querySelector("#go").addEventListener("click", async (e) => {
      if (!quiz.allAnswered()) { ui.toast("Answer every question first", "bad"); return; }
      e.target.disabled = true;
      try {
        const res = await api.post(`/learning/lessons/${data.lesson_id}/quiz`,
          { answers: quiz.getAnswers() });
        quiz.showReview(res.review);
        host.querySelector("#res").innerHTML = `
          <div class="center"><div class="score-ring"
            style="color:${res.passed ? "var(--ok)" : "var(--bad)"}">${res.score}%</div>
          <p class="small">${res.passed ? "Challenge passed!" : "Keep practicing — you'll get it."}</p></div>`;
        if (res.awarded && (res.awarded.quiz_pass || res.awarded.quiz_perfect)) {
          ui.coinToast((res.awarded.quiz_pass ? 5 : 0) + (res.awarded.quiz_perfect ? 10 : 0),
            "Challenge reward");
          mascot.broadcast("celebrate");
        }
        e.target.textContent = "Done ✓";
      } catch (err) {
        ui.toast(err.message, "bad"); e.target.disabled = false;
      }
    });
  }
})();
