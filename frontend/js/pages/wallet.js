/* Panda Wallet — balance, missions, ledger, coin shop, reward rules. */
(function () {
  const pages = (window.PandaPages = window.PandaPages || {});

  pages.wallet = {
    async render(container, params, addCleanup) {
      let wallet, ledger, missions, shop;
      try {
        [wallet, ledger, missions, shop] = await Promise.all([
          api.get("/economy/"), api.get("/economy/ledger?limit=60"),
          api.get("/economy/missions"), api.get("/economy/shop"),
        ]);
      } catch (err) {
        container.innerHTML = ui.empty("⚠️", "Wallet unavailable", err.message);
        return;
      }

      const goal = missions.daily_goal;
      container.innerHTML = `
        <h1 class="page-title">🪙 Panda Wallet</h1>
        <div class="balance-card">
          <div class="tiny" style="opacity:.8">Current balance</div>
          <div class="amount">${wallet.balance} 🪙</div>
          <div class="row mt2 small" style="opacity:.9">
            <span>Earned: ${wallet.earned_total}</span><span>·</span>
            <span>Spent: ${wallet.spent_total}</span>
          </div>
        </div>
        <div class="tip-box tiny mt3">ⓘ ${ui.esc(wallet.disclaimer)}</div>

        <div class="grid grid-2 mt3">
          <div class="card">
            <p class="card-title">🎯 Missions</p>
            <div class="row between mt2">
              <div>
                <strong>Daily goal</strong>
                <div class="tiny muted">${ui.esc(goal.hint)}</div>
                <div class="progress-track mt2" style="width:180px">
                  <div class="progress-fill gold" style="width:${Math.min(100, goal.progress / goal.target * 100)}%"></div>
                </div>
              </div>
              <button class="btn gold sm" id="claim" ${goal.claimed || !goal.progress ? "disabled" : ""}>
                ${goal.claimed ? "Claimed ✓" : `Claim ${goal.reward} 🪙`}</button>
            </div>
            <hr style="border:none;border-top:1px solid var(--line);margin:14px 0">
            <div class="row between">
              <div><strong>🔥 Streak: ${missions.streak.days} days</strong>
                <div class="tiny muted">${missions.streak.next_milestone} days to next
                  ${missions.streak.reward}-🪙 milestone</div></div>
            </div>
          </div>

          <div class="card">
            <p class="card-title">🛒 Coin shop</p>
            <p class="card-sub">Outfits change Panda's look. Themes recolour the app.</p>
            <div class="grid grid-2 mt2" id="shop-grid" style="gap:10px">
              ${shop.items.map(i => `
                <div class="shop-item" style="padding:12px">
                  <div class="row between">
                    <strong class="small">${ui.esc(i.name)}</strong>
                    ${i.payload.hoodie ? `<span class="swatch" style="background:${ui.esc(i.payload.hoodie)}"></span>` : ""}
                    ${i.payload.accent ? `<span class="swatch" style="background:${ui.esc(i.payload.accent)}"></span>` : ""}
                    ${i.payload.badge ? `<span>🏅</span>` : ""}
                    ${i.payload.glasses ? `<span>👓</span>` : ""}
                  </div>
                  <div class="row between mt2">
                    <span class="price small">${i.cost} 🪙</span>
                    <button class="btn sm ${i.owned ? "soft" : ""}" data-id="${i.id}"
                      ${i.owned ? "disabled" : ""}>${i.owned ? "Owned ✓" : "Buy"}</button>
                  </div>
                </div>`).join("")}
            </div>
          </div>
        </div>

        <h2 class="section-title">📜 Transaction ledger</h2>
        <div class="table-wrap">
          <table class="data">
            <thead><tr><th>Date</th><th>Reason</th><th>XP</th><th>Coins</th></tr></thead>
            <tbody>
              ${ledger.transactions.length ? ledger.transactions.map(t => `
                <tr>
                  <td class="muted">${ui.esc(ui.fmtDateTime(t.created_at))}</td>
                  <td>${ui.esc(t.reason.replace(/_/g, " "))}</td>
                  <td>${t.xp ? "+" + t.xp : "—"}</td>
                  <td class="${t.amount >= 0 ? "pos" : "neg"}">${t.amount >= 0 ? "+" : ""}${t.amount}</td>
                </tr>`).join("") : `<tr><td colspan="4" class="muted">No transactions yet —
                  complete a lesson to earn your first coins.</td></tr>`}
            </tbody>
          </table>
        </div>
        <p class="tiny muted mt2">Balance ${wallet.balance} = sum of all ledger entries.
          The ledger is append-only and server-authoritative.</p>

        <h2 class="section-title">⚖️ Reward rules (configurable)</h2>
        <div class="table-wrap">
          <table class="data">
            <thead><tr><th>Action</th><th>Coins</th></tr></thead>
            <tbody>${wallet.rules.map(r => `
              <tr><td>${ui.esc(r.action)}</td><td><strong>${r.coins}</strong></td></tr>`).join("")}
            </tbody>
          </table>
        </div>`;

      const claim = container.querySelector("#claim");
      if (claim) claim.addEventListener("click", async () => {
        claim.disabled = true;
        try {
          const res = await api.post("/economy/claim", { kind: "daily_goal" });
          ui.coinToast(res.claimed, "Daily goal!");
          mascot.broadcast("celebrate");
          setTimeout(() => pages.wallet.render(container, params, addCleanup), 900);
        } catch (err) { ui.toast(err.message, "bad"); claim.disabled = false; }
      });

      container.querySelectorAll(".shop-item button[data-id]").forEach(btn => {
        btn.addEventListener("click", async () => {
          btn.disabled = true;
          try {
            const res = await api.post("/economy/shop/buy", { item_id: btn.dataset.id });
            ui.coinToast(-shop.items.find(i => i.id === btn.dataset.id).cost, "Purchase");
            // Apply payload immediately
            const item = shop.items.find(i => i.id === btn.dataset.id);
            if (item.payload.hoodie || item.payload.glasses) {
              store.settings.pandaOutfit = Object.assign(
                {}, store.settings.pandaOutfit || {}, item.payload);
            }
            if (item.payload.accent) {
              store.settings.pandaTheme = { accent: item.payload.accent };
            }
            if (item.payload.badge) {
              store.settings.badges = Array.from(
                new Set([...(store.settings.badges || []), item.payload.badge]));
            }
            store.saveSettings();
            ui.toast(`${item.name} equipped!`, "ok");
            mascot.broadcast("celebrate");
            setTimeout(() => pages.wallet.render(container, params, addCleanup), 800);
          } catch (err) {
            ui.toast(err.message, "bad");
            btn.disabled = false;
          }
        });
      });
    },
  };
})();
