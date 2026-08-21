# ValorEstate — Architecture

A Django real-estate platform with four roles (SuperAdmin, Agency, Agent, User),
database-driven search, and a SuperAdmin read-only access model over agency data.

---

## 1. Project layout

```
valorestate/                 project configuration
├── settings/
│   ├── __init__.py          picks dev/prod from DJANGO_ENV
│   ├── base.py              shared settings, reads secrets via python-decouple
│   ├── dev.py               DEBUG, local static dirs
│   └── prod.py              HSTS, secure cookies, manifest static storage
├── urls.py                  i18n_patterns + error handlers
├── wsgi.py / asgi.py

properties/                  the single Django app
├── models/                  one module per domain
├── views/                   one package per role
├── urls/                    one module per role (namespaced)
├── forms/                   one module per form family
├── services/                business logic
├── templatetags/ui.py       template helpers (registered as builtins)
├── permissions.py           single source of truth for roles + access
├── filters.py               request → validated filter object
├── validators.py            upload validation (images, documents)
├── ratelimit.py             cache-backed throttling for logins + public forms
├── middleware.py            CSP / Permissions-Policy / media headers
├── http.py                  client IP + safe-redirect helpers
├── context_processors.py    navigation/role/favourites context
└── tests/                   test suite

templates/                   all templates (project level)
├── base/                    public / dashboard / auth shells
├── components/              reusable partials
├── public/  account/  agent/  agency/  superadmin/  errors/

static/
├── css/                     modular CSS, linked individually per shell
└── js/                      ES modules + two bundle entrypoints
```

---

## 2. Request flow

```
Request
  → URLconf (namespaced per role)
  → permission decorator        permissions.py
  → controller (view)           views/<role>/<topic>.py
  → service                     services/*.py
  → model / queryset            models/*.py
  → context
  → template                    templates/<role>/*.html
```

Templates never query the database or compute permissions. Controllers never hold
business logic. Services never render.

---

## 3. Models (`properties/models/`)

| Module | Models |
|---|---|
| `accounts.py` | `UserProfile` |
| `agency.py` | `Agency` |
| `agent.py` | `Agent` |
| `property.py` | `Property`, `PropertyImage`, `PropertyQuerySet` |
| `engagement.py` | `ContactMessage`, `Inquiry`, `Favorite`, `VisitRequest`, `Testimonial`, `PropertyValuation` |
| `blog.py` | `PostCategory`, `Post`, `Comment` |
| `careers.py` | `JobApplication` |
| `crm.py` | `Client`, `Meeting`, `Deal` |

`models/__init__.py` re-exports everything, so `from properties.models import Property`
is unchanged and no migration was affected by the split.

### Added in this restructure

| Model | Purpose |
|---|---|
| `Favorite` | DB-backed saved properties (replaces localStorage wishlist). Unique per `(user, property)`. |
| `Inquiry` | Lead from the public site about a property. Auto-derives `agent`/`agency` from the property. |
| `UserProfile` | Phone, city, avatar, newsletter flag for customer accounts. |

### Added fields

| Model | Fields |
|---|---|
| `Property` | `reference` (listing ID `VE-00001`), `currency`, `video_url`, `agency` (FK), DB indexes on `(transaction,type)`, `city`, `price`, `area_m2`, `(available,-created_at)`, `agency` |
| `Agency` | `slug`, `cover`, `city`, `website`, `facebook`, `instagram`, `linkedin` |
| `PropertyValuation` | `agency`, `agent`, `expected_price` |

`Property.agency` is a deliberate denormalisation: `Property.agent` is `SET_NULL`, so
without it, deleting an agent would orphan the property and break agency isolation.
It is populated automatically in `Property.save()` and was backfilled by migration `0024`.

### Migrations

- `0023_…` — additive schema changes only.
- `0024_backfill_slugs_references_agency` — data migration that fills `Agency.slug`,
  `Property.reference` and `Property.agency`, then applies the `UNIQUE` constraint on
  `Agency.slug`. Reverse migration is a safe no-op; no existing row was deleted or reset.

---

## 4. Permissions (`properties/permissions.py`)

Roles are **derived**, never stored as a duplicate field:

