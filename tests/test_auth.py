"""Plugin tests."""

import os
from collections.abc import Callable, Generator
from pathlib import Path
from typing import Any

import pytest
from cmem.cmempy.workspace.projects.resources.resource import get_resource_response
from cmem_client.models.dataset import Dataset, DatasetData
from cmem_client.models.project import Project
from cmem_client.repositories.protocols.import_item import ImportConflictPolicy
from cmem_plugin_base.dataintegration.client import get_client
from cmem_plugin_base.dataintegration.context import ExecutionContext
from cmem_plugin_base.dataintegration.discovery import discover_plugins
from cmem_plugin_base.dataintegration.parameter.password import Password, PasswordParameterType
from cmem_plugin_base.testing import TestExecutionContext, TestSystemContext
from requests_oauthlib import OAuth2Session

from cmem_plugin_auth.workflow.auth import CLIENT_CREDENTIALS, PASSWORD_GRANT, OAuth2

needs_cmem = pytest.mark.skipif(
    os.environ.get("CMEM_BASE_URI", "") == "", reason="Needs CMEM configuration"
)

PROJECT_NAME = "auth_test_project"
DATASET_NAME = "sample_dataset"
RESOURCE_NAME = "sample_dataset.txt"
DATASET_TYPE = "text"

ENDPOINT = "https://example.org/token"
CLIENT_PLAIN = "plain-of-the-client"
USER_PLAIN = "plain-of-the-user"
ISSUED = "issued-by-the-endpoint"
ENCRYPTION_PREFIX = "encrypted:"


class PrefixSystemContext(TestSystemContext):
    """System context with a visible encryption

    TestSystemContext hands values back unchanged, which would not show whether a
    secret was decrypted before use.
    """

    def encrypt(self, value: str) -> str:
        """Encrypt a value."""
        return f"{ENCRYPTION_PREFIX}{value}"

    def decrypt(self, value: str) -> str:
        """Decrypt a value."""
        return value.removeprefix(ENCRYPTION_PREFIX)


def as_password(value: str) -> Password:
    """Provide a value the way DataIntegration hands over a password parameter."""
    system = PrefixSystemContext()
    return Password(system.encrypt(value), system)


@pytest.fixture
def token_request(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    """Replace the token request and provide the arguments it was called with."""
    arguments: dict[str, Any] = {}

    def fetch_token(_: OAuth2Session, **kwargs: str) -> dict[str, str]:
        arguments.update(kwargs)
        return {"access_token": ISSUED}

    monkeypatch.setattr(OAuth2Session, "fetch_token", fetch_token)
    return arguments


@pytest.fixture
def setup(tmp_path: Path) -> Generator[None, Any]:
    """Provide the DI build project incl. assets."""
    client = get_client(TestExecutionContext())

    project = Project(name=PROJECT_NAME)
    client.projects.create_item(project)

    dataset = Dataset(
        id=DATASET_NAME,
        project_id=PROJECT_NAME,
        data=DatasetData(type=DATASET_TYPE, parameters={"file": RESOURCE_NAME}),
    )
    client.datasets.create_item(dataset)

    resource_file = tmp_path / RESOURCE_NAME
    resource_file.write_text("auth plugin sample file.")
    client.files.import_item(
        path=resource_file,
        key=f"{PROJECT_NAME}:{RESOURCE_NAME}",
        on_conflict=ImportConflictPolicy.REPLACE,
    )
    yield None
    client.projects.delete_item(PROJECT_NAME)


@needs_cmem
@pytest.mark.usefixtures("setup")
def test_integration_placeholder() -> None:
    """Placeholder to write integration testcase with cmem"""
    with get_resource_response(PROJECT_NAME, RESOURCE_NAME) as response:
        assert response.text != ""


def test_dummy() -> None:
    """Dummy test to avoid pytest to run amok in case no cmem is available."""


def test_secrets_are_password_parameters() -> None:
    """Client Secret and Password are encrypted, all other parameters are not."""
    result = discover_plugins("cmem_plugin_auth")
    assert not result.errors
    assert len(result.plugins) == 1
    secrets = {
        parameter.name
        for parameter in result.plugins[0].parameters
        if isinstance(parameter.param_type, PasswordParameterType)
    }
    assert secrets == {"oauth_client_secret", "password"}


@pytest.mark.parametrize("grant_type", [CLIENT_CREDENTIALS, PASSWORD_GRANT])
@pytest.mark.parametrize("wrap", [str, as_password], ids=["plain", "encrypted"])
def test_secrets_reach_the_token_request(
    token_request: dict[str, Any], grant_type: str, wrap: Callable[[str], str | Password]
) -> None:
    """The token request gets the plain secrets, however they were handed over."""
    plugin = OAuth2(
        oauth_grant_type=grant_type,
        oauth_token_url=ENDPOINT,
        oauth_client_id="the-client",
        oauth_client_secret=wrap(CLIENT_PLAIN),
        user_name="the-user",
        password=wrap(USER_PLAIN),
    )
    plugin.execute(inputs=(), context=ExecutionContext())
    assert token_request["client_secret"] == CLIENT_PLAIN
    assert token_request["password"] == USER_PLAIN


def test_empty_secrets_reach_the_token_request_empty(token_request: dict[str, Any]) -> None:
    """A secret left blank arrives as a password and is sent as an empty string."""
    plugin = OAuth2(
        oauth_grant_type=CLIENT_CREDENTIALS,
        oauth_token_url=ENDPOINT,
        oauth_client_id="the-client",
        oauth_client_secret=as_password(CLIENT_PLAIN),
        user_name="",
        password=Password("", PrefixSystemContext()),
    )
    plugin.execute(inputs=(), context=ExecutionContext())
    assert token_request["password"] == ""


@pytest.mark.usefixtures("token_request")
def test_access_token_is_handed_over_as_plain_string() -> None:
    """The config port contract: one entity with the token as `oauth_access_token`."""
    plugin = OAuth2(
        oauth_grant_type=CLIENT_CREDENTIALS,
        oauth_token_url=ENDPOINT,
        oauth_client_id="the-client",
        oauth_client_secret=as_password(CLIENT_PLAIN),
        user_name="",
        password="",
    )
    result = plugin.execute(inputs=(), context=ExecutionContext())
    entities = list(result.entities)
    assert [path.path for path in result.schema.paths] == ["oauth_access_token"]
    assert len(entities) == 1
    assert entities[0].values == [[ISSUED]]
