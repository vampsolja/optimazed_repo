// Execute the generated search script without third-party DOM dependencies.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const {source, scenario} = JSON.parse(fs.readFileSync(0, 'utf8'));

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
    window: {SEARCH_EMPTY: options.empty || 'Nothing found.'},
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
      return {json: async () => payload};
    },
  };
  vm.runInNewContext(source, context, {filename: 'search.js', timeout: 1000});
  return {
    box, out, created, fetched,
    query: async value => {
      box.value = value;
      box.listeners.input();
      await new Promise(resolve => setImmediate(resolve));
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
    assert.deepEqual(env.created, ['a', 'span']);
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
    assert.deepEqual(env.created, ['a', 'span']);
  } else if (scenario === 'empty_and_invalid_data') {
    const message = '<img src=x onerror="globalThis.injected=true">No matches';
    for (const payload of [null, {}, [null, {}, page({title: 1}), page({text: []}), page({url: {}})]]) {
      const env = environment(payload, {empty: message});
      const children = await env.query('attack');
      assert.equal(children.length, 1);
      assert.equal(children[0].tagName, 'span');
      assert.equal(children[0].textContent, message);
      assert.deepEqual(env.created, ['span']);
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
  } else {
    throw new Error('Unknown scenario: ' + scenario);
  }
  console.log('PASS ' + scenario);
}
main().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
