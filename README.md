# ValorEstate

A multi-agency real estate platform built with Django: public property search with a map, agency and agent back offices with a lightweight CRM, and a read-only SuperAdmin view over every agency. The UI is available in six languages.

![Python](https://img.shields.io/badge/python-3.12%2B-blue)
![Django](https://img.shields.io/badge/django-6.0-0C4B33)
![PostgreSQL](https://img.shields.io/badge/database-PostgreSQL-336791)
![Tests](https://img.shields.io/badge/tests-201%20passing-brightgreen)
<!-- TODO: add a license badge once a license is chosen -->

## Screenshots

<!-- TODO: add screenshots to docs/screenshots/ and reference them here, e.g.
![Home](docs/screenshots/home.png)
![Property search and map](docs/screenshots/search-map.png)
![Agency dashboard](docs/screenshots/agency-dashboard.png)
![SuperAdmin analytics](docs/screenshots/superadmin-analytics.png)
-->
_No screenshots yet._

## Highlights

- **Four roles with derived permissions.** Roles are computed from model relations in `properties/permissions.py`, not stored in a duplicate field. Wrong-role access returns 403.
- **Read-only SuperAdmin, enforced in four layers.** The rule function, a `@readonly` decorator, `agency_required` on the agency panel, and an in-controller assertion. There is no impersonation.
- **Tenant isolation.** Every agency query goes through `CompanyAccessService`. The agency is chosen by URL, and the access check re-runs on every request, so changing an ID in the URL can't reach another agency's data.
- **Database-side search.** `filters.py` turns untrusted query strings into a typed filter object, with whitelisted sorting and a viewport (bbox) filter for the Leaflet map. `SearchService` applies it as a queryset.
- **Role-specific analytics.** Period-aware KPIs, with the change against the previous period, and Chart.js charts fed by JSON endpoints, all aggregated in the database.
- **Six languages.** Albanian (source), English, Italian, Greek, French and German, with URL prefixes and `django-modeltranslation` for content fields.
- **Security hardening.** Rate limiting, CSP headers, upload validation (Pillow-verified images), CSV formula-injection protection, honeypot fields and safe redirects.
- **201 tests** covering permissions, tenant isolation, read-only enforcement, search, analytics, i18n and security.

## Table of contents

- [Features](#features)
- [Tech stack](#tech-stack)
- [Getting started](#getting-started)
- [User roles and permissions](#user-roles-and-permissions)
- [Core flows](#core-flows)
- [Architecture and project structure](#architecture-and-project-structure)
- [Testing](#testing)
- [Deployment notes](#deployment-notes)
- [Known limitations](#known-limitations)
- [How to review](#how-to-review)
- [Author and license](#author-and-license)

## Features

### Visitor / customer
- Browse and filter properties by text (title, description, address, city, zone, listing ID), sale/rent, type, status, city, neighborhood, furnishing, price, area, bedrooms, bathrooms, features, agency and agent. Sort by newest, oldest, price, area or featured.
- Map search at `/prona/harta/` using Leaflet, which reloads markers for the visible area.
- Property detail pages with a gallery, view counter and similar listings.
- Send an inquiry about a property, or request a visit.
- Request a property valuation (`/vleresim-prone/`).
- Browse the agent and agency directories, the blog (with moderated comments), the careers page (job applications with document upload), and contact, about, privacy and terms pages.
- Submit a testimonial, which is moderated before it appears.
- Registered customers get an account area (`/llogaria/`) with favorites (stored in the database), their inquiries and visit requests, a profile, and a dashboard.
- Switch language from the navbar.

### Agent
- Own dashboard with analytics.
- Create, edit and delete their own listings, including a multi-image gallery.
- Handle leads: reply, change status.
- Accept or act on visit requests.
- Edit their profile.

### Agency owner
- Everything agents can do, across the whole agency.
- Manage agents (add, edit, activate or deactivate, delete). Creating an agent also creates the login user.
- Toggle a listing as featured.
- Leads, visit requests and valuation requests.
- CRM: clients, meetings and deals.
- Report hub (overview, properties, agents, leads, valuations, deals) and CSV exports.
- Agency account settings.

### SuperAdmin
- Platform dashboard with period filters and charts.
- Create agencies (which also creates the owner account) and suspend them.
- Read-only drill-down into any agency: properties, agents, leads, visits, valuations, clients, deals and reports. CSV export is allowed.
- Platform-wide lists of properties, agents, users and leads, plus platform reports.
- Site management: contact messages, testimonials, blog comments, job applications, valuations, and blog categories and posts (full create/edit/delete).
- The Django admin is also mounted at `/admin/`.

## Tech stack

| Layer | Technology |
|---|---|
| Language / framework | Python, Django 6.0 |
| Database | PostgreSQL (`psycopg2-binary`) |
| i18n | Django i18n + `django-modeltranslation` |
| Images | Pillow |
| Config | `python-decouple` (`.env`) |
| Frontend | Server-rendered Django templates, hand-written modular CSS, vanilla JavaScript (ES modules) |
| Maps / charts | Leaflet 1.9.4 and Chart.js 4.4.1, loaded from unpkg CDN |
| Icons / fonts | Font Awesome 6.5 (cdnjs), Google Fonts |
| Cache | Local memory by default; Redis if `REDIS_URL` is set |
| Email | SMTP (defaults to Gmail's host); sent on a background thread by default |

## Getting started

### Prerequisites
- Python 3.12+ (Django 6.0 requires it; developed on 3.14)
- PostgreSQL running locally
- Git

### Install
```bash
git clone https://github.com/Orgitogj/Real-estate-website.git
cd Real-estate-website
python -m venv venv
# Windows: venv\Scripts\activate    macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
```

### Configuration
Copy `.env.example` to `.env` and fill it in. Every variable the code reads:

```ini
SECRET_KEY=<generate one, see below>      # no default in prod; dev falls back to an insecure key
DJANGO_ENV=dev                            # dev (default) | prod
DEBUG=True                                # read in base settings; dev.py forces True, prod.py forces False
ALLOWED_HOSTS=127.0.0.1,localhost         # comma-separated (dev.py uses its own fixed list)

CSRF_TRUSTED_ORIGINS=                     # prod only, comma-separated, https:// required
SECURE_SSL_REDIRECT=True                  # prod only
TRUST_PROXY_HEADERS=False                 # True only behind a proxy that overwrites X-Forwarded-For

DB_NAME=valorestate_db
DB_USER=postgres
DB_PASSWORD=<your-db-password>
DB_HOST=localhost
DB_PORT=5432

EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_HOST_USER=<smtp-user>
EMAIL_HOST_PASSWORD=<smtp-password-or-app-password>
DEFAULT_FROM_EMAIL=                       # defaults to EMAIL_HOST_USER, else noreply@valorestate.com
CONTACT_EMAIL=                            # defaults to EMAIL_HOST_USER, else info@valorestate.com
CAREERS_EMAIL=                            # defaults to CONTACT_EMAIL
EMAIL_ASYNC=True                          # send notifications on a background thread

RATELIMIT_ENABLED=True                    # throttle logins and public forms
REDIS_URL=                                # blank = in-process cache
```

Generate a secret key:
```bash
python -c "from django.core.management.utils import get_random_secret_key as g; print(g())"
```

### Database setup
```bash
# create the database first, e.g.: createdb valorestate_db
python manage.py migrate
python manage.py createsuperuser     # becomes the SuperAdmin
```

### Run
```bash
python manage.py runserver
```
Open http://127.0.0.1:8000/. In dev, static and media files are served by Django.

### First steps
1. Log in as the superuser at `/superadmin/login/`.
2. Optional: load demo data with `python manage.py seed_demo`. This creates a year of sample agencies, agents, properties, leads and deals so the analytics have something to show. Demo agencies are prefixed `Demo · ` and demo users use `@demo.valorestate.al`. Remove it all with `python manage.py seed_demo --clear`. Flags: `--properties N` (default 140) and `--seed N` (default 7).
3. Create an agency from the SuperAdmin panel (`/superadmin/agjenci/shto/`), then log in as its owner at `/agjenci-panel/login/` and add agents.
4. Customers register at `/llogaria/regjistrohu/`.

> The URLs are in Albanian (the source language), e.g. `prona` = properties, `agjente` = agents, `kerkesat` = requests. Other languages get a prefix such as `/en/`.

## User roles and permissions

Roles are derived in `properties/permissions.py`:

| Role | How it's determined | Login |
|---|---|---|
| SuperAdmin | `user.is_superuser` | `/superadmin/login/` |
| Agency | user owns an active `Agency` | `/agjenci-panel/login/` |
| Agent | user has an active `Agent` profile | `/agjent-panel/login/` |
| Customer | any other authenticated user | `/llogaria/login/` |

| Action | SuperAdmin | Agency owner | Agent | Customer |
|---|---|---|---|---|
| View agency data | any agency | own | own agency | no |
| Export agency data | any agency | own | own agency | no |
| Modify agency data | **never** | own | no | no |
| Modify a property | **never** | any in own agency | own listings | no |

Anonymous users are redirected to the relevant login page. Authenticated users of the wrong role get a 403.

## Core flows

**Search and filtering.** `filters.py` parses `request.GET` into a `PropertyFilters` object. Empty filters are ignored, invalid values are dropped rather than raising errors, inverted ranges are swapped, and sort and choice fields are whitelisted. `SearchService` builds the queryset in the database, paginates (12 per page on the public list) and also supplies facets and map markers. The map page fetches JSON markers from `/prona/harta/data/` for the current viewport.

**Listing creation.** An agent or agency owner submits the property form. `PropertyService` creates or updates the listing and syncs the gallery. `Property.save()` generates a unique slug, a reference such as `VE-00001`, and the denormalized `agency` field. That field is kept so that deleting an agent doesn't orphan a listing or break isolation. Image uploads go through `validators.py` (5 MB limit, JPG/PNG/WEBP/GIF, verified with Pillow).

**Inquiries and visits.** Public forms on the property page create an `Inquiry` or `VisitRequest` via `LeadService`, with the agent and agency derived from the property. Forms carry a honeypot field and are IP-rate-limited. `NotificationService` emails the parties, and failures are logged, not raised. Agents and agencies reply and move leads through new, contacted, qualified, closed and archived.

**Authentication.** Four separate login views, each rate-limited (10 attempts per 5 minutes). After login, `dashboard_url_for(user)` redirects to the role's dashboard. Logout is POST-only. Customer registration runs Django's password validators. Agencies are created only by a SuperAdmin, and agents only by their agency.

**Read-only SuperAdmin.** The SuperAdmin opens `/superadmin/agjenci/<pk>/...`. `CompanyAccessService.for_agency_pk` loads the agency and asserts view access. All querysets come from that service. Any non-GET request to those views raises 403 through `@readonly`, and the agency panel itself rejects users with no agency.

**Analytics.** `AnalyticsService` (platform), `AgencyAnalytics`, `AgentAnalytics` and `AccountAnalytics` aggregate in the database. A `Period` object resolves `?period=today|7d|30d|3m|6m|12m|custom`, compares with the previous equal-length window and picks the bucket size. KPIs render on the server, and charts load from `*/dashboard-data/` JSON endpoints.

**Exports.** `ExportService` produces permission-checked, agency-scoped CSVs. `SafeWriter` neutralizes spreadsheet formula triggers.

## Architecture and project structure

Request flow: URLconf (namespaced per role) → permission decorator → view → service → model → template. Views hold no business logic, and templates don't query the database. See [ARCHITECTURE.md](ARCHITECTURE.md) for the longer write-up.

```
valorestate/                 project config
  settings/{base,dev,prod}.py  chosen by DJANGO_ENV
  urls.py                    i18n_patterns + error handlers
properties/                  the single Django app
  models/                    accounts, agency, agent, property, engagement, blog, careers, crm
  views/                     one package per role: public, account, agent, agency, superadmin
  urls/                      one module per role (namespaced)
  forms/                     one module per form family
  services/                  search, properties, leads, analytics*, reports, exports, notifications, ...
  permissions.py             roles and access rules
  filters.py                 query string -> typed filters
  validators.py              upload validation
  ratelimit.py  middleware.py  http.py  context_processors.py
  templatetags/ui.py         template components (registered as builtins)
  management/commands/seed_demo.py
  migrations/                25 migrations
  tests/                     10 test modules
templates/                   base shells, components, per-role pages, error pages (118 files)
static/                      modular CSS and ES-module JS
locale/                      sq, en, it, el, fr, de catalogs
```

## Testing

```bash
python manage.py test properties.tests
```

**201 tests**, all passing in my run. Modules: analytics (38), role analytics (53), security (22), search (19), i18n (15), engagement (13), read-only (13), public (10), isolation (9), permissions (9).

The project settings use PostgreSQL, so the command above needs a reachable database with permission to create a test database. I ran the suite against in-memory SQLite through a temporary settings override that isn't part of the repo, and all 201 passed. I haven't run it against PostgreSQL in this environment. The suite took about two minutes.

## Deployment notes

- Set `DJANGO_ENV=prod`. `prod.py` turns off `DEBUG`, enables SSL redirect, HSTS, secure cookies and manifest static storage, and **refuses to start** with a missing or insecure `SECRET_KEY`.
- Set `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS` (with `https://`). Set `TRUST_PROXY_HEADERS=True` only if a proxy overwrites `X-Forwarded-For`.
- Run `python manage.py collectstatic`. `STATIC_ROOT` is `staticfiles/`.
- Serve static and media files from the web server. Django only serves them when `DEBUG` is on. Media is stored on the local filesystem in `media/`.
- With more than one worker, set `REDIS_URL` (and install the `redis` package) so rate limits are shared. The default per-process cache counts per worker.
- Configure SMTP credentials for notification email.
- WSGI and ASGI entry points are in `valorestate/`. No Dockerfile, CI config or hosting config is included.

## Known limitations

- **PostgreSQL required.** Settings have no SQLite option, so running the app or tests needs a Postgres instance.
- **No email verification** on customer registration.
- **Valuation is a request form**, not an automatic price estimator. There is no mortgage or loan calculator.
- **Translation catalogs.** `ARCHITECTURE.md` says gettext tools were not available when the catalogs were generated. New strings need `makemessages -a` and `compilemessages` once gettext is installed, or they fall back to Albanian.
- **Some form labels are not translated.** Many model `verbose_name` values are plain Albanian strings, so in the English UI fields such as "Lloji i pronës" or "Telefon" stay in Albanian.
- **`seed_demo` creates no property photos**, so demo listings show a placeholder icon instead of a gallery.
- **CDN dependencies.** Leaflet, Chart.js and icons load from external CDNs, so maps and charts need internet access.
- **Local media storage** only, with no cloud storage backend.
- **Sessions last a year** (`SESSION_COOKIE_AGE`), refreshed on every request.
- **`ARCHITECTURE.md` is partly stale.** Its test table lists 6 of the 10 test modules.
- No CI pipeline, no coverage report, no API.

## How to review

- Run `python manage.py test properties.tests` and expect 201 passing.
- Permissions: read `properties/permissions.py`, then `tests/test_permissions.py` and `tests/test_readonly.py`. The latter fires POST/PUT/PATCH/DELETE at every agency mutation URL as a SuperAdmin and checks the database is unchanged.
- Tenant isolation: `services/access.py` and `tests/test_isolation.py`, which checks that pages and exports don't leak across agencies and that ID tampering fails.
- Search: `filters.py`, `services/search.py`, `tests/test_search.py`.
- Security: `middleware.py`, `ratelimit.py`, `validators.py`, `services/exports.py`, `tests/test_security.py`.
- Seeing it live: run `seed_demo`, then browse the SuperAdmin dashboard, an agency drill-down and the agency panel.

## Author and license

- **Author:** TODO (add your name)
- **Contact:** TODO (add email / LinkedIn)
- **License:** TODO (no license file exists in the repo; add one before sharing publicly)
