from html import unescape
from html.parser import HTMLParser

import pytest
from fluent.runtime import FluentBundle, FluentResource
from fluent.syntax.ast import Junk, Message
from main import LANGUAGES, LOCALES_DIR, bootstrap

from stario.testing import TestClient


def readable(text: str) -> str:
    """Ignore Fluent's bidi isolation marks when comparing visible text."""
    return unescape(text).replace("\u2068", "").replace("\u2069", "")


@pytest.mark.parametrize(
    ("locale", "count", "expected"),
    [
        ("en", 0, "You have 0 items."),
        ("en", 1, "You have 1 item."),
        ("en", 2, "You have 2 items."),
        ("en", 1234, "You have 1,234 items."),
        ("pl", 0, "Masz 0 elementów."),
        ("pl", 1, "Masz 1 element."),
        ("pl", 2, "Masz 2 elementy."),
        ("pl", 5, "Masz 5 elementów."),
        ("pl", 12, "Masz 12 elementów."),
        ("pl", 22, "Masz 22 elementy."),
        ("pl", 1234, "Masz 1\u00a0234 elementy."),
    ],
)
async def test_localized_counts(locale, count, expected):
    async with TestClient(bootstrap) as client:
        page = await client.get(
            "/", headers={"Accept-Language": locale}, params={"count": count}
        )
        assert page.status_code == 200
        assert page.headers.get("content-language") == locale
        assert f'<html lang="{locale}">' in page.text
        assert expected in readable(page.text)


async def test_selection_fallback_and_independent_requests():
    async with TestClient(bootstrap) as client:
        polish = await client.get(
            "/", headers={"Accept-Language": "pl"}, params={"name": "Ada"}
        )
        assert "Cześć, Ada!" in readable(polish.text)
        assert "Stario mówi językiem Fluent" in polish.text
        assert 'name="lang"' not in polish.text
        assert 'id="fallback" lang="en"' in polish.text
        assert "This message is available in English" in polish.text

        for headers in (
            {},
            {"Accept-Language": "unknown"},
            {"Accept-Language": "../../pl"},
        ):
            english = await client.get("/", headers=headers)
            assert english.status_code == 200
            assert english.headers.get("content-language") == "en"
            assert "Hello, guest!" in readable(english.text)
            assert "Stario speaks Fluent" in english.text


@pytest.mark.parametrize("count", ["", "abc", "1.5", "-1", "1000001"])
async def test_invalid_count_is_localized(count):
    async with TestClient(bootstrap) as client:
        response = await client.get(
            "/", headers={"Accept-Language": "pl"}, params={"count": count}
        )
        assert response.status_code == 400
        assert response.headers.get("content-language") == "pl"
        assert "accept-language" in (response.headers.get("vary") or "").lower()
        assert response.text == "Wpisz liczbę całkowitą od 0 do 1000000."


async def test_name_is_escaped_in_text_and_form_value():
    name = '<script>alert("x")</script>&'

    class FormParser(HTMLParser):
        name_value = None
        scripts = 0

        def handle_starttag(self, tag, attrs):
            attributes = dict(attrs)
            if tag == "input" and attributes.get("name") == "name":
                self.name_value = attributes.get("value")
            if tag == "script":
                self.scripts += 1

    async with TestClient(bootstrap) as client:
        page = await client.get("/", params={"name": name})
        assert page.status_code == 200
        assert "&lt;script&gt;" in page.text
        assert f"Hello, {name}!" in readable(page.text)
        parser = FormParser()
        parser.feed(page.text)
        assert parser.name_value == name
        assert parser.scripts == 0


@pytest.mark.parametrize("locale", LANGUAGES)
def test_resources_parse_and_format_without_errors(locale):
    resource = FluentResource((LOCALES_DIR / locale / "main.ftl").read_text("utf-8"))
    assert not any(isinstance(entry, Junk) for entry in resource.body)
    bundle = FluentBundle([locale])
    bundle.add_resource(resource)
    for entry in resource.body:
        if isinstance(entry, Message):
            message = bundle.get_message(entry.id.name)
            assert message.value is not None
            _, errors = bundle.format_pattern(
                message.value, {"name": "Ada", "count": 2}
            )
            assert not errors, (entry.id.name, errors)


async def test_resources_load_from_another_working_directory(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    async with TestClient(bootstrap) as client:
        page = await client.get("/", headers={"Accept-Language": "pl"})
        assert page.status_code == 200
        assert "Stario mówi językiem Fluent" in page.text


@pytest.mark.parametrize(
    ("header", "locale"),
    [
        ("", "en"),
        ("pl-PL,pl;q=0.9,en;q=0.8", "pl"),
        ("en-US,en;q=0.9,pl;q=0.8", "en"),
        ("en;q=0.2,pl;q=0.9", "pl"),
        ("pl;q=0.2,en;q=0.9", "en"),
        ("de,pl;q=0.8,en;q=0.5", "pl"),
        ("pl,en", "pl"),
        ("en,pl", "en"),
        ("PL-pl ; Q=0.9, en;q=0.5", "pl"),
        ("pl;q=0,en;q=0.5", "en"),
        ("*", "en"),
        ("en;q=0,*;q=0.5", "pl"),
        ("pl;q=0,*;q=0.5", "en"),
        ("en;q=0.1,*;q=0.8", "pl"),
        ("pl;q=0.9,*;q=0.5", "pl"),
        ("pl;q=0,en;q=0", "en"),
        ("de,fr;q=0.8", "en"),
        ("pl;q=invalid,en", "en"),
        ("en;q=2,pl;q=0.5", "pl"),
        ("en;q=-1,pl;q=0.5", "pl"),
        ("en;q=nan,pl;q=0.5", "pl"),
        ("en;q=0.1234,pl;q=0.1", "pl"),
        ("../../pl,en", "en"),
    ],
)
async def test_accept_language_negotiation(header, locale):
    async with TestClient(bootstrap) as client:
        page = await client.get("/", headers={"Accept-Language": header})
        assert page.status_code == 200
        assert page.headers.get("content-language") == locale
        assert f'<html lang="{locale}">' in page.text
        assert "accept-language" in (page.headers.get("vary") or "").lower()


async def test_language_query_does_not_override_header():
    async with TestClient(bootstrap) as client:
        page = await client.get(
            "/", headers={"Accept-Language": "pl"}, params={"lang": "en"}
        )
        assert page.headers.get("content-language") == "pl"
        assert "Stario mówi językiem Fluent" in page.text
