"""Shared credential-store test fixtures (temp config dir + fake keyring)."""

from __future__ import annotations

import io
import os
import stat
import tempfile
import unittest
import unittest.mock
from contextlib import redirect_stderr, redirect_stdout

from skillrack_cli import cli, credentials, session
from skillrack_cli.credentials import keyring_backend as credentials_keyring


class FakeKeyring:
    def __init__(self) -> None:
        self.store: dict[tuple[str, str], str] = {}
        self.backend_class = type(
            "Keyring", (), {"__module__": "keyring.backends.SecretService"}
        )
        self.deleted: list[str] = []

    def get_password(self, service: str, user: str) -> str | None:
        return self.store.get((service, user))

    def set_password(self, service: str, user: str, password: str) -> None:
        self.store[(service, user)] = password

    def delete_password(self, service: str, user: str) -> None:
        if (service, user) not in self.store:
            raise KeyError(user)
        del self.store[(service, user)]
        self.deleted.append(user)

    def get_keyring(self):
        return self.backend_class()


class CredentialStoreBase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self._env = dict(os.environ)
        os.environ["SKILLRACK_CONFIG_DIR"] = self._tmp.name
        os.environ.pop("SKILLRACK_CREDENTIAL_STORE", None)
        os.environ.pop("SKILLRACK_PASSWORD", None)
        self._old_kr = credentials_keyring._keyring
        self.fake = FakeKeyring()
        credentials_keyring._keyring = lambda: self.fake  # type: ignore[assignment]

    def tearDown(self) -> None:
        credentials_keyring._keyring = self._old_kr  # type: ignore[assignment]
        os.environ.clear()
        os.environ.update(self._env)
        self._tmp.cleanup()

    def keyring_unavailable(self) -> None:
        def boom():
            raise ImportError("no keyring backend")

        credentials_keyring._keyring = boom  # type: ignore[assignment]


class _DummyClient:
    pass


def _login_args():
    import argparse

    return argparse.Namespace(
        user="113224041083@vec", password_stdin=True,
        no_confirm=False, debug=False,
    )


def _ns():
    import argparse

    return argparse.Namespace()
