import { boot } from './core/app.js';
import { initGalleryEditor } from './dashboard/gallery-editor.js';
import { initNavGroups, initReadonlyGuards, initSidebar } from './dashboard/sidebar.js';
import { initTables } from './dashboard/tables.js';

boot([initSidebar, initNavGroups, initReadonlyGuards, initTables, initGalleryEditor]);
