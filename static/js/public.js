import { boot } from './core/app.js';
import { initFavorites } from './public/favorites.js';
import { initGallery } from './public/gallery.js';
import { initMap } from './public/map.js';
import { initSearch } from './public/search.js';

boot([initSearch, initFavorites, initGallery, initMap]);
