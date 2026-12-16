/* LINGORA AI — shared UI helpers: DOM, toasts, formatting, quiz renderer. */
(function () {
  const ui = {
    /* Create an element from an HTML string */
    el(html) {
      const t = document.createElement("template");
      t.innerHTML = html.trim();
      return t.content.firstElementChild;
    },

    esc(s) {
      return String(s == null ? "" : s)
        .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
    },

    toast(msg, kind = "") {
      const wrap = document.getElementById("toasts");
      const t = ui.el(`<div class="toast ${kind}">${ui.esc(msg)}</div>`);
      wrap.appendChild(t);
      setTimeout(() => { t.style.opacity = "0"; t.style.transition = "opacity .4s"; },
        kind === "gold" ? 3400 : 2600);
      setTimeout(() => t.remove(), kind === "gold" ? 3900 : 3100);
    },

    coinToast(amount, why) {
      ui.toast(`+${amount} 🪙 ${why ? "· " + why : ""}`, "gold");
    },

    fmtDate(iso) {
      try {
        return new Date(iso).toLocaleDateString(undefined,
          { day: "numeric", month: "short", year: "numeric" });
      } catch (e) { return iso; }
    },

    fmtDateTime(iso) {
      try {
        return new Date(iso).toLocaleString(undefined,
          { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
      } catch (e) { return iso; }
    },

    greeting() {
      const h = new Date().getHours();
      if (h < 12) return store.t("greetingMorning");
      if (h < 17) return store.t("greetingAfternoon");
      return store.t("greetingEvening");
    },

    loading() {
      return `<div class="card" aria-busy="true">
        <div class="skeleton" style="width:60%"></div>
        <div class="skeleton mt2" style="width:90%"></div>
        <div class="skeleton mt2" style="width:75%"></div>
      </div>`;
    },

    empty(icon, title, sub, actionHtml = "") {
      return `<div class="empty"><div class="big">${icon}</div>
        <strong>${ui.esc(title)}</strong>
        <div class="small mt2">${sub || ""}</div>
        ${actionHtml ? `<div class="mt3">${actionHtml}</div>` : ""}</div>`;
    },

    /* Render a quiz question block. Returns {root, getAnswers, reset} */
    quiz(questions) {
      const root = ui.el(`<div></div>`);
      const answers = new Array(questions.length).fill(null);

      questions.forEach((q, qi) => {
        const block = ui.el(`<div class="quiz-q">
          <div class="q-text"><span class="badge">${qi + 1}/${questions.length}</span> ${ui.esc(q.q)}</div>
        </div>`);
        q.options.forEach((opt, oi) => {
          const lab = ui.el(`<label class="quiz-opt">
            <input type="radio" name="qq${qi}" value="${oi}">
            <span>${ui.esc(opt)}</span>
          </label>`);
          lab.querySelector("input").addEventListener("change", () => {
            answers[qi] = oi;
            block.querySelectorAll(".quiz-opt").forEach(x => x.classList.remove("selected"));
            lab.classList.add("selected");
          });
          block.appendChild(lab);
        });
        const exp = ui.el(`<div class="quiz-explain" hidden></div>`);
        block.appendChild(exp);
        root.appendChild(block);
      });

      return {
        root,
        getAnswers: () => answers.slice(),
        allAnswered: () => answers.every(a => a !== null),
        showReview(review) {
          [...root.children].forEach((block, qi) => {
            const r = review[qi];
            if (!r) return;
            const opts = block.querySelectorAll(".quiz-opt");
            opts.forEach((o, oi) => {
              o.querySelector("input").disabled = true;
              if (oi === r.correct) o.classList.add("correct");
              else if (r.your === oi) o.classList.add("wrong");
            });
            const exp = block.querySelector(".quiz-explain");
            exp.textContent = (r.ok ? "✓ Correct. " : "✗ ") + (r.explain || "");
            exp.hidden = false;
          });
        },
      };
    },

    /* Speak text with the browser's speech synthesis (no cloud TTS). */
    speak(text, rate) {
      if (!("speechSynthesis" in window)) return false;
      window.speechSynthesis.cancel();
      const u = new SpeechSynthesisUtterance(text);
      u.lang = "en-US";
      u.rate = rate || store.settings.speechRate || 1;
      window.speechSynthesis.speak(u);
      return true;
    },

    /* Browser speech recognition wrapper (Chrome/Edge). Null when unsupported. */
    makeRecognizer({ onPartial, onFinal, onError, lang = "en-US" }) {
      const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
      if (!SR) return null;
      const rec = new SR();
      rec.lang = lang;
      rec.continuous = true;
      rec.interimResults = true;
      let finalText = "";
      rec.onresult = (ev) => {
        let interim = "";
        for (let i = ev.resultIndex; i < ev.results.length; i++) {
          const r = ev.results[i];
          if (r.isFinal) finalText += r[0].transcript + " ";
          else interim += r[0].transcript;
        }
        if (onPartial) onPartial((finalText + interim).trim());
      };
      rec.onerror = (ev) => { if (onError) onError(ev.error); };
      rec.onend = () => { if (onFinal) onFinal(finalText.trim()); };
      return {
        start() { finalText = ""; try { rec.start(); } catch (e) {} },
        stop() { try { rec.stop(); } catch (e) {} },
        abort() { try { rec.abort(); } catch (e) {} },
        supported: true,
      };
    },

    speechSupported() {
      return !!(window.SpeechRecognition || window.webkitSpeechRecognition);
    },
  };

  window.ui = ui;
})();
