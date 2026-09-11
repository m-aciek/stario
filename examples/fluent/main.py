"""Fluent messages rendered with Stario markup.

Run with: uv run stario watch main:bootstrap
      or: uv run stario serve main:bootstrap
"""

from pathlib import Path

from fluent.runtime import FluentLocalization, FluentResourceLoader

import stario.responses as responses
from stario import App, Context, Route, Span, Writer
from stario.markup import html as h

HOME = Route.get("/")
DEFAULT_LOCALE = "en"
LANGUAGES = {"en": "English", "pl": "Polski"}
LOCALES_DIR = Path(__file__).resolve().parent / "locales"


class Localizations:
    """Shared localizations for this demo process."""

    def __init__(self) -> None:
        loader = FluentResourceLoader(str(LOCALES_DIR / "{locale}"))
        self.localizations = {
            locale: FluentLocalization(
                [locale] if locale == DEFAULT_LOCALE else [locale, DEFAULT_LOCALE],
                ["main.ftl"],
                loader,
            )
            for locale in LANGUAGES
        }


def home_view(l10n: FluentLocalization, locale: str, name: str, count: int):
    t = l10n.format_value
    return h.HtmlDocument(
        {"lang": locale},
        h.Head(
            h.Meta({"charset": "UTF-8"}),
            h.Meta(
                {"name": "viewport", "content": "width=device-width, initial-scale=1"}
            ),
            h.Title(t("page-title")),
            h.Style("""
                body { font-family: system-ui; max-width: 40rem;
                       margin: 0 auto; padding: 2rem; line-height: 1.6; }
                form { display: grid; gap: .75rem; }
                label { display: grid; gap: .25rem; }
                input, select, button { font: inherit; padding: .5rem; }
                section { margin-top: 2rem; padding: 1rem;
                          border: 1px solid #888; border-radius: .5rem; }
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
                            *(
                                h.Option(
                                    {
                                        "value": code,
                                        "selected": code == locale,
                                        "lang": code,
                                    },
                                    label,
                                )
                                for code, label in LANGUAGES.items()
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
                    h.P(
                        {"id": "greeting"},
                        t("greeting", {"name": name or t("guest-name")}),
                    ),
                    # Pass numbers as numbers: Fluent selects the plural form
                    # and formats the value according to the message's locale.
                    h.P({"id": "items"}, t("item-count", {"count": count})),
                ),
                h.Section(
                    h.H2(t("fallback-heading")),
                    # This message intentionally exists only in en.
                    h.P(
                        {"id": "fallback", "lang": DEFAULT_LOCALE},
                        t("fallback-message"),
                    ),
                ),
            ),
        ),
    )


def home(state: Localizations):
    async def handler(c: Context, w: Writer) -> None:
        query = c.req.query
        requested_locale = query.get("lang", DEFAULT_LOCALE)
        # Only supported locales reach the loader; selection is per request.
        locale = requested_locale if requested_locale in LANGUAGES else DEFAULT_LOCALE
        l10n = state.localizations[locale]
        w.headers.set("content-language", locale)
        try:
            count = int(query.get("count", "1"))
            if not 0 <= count <= 1000000:
                raise ValueError
        except ValueError:
            responses.text(w, l10n.format_value("invalid-count"), status=400)
            return
        name = query.get("name", "").strip()[:100]
        responses.html(w, home_view(l10n, locale, name, count))

    return handler


async def bootstrap(app: App, span: Span):
    span.attr("app.name", "fluent")
    state = Localizations()

    app.add(HOME, home(state))
    yield
