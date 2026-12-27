(function () {
  var box = document.getElementById('search-box');
  var out = document.getElementById('search-results');
  if (!box || !out) return;
  var index = null;
  var loading = false;
  var failed = false;
  var root = new URL(SITE_ROOT || './', document.baseURI);
  function resultURL(value) {
    if (typeof value !== 'string') return null;
    try {
      var target = new URL(value, root);
      if (target.protocol !== root.protocol || target.origin !== root.origin ||
          !target.pathname.startsWith(root.pathname) || !target.pathname.endsWith('.html') ||
          /%2f|%5c/i.test(target.pathname) ||
          target.username || target.password) return null;
      return target.href;
    } catch (error) {
      return null;
    }
  }
  function showStatus(message, retry) {
    out.replaceChildren();
    var status = document.createElement('span');
    status.className = 'status';
    status.textContent = message;
    out.appendChild(status);
    if (retry) {
      var button = document.createElement('button');
      button.type = 'button';
      button.textContent = window.SEARCH_RETRY || 'Retry search';
      button.addEventListener('click', load);
      out.appendChild(button);
    }
  }
  function load() {
    if (index !== null || loading) return;
    loading = true;
    failed = false;
    run();
    Promise.resolve().then(function () {
      return fetch(new URL('search-index.json', root).href);
    }).then(function (response) {
      if (!response.ok) throw new Error('Search index request failed');
      return response.json();
    }).then(function (data) {
      if (!Array.isArray(data)) throw new Error('Invalid search index');
      index = data;
      loading = false;
      run();
    }).catch(function () {
      loading = false;
      failed = true;
      run();
    });
  }
  function run() {
    var query = box.value.trim().toLowerCase();
    out.replaceChildren();
    if (query.length < 2) return;
    if (index === null) {
      if (failed) showStatus(window.SEARCH_ERROR || 'Search is unavailable. Try again.', true);
      else if (loading) showStatus(window.SEARCH_LOADING || 'Loading search...', false);
      else load();
      return;
    }
    var terms = query.split(/\s+/).filter(Boolean);
    var scored = [];
    for (var i = 0; i < index.length; i++) {
      var page = index[i];
      if (!page || typeof page.title !== 'string' || typeof page.text !== 'string') continue;
      var href = resultURL(page.url);
      if (!href) continue;
      var score = 0;
      for (var t = 0; t < terms.length; t++) {
        var term = terms[t];
        if (page.title.toLowerCase().indexOf(term) !== -1) score += 5;
        if (page.text.indexOf(term) !== -1) score += 1;
      }
      if (score > 0) scored.push([score, page, href]);
    }
    scored.sort(function (a, b) { return b[0] - a[0]; });
    scored.slice(0, 10).forEach(function (item) {
      var page = item[1];
      var snippet = '';
      for (var t = 0; t < terms.length && !snippet; t++) {
        var at = page.text.indexOf(terms[t]);
        if (at !== -1) snippet = page.text.slice(Math.max(0, at - 40), at + 90);
      }
      var link = document.createElement('a');
      link.className = 'hit';
      link.href = item[2];
      link.textContent = page.title;
      var detail = document.createElement('span');
      detail.className = 'snippet';
      detail.textContent = snippet;
      link.appendChild(detail);
      out.appendChild(link);
    });
    if (!out.firstChild) {
      var empty = document.createElement('span');
      empty.className = 'status';
      empty.textContent = window.SEARCH_EMPTY || 'Nothing found.';
      out.appendChild(empty);
    }
  }
  box.addEventListener('input', run);
  box.addEventListener('focus', load);
})();
