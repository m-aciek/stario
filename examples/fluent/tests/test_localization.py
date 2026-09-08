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
        ("en-US", 0, "You have 0 items."),
        ("en-US", 1, "You have 1 item."),
        ("en-US", 2, "You have 2 items."),
        ("en-US", 1234, "You have 1,234 items."),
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
        page = await client.get("/", params={"lang": locale, "count": count})
        assert page.status_code == 200
        assert page.headers.get("content-language") == locale
        assert f'<html lang="{locale}">' in page.text
        assert expected in readable(page.text)


async def test_selection_fallback_and_independent_requests():
    async with TestClient(bootstrap) as client:
        polish = await client.get("/", params={"lang": "pl", "name": "Ada"})
        assert "Cześć, Ada!" in readable(polish.text)
        assert "Stario mówi językiem Fluent" in polish.text
        assert '<option value="pl" selected lang="pl">' in polish.text
        assert 'id="fallback" lang="en-US"' in polish.text
        assert "This message is available in English" in polish.text

        for params in ({}, {"lang": "unknown"}, {"lang": "../../pl"}):
            english = await client.get("/", params=params)
            assert english.status_code == 200
            assert english.headers.get("content-language") == "en-US"
            assert "Hello, guest!" in readable(english.text)
            assert "Stario speaks Fluent" in english.text


@pytest.mark.parametrize("count", ["", "abc", "1.5", "-1", "1000001"])
async def test_invalid_count_is_localized(count):
    async with TestClient(bootstrap) as client:
        response = await client.get("/", params={"lang": "pl", "count": count})
        assert response.status_code == 400
        assert response.headers.get("content-language") == "pl"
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
        page = await client.get("/", params={"lang": "pl"})
        assert page.status_code == 200
        assert "Stario mówi językiem Fluent" in page.text
