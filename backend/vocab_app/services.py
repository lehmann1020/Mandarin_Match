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


def fetch_photo(query, used=()):
    """A photo for a category name that is not already in `used` (the photos other categories have taken), or None if Unsplash is unavailable or has no match. A failed request is not cached."""
    if not settings.UNSPLASH_ACCESS_KEY:
        return None
    key = f"unsplash:{query.strip().lower()}"
    photos = cache.get(key)
    if photos is None:                   # not cached yet: ask Unsplash for its top 5
        try:
            response = requests.get(
                UNSPLASH_URL,
                params={"query": query, "per_page": 5, "orientation": "landscape"},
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
        ]
        cache.set(key, photos, HIT_TTL if photos else 60 * 60)   # an empty list = "no photo found", remembered for an hour

    for photo in photos:                 # the first photo nobody else is using
        if photo["photo_url"] not in used:
            return photo
    return photos[0] if photos else None
