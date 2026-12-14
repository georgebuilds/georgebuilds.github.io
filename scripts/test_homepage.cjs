const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const read = file => fs.readFileSync(path.join(__dirname, '..', file), 'utf8');

test('studio routes point to the published projects and writing', () => {
  for (const page of ['index.html', 'es/index.html']) {
    const home = read(page);
    assert.deepEqual([...home.matchAll(/<h3(?:\s[^>]*)?>(Anneal|Carlos|Knopher)<\/h3>/g)].map(m => m[1]),
      ['Anneal', 'Carlos', 'Knopher']);
    assert.match(home, /href="https:\/\/georgebuilds.github.io\/camavel\/tutorial\/"/);
    assert.match(home, /href="\/about\/george\/"/);
    assert.equal((home.match(/data-try-aspirin href="https:\/\/georgebuilds.github.io\/livewire-molecule\/#dmol-container"/g) || []).length, 2);
    assert.doesNotMatch(home, /viewer-[\w-]+\.js|aspirin\.sdf/);
    const entry = home.match(/<script type="module" src="\/(build\/assets\/[\w.-]+\.js)"/)[1];
    assert.match(read(entry), /import\(["']\.\/viewer-[\w-]+\.js["']\)/);
  }
  assert.match(read('es/index.html'), /<html lang="es">[\s\S]*>Software para gente curiosa</);
  assert.match(read('about/george/index.html'), /href="\/writing\/persona-what-i-learned\/"/);
  assert.match(read('writing/persona-what-i-learned/index.html'), /Global Narrate/);
});
