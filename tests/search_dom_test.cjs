// Execute the generated search script without third-party DOM dependencies.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const {source, scenario} = JSON.parse(fs.readFileSync(0, 'utf8'));
const unhandled = [];
process.on('unhandledRejection', error => unhandled.push(String(error)));
const flush = () => new Promise(resolve => setImmediate(resolve));

class Element {
  constructor(tagName) {
    this.tagName = tagName;
    this.children = [];
    this.listeners = {};
    this.value = '';
    this.text = '';
  }
  set innerHTML(value) {
    throw new Error('Search must not write innerHTML: ' + value);
  }
  set textContent(value) {
    this.text = String(value);
    this.children = [];
  }
  get textContent() {
    return this.text + this.children.map(child => child.textContent).join('');
  }
  get firstChild() {
    return this.children[0] || null;
  }
  appendChild(child) {
    this.children.push(child);
    return child;
  }
  replaceChildren(...children) {
    this.text = '';
    this.children = children;
  }
  addEventListener(name, callback) {
    this.listeners[name] = callback;
  }
}

function environment(payload, options = {}) {
  const box = new Element('input');
  const out = new Element('div');
  const created = [];
  const fetched = [];
  const context = {
    URL,
    SITE_ROOT: options.root === undefined ? '../../' : options.root,
    window: {
      SEARCH_EMPTY: options.empty || 'Nothing found.',
      SEARCH_LOADING: options.loading || 'Loading search...',
      SEARCH_ERROR: options.error || 'Search is unavailable. Try again.',
      SEARCH_RETRY: options.retry || 'Retry search',
    },
    document: {
      baseURI: options.base || 'https://docs.example.invalid/project/docs/ru/topic.html',
      getElementById: id => id === 'search-box' ? box : (options.noOutput ? null : out),
      createElement: tag => {
        created.push(tag);
        return new Element(tag);
      },
    },
    fetch: async url => {
      fetched.push(url);
      return options.fetch ? options.fetch(fetched.length) : {ok: true, json: async () => payload};
    },
  };
  vm.runInNewContext(source, context, {filename: 'search.js', timeout: 1000});
  return {
    box, out, created, fetched,
    query: async value => {
      box.value = value;
      box.listeners.input();
      await flush();
      return out.children;
    },
  };
}

const page = (overrides = {}) => ({
  title: 'Attack guide', text: 'attack searchable text', url: 'docs/guide.html', ...overrides,
});

