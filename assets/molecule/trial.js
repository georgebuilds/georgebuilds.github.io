// Adapted from Livewire Molecule's MIT-licensed Camavel example.
const loadButton = document.querySelector('#load-aspirin');
const container = document.querySelector('#aspirin-model');
const styleControl = document.querySelector('#aspirin-style');
const status = document.querySelector('#aspirin-status');
const styles = {
  'ball-and-stick': { stick: {}, sphere: { scale: 0.3 } },
  stick: { stick: {} },
  sphere: { sphere: {} },
};
let viewer;
loadButton.hidden = false;

function message(key) {
  status.dataset.i18n = key;
  status.textContent = window.i18n.t(key);
}

function fail() {
  viewer?.destroy();
  viewer = undefined;
  container.hidden = true;
  styleControl.parentElement.hidden = true;
  loadButton.hidden = false;
  loadButton.removeAttribute('aria-disabled');
  message('trial.failure');
}

function renderStyle() {
  try {
    viewer.setStyle({}, styles[styleControl.value]);
    viewer.render();
  } catch {
    fail();
  }
}

loadButton.addEventListener('click', async () => {
  if (loadButton.hasAttribute('aria-disabled')) return;
  loadButton.setAttribute('aria-disabled', 'true');
  message('trial.loading');
  try {
    const [{ createViewer }, response] = await Promise.all([
      import('./3Dmol-3.0.0.min.js'),
      fetch(new URL('./aspirin.sdf', import.meta.url)),
    ]);
    if (!response.ok) throw new Error('Model unavailable');
    const sdf = await response.text();
    container.hidden = false;
    viewer = createViewer(container, { backgroundColor: '#0a0f24' });
    viewer.addModel(sdf, 'sdf', { keepH: true });
    viewer.zoomTo();
    viewer.getRenderer().getContext().canvas.addEventListener('webglcontextlost', fail, { once: true });
    viewer.setStyle({}, styles[styleControl.value]);
    viewer.render();
    const moveFocus = document.activeElement === loadButton;
    loadButton.hidden = true;
    styleControl.parentElement.hidden = false;
    if (moveFocus) styleControl.focus();
    message('trial.ready');
  } catch {
    fail();
  }
});

styleControl.addEventListener('change', renderStyle);
