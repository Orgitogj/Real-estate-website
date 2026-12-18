# ValorEstate

A multi-agency real estate platform built with Django and PostgreSQL. Independent agencies run their own listings, agents, leads and CRM from a private panel; visitors search one shared catalogue with filters and a map; a platform administrator oversees everything, read-only.

![Python](https://img.shields.io/badge/python-3.12%2B-blue)
![Django](https://img.shields.io/badge/django-6.0-0C4B33)
![PostgreSQL](https://img.shields.io/badge/database-PostgreSQL-336791)
![Tests](https://img.shields.io/badge/tests-201%20passing-brightgreen)

## Screenshots

| Home | Property detail |
|---|---|
| ![Home page with search](docs/screenshots/home.png) | ![Property detail with inquiry form](docs/screenshots/property-detail.png) |

| Property valuation request |
|---|
| ![Valuation request form](docs/screenshots/valuation.png) |

## Highlights

- **Roles derived, not stored.** Role is computed from model relations in `properties/permissions.py`. Wrong-role access returns 403, so probing URLs leaks nothing.
- **Read-only SuperAdmin, enforced four times.** The rule function, a `@readonly` decorator, `agency_required` on the agency panel, and an assertion inside each controller. There is no impersonation.
- **Tenant isolation through one service.** Every agency query comes from `CompanyAccessService`. The agency is chosen by URL and the check re-runs on every request, so changing an ID can't reach another agency's data.
- **Database-side search.** `filters.py` turns untrusted query strings into a typed filter (invalid values dropped, sorts whitelisted, viewport bbox for the map), and `SearchService` applies it as one queryset.
- **Role-specific analytics.** Period-aware KPIs with change against the previous period, plus Chart.js charts fed by JSON endpoints, all aggregated in the database.
- **Six languages.** Albanian (source), English, Italian, Greek, French and German, with URL prefixes and `django-modeltranslation` for content fields.
- **Security hardening.** Rate limiting, CSP headers, Pillow-verified uploads, CSV formula-injection protection, honeypot fields and safe redirects.

## Table of Contents

- [Features](#features)
- [Tech Stack](#tech-stack)
- [Getting Started](#getting-started)
- [Configuration](#configuration)
- [User Roles](#user-roles)
- [Core Flows](#core-flows)
- [Architecture](#architecture)
- [Project Structure](#project-structure)
- [Testing](#testing)
- [Translations](#translations)
- [Deployment Notes](#deployment-notes)
- [Known Limitations](#known-limitations)
- [How to Review](#how-to-review)
- [Author](#author)

## Features

**Public site**

- Property catalogue with free-text search (title, description, address, city, zone, listing ID) and filters for sale/rent, type, status, city, neighborhood, furnishing, price, area, bedrooms, bathrooms, features, agency and agent
- Sorting by newest, oldest, price, area or featured, with pagination (12 per page)
- Map search at `/prona/harta/` using Leaflet; markers reload for the visible area
- Property pages with gallery, view counter and similar listings
- Inquiry and visit-request forms (honeypot-protected and rate-limited)
- Property valuation request form
- Agent and agency directories, blog with moderated comments, careers page with document upload, testimonials (moderated), contact, about, privacy and terms pages
- Customer accounts: favorites stored in the database, own inquiries and visit requests, profile and dashboard

**Agent panel** (`/agjent-panel/`)

- Dashboard with analytics
- Create, edit and delete own listings, with a multi-image gallery
- Reply to leads and change their status
- Act on visit requests
- Profile editing

**Agency panel** (`/agjenci-panel/`)

- Everything agents can do, across the whole agency
- Manage agents (add, edit, activate/deactivate, delete); creating an agent also creates the login user
- Mark listings as featured
- Leads, visit requests and valuation requests
- CRM: clients, meetings and deals
- Report hub (overview, properties, agents, leads, valuations, deals) and CSV exports
- Agency account settings

**SuperAdmin console** (`/superadmin/`)

- Platform dashboard with period filters and charts
- Create agencies (which also creates the owner account) and suspend them
- Read-only drill-down into any agency: properties, agents, leads, visits, valuations, clients, deals and reports; CSV export is allowed
- Platform-wide lists of properties, agents, users and leads, plus platform reports
- Site management: contact messages, testimonials, blog comments, job applications, valuations, and blog categories and posts (full create/edit/delete)
- The Django admin is also available at `/admin/`

## Tech Stack

| Layer | Technology |
|---|---|
| Language / framework | Python, Django 6.0 |
| Database | PostgreSQL via `psycopg2-binary` |
| i18n | Django i18n + `django-modeltranslation` |
| Images | Pillow (validates uploads) |
| Config | `python-decouple` |
| Front end | Django templates, hand-written modular CSS, native JavaScript ES modules |
| Maps / charts | Leaflet 1.9.4 and Chart.js 4.4.1 from the unpkg CDN |
| Icons / fonts | Font Awesome 6.5 (cdnjs), Google Fonts |
| Cache | Local memory by default, Redis if `REDIS_URL` is set |
| Email | SMTP, sent on a background thread by default |

## Getting Started

### Prerequisites

- Python 3.12 or newer (Django 6.0 requires it; developed on 3.14)
- A running PostgreSQL server (the engine is hard-coded; SQLite is not supported)

### Installation

```bash
git clone https://github.com/Orgitogj/Real-estate-website.git
cd Real-estate-website

python -m venv venv
venv\Scripts\activate          # Windows
source venv/bin/activate       # macOS / Linux

pip install -r requirements.txt
```

Copy `.env.example` to `.env` (see [Configuration](#configuration)), create an empty PostgreSQL database matching `DB_NAME` (`valorestate_db` by default), then:

```bash
python manage.py migrate
python manage.py createsuperuser     # the platform administrator
python manage.py seed_demo           # optional demo data
python manage.py runserver
```

Open http://127.0.0.1:8000/. Albanian is the default language and has no URL prefix; other languages are prefixed, for example `/en/`.

### First steps

1. Sign in at `/superadmin/login/` as the superuser you created.
2. Optional: `python manage.py seed_demo` creates a year of sample agencies, agents, properties, leads and deals so the analytics have data. Demo agencies are prefixed `Demo · ` and demo users use `@demo.valorestate.al`. Remove it all with `python manage.py seed_demo --clear`. Flags: `--properties N` (default 140) and `--seed N` (default 7).
3. Create an agency at `/superadmin/agjenci/shto/`, then sign in as its owner at `/agjenci-panel/login/` and add agents.
4. Customers register at `/llogaria/regjistrohu/`.

URLs are in Albanian, the source language: `prona` = properties, `agjente` = agents, `agjenci` = agencies, `kerkesat` = requests.

## Configuration

Configuration is read through `python-decouple` from the environment or a git-ignored `.env`. Every variable the code reads:

```ini
# --- Django core ---
SECRET_KEY=replace-me-with-a-long-random-string   # prod refuses to start with a missing/insecure key
DJANGO_ENV=dev                                    # dev (default) | prod
DEBUG=True                                        # dev.py forces True, prod.py forces False
ALLOWED_HOSTS=127.0.0.1,localhost

# --- Database ---
DB_NAME=valorestate_db
DB_USER=postgres
DB_PASSWORD=
DB_HOST=localhost
DB_PORT=5432

# --- Email ---
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_HOST_USER=
EMAIL_HOST_PASSWORD=
DEFAULT_FROM_EMAIL=        # defaults to EMAIL_HOST_USER, else noreply@valorestate.com
CONTACT_EMAIL=             # defaults to EMAIL_HOST_USER, else info@valorestate.com
CAREERS_EMAIL=             # defaults to CONTACT_EMAIL
EMAIL_ASYNC=True           # send notifications on a background thread

# --- Throttling and proxies ---
RATELIMIT_ENABLED=True
TRUST_PROXY_HEADERS=False  # True only behind a proxy that overwrites X-Forwarded-For
REDIS_URL=                 # blank = in-process cache

# --- Production only ---
CSRF_TRUSTED_ORIGINS=      # comma-separated, https:// required
SECURE_SSL_REDIRECT=True
```

Generate a secret key with:

```bash
python -c "from django.core.management.utils import get_random_secret_key as g; print(g())"
```

## User Roles

Roles are derived from the Django `User` in `properties/permissions.py`, not stored in a separate column.

| Role | Determined by | Login |
|---|---|---|
| SuperAdmin | `user.is_superuser` | `/superadmin/login/` |
| Agency owner | user owns an active `Agency` | `/agjenci-panel/login/` |
| Agent | user has an active `Agent` profile | `/agjent-panel/login/` |
| Customer | any other authenticated user | `/llogaria/login/` |

| Action | SuperAdmin | Agency owner | Agent | Customer |
|---|---|---|---|---|
| View agency data | any agency | own | own agency | no |
| Export agency data | any agency | own | own agency | no |
| Modify agency data | **never** | own | no | no |
| Modify a property | **never** | any in own agency | own listings | no |

Anonymous users are redirected to the relevant login page. Authenticated users with the wrong role get a 403. Agencies are created only by a SuperAdmin, and agents only by their agency.

## Core Flows

**Search and filtering.** `filters.py` parses `request.GET` into a `PropertyFilters` object: empty filters are ignored, invalid values dropped rather than raising errors, inverted ranges swapped, and sort and choice fields whitelisted. `SearchService` builds the queryset in the database, paginates, and supplies facets and map markers. The map page fetches JSON markers from `/prona/harta/data/` for the current viewport.

**Listing creation.** An agent or agency owner submits the property form and `PropertyService` creates or updates the listing and syncs the gallery. `Property.save()` generates a unique slug, a reference such as `VE-00001`, and the denormalized `agency` field, which is kept so deleting an agent doesn't orphan a listing or break isolation. Image uploads go through `validators.py` (5 MB limit, JPG/PNG/WEBP/GIF, verified with Pillow).

**Inquiries and visits.** Forms on the property page create an `Inquiry` or `VisitRequest` via `LeadService`, with agent and agency derived from the property. They carry a honeypot field and are IP-rate-limited. `NotificationService` emails the parties and logs failures instead of raising. Agents and agencies reply and move leads through new, contacted, qualified, closed and archived.

**Authentication.** Four separate login views, each rate-limited (10 attempts per 5 minutes). After login, `dashboard_url_for(user)` redirects to the role's dashboard. Logout is POST-only. Customer registration runs Django's password validators.

**Read-only SuperAdmin.** The SuperAdmin opens `/superadmin/agjenci/<pk>/...`. `CompanyAccessService.for_agency_pk` loads the agency and asserts view access, and all querysets come from that service. Any non-GET request to those views raises 403 through `@readonly`, and the agency panel rejects users with no agency.

**Analytics.** `AnalyticsService` (platform), `AgencyAnalytics`, `AgentAnalytics` and `AccountAnalytics` aggregate in the database. A `Period` object resolves `?period=today|7d|30d|3m|6m|12m|custom`, compares with the previous equal-length window and picks the bucket size. KPIs render on the server; charts load from `*/dashboard-data/` JSON endpoints.

**Exports.** `ExportService` produces permission-checked, agency-scoped CSVs, and `SafeWriter` neutralizes spreadsheet formula triggers.

## Architecture

Request flow: URLconf (namespaced per role) → permission decorator → view → service → model → template. Views hold no business logic, and templates don't query the database.

| Layer | Responsibility | Location |
|---|---|---|
| Model | State and domain rules | `properties/models/` |
| Service | Business logic, transactions, scoped querysets, email | `properties/services/` |
| View | Request handling, one package per role | `properties/views/`, `properties/urls/` |
| Template | Presentation | `templates/`, `properties/templatetags/ui.py` |

- **Permissions** live in `properties/permissions.py`, the single source of truth for roles and access rules.
- **Middleware** (`properties/middleware.py`) adds CSP, Permissions-Policy and sandboxing headers for media.
- **Routing** uses `i18n_patterns`, with namespaces `superadmin`, `agency`, `agent` and `account` plus the unnamespaced public routes.
- **Templates** use three shells (public, dashboard, auth) and reusable components registered as template builtins, so `{% property_card %}` and `{% field %}` work without `{% load %}`.

See [ARCHITECTURE.md](ARCHITECTURE.md) for a longer write-up. Its test table is out of date.

## Project Structure

```
valorestate/                 Django project
  settings/{base,dev,prod}.py  chosen by DJANGO_ENV
  urls.py                    i18n_patterns + error handlers
properties/                  the single Django app
  models/                    accounts, agency, agent, property, engagement, blog, careers, crm
  views/                     public, account, agent, agency, superadmin
  urls/                      one module per role (namespaced)
  forms/                     one module per form family
  services/                  search, properties, leads, analytics*, reports, exports, notifications, ...
  permissions.py             roles and access rules
  filters.py                 query string -> typed filters
  validators.py              upload validation
  ratelimit.py  middleware.py  http.py  context_processors.py
  templatetags/ui.py         template components
  management/commands/seed_demo.py
  migrations/                25 migrations
  tests/                     10 test modules
templates/                   base shells, components, per-role pages, errors (118 files)
static/                      css/ (base, components, public, dashboard) and js/ (core, components, public, dashboard)
locale/                      sq, en, it, el, fr, de catalogs
docs/screenshots/            README images
manage.py
```

## Testing

```bash
python manage.py test properties.tests
```

**201 tests** across ten modules: role analytics (53), analytics (38), security (22), search (19), i18n (15), engagement (13), read-only enforcement (13), public pages (10), tenant isolation (9) and permissions (9).

The settings use PostgreSQL, so the command needs a reachable database where Django may create a test database. I ran the suite against in-memory SQLite through a temporary settings override that isn't in the repo, and all 201 passed. I haven't run it against PostgreSQL in this environment. A run took about two minutes.

## Translations

Albanian (`sq`) is the source language. Every user-facing string goes through `{% trans %}`, `{% blocktrans %}` or `gettext_lazy`, and content fields use `django-modeltranslation`. Catalogs live in `locale/<lang>/LC_MESSAGES/` as `django.po` plus the compiled `django.mo`, both committed.

The navbar posts to a custom `set_language` view that rewrites the language prefix; Django's built-in `set_language` URL is deliberately not included, and `test_i18n.py` guards the switching behaviour.

`makemessages` and `compilemessages` need GNU gettext, which was not installed when the catalogs were generated. After installing it, run `python manage.py makemessages -a` when you add strings, otherwise new strings fall back to Albanian.

## Deployment Notes

- Set `DJANGO_ENV=prod`. `prod.py` turns off `DEBUG`, enables SSL redirect, HSTS, secure cookies and hashed static filenames, and refuses to start with a missing or insecure `SECRET_KEY`.
- Set `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS` (with `https://`). Set `TRUST_PROXY_HEADERS=True` only behind a proxy that overwrites `X-Forwarded-For`.
- Run `python manage.py collectstatic` (`STATIC_ROOT` is `staticfiles/`) and serve static and media files from the web server; Django serves them only when `DEBUG` is on. Media is stored on the local filesystem in `media/`.
- With more than one worker, set `REDIS_URL` and install the `redis` package so rate limits are shared; the default per-process cache counts per worker.
- Configure SMTP credentials for notification email.
- WSGI and ASGI entry points are in `valorestate/`. No Dockerfile, CI configuration or hosting configuration is included.

## Known Limitations

- PostgreSQL is required; there is no SQLite option.
- Customer registration does not verify email ownership.
- Valuation is a request form handled by agencies, not an automatic price estimator, and there is no mortgage calculator.
- Many model `verbose_name` values are plain Albanian strings, so some form labels (for example "Lloji i pronës") stay in Albanian in the English UI.
- `seed_demo` creates no property photos, so demo listings show a placeholder icon.
- Leaflet, Chart.js and icons load from external CDNs, so maps and charts need internet access.
- Media is stored on the local filesystem only.
- Sessions last a year (`SESSION_COOKIE_AGE`) and are refreshed on every request.
- No CI pipeline, coverage report or public API.

## How to Review

- **Tests:** run `python manage.py test properties.tests` and expect 201 passing.
- **Permissions:** read `properties/permissions.py`, then `tests/test_permissions.py` and `tests/test_readonly.py`. The latter sends POST/PUT/PATCH/DELETE to every agency mutation URL as a SuperAdmin and checks the database is unchanged.
- **Tenant isolation:** `services/access.py` and `tests/test_isolation.py`, which check that pages and exports don't leak across agencies and that ID tampering fails.
- **Search:** `filters.py`, `services/search.py` and `tests/test_search.py`.
- **Security:** `middleware.py`, `ratelimit.py`, `validators.py`, `services/exports.py` and `tests/test_security.py`.
- **Live check:** run `seed_demo`, then browse the SuperAdmin dashboard, an agency drill-down and the agency panel.
- **Configuration hygiene:** `.env` is git-ignored and every setting comes from the environment.

## Author

[Orgitogj](https://github.com/Orgitogj) on GitHub
