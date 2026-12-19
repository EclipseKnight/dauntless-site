/* Live status page: GET /launcher/v1/status (online, players, worlds). */
(function () {
  "use strict";

  var API = "https://dauntless.eclipseforge.xyz/launcher/v1/status";
  var byId = function (id) { return document.getElementById(id); };
  var setValue = function (id, text, state) {
    var el = byId(id);
    if (!el) return;
    el.textContent = text;
    el.className = "status-value" + (state ? " is-" + state : "");
  };
  var formatTime = function (iso) {
    var d = new Date(iso);
    if (isNaN(d.getTime())) return iso || "unknown";
    return d.toLocaleString();
  };

  var render = function (j) {
    var worlds = (j && j.worlds) || {};
    var known = worlds.known !== false;
    var online = !!(j && j.online);
    var ready = typeof worlds.ready === "number" ? worlds.ready : 0;
    var degraded = online && known && ready < 2;
    setValue("stState", online ? (degraded ? "Degraded" : "Online") : "Offline",
      online ? (degraded ? "warn" : "ok") : "bad");
    setValue("stPlayers", typeof j.players === "number" ? String(j.players) : "?", "");
    setValue("stRamsgate", known ? (worlds.ramsgate ? "Online" : "Offline") : "Unknown",
      known ? (worlds.ramsgate ? "ok" : "bad") : "");
    setValue("stDojo", known ? (worlds.trainingDojo ? "Online" : "Offline") : "Unknown",
      known ? (worlds.trainingDojo ? "ok" : "bad") : "");
    byId("stHead").textContent = online
      ? (degraded ? "Server online, worlds degraded" : "Server online")
      : "Server offline";
    byId("stText").textContent = online
      ? "The backend is answering; players can sign in and use the worlds that are up."
      : "The backend reports that persistence is unavailable, so sign-in and saving will fail until it recovers.";
    byId("stBuild").textContent = String(j.supportedBuildChangelist || "1.14.7");
    byId("stPlayersMeta").textContent = typeof j.players === "number" ? String(j.players) : "?";
    byId("stWorldsMeta").textContent = known ? (ready + " / 2 ready") : "world check unavailable";
    byId("stObserved").textContent = formatTime(j.observedAt);
    byId("stMeta").textContent = "Last checked " + formatTime(new Date().toISOString()) + ". The page refreshes every 60 seconds.";
  };

  var fail = function (message) {
    setValue("stState", "Unreachable", "bad");
    setValue("stPlayers", "?", "");
    setValue("stRamsgate", "Unknown", "");
    setValue("stDojo", "Unknown", "");
    byId("stHead").textContent = "Could not reach the server";
    byId("stText").textContent = message || "The status endpoint did not answer.";
    byId("stMeta").textContent = "Last attempt " + formatTime(new Date().toISOString()) + ". Retrying every 60 seconds.";
  };

  var refresh = function () {
    var controller = typeof AbortController === "function" ? new AbortController() : null;
    var timer = controller ? setTimeout(function () { controller.abort(); }, 8000) : null;
    fetch(API, { headers: { accept: "application/json" }, cache: "no-store", signal: controller ? controller.signal : undefined })
      .then(function (r) { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); })
      .then(render)
      .catch(function (err) { fail("The status endpoint did not answer" + (err && err.message ? " (" + err.message + ")" : "") + "."); })
      .then(function () { if (timer) clearTimeout(timer); });
  };

  refresh();
  setInterval(function () { if (!document.hidden) refresh(); }, 60000);
})();
