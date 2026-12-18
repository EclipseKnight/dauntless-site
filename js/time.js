(function () {
  document.querySelectorAll('time.cl-when[datetime]').forEach(function (t) {
    var d = new Date(t.getAttribute('datetime'));
    if (isNaN(d.getTime())) return;
    var utc = t.textContent;
    t.title = utc + ' UTC';
    try {
      t.textContent = d.toLocaleString(undefined, { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' });
    } catch (e) { /* keep UTC */ }
  });
})();
