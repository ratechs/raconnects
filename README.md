# SuiteDJ — Suite DJre-built on Django + MongoDB

A modern re-implementation of Suite DJ7.15's core sales, support and activity features on
**Django 5.2** with **MongoDB** (via the official `django-mongodb-backend`) and a new dependency-free UI
(light/dark, responsive, kanban boards).

> **Status:** first version, written without access to a running Django/MongoDB in the authoring sandbox.
> Python files were syntax-checked and templates tag-balance-checked, but **the app has not been executed
> end-to-end**. Expect to fix small issues on first run — see *Troubleshooting*. The scope is the core CRM,
> not all ~120 Suite DJmodules: see [`docs/MODULE_MAP.md`](docs/MODULE_MAP.md).

## What you get

- **Modules:** Accounts, Contacts, Leads, Opportunities, Cases, Tasks, Calls, Meetings, Notes, Campaigns,
  Products, Quotes (line items, discount, tax), Documents (file upload).
- **Sales workflow:** lead → contact/account/opportunity conversion, stage → probability, pipeline funnel.
- **Boards:** drag-and-drop kanban for leads, opportunities, cases and tasks.
- **Dashboard:** KPIs, pipeline by stage, closed-won by month, leads by source, cases by priority, my tasks, upcoming.
- **Calendar**, global **search**, CSV **import/export** (understands Suite DJexport headers).
- **Roles:** admin, manager, sales user (edits own/unassigned records), read-only.
- **UI:** system-font, no CDN/JS framework, dark mode, mobile layout, keyboard-friendly forms.
- **Ops:** Dockerfile, docker-compose (with Mongo), gunicorn + WhiteNoise.

## Quick start with Docker

```bash
docker compose up --build
# open http://localhost:8000   (login: admin / admin123 — demo data is seeded)
```
Set `SEED_DEMO=0` to start empty, and change `ADMIN_PASSWORD` / `DJANGO_SECRET_KEY` for anything real.

## Quick start without Docker

Requires Python 3.10+ and a MongoDB instance (`mongod` locally or an Atlas URI).

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export MONGODB_URI="mongodb://localhost:27017"        # optional, this is the default

# MongoDB needs migrations generated for Django's built-in apps and the CRM (ObjectId keys):
python manage.py makemigrations admin auth contenttypes crm
python manage.py migrate
python manage.py seed_demo                              # demo users + data (optional)
python manage.py runserver
```
Then browse to http://localhost:8000. Create your own admin with `python manage.py createsuperuser`.
Commit the generated `crm/migrations/` and `mongo_migrations/*/` files once they exist.

## Moving data from SuiteCRM

1. In SuiteCRM, open each module's list view → **Export** → CSV.
2. Import in this order: accounts, contacts, leads, opportunities, cases, then the others:
   `python manage.py import_csv accounts accounts.csv --user admin` (or use the **Import** button).
3. Related records (account, campaign) are matched **by name**; "assigned to" by **username**.
   Each row passes through the same validation as the web form; problems are listed per row.

## Project layout

```
config/             settings (env-driven), URLs, Mongo-aware app configs
mongo_migrations/   target package for generated migrations of django.contrib apps
crm/models.py       data model (field names/dropdowns follow SuiteCRM)
crm/registry.py     one declarative entry per module → drives list/detail/form/kanban/import/export/search/URLs
crm/views.py        generic, registry-driven views + dashboard, calendar, lead conversion
crm/forms.py        styled ModelForms, quote line-item formset
crm/csvio.py        CSV import/export
crm/permissions.py  role checks
crm/templates, crm/static   UI
crm/management/commands     seed_demo, import_csv
```

**Adding a module:** create a model in `models.py`, add a `Module(...)` entry in `registry.py`, run
`makemigrations crm && migrate`. URLs, nav, list, form, detail, search, export and import appear automatically.

## Configuration (environment variables)

| Variable | Default | Purpose |
|---|---|---|
| `MONGODB_URI` / `MONGODB_NAME` | `mongodb://localhost:27017` / `suitecrm_django` | database |
| `DJANGO_DEBUG` | `1` | set `0` in production (then `DJANGO_SECRET_KEY` is mandatory) |
| `DJANGO_ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS` | `*`, empty | host / CSRF settings |
| `DJANGO_SECURE_COOKIES` | `1` when not debug | `0` if you serve plain HTTP |
| `DJANGO_TIME_ZONE` | `Asia/Kolkata` | display time zone |
| `CRM_CURRENCY_SYMBOL`, `CRM_PAGE_SIZE`, `CRM_MAX_UPLOAD_MB` | `₹`, 20, 25 | UI/behaviour |
| `CRM_MEDIA_ROOT` | `./media` | uploaded documents |

## Design notes / known limits

- Mongo-specific: primary keys are `ObjectId`s; `select_related` is avoided (relations are batch-loaded in
  `views.prefetch_fks`); there are no multi-document transactions, so lead conversion is not atomic.
- Record-level permissions are intentionally simple (see `crm/permissions.py`); there is no per-field ACL.
- No per-field audit log, workflows, report builder, email client or Studio equivalent yet.
- Select boxes for related records load all rows — swap in an autocomplete if you have tens of thousands of accounts.
- Tests (`python manage.py test`) are smoke tests that need MongoDB; they have not been run yet.

## Troubleshooting

- *`makemigrations` complains about auto fields:* make sure `INSTALLED_APPS` still uses the three
  `config.apps.Mongo*Config` entries and `DEFAULT_AUTO_FIELD` is the ObjectId field.
- *Version mismatch:* `django-mongodb-backend` 5.2.x pairs with Django 5.2.x; keep the pins in `requirements.txt`.
- *Static files missing in production:* run `python manage.py collectstatic`.

## License

Suite DJis AGPL-3.0. This is an independent re-implementation, but it mirrors SuiteCRM's field names and
dropdown values; if you distribute it or run it as a network service, keep it under AGPL-3.0 to be safe.
