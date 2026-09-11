# Fluent localization

A proof of concept using [python-fluent](https://github.com/projectfluent/python-fluent)
(`fluent.runtime`) with Stario markup. The browser's `Accept-Language` header
selects the language; a GET form changes the name and item count. It works
without JavaScript.

## Run

```bash
git clone https://github.com/bobowski/stario.git
cd stario/examples/fluent
uv sync
uv run stario watch main:bootstrap
```

Open http://127.0.0.1:8000. Set Polish as your browser's preferred language
and try counts **1**, **2**, **5**, **12**, and **22** to see Polish plural forms.
Try **1234** to see
locale-aware number formatting. The form keeps its values in the URL, so
names and counts can be bookmarked. To try a language directly:

```bash
curl -H 'Accept-Language: pl-PL,pl;q=0.9,en;q=0.8' 'http://127.0.0.1:8000/?count=22'
```

## Integration

- [`main.py`](main.py) creates a `FluentLocalization` for each request using
  `Accept-Language`. It supports `en` and `pl`, maps regional tags such as
  `pl-PL` to their base language, and ranks preferences by quality (`q`), using
  header order for ties. Wildcards select a language without an explicit
  preference. Invalid entries are ignored; zero-quality entries are excluded
  from negotiation. If no supported language can be selected, the demo serves
  English. There is no language query override or cookie.
- [`locales/en/main.ftl`](locales/en/main.ftl) and
  [`locales/pl/main.ftl`](locales/pl/main.ftl) contain the UI text, variables,
  and plural rules. Python passes the item count as an integer; Fluent chooses
  the plural variant and formats numbers.
- The Polish localization uses `en` as its fallback. `fallback-message`
  deliberately exists only in English, so the Polish page demonstrates a
  missing translation without showing a message ID. If a message is missing
  from every locale, Fluent returns its ID.
- `format_value()` returns plain text, which Stario escapes when used as a
  markup child or attribute. Translations and names are never treated as HTML.
  Fluent's default Unicode isolation around interpolated values is preserved.
- The response sets `Content-Language`, `Vary: Accept-Language`, and the
  document's `lang`. The English fallback paragraph has its own `lang`.
  Counts outside 0–1000000 or invalid
  integers return a localized HTTP 400 response. Names are limited to 100
  characters.

Resource paths are relative to `main.py`, so loading does not depend on the
working directory. Each request loads its own localization resources, so edits
are visible on the next request. No shared localization state is kept.

See the upstream [runtime usage guide](https://projectfluent.org/python-fluent/fluent.runtime/stable/usage.html)
for variables, fallback chains, and formatting options. The integration is
entirely in this example; Fluent is an example dependency.

## Test

```bash
uv run pytest
```

Tests cover header negotiation, request isolation, plural forms, number
formatting, message fallback, input validation, HTML escaping, and resource validity.