async function main() {
  if (scenario === 'malicious_fields') {
    const title = 'Attack <img src=x onerror="globalThis.injected=true">';
    const text = 'attack <svg onload="globalThis.injected=true"></svg> & text';
    const env = environment([page({title, text})]);
    const [link] = await env.query('attack');
    assert.equal(link.text, title);
    assert.equal(link.children[0].textContent, text);
    assert.equal(link.href, 'https://docs.example.invalid/project/docs/guide.html');
    assert.deepEqual(env.created, ['span', 'a', 'span']);
    assert.deepEqual(env.fetched, ['https://docs.example.invalid/project/search-index.json']);
    await env.query('a');
    assert.equal(env.out.children.length, 0);
  } else if (scenario === 'unsafe_urls') {
    const invalid = [
      'javascript:globalThis.injected=true',
      'data:text/html,<script>globalThis.injected=true</script>',
      '//evil.example.invalid/attack.html', 'https://evil.example.invalid/attack.html',
      '../outside.html', '/project-escape/attack.html',
      'docs/%2e%2e/%2e%2e/outside.html', 'docs/file.json',
      'docs/%2e%2e%2f%2e%2e%2foutside.html', 'docs/%2e%2e%5coutside.html',
      'https://user:password@docs.example.invalid/project/docs/attack.html',
      'http://[invalid',
    ];
    const env = environment([
      ...invalid.map(url => page({url})),
      page({url: 'docs/quote" onmouseover="attack.html'}),
    ]);
    const links = await env.query('attack');
    assert.equal(links.length, 1);
    assert.equal(links[0].href, 'https://docs.example.invalid/project/docs/quote%22%20onmouseover=%22attack.html');
    assert.deepEqual(env.created, ['span', 'a', 'span']);
  } else if (scenario === 'empty_and_invalid_data') {
    const message = '<img src=x onerror="globalThis.injected=true">No matches';
    for (const payload of [[], [null, {}, page({title: 1}), page({text: []}), page({url: {}})]]) {
      const env = environment(payload, {empty: message});
      const children = await env.query('attack');
      assert.equal(children.length, 1);
      assert.equal(children[0].tagName, 'span');
      assert.equal(children[0].textContent, message);
      assert.deepEqual(env.created, ['span', 'span']);
    }
  } else if (scenario === 'ranking_limit_and_navigation') {
    const env = environment([
      page({title: 'Other guide'}),
      ...Array.from({length: 12}, (_, i) => page({title: `Attack ${i}`, url: `docs/page-${i}.html`})),
    ]);
    const links = await env.query('attack');
    assert.equal(links.length, 10);
    assert.equal(links[0].text, 'Attack 0');
    assert.equal(links[0].href, 'https://docs.example.invalid/project/docs/page-0.html');
    assert.equal(links[9].text, 'Attack 9');
    assert.ok(links.every(link => link.className === 'hit' && link.children[0].className === 'snippet'));
    const root = environment([page()], {root: '', base: 'https://docs.example.invalid/project/index.html'});
    assert.equal((await root.query('attack'))[0].href, 'https://docs.example.invalid/project/docs/guide.html');
  } else if (scenario === 'missing_output') {
    const env = environment([page()], {noOutput: true});
    assert.deepEqual(env.box.listeners, {});
    assert.deepEqual(env.created, []);
  } else if (['rejected_fetch', 'http_error', 'malformed_json', 'malformed_index'].includes(scenario)) {
    let jsonCalls = 0;
    const message = '<img src=x onerror="globalThis.injected=true">Search unavailable';
    const retry = '<svg onload="globalThis.injected=true">Retry';
    const failures = scenario === 'http_error' ? [404, 503] :
      (scenario === 'malformed_index' ? [null, {}] : [null]);
    for (const failure of failures) {
      const env = environment(null, {
        error: message, retry,
        fetch: attempt => {
          if (attempt > 1) return {ok: true, json: async () => [page()]};
          if (scenario === 'rejected_fetch') return Promise.reject(new Error('<script>secret diagnostic</script>'));
          if (scenario === 'http_error') return {
            ok: false, status: failure, json: async () => { jsonCalls++; return [page()]; },
          };
          if (scenario === 'malformed_json') return {
            ok: true, json: async () => { throw new SyntaxError('<script>invalid JSON</script>'); },
          };
          return {ok: true, json: async () => failure};
        },
      });
      await env.query('attack');
      assert.equal(env.fetched.length, 1);
      assert.equal(env.out.children.length, 2);
      assert.equal(env.out.children[0].textContent, message);
      const button = env.out.children[1];
      assert.equal(button.tagName, 'button');
      assert.equal(button.type, 'button');
      assert.equal(button.textContent, retry);
      assert.ok(!env.out.textContent.includes('secret diagnostic'));
      assert.ok(env.created.every(tag => ['a', 'span', 'button'].includes(tag)));
      await env.query('different query');
      assert.equal(env.fetched.length, 1, 'Typing after failure must not create an automatic retry loop');
      env.box.value = 'attack';
      button.listeners.click();
      button.listeners.click();
      assert.equal(env.out.children[0].textContent, 'Loading search...');
      await flush();
      assert.equal(env.fetched.length, 2);
      assert.equal(env.out.children[0].tagName, 'a');
      assert.equal(env.out.children[0].text, 'Attack guide');
      assert.equal(env.out.children.length, 1);
    }
    assert.equal(jsonCalls, 0, 'HTTP errors must not be interpreted as a successful index');
  } else if (scenario === 'shared_pending_request') {
    let finish;
    const pending = new Promise(resolve => { finish = resolve; });
    const env = environment(null, {fetch: () => pending});
    env.box.listeners.focus();
    env.box.value = 'attack';
    env.box.listeners.input();
    env.box.value = 'latest';
    env.box.listeners.input();
    env.box.listeners.focus();
    assert.equal(env.out.children[0].textContent, 'Loading search...');
    await flush();
    assert.equal(env.fetched.length, 1);
    finish({ok: true, json: async () => [page({title: 'Latest guide', text: 'latest text'})]});
    await flush();
    assert.equal(env.out.children[0].text, 'Latest guide');
    let reject;
    const failing = environment(null, {fetch: () => new Promise((resolve, fail) => { reject = fail; })});
    failing.box.value = 'attack';
    failing.box.listeners.input();
    await flush();
    await failing.query('');
    reject(new Error('offline'));
    await flush();
    assert.equal(failing.out.children.length, 0, 'Late errors must not repopulate a cleared query');
    await failing.query('attack');
    assert.equal(failing.out.children[1].tagName, 'button');
    assert.equal(failing.fetched.length, 1);
  } else {
    throw new Error('Unknown scenario: ' + scenario);
  }
  await flush();
  assert.deepEqual(unhandled, [], 'No unhandled promise rejections');
  console.log('PASS ' + scenario);
}
main().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
