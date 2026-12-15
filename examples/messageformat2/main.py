"""MessageFormat 2 localization rendered with Stario markup.

Run with: uv run stario watch main:bootstrap
      or: uv run stario serve main:bootstrap
"""

import json
import re
from pathlib import Path
from typing import Any

from messageformat2 import Message

import stario.responses as responses
from stario import App, Context, Route, Span, Writer
from stario.markup import html as h

HOME = Route.get("/")
DEFAULT_LOCALE = "en"
LANGUAGES = ("en", "pl")
LOCALES_DIR = Path(__file__).resolve().parent / "locales"


def load_catalog(locale: str) -> dict[str, Message]:
    """Load and parse a JSON catalog of MessageFormat 2 patterns."""
    patterns = json.loads((LOCALES_DIR / f"{locale}.json").read_text("utf-8"))
    return {key: Message(pattern) for key, pattern in patterns.items()}


CATALOGS = {locale: load_catalog(locale) for locale in LANGUAGES}


def translate(locale: str, key: str, inputs: dict[str, Any] | None = None) -> str:
    """Format a catalog message, falling back to English for missing keys."""
    message = CATALOGS[locale].get(key, CATALOGS[DEFAULT_LOCALE][key])
    return message.format(inputs or {}, locale=locale)


def select_locale(accept_language: str) -> str:
    """Choose a supported language from the browser's preference header."""
    preferences: dict[str, float] = {}
    for item in accept_language.lower().split(","):
        match = re.fullmatch(
            r"\s*([a-z]{1,8}(?:-[a-z0-9]{1,8})*|\*)"
            r"(?:\s*;\s*q=(0(?:\.\d{0,3})?|1(?:\.0{0,3})?))?\s*",
            item,
        )
        if match is None:
            continue
        language = match[1].split("-", 1)[0]
        quality = float(match[2]) if match[2] is not None else 1.0
        if language in LANGUAGES or language == "*":
            preferences[language] = max(preferences.get(language, 0.0), quality)

    for language, quality in sorted(
        preferences.items(), key=lambda item: item[1], reverse=True
    ):
        if quality == 0:
            continue
        if language == "*":
            return next(
                (supported for supported in LANGUAGES if supported not in preferences),
                DEFAULT_LOCALE,
            )
        return language
    return DEFAULT_LOCALE


def home_view(locale: str, name: str, count: int):
    def t(key: str, inputs: dict[str, Any] | None = None) -> str:
        return translate(locale, key, inputs)

    return h.HtmlDocument(
        {"lang": locale},
        h.Head(
            h.Meta({"charset": "UTF-8"}),
            h.Meta(
                {"name": "viewport", "content": "width=device-width, initial-scale=1"}
            ),
            h.Title(t("page-title")),
            h.Style("""
                :root { color-scheme: light; font-family: system-ui, sans-serif; }
                body { max-width: 42rem; margin: 0 auto; padding: 2rem;
                       line-height: 1.6; color: #172033; background: #f5f7fb; }
                main { padding: 2rem; background: white; border: 1px solid #dce2ed;
                       border-radius: 1rem; box-shadow: 0 1rem 3rem #192b4b12; }
                h1 { margin-top: 0; }
                form { display: grid; gap: .8rem; margin: 1.5rem 0; }
                label { display: grid; gap: .3rem; font-weight: 600; }
                input, select, button { font: inherit; padding: .65rem .8rem;
                                        border: 1px solid #aeb9ca; border-radius: .5rem; }
                button { color: white; background: #3156c9; border-color: #3156c9;
                         cursor: pointer; }
                section { margin-top: 1.5rem; padding: 1rem 1.25rem;
                          background: #f5f7fb; border-radius: .75rem; }
                section h2 { margin-top: 0; font-size: 1.1rem; }
            """),
        ),
        h.Body(
            h.Main(
                h.H1(t("page-title")),
                h.P(t("intro")),
                h.Form(
                    {"method": "get", "action": HOME.href()},
                    h.Label(
                        t("language-label"),
                        h.Select(
                            {"name": "lang"},
                            h.Option(
                                {"value": "en", "selected": locale == "en"},
                                "English",
                            ),
                            h.Option(
                                {"value": "pl", "selected": locale == "pl"},
                                "Polski",
                            ),
                        ),
                    ),
                    h.Label(
                        t("name-label"),
                        h.Input({"name": "name", "value": name, "maxlength": 100}),
                    ),
                    h.Label(
                        t("count-label"),
                        h.Input(
                            {
                                "name": "count",
                                "type": "number",
                                "min": 0,
                                "max": 1000000,
                                "step": 1,
                                "value": count,
                                "required": True,
                            }
                        ),
                    ),
                    h.Button({"type": "submit"}, t("update-button")),
                ),
                h.Section(
                    h.H2(t("preview-heading")),
                    h.P(t("greeting", {"name": name or t("guest-name")})),
                    h.P({"id": "items"}, t("item-count", {"count": count})),
                    h.P(t("price", {"price": 19.99})),
                ),
            ),
        ),
    )


async def home(c: Context, w: Writer) -> None:
    query = c.req.query
    requested_locale = query.get("lang", "").lower()
    locale = (
        requested_locale
        if requested_locale in LANGUAGES
        else select_locale(c.req.headers.get("accept-language", ""))
    )
    w.headers.set("content-language", locale)
    w.headers.set("vary", "Accept-Language")
    try:
        count = int(query.get("count", "3"))
        if not 0 <= count <= 1000000:
            raise ValueError
    except ValueError:
        responses.text(w, translate(locale, "invalid-count"), status=400)
        return
    name = query.get("name", "").strip()[:100]
    responses.html(w, home_view(locale, name, count))


async def bootstrap(app: App, span: Span):
    span.attr("app.name", "messageformat2")
    app.add(HOME, home)
    yield
