export function initGallery() {
  const gallery = document.querySelector('[data-gallery]');
  if (!gallery) return;

  const main = gallery.querySelector('[data-gallery-main]');
  const counter = gallery.querySelector('[data-gallery-counter]');
  const thumbs = Array.from(gallery.querySelectorAll('[data-gallery-thumb]'));
  const sources = thumbs.map((thumb) => thumb.dataset.full);
  if (!main || !sources.length) return;

  let index = 0;

  function show(next) {
    index = (next + sources.length) % sources.length;
    main.src = sources[index];
    thumbs.forEach((thumb, position) => thumb.classList.toggle('is-active', position === index));
    if (counter) counter.textContent = `${index + 1} / ${sources.length}`;
    if (lightboxImage) lightboxImage.src = sources[index];
  }

  thumbs.forEach((thumb, position) => {
    thumb.addEventListener('click', () => show(position));
  });

  gallery.querySelector('[data-gallery-prev]')?.addEventListener('click', () => show(index - 1));
  gallery.querySelector('[data-gallery-next]')?.addEventListener('click', () => show(index + 1));

  const lightbox = document.querySelector('[data-lightbox]');
  const lightboxImage = lightbox?.querySelector('img');

  gallery.querySelector('[data-gallery-expand]')?.addEventListener('click', () => {
    if (!lightbox || !lightboxImage) return;
    lightboxImage.src = sources[index];
    lightbox.classList.add('is-open');
    document.body.style.overflow = 'hidden';
  });

  lightbox?.querySelector('[data-lightbox-close]')?.addEventListener('click', closeLightbox);
  lightbox?.querySelector('[data-lightbox-prev]')?.addEventListener('click', () => show(index - 1));
  lightbox?.querySelector('[data-lightbox-next]')?.addEventListener('click', () => show(index + 1));

  lightbox?.addEventListener('click', (event) => {
    if (event.target === lightbox) closeLightbox();
  });

  document.addEventListener('keydown', (event) => {
    if (lightbox?.classList.contains('is-open')) {
      if (event.key === 'Escape') closeLightbox();
      if (event.key === 'ArrowLeft') show(index - 1);
      if (event.key === 'ArrowRight') show(index + 1);
    }
  });

  function closeLightbox() {
    lightbox?.classList.remove('is-open');
    document.body.style.overflow = '';
  }

  show(0);
}
