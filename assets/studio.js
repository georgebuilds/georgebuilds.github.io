const articleFragment = '#article/persona-what-i-learned';
function openBookmarkedArticle() {
  if (location.pathname === '/' && location.hash === articleFragment) {
    location.replace('/writing/persona-what-i-learned/' + location.search);
  }
}
openBookmarkedArticle();
window.addEventListener('hashchange', openBookmarkedArticle);

const translations = Array.from(document.querySelectorAll('[data-es]'),
  element => [element, element.textContent, element.dataset.es]);
const languageButton = document.getElementById('language');
const url = new URL(location.href);
function preferredLanguage() {
  let saved;
  try { saved = localStorage.getItem('lang'); } catch { /* Storage may be disabled. */ }
  return [url.searchParams.get('lang'), saved].find(lang => lang === 'en' || lang === 'es')
    || (navigator.language.startsWith('es') ? 'es' : 'en');
}
function applyLanguage(lang) {
  const spanish = lang === 'es';
  document.documentElement.lang = lang;
  for (const [element, english, translation] of translations) {
    element.textContent = spanish ? translation : english;
  }
  document.querySelector('.nav').setAttribute('aria-label', spanish ? 'Navegación principal' : 'Main navigation');
  languageButton.textContent = spanish ? 'EN' : 'ES';
  languageButton.lang = spanish ? 'en' : 'es';
  languageButton.setAttribute('aria-label', spanish ? 'View in English' : 'Ver en español');
  for (const link of document.querySelectorAll('a[href^="/"], .directory a[href*="/anneal/"]')) {
    const destination = new URL(link.href);
    if (spanish) destination.searchParams.set('lang', 'es');
    else destination.searchParams.delete('lang');
    link.href = destination.origin === location.origin
      ? destination.pathname + destination.search + destination.hash : destination.href;
  }
  document.dispatchEvent(new Event('languagechange'));
}
languageButton.hidden = false;
languageButton.addEventListener('click', () => {
  const lang = document.documentElement.lang === 'en' ? 'es' : 'en';
  try { localStorage.setItem('lang', lang); } catch { /* The URL carries the preference. */ }
  const current = new URL(location.href);
  current.searchParams.set('lang', lang);
  history.replaceState(null, '', current);
  applyLanguage(lang);
});
applyLanguage(preferredLanguage());

window.addEventListener('load', () => {
  if (location.pathname === '/writing/persona-what-i-learned/') {
    window.passerby?.event('article', 'open', 'persona-what-i-learned');
  }
});

const encodedContactEmail = 'Z2VvcmdlQGdlb3JnZWJ1aWxkcy5jb20=';
for (const button of document.querySelectorAll('.contact-email')) {
  let link;
  button.addEventListener('click', () => {
    if (link) {
      link.remove();
      link = null;
      button.setAttribute('aria-expanded', 'false');
      return;
    }

    try {
      const address = atob(encodedContactEmail);
      const mailbox = /^([a-z0-9.!#$%&'*+/=?^_`{|}~-]+)@([a-z0-9-]+(?:\.[a-z0-9-]+)+)$/i.exec(address);
      if (!mailbox || mailbox[0] !== address) throw new Error('Invalid contact configuration');
      link = document.createElement('a');
      link.href = 'mailto:' + encodeURIComponent(mailbox[1]) + '@' + mailbox[2];
      link.textContent = address;
      button.after(link);
      button.setAttribute('aria-expanded', 'true');
    } catch {
      const error = document.createElement('span');
      error.setAttribute('role', 'status');
      button.after(error);
      const showError = () => {
        error.textContent = document.documentElement.lang === 'es'
          ? 'El correo electrónico no está disponible.' : 'Email is unavailable.';
      };
      showError();
      document.addEventListener('languagechange', showError);
      button.hidden = true;
    }
  });
  button.hidden = false;
}