```
SUPERADMIN → user.is_superuser
AGENCY     → user.agency         (OneToOne, must be is_active)
AGENT      → user.agent_profile  (OneToOne, must be is_active)
USER       → any other authenticated user
```

Rule functions:

| Function | SuperAdmin | Agency owner | Agent | Customer |
|---|---|---|---|---|
| `can_view_agency` | ✅ any | ✅ own | ✅ own | ❌ |
| `can_export_agency_data` | ✅ any | ✅ own | ✅ own | ❌ |
| `can_modify_agency` | **❌ always** | ✅ own | ❌ | ❌ |
| `can_modify_property` | **❌ always** | ✅ own agency | ✅ own listings | ❌ |

Decorators: `superadmin_required`, `agency_required`, `agent_required`,
`customer_required`, `readonly`.

Anonymous users are redirected to the relevant login page; authenticated users with the
wrong role get **403**, not a redirect, so URL probing leaks nothing.

`AgencyAccess` is the object passed to templates as `access`. Templates ask
`access.can_modify` — they never inspect the role themselves.

---

## 5. SuperAdmin read-only system

### Selecting an agency

Agency selection is **URL-based**, not session-based:

```
/superadmin/agjenci/<pk>/            overview
/superadmin/agjenci/<pk>/prona/      properties
/superadmin/agjenci/<pk>/agjente/    agents
/superadmin/agjenci/<pk>/kerkesat/   leads
…                                    visits, valuations, clients, deals, reports
/superadmin/agjenci/<pk>/eksport/<dataset>/
```

`CompanyAccessService.for_agency_pk(user, pk)` loads the agency and immediately calls
`access.assert_can_view()`. Changing the `pk` in the URL re-runs that check, so ID
tampering cannot bypass authorisation.

### No impersonation

`request.user` is never reassigned. The SuperAdmin stays the SuperAdmin; the selected
agency lives only inside the `CompanyAccessService` instance for that request:

```
Authenticated user : SuperAdmin
Selected agency    : Agency A
Access mode        : READ ONLY
```

### Four independent layers of blocking

1. **`can_modify_agency()` returns `False` for any superuser.** This is the rule, and
   everything else derives from it.
2. **`@readonly` on every SuperAdmin agency view.** Any non-GET/HEAD/OPTIONS method
   raises `PermissionDenied` before the view body runs.
3. **`agency_required` rejects users without their own agency.** A superuser has no
   `user.agency`, so `POST /agjenci-panel/prona/<id>/fshi/` is a 403 regardless of how
   the request is crafted (browser, curl, Postman, modified JS).
4. **`access.assert_can_modify()` inside every agency mutation controller**, so even a
   future refactor that loosens a decorator still hits the rule.

### Frontend state

Blocked actions stay visible but are rendered as
`<span class="icon-btn read-only-action" aria-disabled="true">` — `opacity: .45`,
`cursor: not-allowed`, `pointer-events: none`. The page also shows a
`readonly-banner` and a `readonly-badge` in the header. This is UX only; it is not
relied on for security.

### Exports

Exports are reads, so SuperAdmin **can** export. `ExportService.export()` calls
`access.assert_can_view()` and builds every row from `CompanyAccessService` querysets,
which are already scoped to the selected agency.

### Isolation

Every queryset comes from `CompanyAccessService`:

```python
service.properties()      # Property.objects.for_agency(agency)
service.agents()          # Agent.objects.filter(agency=agency)
service.inquiries()       # Inquiry.objects.filter(agency=agency)
service.clients() / .deals() / .meetings() / .valuations() / .visit_requests()
```

No view filters in Python and no template filters a queryset.

---

## 6. Services (`properties/services/`)

| Service | Responsibility |
|---|---|
| `SearchService` | filters → queryset → ordering → pagination; facets; map markers |
| `PropertyService` | create/update, gallery sync, view counting, similar/featured |
| `AgencyService` | create agency + owner atomically, platform stats, public directory |
| `AgentService` | create/delete agent + user atomically, directory, per-agent stats |
| `LeadService` | create inquiries and visit requests, replies, status changes |
| `FavoriteService` | toggle/add/remove/list, ID set for templates |
| `ValuationService` | create valuation requests, status changes |
| `ReportService` | six report builders (overview, properties, agents, leads, valuations, deals) |
| `ExportService` | CSV exports, permission-checked and agency-scoped |
| `CompanyAccessService` | the read-only agency context and all scoped querysets |
| `NotificationService` | all outbound email, failures logged not raised |

