/* Panda AI room — chat with the tutor, voice input/output, roleplay, memory controls. */
(function () {
  const pages = (window.PandaPages = window.PandaPages || {});
  let mode = "beginner";
  let activeScenario = "";
  let exchanges = 0;
  let correctionTally = 0;

  pages.panda = {
    async render(container, params, addCleanup) {
      const scenarioId = params.p && params.p[0] ? decodeURIComponent(params.p[0]) : "";
      if (!store.isAuthed()) { location.hash = "#/login"; return; }

      let status;
      try { status = await api.get("/panda/status"); }
      catch (err) {
        container.innerHTML = ui.empty("⚠️", "Panda is unreachable", err.message);
        return;
      }

      activeScenario = scenarioId;
      exchanges = 0; correctionTally = 0;

      container.innerHTML = `
        <div class="chat-shell">
          <div class="row between mb2">
            <div class="row">
              <div id="mini-panda"></div>
              <div>
                <strong>Panda</strong>
                <div class="tiny muted" id="engine-label"></div>
              </div>
            </div>
            <div class="row">
              <select id="mode" class="badge" style="border:1px solid var(--line);padding:6px 8px"
                      aria-label="Conversation level">
                <option value="beginner">Beginner</option>
                <option value="intermediate">Intermediate</option>
                <option value="advanced">Advanced</option>
              </select>
              <button class="btn sm soft" id="tts-toggle" title="Speak replies"></button>
              <button class="btn sm soft" id="clear" title="Clear conversation memory">🧹</button>
            </div>
          </div>

          <div class="engine-banner ${status.llm_configured ? "ai" : ""}">
            <span>${status.llm_configured ? "✅" : "🧩"}</span>
            <div>
              <strong>${status.llm_configured
                ? `AI model connected (${ui.esc(status.model)})`
                : "Built-in tutor engine active"}</strong>
              <div>${ui.esc(status.fallback_note || "")}
                ${status.llm_configured ? "Panda's replies come from your configured LLM." : ""}</div>
              <div class="tiny mt1">Voice: ${ui.esc(status.voice.note)}</div>
            </div>
          </div>

          <div id="scenario-banner" class="badge warn mb2" hidden></div>

          <div class="chat-scroll" id="scroll" aria-live="polite"></div>

          <div class="row mt2" id="session-report" hidden></div>

          <form class="chat-composer" id="composer">
            <button type="button" class="round-btn" id="mic" title="Speak your answer"
              aria-label="Speak">🎙️</button>
            <input id="input" placeholder="Say something to Panda… (Hindi is welcome for beginners)"
                   autocomplete="off" maxlength="4000" aria-label="Message">
            <button type="submit" class="round-btn primary" aria-label="Send">➤</button>
          </form>
          <div class="tiny muted mt1" id="mic-status"></div>
        </div>`;

      const mini = container.querySelector("#mini-panda");
      mascot.mountPanda(mini, { size: 54 });
      container.querySelector("#engine-label").textContent =
        status.engine === "ai" ? "AI-connected tutor" : "Rule-based tutor engine";

      const scroll = container.querySelector("#scroll");
      const input = container.querySelector("#input");
      const modeSel = container.querySelector("#mode");

      function addMsg(role, html, meta = {}) {
        const cls = role === "user" ? "user" : "assistant";
        const srcLabel = role === "assistant"
          ? `<span class="src">${meta.source === "ai" ? "AI model" : "Tutor engine"}${meta.scenario ? " · " + ui.esc(meta.scenario) : ""}</span>` : "";
        const corrections = (meta.corrections || []).map(c =>
          `<div class="correction">💡 Try: <strong>${ui.esc(c.right)}</strong>
             ${c.why ? `<div class="tiny">${ui.esc(c.why)}</div>` : ""}</div>`).join("");
        const hint = meta.hint_hi ? `<span class="hint-hi">हिंदी संकेत: ${ui.esc(meta.hint_hi)}</span>` : "";
        const msg = ui.el(`<div class="msg ${cls}">
          <div>${html}</div>${corrections}${hint}${srcLabel}</div>`);
        scroll.appendChild(msg);
        scroll.scrollTop = scroll.scrollHeight;
        return msg;
      }

      function plain(t) { return ui.esc(t).replace(/\n/g, "<br>"); }

      /* Load existing conversation memory */
      try {
        const hist = await api.get("/panda/history");
        if (!hist.messages.length) {
          addMsg("assistant", plain(
            activeScenario
              ? "Let's roleplay! I'll play my part — you practice yours. Ready?"
              : `Hello! I'm Panda, your English teacher 🐼 Choose a level above and let's practice. You can write in English or Hindi.`),
            { source: status.engine });
        } else {
          hist.messages.slice(-40).forEach(m => {
            addMsg(m.role, plain(m.content), { source: m.source, scenario: m.scenario });
            if (m.role === "assistant") exchanges++;
          });
        }
      } catch (e) { addMsg("assistant", "Could not load conversation history."); }

      /* Roleplay opener */
      if (activeScenario) {
        const banner = container.querySelector("#scenario-banner");
        banner.hidden = false;
        banner.textContent = `🎭 Roleplay: ${activeScenario}`;
        modeSel.value = "intermediate";
        try {
          const res = await api.post("/panda/roleplay/start", { scenario: activeScenario });
          addMsg("assistant", plain(res.reply), { source: res.source, scenario: activeScenario });
        } catch (err) { ui.toast(err.message, "bad"); }
      }

      modeSel.value = mode;
      modeSel.addEventListener("change", () => {
        mode = modeSel.value;
        ui.toast(`Mode: ${mode}`, "ok");
      });

      /* TTS toggle */
      const ttsBtn = container.querySelector("#tts-toggle");
      function paintTts() {
        ttsBtn.textContent = store.settings.tts ? "🔊 Voice on" : "🔇 Voice off";
        ttsBtn.classList.toggle("gold", store.settings.tts);
      }
      paintTts();
      ttsBtn.addEventListener("click", () => {
        store.settings.tts = !store.settings.tts;
        store.saveSettings(); paintTts();
      });

      /* Clear memory */
      container.querySelector("#clear").addEventListener("click", async () => {
        try {
          await api.del("/panda/history");
          scroll.innerHTML = "";
          addMsg("assistant", "Memory cleared. Fresh start — shall we begin again? 🐼");
          ui.toast("Conversation memory cleared", "ok");
        } catch (err) { ui.toast(err.message, "bad"); }
      });

      /* Send */
      async function send(text) {
        if (!text.trim()) return;
        addMsg("user", plain(text));
        input.value = "";
        mascot.broadcast("think");

        const typing = ui.el(`<div class="msg assistant"><span class="muted">Panda is thinking…</span></div>`);
        scroll.appendChild(typing);
        scroll.scrollTop = scroll.scrollHeight;

        try {
          const res = await api.post("/panda/chat",
            { message: text, mode, scenario: activeScenario });
          typing.remove();
          addMsg("assistant", plain(res.reply), res);
          exchanges++;
          correctionTally += (res.corrections || []).length;

          if (store.settings.tts) {
            mascot.speakWithAnimation(res.reply, store.settings.speechRate);
          } else {
            mascot.broadcast("encourage");
            setTimeout(() => mascot.broadcast("idle"), 2200);
          }
          if (res.note) {
            const n = ui.el(`<div class="tiny muted" style="text-align:center">${ui.esc(res.note)}</div>`);
            scroll.appendChild(n); scroll.scrollTop = scroll.scrollHeight;
          }
          maybeReport();
        } catch (err) {
          typing.remove();
          addMsg("assistant", `⚠️ ${plain(err.message)}`);
          mascot.broadcast("idle");
        }
      }

      container.querySelector("#composer").addEventListener("submit", (e) => {
        e.preventDefault(); send(input.value);
      });

      /* Mic (browser STT) */
      const micBtn = container.querySelector("#mic");
      const micStatus = container.querySelector("#mic-status");
      let recorder = null, recording = false;
      if (ui.speechSupported()) {
        micBtn.addEventListener("click", () => {
          if (recording) { recorder.stop(); return; }
          recorder = ui.makeRecognizer({
            onPartial: (t) => { input.value = t; },
            onFinal: (t) => { if (t) send(t); },
            onError: (e) => {
              micStatus.textContent = e === "not-allowed"
                ? "Microphone blocked — allow it in your browser settings, or type instead."
                : "Mic error: " + e;
              recording = false; micBtn.classList.remove("rec");
            },
          });
          if (!recorder) { micStatus.textContent = "Voice input not supported here — type instead."; return; }
          recorder.start();
          recording = true; micBtn.classList.add("rec");
          mascot.broadcast("listen");
          micStatus.textContent = "Listening… speak, then tap the mic again to stop.";
        });
        addCleanup(() => { if (recorder && recording) recorder.abort(); mascot.broadcast("idle"); });
      } else {
        micBtn.disabled = true;
        micBtn.title = "Speech recognition unavailable in this browser";
        micStatus.textContent = "Voice input isn't available in this browser — typing works fully.";
      }

      /* Post-session report after a few exchanges */
      function maybeReport() {
        if (exchanges < 4 || exchanges % 4 !== 0) return;
        const report = container.querySelector("#session-report");
        report.hidden = false;
        report.innerHTML = `
          <span class="badge ok">📊 Session: ${exchanges} messages</span>
          <span class="badge ${correctionTally ? "warn" : ""}">${correctionTally} gentle correction${correctionTally === 1 ? "" : "s"}</span>
          <span class="badge">${ui.esc(mode)} mode</span>
          ${activeScenario ? `<span class="badge gold">🎭 ${ui.esc(activeScenario)}</span>` : ""}
          <span class="tiny muted">Corrections are estimates — Panda is a coach, not an examiner.</span>`;
      }
    },
  };
})();
