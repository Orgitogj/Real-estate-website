const TIRANA = [41.3275, 19.8187];

export function initMap() {
  const container = document.querySelector('[data-map]');
  if (!container || typeof window.L === 'undefined') return;

  const dataUrl = container.dataset.map;
  const resultsBox = document.querySelector('[data-map-results]');
  const countBox = document.querySelector('[data-map-count]');

  const map = window.L.map(container, { scrollWheelZoom: true }).setView(TIRANA, 12);

  window.L.tileLayer('https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png', {
    attribution: '&copy; OpenStreetMap &copy; CARTO',
    maxZoom: 19,
  }).addTo(map);

  const layer = window.L.layerGroup().addTo(map);
  let controller = null;

  async function load() {
    controller?.abort();
    controller = new AbortController();

    const url = new URL(dataUrl, window.location.origin);
    new URLSearchParams(window.location.search).forEach((value, key) => {
      if (key !== 'page') url.searchParams.set(key, value);
    });

    const bounds = map.getBounds();
    url.searchParams.set(
      'bbox',
      [
        bounds.getSouth(), bounds.getWest(),
        bounds.getNorth(), bounds.getEast(),
      ].join(',')
    );

    try {
      const response = await fetch(url, { signal: controller.signal });
      const data = await response.json();
      render(data.markers || []);
    } catch (error) {
      if (error.name !== 'AbortError') console.error('[map]', error);
    }
  }

  function render(markers) {
    layer.clearLayers();

    markers.forEach((item) => {
      const marker = window.L.marker([item.lat, item.lng], { icon: pin(item) });
      marker.bindPopup(popup(item), { minWidth: 240 });
      marker.addTo(layer);
    });

    if (countBox) countBox.textContent = markers.length;
    if (resultsBox) {
      resultsBox.innerHTML = markers.length
        ? markers.map(card).join('')
        : '<div class="empty-state"><div class="empty-state__title">Asnjë pronë në këtë zonë</div>'
          + '<p class="empty-state__text">Zhvendosni ose zvogëloni hartën për të parë më shumë prona.</p></div>';
    }
  }

  function pin(item) {
    return window.L.divIcon({
      className: 'map-pin',
      html: `<span style="display:inline-flex;align-items:center;padding:5px 10px;border-radius:999px;
             background:#0A0A0A;color:#D4A72C;font:600 12px/1 'DM Sans',sans-serif;
             border:1px solid #D4A72C;white-space:nowrap;">
             ${escapeHtml(item.currency)}${Math.round(item.price).toLocaleString('de-DE')}</span>`,
      iconSize: null,
    });
  }

  function popup(item) {
    return `
      <a href="${safeUrl(item.url)}" style="display:block;text-decoration:none;color:#111;">
        ${item.image ? `<img src="${safeUrl(item.image)}" alt="" style="width:100%;height:130px;object-fit:cover;border-radius:6px;margin-bottom:8px;">` : ''}
        <strong style="display:block;font-size:14px;margin-bottom:4px;">${escapeHtml(item.title)}</strong>
        <span style="display:block;color:#6B7280;font-size:12px;margin-bottom:6px;">${escapeHtml(item.address || item.city)}</span>
        <span style="font-weight:700;color:#B08A1F;">${escapeHtml(item.currency)}${Math.round(item.price).toLocaleString('de-DE')}</span>
        <span style="color:#6B7280;font-size:12px;"> · ${item.area} m²</span>
      </a>`;
  }

  function card(item) {
    return `
      <a class="property-card property-card--list" href="${safeUrl(item.url)}" style="text-decoration:none">
        <div class="property-card__media" style="width:140px">
          ${item.image
            ? `<img class="property-card__img" src="${safeUrl(item.image)}" alt="">`
            : '<div class="property-card__placeholder"><i class="fas fa-building"></i></div>'}
        </div>
        <div class="property-card__body">
          <span class="property-card__title">${escapeHtml(item.title)}</span>
          <span class="property-card__location"><i class="fas fa-location-dot"></i>${escapeHtml(item.city)}</span>
          <span style="font-weight:700;color:#B08A1F">${escapeHtml(item.currency)}${Math.round(item.price).toLocaleString('de-DE')}</span>
        </div>
      </a>`;
  }

  function escapeHtml(value) {
    const div = document.createElement('div');
    div.textContent = value ?? '';
    return div.innerHTML;
  }

  function escapeAttr(value) {
    return escapeHtml(value).replace(/"/g, '&quot;');
  }

  function safeUrl(value) {
    if (!value) return '';
    try {
      const url = new URL(value, window.location.origin);
      return url.protocol === 'http:' || url.protocol === 'https:' ? escapeAttr(url.href) : '';
    } catch {
      return '';
    }
  }

  map.on('moveend', load);
  load();
}
