# Jinja and Fluent

A shared live counter combining Jinja templates, Fluent localization, Datastar,
SSE, and an in-process Relay. Tabs share the count and can use different languages.

## Run

```bash
git clone https://github.com/bobowski/stario.git
cd stario/examples/jinja-fluent
uv sync
uv run stario watch main:bootstrap
```

Open http://127.0.0.1:8000 in two tabs. Choose **Polski** in one and submit
the language form. Click **Add one** or **Dodaj jeden**: both counters update,
each in its chosen language. **Reset** or **Wyzeruj** resets both counters.
The language is stored in the URL, so a localized page can be bookmarked.

The Datastar module loads from a pinned CDN URL and requires internet access.
The counter lives in one server process and resets when it restarts.

## Integration

[`main.py`](main.py) creates a `FluentLocalization` for each supported language
during bootstrap. Each page request and SSE subscription selects a localization
from `lang`; missing or unsupported codes use `en-US`.

The selected `format_value` method is passed to Jinja as `t` for each render.
Templates call it directly, including numeric arguments:

```jinja
{{ t("counter-value", {"count": count}) }}
```

The count remains an integer so Fluent chooses plural forms and formats numbers.
The translator is passed through template context, keeping concurrent requests
and subscriptions independent. Jinja autoescaping and `StrictUndefined` are
enabled. Fluent messages are plain text and are escaped by Jinja; Unicode
isolation around interpolated values is preserved.

[`home.html.jinja`](templates/home.html.jinja) includes
[`counter.html.jinja`](templates/counter.html.jinja) for the initial page. The
same fragment is rendered for SSE updates, using the subscription's locale.
The subscription URL includes `lang`, so reconnects retain the chosen language
and receive the current count immediately. Only `id="counter"` is patched;
the subscription remains on the outer `main` element. Datastar expressions use
`tojson` inside single-quoted HTML attributes for their URLs.

[`locales/en-US/main.ftl`](locales/en-US/main.ftl) and
[`locales/pl/main.ftl`](locales/pl/main.ftl) contain the UI text. Polish falls
back to English for the deliberately untranslated `fallback-message`, whose
paragraph has `lang="en-US"`. The page and stream set `Content-Language`, and
the document sets `lang` to the selected locale.

Template and resource paths are relative to `main.py`. Restart the server after
editing Fluent resources when using `stario serve`.

| Route | Purpose |
|-------|---------|
| `GET /?lang=pl` | Render the page and counter in Polish |
| `GET /subscribe?lang=pl` | Stream the current counter and later updates in Polish |
| `POST /increment` | Increment the shared count and notify all subscribers |
| `POST /reset` | Reset the shared count and notify all subscribers |

See [jinja](../jinja/) and [fluent](../fluent/) for the individual integrations.

## Test

```bash
uv run pytest
```

Tests cover simultaneous English and Polish subscribers, reset and reconnect,
locale and message fallback, plural forms, number formatting, template escaping,
and resource validity.
