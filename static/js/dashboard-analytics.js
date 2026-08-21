import { initAnalyticsDashboard } from './dashboard/analytics.js';

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', initAnalyticsDashboard);
} else {
  initAnalyticsDashboard();
}
