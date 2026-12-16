# Personal Project Requirements

## Overview

You will design, build, and deploy a full-stack web application of your own choosing. The application must be containerized with Docker Compose, deployed to AWS, and served over HTTP/S. You'll also configure Claude Code for your project with your own custom skills, agents, and MCP servers, and commit that configuration to your repository.

Pick a project idea you care about. The requirements below set the minimum. A thoughtful, well-built app that meets them is better than an ambitious one that doesn't.

---

## Tech Stack

Your project must use every technology listed below. (This is not a limitation. If you want to add more, feel free to do so.)

### Infrastructure

| Technology | Purpose |
|---|---|
| Docker Compose | Orchestrates all services (frontend, backend, database, cache, web server) |
| PostgreSQL | Primary relational database |
| Redis | Caching layer (e.g., caching external API responses) |
| Nginx | Reverse proxy and static file server for the React build; terminates HTTPS |
| Gunicorn | WSGI server running the Django application |

### Front-End

| Technology | Purpose |
|---|---|
| React | UI library |
| Vite | Build tool and dev server |
| Tailwind CSS and/or Bootstrap | Styling |
| axios | HTTP requests to your Django API |

### Back-End

| Technology | Purpose |
|---|---|
| Django | Web framework |
| Django REST Framework | Building your RESTful API |
| Psycopg3 | PostgreSQL adapter for Django |
| requests | Making server-side calls to external APIs |

---

## Technical Capabilities

### 1. Two CRUD Resources

Your API must expose at least two resources with full Create, Read, Update, and Delete functionality. The User model does not count toward this requirement.

- Each resource must be backed by a Django model stored in PostgreSQL.
- Each CRUD operation must be usable from the React front-end, not only through the API.
- Resources should be related to your users and/or to each other where it makes sense (e.g., a user owns many Recipes, a Recipe has many Reviews).

### 2. User Authentication

Users must be able to:

- Register a new account
- Log in
- Log out
- Update their account information

Protected routes and endpoints must require authentication, and users should only be able to modify their own data.

### 3. Two External APIs

Your application must integrate at least two external (third-party) APIs.

- At least one must be called server-side from Django using `requests`. Any API keys must stay on the server and must never be exposed to the browser and/or git history.
- The second API may be called from either the server or the client.
- Use Redis to cache API responses where appropriate.

### 4. RESTful API Design

Your Django API should follow REST conventions:

- Resource-based, plural noun URLs (e.g., `/api/recipes/`, `/api/recipes/<id>/`)
- Correct HTTP methods (GET, POST, PUT/PATCH, DELETE)
- Appropriate HTTP status codes (200, 201, 204, 400, 401, 403, 404, etc.)
- Consistent JSON request and response structures
- Logical organization of apps, views, serializers, and URLs

---

## Claude Code Configuration

Your repository must include project-level Claude Code configuration that you created for this project. Commit it to the repo so it can be reviewed.

| Requirement | Location in Repo | Minimum |
|---|---|---|
| Custom Skill(s) | `.claude/skills/<skill-name>/SKILL.md` | 1 |
| Custom Agent(s) | `.claude/agents/<agent-name>.md` | 1 |
| MCP Server Configuration | `.mcp.json` (project root) | 1 server |
| Permissions Configuration | `.claude/settings.json` | 1 permission |

**Guidelines:**

- Skills and agents should be specific to your project (e.g., a skill that knows your serializer conventions, or an agent that reviews your API endpoints for RESTful design). Generic copy-pasted examples will not count.
- Never commit secrets. Reference API keys and tokens through environment variables, not hard-coded values in `.mcp.json`.

---

## Deployment

- Your application must be deployed on AWS (e.g., an EC2 instance running Docker Compose).
- Your application must be served over HTTPS with a valid certificate (e.g., a domain name with a Let's Encrypt certificate obtained via Certbot).
- All secrets (Django `SECRET_KEY`, database credentials, API keys) must be stored in environment variables or a `.env` file that is excluded from version control.
- Set Django's `DEBUG = False` in production.

---

## Suggested Repository Structure

```
project-root/
├── .claude/
│   ├── agents/
│   │   └── <agent-name>.md
│   └── skills/
│       └── <skill-name>/
│           └── SKILL.md
├── .mcp.json
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── <django project and apps>
├── frontend/
│   ├── Dockerfile
│   ├── package.json
│   └── <vite + react app>
├── nginx/
│   └── default.conf
├── docker-compose.yml
├── .env.example
├── .gitignore
└── README.md
```

---

## Grading

| Category | Criteria | Points |
|---|---|---|
| CRUD Resources | Two non-User resources with full CRUD, usable from the front-end | 4 |
| External APIs | Two external APIs integrated, at least one server-side | 4 |
| Authentication | Register, log in, log out, and update account all work | 4 |
| UI Design | Dynamic, user-friendly, and visually coherent interface (instructor's judgment) | 2 |
| RESTful API Design | Follows REST conventions described above | 4 |
| AWS Deployment | Application is live and functional on AWS | 6 |
| HTTPS | Application is served securely over HTTPS | 0 |
| **Total** | | **24** |

The Tech Stack and Claude Code Configuration sections are **required for submission**. Projects missing these requirements may not be graded.

---

## Submission

Submit the following within the Student Portal:

1. GitHub repository link (public, or shared with your instructor)
2. Live HTTPS URL of your deployed application
3. `README.md` in your repo that includes:
   - Project description and purpose
   - List of external APIs used and what each does in your app
   - Instructions to run the project locally with `docker compose up`
   - An `.env.example` listing every required environment variable (with no real values)
