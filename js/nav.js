(function () {
  "use strict";

  var header = document.querySelector(".site-nav");
  var button = header && header.querySelector(".nav-toggle");
  var menu = header && header.querySelector("#site-menu");
  if (button && menu) {
    header.classList.add("collapsible");
    button.hidden = false;
    var setOpen = function (open) {
      header.classList.toggle("open", open);
      button.setAttribute("aria-expanded", String(open));
    };
    button.addEventListener("click", function () {
      setOpen(!header.classList.contains("open"));
    });
    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && header.classList.contains("open")) {
        setOpen(false);
        button.focus();
      }
    });
    document.addEventListener("click", function (event) {
      if (header.classList.contains("open") && !header.contains(event.target)) setOpen(false);
    });
    menu.addEventListener("click", function (event) {
      if (header.classList.contains("open") && event.target.closest && event.target.closest("a")) setOpen(false);
    });
  }

  var status = document.querySelector(".nav-status");
  if (status) {
    var toggle = status.querySelector(".nav-status-toggle");
    var panel = document.getElementById("nav-status-panel");
    var label = status.querySelector(".nav-status-label");
    var title = status.querySelector(".nav-status-title");
    var sub = status.querySelector(".nav-status-sub");
    var API = "https://dauntless.eclipseforge.xyz/launcher/v1/status";

    var paint = function (state, text, head, detail) {
      status.dataset.state = state;
      if (label) label.textContent = text;
      if (title && head) title.textContent = head;
      if (sub && detail) sub.textContent = detail;
    };

    if (toggle && panel) {
      toggle.addEventListener("click", function () {
        var open = panel.hidden;
        panel.hidden = !open;
        toggle.setAttribute("aria-expanded", String(open));
      });
      document.addEventListener("click", function (event) {
        if (!panel.hidden && !status.contains(event.target)) {
          panel.hidden = true;
          toggle.setAttribute("aria-expanded", "false");
        }
      });
      document.addEventListener("keydown", function (event) {
        if (event.key === "Escape" && !panel.hidden) {
          panel.hidden = true;
          toggle.setAttribute("aria-expanded", "false");
          toggle.focus();
        }
      });
    }

    try {
      var cached = JSON.parse(sessionStorage.getItem("si.status.v2") || "null");
      if (cached) paint(cached.state, cached.label, cached.head, cached.detail);
    } catch (e) { /* ignore */ }

    var plural = function (n, one, many) { return n + " " + (n === 1 ? one : many); };
    var describe = function (j) {
      var w = j && j.worlds;
      var players = (j && typeof j.players === "number") ? plural(j.players, "player", "players") + " in game" : "";
      if (!j || !j.online) {
        return { state: "offline", label: "Offline", head: "Server offline", detail: "The status endpoint answered, but the server reports offline." };
      }
      var worlds = "world check unavailable";
      if (w && w.known !== false) {
        worlds = (w.ready || 0) + "/2 worlds ready: Ramsgate " + (w.ramsgate ? "up" : "down") + ", Dojo " + (w.trainingDojo ? "up" : "down") + ".";
      }
      if (w && w.known !== false && (w.ready || 0) < 2) {
        return { state: "degraded", label: "Degraded", head: "Server online, worlds degraded", detail: "Build " + (j.supportedBuildChangelist || "1.14.7") + " · " + players + " · " + worlds };
      }
      return { state: "online", label: "Online", head: "Server online", detail: "Build " + (j.supportedBuildChangelist || "1.14.7") + " · " + players + " · " + worlds };
    };

    var refresh = function () {
      fetch(API, { headers: { accept: "application/json" } })
        .then(function (r) { if (!r.ok) throw new Error("http " + r.status); return r.json(); })
        .then(function (j) {
          var v = describe(j);
          sessionStorage.setItem("si.status.v2", JSON.stringify(v));
          paint(v.state, v.label, v.head, v.detail);
        })
        .catch(function () {
          paint("offline", "Offline", "Server unreachable", "Could not reach dauntless.eclipseforge.xyz from this browser.");
        });
    };
    refresh();
    setInterval(function () { if (!document.hidden) refresh(); }, 60000);
  }

  document.querySelectorAll("[data-copy]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var text = btn.getAttribute("data-copy");
      var done = function () {
        var old = btn.textContent;
        btn.textContent = "Copied";
        setTimeout(function () { btn.textContent = old; }, 1500);
      };
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(done).catch(function () {});
      }
    });
  });
})();
