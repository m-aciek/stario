# Fluent localization

A proof of concept using [python-fluent](https://github.com/projectfluent/python-fluent)
(`fluent.runtime`) with Stario markup. A GET form changes the language, name,
and item count. It works without JavaScript.

## Run

```bash
git clone https://github.com/bobowski/stario.git
cd stario/examples/fluent
uv sync
uv run stario watch main:bootstrap
```

Open http://127.0.0.1:8000. Select **Polski** and try counts **1**, **2**,
**5**, **12**, and **22** to see Polish plural forms. Try **1234** to see
locale-aware number formatting. The form keeps its values in the URL, so
previews can be bookmarked or opened in separate tabs with different languages.

## Integration

- [`main.py`](main.py) creates one `FluentLocalization` per supported locale
  during app bootstrap. Each request selects its own localization from `lang`.
  Missing or unsupported language codes use `en-US`; this example does not
  negotiate `Accept-Language` or persist a language cookie.
- [`locales/en-US/main.ftl`](locales/en-US/main.ftl) and
  [`locales/pl/main.ftl`](locales/pl/main.ftl) contain the UI text, variables,
  and plural rules. Python passes the item count as an integer; Fluent chooses
  the plural variant and formats numbers.
- The Polish localization uses `en-US` as its fallback. `fallback-message`
  deliberately exists only in English, so the Polish page demonstrates a
  missing translation without showing a message ID. If a message is missing
  from every locale, Fluent returns its ID.
- `format_value()` returns plain text, which Stario escapes when used as a
  markup child or attribute. Translations and names are never treated as HTML.
  Fluent's default Unicode isolation around interpolated values is preserved.
- The response sets `Content-Language` and the document's `lang`. The English
  fallback paragraph has its own `lang`. Counts outside 0–1000000 or invalid
  integers return a localized HTTP 400 response. Names are limited to 100
  characters.

Resource paths are relative to `main.py`, so loading does not depend on the
working directory. Fluent caches resources; `stario watch` restarts the app
when `.ftl` files change. With `stario serve`, restart it manually after edits.

See the upstream [runtime usage guide](https://projectfluent.org/python-fluent/fluent.runtime/stable/usage.html)
for variables, fallback chains, and formatting options. The integration is
entirely in this example; Fluent is an example dependency.

## Test

```bash
uv run pytest
```

Tests cover language selection, plural forms, number formatting, message
fallback, input validation, HTML escaping, and resource validity.
