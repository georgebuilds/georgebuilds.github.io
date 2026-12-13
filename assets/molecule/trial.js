// Adapted from Livewire Molecule’s MIT-licensed Camavel example.
const model = document.getElementById('aspirin-model');
const modelStyle = document.getElementById('aspirin-style');
const styleControl = document.getElementById('aspirin-style-control');
const posterLink = document.querySelector('.specimen-activate');
const viewerStatus = document.getElementById('aspirin-status');
const moleculeStyles = {
  'ball-and-stick': { stick: {}, sphere: { scale: 0.3 } },
  stick: { stick: {} },
  sphere: { sphere: {} },
};
const viewerMessages = {
  idle: ['', ''],
  loading: ['Loading the molecule…', 'Cargando la molécula…'],
  ready: ['Drag or use the arrow keys to rotate.', 'Arrastra o usa las flechas para girar.'],
  failed: ['3D could not load here. Open the full viewer above.', 'No se pudo cargar el modelo 3D. Abre el visor completo arriba.'],
};
let viewer;
let viewerState = 'idle';
const modelSize = new ResizeObserver(() => viewer?.resize());

function showViewerStatus(state) {
  viewerState = state;
  viewerStatus.textContent = viewerMessages[state][document.documentElement.lang === 'es' ? 1 : 0];
}

function restorePoster() {
  const moveFocus = document.activeElement === model || styleControl.contains(document.activeElement);
  modelSize.disconnect();
  const failedViewer = viewer;
  viewer = undefined;
  model.hidden = true;
  styleControl.hidden = true;
  posterLink.hidden = false;
  showViewerStatus('failed');
  if (moveFocus) posterLink.focus();
  try { failedViewer?.destroy(); } catch { /* A lost context can prevent disposal. */ }
}

function updateMoleculeStyle() {
  viewer.setStyle({}, moleculeStyles[modelStyle.value]);
  viewer.render();
}

async function activateMolecule(event) {
  if (viewerState === 'failed' || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
  event.preventDefault();
  if (viewerState === 'ready') {
    model.focus();
    return;
  }
  if (viewerState === 'loading') return;
  showViewerStatus('loading');
  try {
    const probe = document.createElement('canvas');
    const context = probe.getContext('webgl2') || probe.getContext('webgl');
    if (!context) {
      restorePoster();
      return;
    }
    context.getExtension('WEBGL_lose_context')?.loseContext();
    const { createViewer } = await import('./3Dmol-3.0.0.min.js');
    const response = await fetch(new URL('./aspirin.sdf', import.meta.url));
    if (!response.ok) throw new Error('Aspirin model unavailable');
    const sdf = await response.text();
    model.hidden = false;
    viewer = createViewer(model, { backgroundColor: '#0a0f24' });
    viewer.addModel(sdf, 'sdf', { keepH: true });
    viewer.zoomTo();
    updateMoleculeStyle();
    viewer.getRenderer().getContext().canvas.addEventListener('webglcontextlost', restorePoster, { once: true });
    posterLink.hidden = true;
    styleControl.hidden = false;
    showViewerStatus('ready');
    modelSize.observe(model);
    model.focus();
  } catch {
    restorePoster();
  }
}

document.querySelectorAll('[data-try-aspirin]').forEach(link => link.addEventListener('click', activateMolecule));
modelStyle.addEventListener('change', () => {
  try { updateMoleculeStyle(); } catch { restorePoster(); }
});
model.addEventListener('keydown', event => {
  if (!viewer || !['ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight'].includes(event.key)) return;
  event.preventDefault();
  const angle = event.key === 'ArrowUp' || event.key === 'ArrowLeft' ? -15 : 15;
  const axis = event.key === 'ArrowUp' || event.key === 'ArrowDown' ? 'x' : 'y';
  viewer.rotate(angle, axis);
});

function translateViewer() {
  model.setAttribute('aria-label', document.documentElement.lang === 'es'
    ? 'Molécula interactiva de aspirina' : 'Interactive aspirin molecule');
  showViewerStatus(viewerState);
}
document.addEventListener('languagechange', translateViewer);
translateViewer();
