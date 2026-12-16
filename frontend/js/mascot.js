/* LINGORA AI — original animated panda mascot (SVG + CSS state machine).

   States: idle | blink(auto) | listen | think | speak | celebrate | encourage
   | sleep. This is a real CSS/JS animation implementation (not a static image
   pretending to be live) — lip-sync is approximated while audio plays; the UI
   never claims a perfect 3D lip-sync without a rigged 3D asset.
*/
(function () {
  const HOODIE = "#0F4C5C";      // teal default (overridden by outfits)
  const HOODIE_TRIM = "#F2B705"; // golden yellow

  function pandaSVG(opts = {}) {
    const hoodie = (store.settings.pandaOutfit && store.settings.pandaOutfit.hoodie) || HOODIE;
    const glasses = !!(store.settings.pandaOutfit && store.settings.pandaOutfit.glasses);
    const size = opts.size || 190;
    return `
    <div class="panda-wrap" data-state="idle" style="width:${size}px" ${opts.label ? `role="img" aria-label="${opts.label}"` : 'aria-hidden="true"'}>
      <span class="panda-zzz">💤</span>
      <svg class="panda-svg" viewBox="0 0 200 230" width="${size}" height="${size * 230 / 200}">
        <!-- ears -->
        <g class="panda-ear">
          <circle cx="52" cy="44" r="21" fill="#15222B"/>
          <circle cx="148" cy="44" r="21" fill="#15222B"/>
          <circle cx="52" cy="44" r="10" fill="#33454F"/>
          <circle cx="148" cy="44" r="10" fill="#33454F"/>
        </g>
        <!-- body / hoodie -->
        <g class="panda-body">
          <path d="M40 150 Q40 120 100 120 Q160 120 160 150 L164 214 Q164 224 152 224 L48 224 Q36 224 36 214 Z"
                fill="${hoodie}"/>
          <path d="M40 152 Q100 176 160 152 L160 164 Q100 188 40 164 Z" fill="${HOODIE_TRIM}" opacity=".92"/>
          <rect x="86" y="168" width="28" height="34" rx="8" fill="${HOODIE_TRIM}" opacity=".85"/>
          <!-- arms -->
          <path d="M42 152 Q24 170 30 200 Q33 212 45 208 Q52 196 54 178 Z" fill="${hoodie}"/>
          <path d="M158 152 Q176 170 170 200 Q167 212 155 208 Q148 196 146 178 Z" fill="${hoodie}"/>
          <circle cx="34" cy="204" r="11" fill="#15222B"/>
          <circle cx="166" cy="204" r="11" fill="#15222B"/>
          <!-- microphone in right paw -->
          <g transform="rotate(18 176 190)">
            <rect x="170" y="168" width="12" height="34" rx="6" fill="#2B3A44"/>
            <circle cx="176" cy="164" r="12" fill="#55666F"/>
            <circle cx="176" cy="164" r="7" fill="#8A9AA3"/>
          </g>
          <!-- head -->
          <g class="panda-head">
            <ellipse cx="100" cy="78" rx="58" ry="52" fill="#FFFFFF" stroke="#E3E9EC" stroke-width="2"/>
            <!-- eye patches -->
            <ellipse cx="74" cy="76" rx="17" ry="21" fill="#15222B" transform="rotate(-14 74 76)"/>
            <ellipse cx="126" cy="76" rx="17" ry="21" fill="#15222B" transform="rotate(14 126 76)"/>
            <g class="panda-eyes">
              <circle cx="76" cy="78" r="7" fill="#FFF"/>
              <circle cx="124" cy="78" r="7" fill="#FFF"/>
              <circle cx="77" cy="79" r="4.4" fill="#101820"/>
              <circle cx="125" cy="79" r="4.4" fill="#101820"/>
              <circle cx="79" cy="77" r="1.6" fill="#FFF"/>
              <circle cx="127" cy="77" r="1.6" fill="#FFF"/>
            </g>
            ${glasses ? `<g fill="none" stroke="#15222B" stroke-width="3">
              <circle cx="76" cy="78" r="14"/><circle cx="124" cy="78" r="14"/>
              <path d="M90 78 Q100 72 110 78"/></g>` : ""}
            <!-- cheeks -->
            <circle cx="58" cy="98" r="8" fill="#FFC9C2" opacity=".75"/>
            <circle cx="142" cy="98" r="8" fill="#FFC9C2" opacity=".75"/>
            <!-- nose + mouth -->
            <ellipse cx="100" cy="96" rx="8" ry="6" fill="#15222B"/>
            <path class="panda-mouth" d="M92 108 Q100 117 108 108" fill="none"
                  stroke="#15222B" stroke-width="3.6" stroke-linecap="round"/>
            <!-- hoodie hood behind neck -->
            <path d="M52 118 Q100 140 148 118 L148 128 Q100 150 52 128 Z" fill="${hoodie}"/>
            <path d="M52 118 Q100 140 148 118" fill="none" stroke="${HOODIE_TRIM}" stroke-width="4"/>
          </g>
        </g>
      </svg>
    </div>`;
  }

  /* Insert a panda into a container element */
  function mountPanda(container, opts = {}) {
    container.innerHTML = pandaSVG(opts);
    return container.querySelector(".panda-wrap");
  }

  function setState(el, state) {
    if (el) el.dataset.state = state;
  }

  /* Every panda on the page follows the same state (there is one teacher). */
  function broadcast(state) {
    document.querySelectorAll(".panda-wrap").forEach(p => setState(p, state));
  }

  /* While TTS audio plays, show the speak state; then return to idle. */
  function speakWithAnimation(text, rate) {
    const ok = ui.speak(text, rate);
    broadcast("speak");
    const restore = () => broadcast("idle");
    if (ok && "speechSynthesis" in window) {
      const t0 = Date.now();
      const poll = setInterval(() => {
        if (!window.speechSynthesis.speaking) {
          clearInterval(poll);
          restore();
        } else if (Date.now() - t0 > 30000) {
          clearInterval(poll);
          restore();
        }
      }, 350);
    } else {
      setTimeout(restore, Math.min(6000, 1200 + text.length * 45));
    }
    return ok;
  }

  window.mascot = { pandaSVG, mountPanda, setState, broadcast, speakWithAnimation };
})();
