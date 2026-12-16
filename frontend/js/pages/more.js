/* More — secondary destinations on small screens. */
(function () {
  const pages = (window.PandaPages = window.PandaPages || {});

  pages.more = {
    async render(container, params, addCleanup) {
      const isAdmin = store.user && store.user.role === "admin";
      container.innerHTML = `
        <h1 class="page-title">More</h1>
        <div class="more-list">
          <a href="#/global"><span class="mi">🌍</span> Global — Panda World & rankings</a>
          <a href="#/wallet"><span class="mi">🪙</span> Wallet — coins, missions, shop</a>
          <a href="#/profile"><span class="mi">👤</span> Profile & account</a>
          <a href="#/settings"><span class="mi">⚙️</span> Settings</a>
          <a href="#/community"><span class="mi">👥</span> Community groups</a>
          <a href="#/career"><span class="mi">💼</span> Career academy</a>
          <a href="#/ads"><span class="mi">📢</span> Advertising & partnerships</a>
          <a href="#/support"><span class="mi">🎧</span> Help & feedback</a>
          <a href="#/placement"><span class="mi">📍</span> Placement test</a>
          ${isAdmin ? `<a href="#/admin"><span class="mi">🛠️</span> Admin control centre</a>` : ""}
        </div>
        <p class="tiny muted center mt4">LINGORA AI · Learn Globally. Speak Confidently. Grow Together.</p>`;
    },
  };
})();
