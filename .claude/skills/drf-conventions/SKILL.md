---
name: drf-conventions
description: Conventions for adding or changing API endpoints, serializers and external API calls in the Mandarin Match app. Use when editing anything under backend/vocab_app or backend/user_app.
---

# API conventions for this project

## Ownership
- Every lookup is scoped to the caller: `get_object_or_404(request.user.categories.all(), id=id)`, and
  `get_object_or_404(Word, id=id, category__user=request.user)`. Another user's object is a 404, never a 403 leak.
- The view sets the owner (`data["user"] = request.user.id`) and the parent (`data["category"] = ...`) itself; it never trusts them from the request body.
- `HSKWord` is a read-only pool (`AllHSKWords` defines only `get`). Never add write methods to it.

## URLs and methods
- Everything is under `/api/v1/`, with plural nouns: `/api/v1/categories/`, `/api/v1/words/<id>/`, `/api/v1/hsk-words/`. Filters are query params (`?search=dog&level=1`); a category's words live under `/api/v1/categories/<id>/words/`.
- Status codes: 201 create, 204 delete, 400 validation, 401 unauthenticated, 404 not yours / missing,
  502 when an external API is down.

## Auth
- DRF `TokenAuthentication`. The browser holds the token in an HttpOnly cookie (read by `CookieTokenAuthentication`); other clients may send `Authorization: Token <key>`. Logout deletes the token and the cookie.
  Never log tokens or put them in URLs or JSON bodies.

## External APIs
- Call with `requests` from a plain helper function in the file that uses it (`lookup_english` and `fetch_photo`, both in `vocab_app/views.py`), always `timeout=5`.
- Wrap in `django.core.cache` (Redis). Cache hits for days, misses for minutes, never cache failures.
- Keys come from `settings.*` (loaded from env). Never hard-code keys or return them to the client.
- Unsplash photos are not stored in the database. `fetch_photo(query, used)` returns a photo (url + photographer credit) and skips photos already used by other categories in the same list. Always show the credit.

## Seeding
- New users get a copy of `vocab_app/data/starter_categories.json` via `seed_starter_content(user)` (defined in `user_app/views.py`) when they
  register. Do not share category rows between users.
