"""Shared counter with Jinja templates, Fluent translations, and live SSE updates.

Run with: uv run python -m main
"""

from pathlib import Path

from fluent.runtime import FluentLocalization, FluentResourceLoader
from jinja2 import Environment, FileSystemLoader, StrictUndefined

from stario import App, Context, Relay, Route, SafeString, Span, Writer, serve
from stario.datastar import DATASTAR_CDN_URL, SSE

HOME = Route("GET /")
SUBSCRIBE = Route("GET /subscribe")
INCREMENT = Route("POST /increment")
RESET = Route("POST /reset")
DEFAULT_LOCALE = "en-US"
LANGUAGES = {"en-US": "English", "pl": "Polski"}
BASE_DIR = Path(__file__).resolve().parent

templates = Environment(
    loader=FileSystemLoader(BASE_DIR / "templates"),
    autoescape=True,
    undefined=StrictUndefined,
)


def request_locale(c: Context) -> str:
    requested = c.req.query.get("lang", DEFAULT_LOCALE)
    return requested if requested in LANGUAGES else DEFAULT_LOCALE


async def bootstrap(app: App, span: Span):
    span.attr("app.name", "jinja-fluent")
    loader = FluentResourceLoader(str(BASE_DIR / "locales" / "{locale}"))
    localizations = {
        locale: FluentLocalization(
            [locale] if locale == DEFAULT_LOCALE else [locale, DEFAULT_LOCALE],
            ["main.ftl"],
            loader,
        )
        for locale in LANGUAGES
    }
    count = 0
    relay = Relay[None]()

    async def home(c: Context, w: Writer) -> None:
        locale = request_locale(c)
        w.headers.set("content-language", locale)
        page = templates.get_template("home.html.jinja").render(
            # Pass the translator per render, never through shared globals.
            t=localizations[locale].format_value,
            locale=locale,
            default_locale=DEFAULT_LOCALE,
            languages=LANGUAGES,
            home_url=HOME.href(),
            count=count,
            datastar_url=DATASTAR_CDN_URL,
            subscribe_url=SUBSCRIBE.href(query={"lang": locale}),
            increment_url=INCREMENT.href(),
            reset_url=RESET.href(),
        )
        w.html(SafeString(page))

    async def subscribe(c: Context, w: Writer) -> None:
        locale = request_locale(c)
        t = localizations[locale].format_value
        w.headers.set("content-language", locale)

        def counter_view() -> str:
            return templates.get_template("counter.html.jinja").render(t=t, count=count)

        # Subscribe before rendering so an update cannot fall into a gap.
        async with relay.subscribe("counter") as live:
            sse = SSE(w)
            sse.patch_elements(SafeString(counter_view()))
            async for _ in c.alive(live):
                sse.patch_elements(SafeString(counter_view()))

    async def increment(c: Context, w: Writer) -> None:
        nonlocal count
        count += 1
        relay.publish("counter", None)
        w.empty()

    async def reset(c: Context, w: Writer) -> None:
        nonlocal count
        count = 0
        relay.publish("counter", None)
        w.empty()

    app.add(HOME, home)
    app.add(SUBSCRIBE, subscribe)
    app.add(INCREMENT, increment)
    app.add(RESET, reset)
    yield


if __name__ == "__main__":
    import asyncio

    asyncio.run(serve(bootstrap))
