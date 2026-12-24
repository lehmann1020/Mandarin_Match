# I got it bad 
# got it bad
# got it bad
# I'm notes for teacher

A one-page map of Mandarin Match: how a request moves through the app, and where to look for each part. For setup and the API table, see [README.md](README.md).

Live site: https://mandarin-match.duckdns.org

## How it fits together

```mermaid
flowchart LR
    user(["Browser"])

    subgraph ec2["AWS EC2 (Docker Compose)"]
        nginx["Nginx<br/>80 and 443<br/>serves the React build<br/>terminates HTTPS"]
        django["Gunicorn + Django REST Framework"]
        db[("PostgreSQL")]
        redis[("Redis cache")]
    end

    mymemory["MyMemory API<br/>translations"]
    unsplash["Unsplash API<br/>photos"]

    user -->|"HTTPS"| nginx
    nginx -->|"/ serves index.html and assets"| user
    nginx -->|"/api/ /admin/ /static/"| django
    django --> db
    django -->|"cache get/set"| redis
    django -->|"requests, on a cache miss only"| mymemory
    django -->|"requests, on a cache miss only"| unsplash
```

- The browser only talks to Nginx, so there is one origin and no CORS.
- Only Nginx exposes ports. Postgres and Redis can be reached only by other containers.
- API keys live in the backend container's environment and never reach the browser.

## Where to look

| If you want to see... | Look in... |
|---|---|
| Register, log in, log out, account update and delete | [`backend/user_app/`](backend/user_app/) ([`views.py`](backend/user_app/views.py), [`serializers.py`](backend/user_app/serializers.py), [`models.py`](backend/user_app/models.py)) |
| Cookie token authentication | [`backend/user_app/authentication.py`](backend/user_app/authentication.py), `DEFAULT_AUTHENTICATION_CLASSES` in [`backend/mandarin_proj/settings.py`](backend/mandarin_proj/settings.py) |
| Categories and words (CRUD), the game words, the HSK search | [`backend/vocab_app/views.py`](backend/vocab_app/views.py), routes in [`backend/vocab_app/urls.py`](backend/vocab_app/urls.py) |
| Database models | [`backend/vocab_app/models.py`](backend/vocab_app/models.py), [`backend/user_app/models.py`](backend/user_app/models.py) |
| Unsplash and MyMemory calls, Redis caching, photo screening | [`backend/vocab_app/services.py`](backend/vocab_app/services.py) |
| Front-end pages (login, categories, game, account) | [`frontend/src/pages/`](frontend/src/pages/) |
| Reusable pieces (word row, modals) | [`frontend/src/components/`](frontend/src/components/) |
| Every front-end API call | [`frontend/src/api.jsx`](frontend/src/api.jsx) |
| Front-end routes and loaders | [`frontend/src/router.jsx`](frontend/src/router.jsx), [`frontend/src/utilities.jsx`](frontend/src/utilities.jsx) |
| The match game | [`frontend/src/pages/GamePage.jsx`](frontend/src/pages/GamePage.jsx) |
| Nginx and HTTPS | [`nginx/default.conf`](nginx/default.conf) (local), [`nginx/default.prod.conf`](nginx/default.prod.conf) (live) |
| Docker and deployment | [`docker-compose.yml`](docker-compose.yml), [`docker-compose.prod.yml`](docker-compose.prod.yml), [`backend/start_server_prod.sh`](backend/start_server_prod.sh) |
| Tests and CI | [`backend/user_app/tests.py`](backend/user_app/tests.py), [`backend/vocab_app/tests.py`](backend/vocab_app/tests.py), [`.github/workflows/ci.yml`](.github/workflows/ci.yml) |
| Claude Code setup | [`.claude/skills/`](.claude/skills/), [`.claude/agents/`](.claude/agents/), [`.claude/settings.json`](.claude/settings.json), [`.mcp.json`](.mcp.json) |

## Following one action: creating a category

1. On the categories page, the Add category popup (`frontend/src/components/AddCategoryModal.jsx`) calls `createCategory` from `frontend/src/api.jsx`.
2. axios sends `POST /api/v1/categories/` with the login cookie.
3. Nginx forwards `/api/` to Gunicorn and Django.
4. `AllCategories.post` in `backend/vocab_app/views.py` takes the owner from `request.user`, never from the request body.
5. `CategorySerializer` validates the data and saves a `Category` row in PostgreSQL. If the user asked for starter words, `seed_category` copies matching words from the read-only HSK table.
6. The category's cover photo comes from `fetch_photo` in `services.py`. Redis is checked first, and Unsplash is called only on a cache miss.
7. Django returns `201 Created` with the new category, and React adds it to the page.

## Running it and the tests

- Run locally: see "Run it locally" in the README (`docker compose up --build`).
- Backend tests: `docker compose exec backend python manage.py test`. There are 55 tests across `user_app` and `vocab_app`.
- There are no automated front-end tests. CI builds the front end, and the UI was checked by hand and with Playwright.
