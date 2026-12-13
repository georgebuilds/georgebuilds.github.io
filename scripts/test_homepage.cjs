const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const read = file => fs.readFileSync(path.join(__dirname, '..', file), 'utf8');
const home = read('index.html');

test('studio routes point to the published projects and writing', () => {
  assert.deepEqual([...home.matchAll(/<h3>(Anneal|Carlos|Knopher)<\/h3>/g)].map(m => m[1]),
    ['Anneal', 'Carlos', 'Knopher']);
  assert.match(home, /href="https:\/\/georgebuilds.github.io\/camavel\/tutorial\/"/);
  assert.match(home, /href="\/about\/george\/"/);
  const about = read('about/george/index.html');
  assert.match(about, /href="\/writing\/persona-what-i-learned\/"/);
  assert.match(read('writing/persona-what-i-learned/index.html'), /Global Narrate/);
});

test('aspirin has two direct fallback actions and loads its local model on activation', () => {
  assert.equal((home.match(/data-try-aspirin href="https:\/\/georgebuilds.github.io\/livewire-molecule\/#dmol-container"/g) || []).length, 2);
  assert.doesNotMatch(home, /3Dmol-3|aspirin\.sdf/);
  const trial = read('assets/molecule/trial.js');
  assert.match(trial, /async function activateMolecule[\s\S]+await import\('\.\/3Dmol-3.0.0.min.js'\)/);
  assert.match(trial, /webglcontextlost/);
});

test('switching languages updates labels, keyboard button and page URL', () => {
  const label = { textContent: 'Writing', dataset: { es: 'Artículos' } };
  const button = { setAttribute() {}, addEventListener(_, fn) { this.click = fn; } };
  const html = {};
  const location = new URL('https://georgebuilds.github.io/?lang=es');
  const document = {
    documentElement: html, querySelectorAll: s => s === '[data-es]' ? [label] : [],
    querySelector: () => button, getElementById: () => button, dispatchEvent() {},
  };
  let replacement;
  vm.runInNewContext(read('assets/studio.js'), {
    document, location, URL, Event, navigator: { language: 'en' },
    history: { replaceState: (_, title, url) => { replacement = url; } },
    window: { addEventListener() {} },
  });
  assert.equal(html.lang, 'es');
  assert.equal(label.textContent, 'Artículos');
  assert.equal(button.textContent, 'EN');
  button.click();
  assert.equal(label.textContent, 'Writing');
  assert.equal(html.lang, 'en');
  assert.equal(replacement.searchParams.get('lang'), 'en');
});
