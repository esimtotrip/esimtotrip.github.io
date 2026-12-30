const ru = document.documentElement.lang === 'ru';
const statusText = document.getElementById('status');
let timer;
for (const btn of document.querySelectorAll('[data-cite]')) {
  btn.hidden = false;
  btn.addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(btn.dataset.cite);
      clearTimeout(timer);
      statusText.textContent = ru ? 'Ссылка для цитирования скопирована' : 'Citation copied';
      timer = setTimeout(() => { statusText.textContent = ''; }, 2600);
    } catch {
      window.prompt(ru ? 'Скопируйте ссылку для цитирования' : 'Copy this citation', btn.dataset.cite);
    }
  });
}
