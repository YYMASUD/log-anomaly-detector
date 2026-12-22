# Migrations

The initial schema is represented by `storage.models.Base`. Production
deployments can use Alembic with this metadata as the migration target; the
services call `create_all` for the laptop-only Compose quick start.

