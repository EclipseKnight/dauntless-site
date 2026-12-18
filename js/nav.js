(function () {
  var nav = document.querySelector('.site-nav');
  var toggle = document.querySelector('.nav-toggle');
  if (nav && toggle) {
    toggle.addEventListener('click', function () {
      var open = nav.classList.toggle('open');
      toggle.setAttribute('aria-expanded', String(open));
    });
  }

  var pill = document.getElementById('navStatus');
  if (!pill) return;
  var label = pill.querySelector('.label');
  var API = 'https://dauntless.eclipseforge.xyz/launcher/v1/status';
  function paint(state, text) {
    pill.dataset.state = state;
    if (label) label.textContent = text;
  }
  try {
    var cached = JSON.parse(sessionStorage.getItem('si.status') || 'null');
    if (cached) paint(cached.state, cached.label);
  } catch (e) { /* ignore */ }
  function refresh() {
    fetch(API, { headers: { accept: 'application/json' } })
      .then(function (r) { if (!r.ok) throw new Error('http ' + r.status); return r.json(); })
      .then(function (j) {
        var v = j && j.online ? { state: 'online', label: 'online' } : { state: 'offline', label: 'offline' };
        sessionStorage.setItem('si.status', JSON.stringify(v));
        paint(v.state, v.label);
      })
      .catch(function () { paint('offline', 'offline'); });
  }
  refresh();
  setInterval(function () { if (!document.hidden) refresh(); }, 60000);
})();
