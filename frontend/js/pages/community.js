/* Community — groups, moderated posts, reporting. */
(function () {
  const pages = (window.PandaPages = window.PandaPages || {});

  pages.community = {
    async render(container, params, addCleanup) {
      let groups, posts;
      try {
        [groups, posts] = await Promise.all([
          api.get("/community/groups"), api.get("/community/posts"),
        ]);
      } catch (err) {
        container.innerHTML = ui.empty("⚠️", "Community unavailable", err.message);
        return;
      }
      let activeGroup = null;

      container.innerHTML = `
        <h1 class="page-title">👥 Learning community</h1>
        <p class="muted small">Public groups with moderated discussion. Don't share contact
          details or precise location — report anything uncomfortable.</p>
        <div class="pill-tabs mt2" id="gtabs">
          <button data-g="" class="active">All</button>
          ${groups.groups.map(g => `<button data-g="${g.id}">${ui.esc(g.name)}
            <span class="tiny muted">(${g.posts})</span></button>`).join("")}
        </div>
        <div class="card">
          <div class="field"><label>Share with the group</label>
            <textarea id="post-body" rows="3" maxlength="4000"
              placeholder="Write an update, a question, or a learning tip…"></textarea></div>
          <button class="btn sm" id="post-btn">Post</button>
        </div>
        <div class="mt3" id="feed"></div>`;

      const feed = container.querySelector("#feed");

      function paintFeed() {
        const list = activeGroup
          ? posts.posts.filter(p => p.group_id === activeGroup) : posts.posts;
        if (!list.length) {
          feed.innerHTML = ui.empty("💬", "No posts yet",
            "Be the first to share something kind and useful.");
          return;
        }
        feed.innerHTML = list.map(p => `
          <div class="card" style="margin-bottom:12px">
            <div class="row between">
              <strong class="small">${ui.esc(p.author)}
                ${p.is_demo_author ? `<span class="badge demo">demo</span>` : ""}</strong>
              <span class="tiny muted">${ui.esc(ui.fmtDateTime(p.created_at))}</span>
            </div>
            <p style="margin:8px 0 6px;white-space:pre-wrap">${ui.esc(p.body)}</p>
            <div class="row tiny muted">
              <button class="btn sm soft" data-report="${p.id}">🚩 Report${p.report_count ? ` (${p.report_count})` : ""}</button>
            </div>
          </div>`).join("");
        feed.querySelectorAll("[data-report]").forEach(b =>
          b.addEventListener("click", async () => {
            try {
              const res = await api.post(`/community/posts/${b.dataset.report}/report`);
              ui.toast(res.message, "ok");
            } catch (err) { ui.toast(err.message, "bad"); }
          }));
      }

      container.querySelectorAll("#gtabs button").forEach(b =>
        b.addEventListener("click", () => {
          container.querySelectorAll("#gtabs button").forEach(x => x.classList.remove("active"));
          b.classList.add("active");
          activeGroup = b.dataset.g ? parseInt(b.dataset.g, 10) : null;
          paintFeed();
        }));

      container.querySelector("#post-btn").addEventListener("click", async () => {
        const body = container.querySelector("#post-body").value.trim();
        if (!body) { ui.toast("Write something first", "bad"); return; }
        const gid = activeGroup || (groups.groups[0] && groups.groups[0].id);
        if (!gid) { ui.toast("No groups available", "bad"); return; }
        try {
          await api.post("/community/posts", { group_id: gid, body });
          posts = await api.get("/community/posts");
          container.querySelector("#post-body").value = "";
          paintFeed();
          ui.toast("Posted!", "ok");
        } catch (err) { ui.toast(err.message, "bad"); }
      });

      paintFeed();
    },
  };
})();
