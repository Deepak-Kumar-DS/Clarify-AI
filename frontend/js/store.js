/* LINGORA AI — client state: session, settings, preferences (localStorage). */
(function () {
  const DEFAULTS = {
    theme: "light",        // light | dark
    fontScale: 1,          // 0.9 | 1 | 1.15 | 1.3
    speechRate: 1,         // 0.7 | 0.85 | 1 | 1.15
    reducedMotion: false,
    uiLang: "en",          // en | hi  (bridge language)
    slowSpeech: false,     // panda reply speed override
    tts: true,             // speak panda replies
    pandaOutfit: null,     // purchased hoodie payload
    pandaTheme: null,      // purchased accent payload
    badges: [],
  };

  const store = {
    user: null,
    settings: Object.assign({}, DEFAULTS),

    load() {
      try {
        const s = JSON.parse(localStorage.getItem("panda_settings") || "{}");
        this.settings = Object.assign({}, DEFAULTS, s);
      } catch (e) { this.settings = Object.assign({}, DEFAULTS); }
      this.applySettings();
    },

    saveSettings() {
      localStorage.setItem("panda_settings", JSON.stringify(this.settings));
      this.applySettings();
    },

    applySettings() {
      const s = this.settings;
      document.documentElement.dataset.theme = s.theme;
      document.documentElement.style.setProperty("--font-scale", s.fontScale);
      document.documentElement.dataset.reducedMotion = s.reducedMotion ? "true" : "false";
      if (s.pandaTheme && s.pandaTheme.accent) {
        document.documentElement.style.setProperty("--accent", s.pandaTheme.accent);
        document.documentElement.style.setProperty("--accent-hover", s.pandaTheme.accent);
      } else {
        document.documentElement.style.removeProperty("--accent");
        document.documentElement.style.removeProperty("--accent-hover");
      }
    },

    token() { return localStorage.getItem("panda_token"); },
    setSession(token, user) {
      localStorage.setItem("panda_token", token);
      this.user = user;
    },
    logout() {
      localStorage.removeItem("panda_token");
      this.user = null;
    },
    isAuthed() { return !!this.token(); },

    /* i18n bridge: English UI ships fully; Hindi strings for key labels. */
    t(key) {
      const hi = this.settings.uiLang === "hi";
      const dict = hi ? HINDI : EN;
      return dict[key] || EN[key] || key;
    },
  };

  const EN = {
    home: "Home", learn: "Learn", practice: "Practice", panda: "Panda AI",
    global: "Global", wallet: "Wallet", profile: "Profile",
    greetingMorning: "Good morning", greetingAfternoon: "Good afternoon",
    greetingEvening: "Good evening", talkToPanda: "Talk to Panda",
    continueLesson: "Continue lesson", dailyGoal: "Daily goal", streak: "Day streak",
  };
  const HINDI = {
    home: "होम", learn: "सीखें", practice: "अभ्यास", panda: "पांडा एआई",
    global: "वैश्विक", wallet: "वॉलेट", profile: "प्रोफ़ाइल",
    greetingMorning: "सुप्रभात", greetingAfternoon: "नमस्कार", greetingEvening: "शुभ संध्या",
    talkToPanda: "पांडा से बात करें", continueLesson: "पाठ जारी रखें",
    dailyGoal: "दैनिक लक्ष्य", streak: "दिन की श्रृंखला",
  };

  window.store = store;
})();
