"""Calls to the two external APIs (MyMemory, Unsplash), cached in Redis. The views stay thin and just call these."""
import re

import requests
from django.conf import settings
from django.core.cache import cache
from pypinyin import Style, pinyin

MYMEMORY_URL = "https://api.mymemory.translated.net/get"
UNSPLASH_URL = "https://api.unsplash.com/search/photos"
UTM = "utm_source=mandarin_match&utm_medium=referral"
HAS_HANZI = re.compile(r"[一-鿿]")
PHOTOS_KEPT = 5                 # photos kept per search
PHOTOS_REQUESTED = 10           # asked for, so enough remain after screening
# Unsplash's own safe-search filter still lets nude photos through (a "Body" search returned them, and bare torsos), so captions are screened too.
BLOCKED_CAPTION = re.compile(
    r"\b(nude|nudes|nudity|naked|topless|bottomless|undressed|lingerie|underwear|erotic|sexy|sensual|seductive|porn\w*|fetish|buttocks|boobs?|nipples?|torsos?|chests?|shirtless|no shirt|without a shirt|bare[- ]chest(?:ed)?)\b",
    re.IGNORECASE,
)
# Photos whose Unsplash caption is wrong or empty (a bare torso captioned "persons face"), so only their id can catch them.
BLOCKED_PHOTO_IDS = {"3aJaXFRnR1k", "XiCEx98PnUA"}
HIT_TTL = 60 * 60 * 24 * 7      # 7 days
MISS_TTL = 60 * 10              # remember "no result" briefly so we don't hammer the API


def lookup_english(text):
    """English -> {hanzi, pinyin, english}, or None. Raises requests.RequestException if the API is down."""
    key = f"mymemory:{text.strip().lower()}"
    cached = cache.get(key)
    if cached is not None:
        return cached or None            # {} means a remembered miss

    params = {"q": text, "langpair": "en|zh-CN"}
    if settings.MYMEMORY_EMAIL:
        params["de"] = settings.MYMEMORY_EMAIL
    response = requests.get(MYMEMORY_URL, params=params, timeout=5)
    response.raise_for_status()
    payload = response.json()

    translated = (payload.get("responseData") or {}).get("translatedText", "").strip()
    ok = str(payload.get("responseStatus")) == "200" and HAS_HANZI.search(translated)
    if not ok:                           # error text, quota message, or untranslated echo
        cache.set(key, {}, MISS_TTL)
        return None

    result = {
        "hanzi": translated,
        "pinyin": " ".join(syllable[0] for syllable in pinyin(translated, style=Style.TONE)),
        "english": text.strip(),
    }
    cache.set(key, result, HIT_TTL)
    return result


def photo_cache_key(query):
    return f"unsplash:v4:{query.strip().lower()}"        # v4: lists cached before the latest screening are ignored


def is_safe(photo):
    """False when the photo is on the BLOCKED_PHOTO_IDS list or its own description mentions anything in BLOCKED_CAPTION."""
    if photo.get("id") in BLOCKED_PHOTO_IDS:
        return False
    caption = f'{photo.get("alt_description") or ""} {photo.get("description") or ""}'
    return not BLOCKED_CAPTION.search(caption)


def fetch_photo(query, used=(), index=None):
    """A photo for a search text, or None if Unsplash is unavailable or has no match. A failed request is not cached.
    index=None: the first photo not already in `used` (the photos other categories have taken).
    index=n: the user's pick, the n-th cached photo (wrapping around), whatever other categories show.
    The photo comes back with its `position` and the `total` number of photos, so the caller can ask for the next one."""
    if not settings.UNSPLASH_ACCESS_KEY:
        return None
    key = photo_cache_key(query)
    photos = cache.get(key)
    if photos is None:                   # not cached yet: ask Unsplash for its top results
        try:
            response = requests.get(
                UNSPLASH_URL,
                params={"query": query, "per_page": PHOTOS_REQUESTED, "orientation": "landscape", "content_filter": "high"},
                headers={"Authorization": f"Client-ID {settings.UNSPLASH_ACCESS_KEY}"},
                timeout=5,
            )
            response.raise_for_status()
        except requests.RequestException:
            return None                  # don't cache failures; the category still saves
        photos = [
            {
                "photo_url": photo["urls"]["small"],
                "photographer_name": photo["user"]["name"],
                "photographer_url": f'{photo["user"]["links"]["html"]}?{UTM}',
            }
            for photo in response.json().get("results", [])
            if is_safe(photo)
        ][:PHOTOS_KEPT]
        cache.set(key, photos, HIT_TTL if photos else 60 * 60)   # an empty list = "no photo found", remembered for an hour

    if not photos:
        return None
    if index is not None:
        position = index % len(photos)
    else:                                # the first photo nobody else is using
        position = next((i for i, photo in enumerate(photos) if photo["photo_url"] not in used), 0)
    return {**photos[position], "position": position, "total": len(photos)}
