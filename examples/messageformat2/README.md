# MessageFormat 2 localization

A small English and Polish localization demo using
[messageformat2](https://github.com/tomasr8/messageformat2) with Stario markup.
Choose a language, enter a name and a count, then submit to see the translated
page, plural form, and locale-aware currency formatting. The selected language
is kept in the URL, so each version can be bookmarked or shared.

## Run

```bash
git clone https://github.com/bobowski/stario.git
cd stario/examples/messageformat2
uv sync
uv run stario watch main:bootstrap
```

Open http://127.0.0.1:8000. Try counts **1**, **2**, **5**, **12**, and **22**
to compare English and Polish plural categories. To open Polish directly:

```text
http://127.0.0.1:8000/?lang=pl&count=22
```

## Integration

- [`main.py`](main.py) loads catalogs relative to the example directory and
  parses each pattern once with `Message`. `Message.format()` receives the
  selected locale for plural selection and number formatting.
- [`locales/en.json`](locales/en.json) and [`locales/pl.json`](locales/pl.json)
  contain the UI strings as MessageFormat 2 patterns. The plural message uses
  `one` and fallback in English, plus `one`, `few`, `many`, and `other` in Polish.
- The language selector uses a GET form. A valid `lang` query parameter takes
  priority; otherwise the app chooses the first supported language in
  `Accept-Language`, then falls back to English. The response sets
  `Content-Language`, `Vary: Accept-Language`, and the document's `lang`.
- JSON is only the demo's small catalog format: the upstream library formats
  MessageFormat 2 patterns and does not provide a standardized catalog loader.
  Add translations by adding pattern strings to the locale JSON files.

The form works without JavaScript. Message text and interpolated values are
plain text and Stario escapes them when rendering HTML. Counts outside
0–1000000 or invalid integers return a localized HTTP 400 response.