---

## 7. Search

`filters.py` turns untrusted `request.GET` into a typed `PropertyFilters`:

- empty filters are ignored
- invalid values are dropped silently (never a 500)
- inverted ranges are swapped
- `sort` and all choice fields are whitelisted
- `bbox` is parsed and range-checked

`SearchService` then builds the queryset. **All filtering happens in the database** —
no bulk load into Python or JavaScript.

Supported: free text (title, description, address, city, zone, listing ID),
transaction, type, status, city, neighborhood, furnishing, price range, area range,
bedrooms (min), bathrooms (min), features (AND-combined), agency, agent, map bbox.

Sorting: `newest`, `oldest`, `price_asc`, `price_desc`, `area_asc`, `area_desc`, `featured`.

Pagination: `SearchService.paginate()`, 12 per page on the public list.

Map search: `/prona/harta/` renders Leaflet; `/prona/harta/data/` returns JSON markers
for the current viewport, re-fetched on `moveend`.

---

## 8. URLs

| Namespace | Prefix | Login |
|---|---|---|
| *(none)* | `/` | — |
| `superadmin:` | `/superadmin/` | `/superadmin/login/` |
| `agency:` | `/agjenci-panel/` | `/agjenci-panel/login/` |
| `agent:` | `/agjent-panel/` | `/agjent-panel/login/` |
| `account:` | `/llogaria/` | `/llogaria/login/` |

Public names stay unnamespaced because `get_absolute_url()` and every public template
depend on them: `home`, `property_list`, `property_detail`, `property_map`,
`agent_list`, `agent_detail`, `agency_list`, `agency_detail`, `about`, `contact`,
`careers`, `valuation`, `blog`, `blog_detail`, …

`dashboard_url_for(user)` in `permissions.py` drives role-based login redirection.

---

## 9. Templates

- `base/public.html`, `base/dashboard.html`, `base/auth.html` — the three shells.
- Each role has a `_base.html` that fills the dashboard sidebar and user menu.
- `components/` holds every reusable partial: `property_card`, `property_table`,
  `property_form`, `generic_form`, `agent_card`, `agency_card`, `stat_card`,
  `search_form`, `dashboard_filters`, `pagination`, `field`, `messages`,
  `empty_state`, `readonly_banner`.
- `templatetags/ui.py` is registered as a template **builtin**, so `{% property_card %}`,
  `{% field %}`, `{% stat_card %}`, `{% empty_state %}`, `|money`, `|initials`,
  `|status_tone` work without `{% load %}`.

The active sidebar item is driven by a `section` key supplied by each controller.

---

## 10. CSS

The modules are linked individually by two template partials:

- `templates/components/_css_public.html` — base + components + public
- `templates/components/_css_dashboard.html` — base + components + dashboard

They used to be two `.css` files chaining `@import`. Each `@import` is a serial
round trip the preload scanner cannot see, so the whole graph resolved one file
at a time before first paint. Separate `<link>` tags download in parallel.
Order still matters: tokens and reset first, then components, then page styles.

```
base/        variables.css  reset.css  typography.css  layout.css
components/  buttons  forms  cards  badges  tables  navbar  footer  feedback
public/      search  home  property-detail  pages
dashboard/   layout  widgets
```

All colours come from `base/variables.css`. Nothing else defines a colour literal.

### Branding

```css
--primary: #0A0A0A;   --primary-light: #171717;  --secondary: #1F1F1F;
--gold: #D4A72C;      --gold-light: #E5C45A;     --gold-dark: #B08A1F;
--background: #F7F7F5; --surface: #FFFFFF;
--text: #111111;      --text-light: #FFFFFF;
--muted: #6B7280;     --border: #E5E5E5;
```

