import { api } from '../core/api.js';
import { toast } from '../components/toast.js';

export function initFavorites() {
  document.querySelectorAll('[data-favorite]').forEach((button) => {
    button.addEventListener('click', async (event) => {
      event.preventDefault();
      event.stopPropagation();

      const url = button.dataset.favorite;
      button.disabled = true;

      try {
        const data = await api.post(url, {});
        button.classList.toggle('is-active', data.favorited);
        button.setAttribute('aria-pressed', String(data.favorited));

        const icon = button.querySelector('i');
        if (icon) icon.className = data.favorited ? 'fas fa-heart' : 'far fa-heart';

        updateCounter(data.count);
        toast(
          data.favorited ? 'U shtua te të preferuarat.' : 'U hoq nga të preferuarat.',
          'success'
        );
      } catch (error) {
        if (error.status === 401) {
          toast('Hyni në llogari për të ruajtur prona.', 'error');
          window.setTimeout(() => {
            window.location.href = `/llogaria/login/?next=${encodeURIComponent(location.pathname)}`;
          }, 900);
        } else {
          toast(error.message, 'error');
        }
      } finally {
        button.disabled = false;
      }
    });
  });
}

function updateCounter(count) {
  const badge = document.querySelector('[data-favorites-count]');
  if (!badge) return;
  badge.textContent = count;
  badge.hidden = count === 0;
}
