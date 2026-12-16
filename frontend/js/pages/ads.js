/* Advertising & partnerships — honest status page (no fabricated metrics). */
(function () {
  const pages = (window.PandaPages = window.PandaPages || {});

  pages.ads = {
    async render(container, params, addCleanup) {
      container.innerHTML = `
        <h1 class="page-title">📢 Lingora Ads & partnerships</h1>
        <div class="engine-banner" style="background:var(--warn-soft);color:var(--warn)">
          <span>🚧</span>
          <div><strong>Status: planned — not yet configured</strong>
            <div>No advertiser campaigns exist in this build, so no ads are shown
              anywhere in the app. We will never display fake ads or fake metrics.</div></div>
        </div>

        <div class="grid grid-2 mt3">
          <div class="card">
            <p class="card-title">What is designed</p>
            <ul class="small" style="padding-left:18px;line-height:1.9">
              <li>Advertiser registration & verification</li>
              <li>Campaign creation: banner, video, native, rewarded formats</li>
              <li>Broad geography/language targeting, budgets, scheduling</li>
              <li>Impression / click / conversion reporting</li>
              <li>Review → approve → pause / resume workflow</li>
              <li>Clearly labelled sponsored content & frequency caps</li>
            </ul>
          </div>
          <div class="card">
            <p class="card-title">What is required to go live</p>
            <ul class="small" style="padding-left:18px;line-height:1.9">
              <li>Ad-serving infrastructure & creative review operations</li>
              <li>Billing/invoicing integration</li>
              <li>Consent & privacy review per launch jurisdiction</li>
              <li>Child/teen safeguards review</li>
            </ul>
            <p class="tiny muted mt2">Advertisers never receive personal learning records
              or voice transcripts. Ads never affect English skill scores, and rewarded ads
              are optional — never required for core learning.</p>
          </div>
        </div>

        <div class="card mt3">
          <p class="card-title">Partnerships (sponsorships, sponsored courses)</p>
          <p class="card-sub">Sponsored lessons or challenges will always carry a visible
            “Sponsored” label. None are configured yet.</p>
          <p class="tiny muted mt2">Interested? Use Help & feedback → Suggest a feature, or
            see the contact details in docs/DEPLOYMENT.md of the source package.</p>
        </div>

        <a class="btn soft mt3" href="#/profile">← Back</a>`;
    },
  };
})();