`--muted-light` is an alias of `--muted`. It used to be `#9CA3AF`, which is
2.5:1 on white and fails WCAG AA for body text; no grey meaningfully lighter
than `--muted` clears AA on both `--surface` and `--surface-alt`, so hierarchy
comes from size and weight instead. `--muted-faint` (`#9CA3AF`) exists for
non-text decoration only.

Breakpoints follow `--bp-sm/md/lg/xl` (600 / 720 / 1024 / 1280). The navbar
(1100, 1440) and property card (860) sit off that ladder deliberately — those
are content breakpoints, set where the component itself runs out of room.

Black: navbar, footer, dashboard sidebar, hero, dark sections, agent boxes.
Gold: primary CTAs, active nav, featured badges, selected filters, stat accents, icons.
White / `#F7F7F5`: cards, forms, tables, page background.

---

## 11. JavaScript

ES modules, two entrypoints:

- `static/js/public.js` → `initSearch`, `initFavorites`, `initGallery`, `initMap`
- `static/js/dashboard.js` → `initSidebar`, `initReadonlyGuards`, `initTables`

```
core/        app.js (boot, navbar, alerts, confirms)  csrf.js  api.js
components/  dropdown.js  modal.js  toast.js
public/      search.js  gallery.js  favorites.js  map.js
dashboard/   sidebar.js  tables.js
```

`core/api.js` centralises CSRF, JSON encoding and error handling. Feature modules
contain only feature behaviour.

---

## 12. Forms

`properties/forms/` — `property.py`, `search.py`, `agency.py`, `agent.py`, `user.py`,
`inquiry.py`, `valuation.py`, `crm.py`, `blog.py`, `career.py`, `testimonial.py`,
plus `widgets.py` for shared widget factories and the multi-file upload field.

Forms validate and normalise. Workflows (creating a user alongside an agency, syncing a
gallery, sending notifications) live in services. CRM forms take an `agency` argument
and scope their own querysets, so a dropdown can never offer another agency's records.

---

## 13. Tests

`properties/tests/` — run with:

```bash
python manage.py test properties.tests
```

| Module | Covers |
|---|---|
| `test_search.py` | filter parsing, invalid input, all filters, AND-features, sorting, bbox, facets, pagination |
| `test_permissions.py` | role resolution, every access rule, `AgencyAccess` |
| `test_readonly.py` | SuperAdmin blocked on every agency mutation URL × POST/PUT/PATCH/DELETE, DB unchanged, workspace rejects unsafe methods, exports allowed, agency owner keeps full access |
| `test_isolation.py` | scoped querysets/stats, no cross-agency leakage in pages or exports, ID tampering |
| `test_engagement.py` | favourites, inquiries, honeypot, visit requests, agent ownership |
| `test_public.py` | all public pages, view counting, map JSON, empty state, malicious filters, auth flows, role redirection |

---

## 14. Translations

Source language is Albanian (`sq`); every user-facing string goes through
`{% trans %}`, `{% blocktrans %}` or `gettext_lazy`.

```
locale/<lang>/LC_MESSAGES/django.po    catalog (861 strings)
locale/<lang>/LC_MESSAGES/django.mo    compiled
```

All six languages are fully translated — `sq`, `en`, `it`, `el`, `fr`, `de` — with
no fuzzy or empty entries. `blocktrans count` plurals carry correct `Plural-Forms`
per language (`n > 1` for French, `n != 1` for the rest).

Language is switched by the navbar form posting to `set_language`
(`properties/views/public/i18n.py`, mounted at `/i18n/setlang/`). It rewrites the
language prefix on the `next` path by plain string manipulation, sets the
`django_language` cookie and redirects. Albanian has no prefix
(`prefix_default_language=False`).

> Django's built-in `django.conf.urls.i18n` is deliberately **not** included. It
> registers a second URL pattern also named `set_language`, which shadowed this view,
> and its `translate_url()` failed to re-resolve an already-prefixed path — so
> switching from `/en/…` to any other language redirected back to `/en/…` and only
> flipped the cookie, which the URL prefix then overrode. `test_i18n.py` guards
> against both the name collision and the switching regression.

> **Note:** GNU gettext (`xgettext`/`msgfmt`) is not installed on this machine, so
> `makemessages`/`compilemessages` cannot run. The catalogs were generated with the
> scripts kept in the session scratchpad. **After installing gettext, re-run
> `makemessages -a` when you add new strings**, otherwise new `{% trans %}` strings
> will silently fall back to Albanian.

