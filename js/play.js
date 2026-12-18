(function () {
  var KEY = "si.play";
  var state = {};
  try { state = JSON.parse(localStorage.getItem(KEY) || "{}"); } catch (e) { state = {}; }
  document.querySelectorAll("input[data-step]").forEach(function (box) {
    var id = box.getAttribute("data-step");
    if (state[id]) box.checked = true;
    box.addEventListener("change", function () {
      state[id] = box.checked;
      try { localStorage.setItem(KEY, JSON.stringify(state)); } catch (e) { /* ignore */ }
    });
  });
})();
