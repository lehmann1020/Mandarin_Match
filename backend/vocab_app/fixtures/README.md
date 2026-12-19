# HSK word list

`hsk_words.json` is a Django fixture (loaded with `loaddata`) converted from the HSK vocabulary data in
[complete-hsk-vocabulary](https://github.com/drkameleon/complete-hsk-vocabulary)
by Yanis Zafirópulos, used under the MIT License (© 2026 Yanis Zafirópulos).
Fields were renamed to `hanzi`, `pinyin`, `english` and `hsk_level`. The traditional
characters and category fields were dropped.

## Topics

Each word also has a `topics` list (for example `["food"]`), added for this project: 481 words are tagged with one or
more of 25 everyday topics (food, drink, fruit, animals, colors, family, body, clothes, numbers, time, weather, school,
work, travel, directions, transport, house, city, sports, music, health, emotions, nature, shopping, technology).
The tags were generated from exact English meanings (e.g. "red", "dog") and then reviewed, so a few words are untagged
or tagged imperfectly. A new category created with "Start with up to 10 HSK words" gets the words tagged with its name
(or an alias such as "Pets"), then words whose English meaning contains the name. After changing this file, reload it
with `python manage.py loaddata hsk_words.json` (it updates the same rows and touches no user data).
