export function initGalleryEditor() {
  const hidden = document.querySelector('input[name="delete_images"]');
  if (!hidden) return;

  const boxes = document.querySelectorAll('[data-delete-image]');
  if (!boxes.length) return;

  boxes.forEach((box) => {
    box.addEventListener('change', () => {
      const ids = Array.from(document.querySelectorAll('[data-delete-image]:checked'))
        .map((item) => item.value);
      hidden.value = ids.join(',');

      const thumb = box.closest('.gallery__thumb');
      if (thumb) thumb.style.opacity = box.checked ? '0.35' : '1';
    });
  });
}
