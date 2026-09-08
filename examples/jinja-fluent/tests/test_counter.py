import asyncio
from html import unescape

import pytest
from fluent.runtime import (
    FluentBundle,
    FluentLocalization,
    FluentResource,
    FluentResourceLoader,
)
from fluent.syntax.ast import Junk, Message
from jinja2 import UndefinedError
from main import BASE_DIR, LANGUAGES, bootstrap, templates

from stario.testing import TestClient


def readable(text: str) -> str:
    """Ignore Fluent's bidi isolation marks when comparing visible text."""
    return unescape(text).replace("\u2068", "").replace("\u2069", "")


async def test_shared_counter_keeps_each_subscribers_language():
    async with TestClient(bootstrap) as client:
        async with (
            client.stream("GET", "/subscribe?lang=en-US") as english,
            client.stream("GET", "/subscribe?lang=pl") as polish,
            asyncio.timeout(5),
        ):
            assert english.headers.get("content-language") == "en-US"
            assert polish.headers.get("content-language") == "pl"
            streams = [english.iter_events(), polish.iter_events()]

            async def expect_counts(en_text, pl_text):
                for events, expected in zip(streams, (en_text, pl_text), strict=True):
                    event = await anext(events)
                    assert event["event"] == "datastar-patch-elements"
                    assert 'id="counter"' in event["data"]
                    assert expected in readable(event["data"])
                    assert "<main" not in event["data"]

            await expect_counts(
                "The button has been clicked 0 times.", "Zarejestrowano 0 kliknięć."
            )
            for count, ending in ((1, "kliknięcie"), (2, "kliknięcia")):
                assert (await client.post("/increment")).status_code == 204
                times = "time" if count == 1 else "times"
                await expect_counts(
                    f"The button has been clicked {count} {times}.",
                    f"Zarejestrowano {count} {ending}.",
                )
                # Rendering another page must not change existing subscriptions.
                page = await client.get("/?lang=pl")
                assert f"Zarejestrowano {count} {ending}." in readable(page.text)
            assert (await client.post("/reset")).status_code == 204
            await expect_counts(
                "The button has been clicked 0 times.", "Zarejestrowano 0 kliknięć."
            )

        await client.post("/increment")
        async with client.stream("GET", "/subscribe?lang=pl") as reconnected:
            async with asyncio.timeout(5):
                event = await anext(reconnected.iter_events())
                assert "Zarejestrowano 1 kliknięcie." in readable(event["data"])

    async with TestClient(bootstrap) as fresh:
        page = await fresh.get("/")
        assert "The button has been clicked 0 times." in readable(page.text)


async def test_page_language_selection_and_message_fallback():
    async with TestClient(bootstrap) as client:
        page = await client.get("/?lang=pl")
        assert page.status_code == 200
        assert "text/html" in page.headers.get("content-type", "")
        assert page.headers.get("content-language") == "pl"
        assert '<html lang="pl">' in page.text
        assert '<option value="pl" lang="pl" selected>' in page.text
        assert '@get("/subscribe?lang=pl"' in page.text
        assert "Wspólny licznik" in page.text
        assert "Zarejestrowano 0 kliknięć." in readable(page.text)
        assert 'id="fallback" lang="en-US"' in page.text
        assert "This message is available in English" in page.text

        english = await client.get("/?lang=en-US")
        assert '<html lang="en-US">' in english.text
        assert '@get("/subscribe?lang=en-US"' in english.text
        assert "The button has been clicked 0 times." in readable(english.text)


@pytest.mark.parametrize("query", ["", "?lang=unknown", "?lang=../../pl"])
async def test_default_locale_on_pages_and_streams(query):
    async with TestClient(bootstrap) as client:
        page = await client.get(f"/{query}")
        assert page.status_code == 200
        assert page.headers.get("content-language") == "en-US"
        assert '<html lang="en-US">' in page.text
        assert "Shared counter" in page.text
        async with client.stream("GET", f"/subscribe{query}") as stream:
            async with asyncio.timeout(5):
                assert stream.headers.get("content-language") == "en-US"
                event = await anext(stream.iter_events())
                assert "The button has been clicked 0 times." in readable(event["data"])


@pytest.mark.parametrize(
    ("locale", "count", "expected"),
    [
        ("en-US", 1, "The button has been clicked 1 time."),
        ("en-US", 1234, "The button has been clicked 1,234 times."),
        ("pl", 1, "Zarejestrowano 1 kliknięcie."),
        ("pl", 2, "Zarejestrowano 2 kliknięcia."),
        ("pl", 5, "Zarejestrowano 5 kliknięć."),
        ("pl", 12, "Zarejestrowano 12 kliknięć."),
        ("pl", 22, "Zarejestrowano 22 kliknięcia."),
        ("pl", 1234, "Zarejestrowano 1\u00a0234 kliknięcia."),
    ],
)
def test_fragment_plural_forms_and_number_formatting(locale, count, expected):
    l10n = FluentLocalization(
        [locale],
        ["main.ftl"],
        FluentResourceLoader(str(BASE_DIR / "locales" / "{locale}")),
    )
    fragment = templates.get_template("counter.html.jinja").render(
        t=l10n.format_value, count=count
    )
    assert expected in readable(fragment)


def test_translations_are_escaped_and_context_is_required(tmp_path):
    (tmp_path / "main.ftl").write_text(
        'counter-value = <script>alert("x")</script> & { $count }', encoding="utf-8"
    )
    l10n = FluentLocalization(
        ["en-US"], ["main.ftl"], FluentResourceLoader(str(tmp_path))
    )
    fragment = templates.get_template("counter.html.jinja")
    rendered = fragment.render(t=l10n.format_value, count=2)
    assert "<script>" not in rendered
    assert "&lt;script&gt;" in rendered
    assert "&amp;" in rendered
    with pytest.raises(UndefinedError):
        fragment.render(count=2)


@pytest.mark.parametrize("locale", LANGUAGES)
def test_resources_parse_and_format_without_errors(locale):
    resource = FluentResource(
        (BASE_DIR / "locales" / locale / "main.ftl").read_text("utf-8")
    )
    assert not any(isinstance(entry, Junk) for entry in resource.body)
    bundle = FluentBundle([locale])
    bundle.add_resource(resource)
    for entry in resource.body:
        if isinstance(entry, Message):
            message = bundle.get_message(entry.id.name)
            assert message.value is not None
            _, errors = bundle.format_pattern(message.value, {"count": 2})
            assert not errors, (entry.id.name, errors)


async def test_templates_and_resources_load_from_another_directory(
    monkeypatch, tmp_path
):
    monkeypatch.chdir(tmp_path)
    async with TestClient(bootstrap) as client:
        page = await client.get("/?lang=pl")
        assert page.status_code == 200
        assert "Wspólny licznik" in page.text
