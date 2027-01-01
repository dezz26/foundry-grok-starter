"""Checks the compiled templates. CI compiles them first and sets TEMPLATE."""

import json
import os

import pytest

PATH = os.environ.get("TEMPLATE")
pytestmark = pytest.mark.skipif(not PATH, reason="set TEMPLATE to a compiled main.bicep")


def resources(template):
    found = template["resources"]
    for item in found.values() if isinstance(found, dict) else found:
        yield item
        if item["type"] == "Microsoft.Resources/deployments":
            yield from resources(item["properties"]["template"])


@pytest.fixture(scope="module")
def items():
    with open(PATH, encoding="utf-8") as file:
        return list(resources(json.load(file)))


def only(items, kind):
    matches = [i for i in items if i["type"] == kind]
    assert len(matches) == 1
    return matches[0]


def test_model_is_private_and_keyless(items):
    account = only(items, "Microsoft.CognitiveServices/accounts")["properties"]
    assert account["disableLocalAuth"] is True
    assert account["publicNetworkAccess"] == "Disabled"


def test_registry_has_no_admin_user(items):
    registry = only(items, "Microsoft.ContainerRegistry/registries")["properties"]
    assert registry["adminUserEnabled"] is False


def test_app_is_public_only_with_sign_in(items):
    environment = only(items, "Microsoft.App/managedEnvironments")["properties"]
    assert environment["vnetConfiguration"]["internal"] == "[not(variables('isPublic'))]"
    assert "isPublic" in only(items, "Microsoft.App/containerApps/authConfigs")["condition"]


def test_templates_never_read_keys(items):
    assert "listkeys" not in json.dumps(items).lower()
