
## Core Configuration and Global Settings

### Completed
- Created the `apps.core` Django application.
- Created the SiteSettings model.
- Added academy branding and contact fields.
- Added platform feature toggles.
- Registered SiteSettings in Django Admin.
- Created and applied database migrations.
- Implemented a global academy settings context processor.

### Architecture Decisions
- One SiteSettings record per academy deployment.
- Academy branding is database-driven.
- SQLite is used during development.
- PostgreSQL is the planned production database.
- Custom email-based authentication is used.

### Outstanding
- Build reusable base templates.
- Implement the theme loader.
- Apply academy branding dynamically.
- Add default academy settings initialization.
