# gitsap

**Open source Git management for modern teams.**

gitsap is a self-hosted place for your team's code. It covers repositories, issues, pull requests, pipelines, environments and artifacts, all in one server you run and control.

> **Status:** early development. The repository browser works. Most other sections are placeholders for now.

## Features

- **Repositories:** bare Git repositories on disk, browsed with pygit2.
  - Tree and file views, plus a branch and tag picker.
  - README rendering and HTTPS/SSH clone URLs.
  - `.zip` and `.tar.gz` archive downloads.
- **Users and teams:** repositories can belong to a user or a team, and have members.
- **Dashboard:** `/<owner>/` lists the repositories a user owns or is a member of.
- **Site settings:** the instance is configured at runtime from the database, with no redeploy needed. This covers:
  - instance name and URLs
  - SSH clone host
  - SMTP email
  - media storage (filesystem or S3-compatible)
  - the Git storage path
- **Planned:** Issues, Compare, Pull Requests, Commits, Pipelines, Environments, Artifacts, Security, Monitoring and Settings. Each one already has a page in the repository sidebar.

## Tech stack

| Layer      | Choice                                                                   |
| ---------- | ------------------------------------------------------------------------ |
| Language   | Python 3.14                                                              |
| Framework  | Django 6.1 with server-rendered templates; Django REST Framework for APIs |
| Git        | [pygit2](https://www.pygit2.org/) (libgit2 bindings)                     |
| Frontend   | Bootstrap 6, Lucide icons, Inter font; no build step                     |
| Database   | SQLite for development; psycopg is included for PostgreSQL               |
| Cache      | Redis, also shared with Celery                                           |
| Background | Celery                                                                   |
| Storage    | Local filesystem or S3-compatible storage via boto3                      |
| Tooling    | [uv](https://docs.astral.sh/uv/), pytest, black                          |

## Getting started

### Prerequisites

- Python 3.14
- [uv](https://docs.astral.sh/uv/getting-started/installation/)
- Redis, running on `localhost:6379` or wherever `REDIS_URL` points

### Setup

```bash
git clone <repo-url> gitsap
cd gitsap

# Install dependencies into .venv
uv sync

# Create the database and an admin user
uv run python manage.py migrate
uv run python manage.py createsuperuser

# Start the development server
uv run python manage.py runserver
```

Open http://localhost:8000/admin/ and log in. Your dashboard is at `http://localhost:8000/<your-username>/`.

### Configuration

| Where          | What                                                                                                                         |
| -------------- | ---------------------------------------------------------------------------------------------------------------------------- |
| Environment    | `REDIS_URL`, default `redis://localhost:6379`. The cache uses DB 1.                                                          |
| Site settings  | Everything else. The defaults and allowed values are in `gitsap/conf/defaults.py`.                                           |
| Git repos      | Stored under `GIT_STORAGE_PATH`, which defaults to `./repositories`.                                                         |
| Email          | Printed to the console until `EMAIL_HOST` is set.                                                                            |

> `gitsap/settings.py` is set up for development (`DEBUG = True`, a hard-coded `SECRET_KEY`). Change both before you deploy.

### Tests

```bash
uv run pytest
```

## Project layout

```
gitsap/
├── conf/           # site settings: definitions and runtime access
├── git/            # pygit2 wrapper around a repository on disk
├── models/         # User, Team, Repository, Issue, SiteSetting
├── views/
│   ├── home.py     # dashboard
│   └── repository/ # one module per sidebar section (source, issues, pulls, ...)
├── templates/
│   ├── _layouts/   # app, repository, minimal and email layouts
│   └── repository/<section>/
└── static/
    ├── css/  js/   # base files plus a repository/<section>/ folder for each section
    └── images/
```

## Contributing

gitsap is early, and issues and pull requests are welcome. Before you open a pull request, format your code with `uv run black .` and run the tests.