---

## 15. SuperAdmin dashboard analytics

`properties/services/analytics.py` is the only place that computes platform metrics.
Everything is aggregated in the database — no Python-side looping over querysets.

| Piece | What it does |
|---|---|
| `Period` | Resolves `?period=today\|7d\|30d\|3m\|6m\|12m\|custom`, exposes `.previous` (equal-length preceding window) and picks the bucket: day ≤45d, week ≤180d, month beyond |
| `AnalyticsService.kpis` | 5 KPIs with total, new-in-period, % change vs the previous window, and a sparkline series |
| `.property_activity` | Added / sold / rented time series |
| `.revenue` | Switchable: value, transactions, sales, rentals |
| `.property_status` / `.property_types` | Donut + horizontal bar distributions |
| `.agency_performance` | Top 8, switchable across 5 metrics |
| `.user_growth` | Clients / agents / agency owners by `date_joined` |
| `.top_locations` | Cities ranked by property count |
| `.recent_activity` | Merged timeline across properties, agencies, deals, inquiries, valuations |
| `.pending_actions` | Only non-zero rows, each with a deep link |

### Rendering

- KPIs, pending actions and the activity feed are **server-rendered** — instant first paint.
- Charts fetch `superadmin:dashboard_data` (JSON) and render with Chart.js, so each panel
  loads independently behind a skeleton. Metric switches re-fetch without a page reload.
- Period changes are plain links (`?period=…`), so the view is bookmarkable and there is
  no duplicated rendering logic between server and client.
- Every chart has an explicit empty state; nothing ever prints `NaN`, `undefined` or a
  bare `0%`.

Both dashboard views are `@superadmin_required @readonly`, so any non-GET returns 403 —
the JSON endpoint is covered by the same guard as the page.

### Demo data

`python manage.py seed_demo` creates a year of reversible sample data (agencies prefixed
`Demo · `, users on `@demo.valorestate.al`) so the analytics can be evaluated.
`python manage.py seed_demo --clear` removes exactly what it created and nothing else.

---

## 16. Security notes

- Backend is the authority; disabled buttons are UX only.
- All mutation endpoints are `@require_POST` or method-guarded.
- Ownership is always re-checked server-side via scoped querysets (`get_object_or_404`
  against `service.properties()`, not `Property.objects`).
- Object ownership on write is set by the server, never taken from POST data.
- Honeypot fields on all public forms, plus IP throttling via `ratelimit.py`
  (`RATELIMIT_LOGIN`, `RATELIMIT_PUBLIC_FORM`). Counters live in `CACHES`, so a
  multi-worker deployment must set `REDIS_URL` or each worker counts separately.
- Uploads go through `validators.py`. Model `save()` does not run field
  validators, so any code path that writes an `ImageField` directly (for example
  `PropertyImage.objects.create`) must call `validate_image_upload` itself.
- Passwords go through `AUTH_PASSWORD_VALIDATORS` via `validate_password()` in
  `RegisterForm`, `AgencyCreateForm` and `PasswordChangeForm`.
- CSV exports run through `SafeWriter`, which prefixes formula triggers so a
  lead name like `=HYPERLINK(...)` cannot execute in Excel.
- Logout is `@require_POST` on all four roles; templates post a CSRF'd form.
- Redirect targets from `next` or `Referer` are validated by
  `http.safe_next` / `http.safe_referer`.
- `X-Forwarded-For` is only trusted when `TRUST_PROXY_HEADERS` is on. Leave it
  off unless a proxy in front of the app overwrites the header.
- Account-scoped data is filtered on foreign keys, never on email: registration
  does not verify email ownership.
- `middleware.SecurityHeadersMiddleware` sends CSP and Permissions-Policy, and
  sandboxes anything served from `MEDIA_URL`.
- `prod.py` enables HSTS, secure cookies and SSL redirect, and refuses to boot
  on the development `SECRET_KEY`.
- Secrets are read through `python-decouple` from `.env`, which is gitignored.
  Copy `.env.example` and fill it in.
