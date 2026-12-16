/* LINGORA AI — API client. All requests are relative (works behind any proxy). */
(function () {
  const BASE = "/api/v1";

  async function request(path, opts = {}) {
    const { method = "GET", body, quiet } = opts;
    const headers = { "Content-Type": "application/json" };
    const token = store.token();
    if (token) headers.Authorization = "Bearer " + token;

    let res;
    try {
      res = await fetch(BASE + path, {
        method, headers,
        body: body !== undefined ? JSON.stringify(body) : undefined,
      });
    } catch (e) {
      const err = new Error("Network error — are you online?");
      err.status = 0;
      throw err;
    }

    let data = null;
    try { data = await res.json(); } catch (e) { /* non-JSON */ }

    if (!res.ok) {
      if (res.status === 401 && token && !quiet) {
        store.logout();
        if (location.hash !== "#/login") location.hash = "#/login";
      }
      const err = new Error(
        typeof (data && data.detail) === "string" ? data.detail
        : data && data.detail && data.detail[0] ? data.detail[0].msg
        : "Request failed (" + res.status + ")");
      err.status = res.status;
      err.data = data;
      throw err;
    }
    return data;
  }

  window.api = {
    get: (p) => request(p),
    post: (p, body) => request(p, { method: "POST", body }),
    put: (p, body) => request(p, { method: "PUT", body }),
    patch: (p, body) => request(p, { method: "PATCH", body }),
    del: (p) => request(p, { method: "DELETE" }),
    request,
  };
})();
