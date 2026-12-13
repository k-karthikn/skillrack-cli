"""Credential-store tests (temp config dir + fake keyring)."""

from __future__ import annotations

import os
import tempfile
import unittest

from skillrack_cli import credentials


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


class CredentialStoreTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self._old_env = os.environ.get("SKILLRACK_CONFIG_DIR")
        os.environ["SKILLRACK_CONFIG_DIR"] = self._tmp.name
        self._old_kr = credentials._keyring
        self.fake = FakeKeyring()
        credentials._keyring = lambda: self.fake  # type: ignore[assignment]

    def tearDown(self) -> None:
        credentials._keyring = self._old_kr  # type: ignore[assignment]
        os.environ.pop("SKILLRACK_CONFIG_DIR", None)
        if self._old_env is not None:
            os.environ["SKILLRACK_CONFIG_DIR"] = self._old_env
        self._tmp.cleanup()

    def test_store_remembers_username_and_password(self) -> None:
        credentials.store_password("113224041083@vec", "hunter2")
        self.assertEqual(credentials.saved_username(), "113224041083@vec")
        self.assertEqual(credentials.get_password(), "hunter2")

    def test_lookup_falls_back_to_bare_roll(self) -> None:
        credentials.store_password("113224041083", "hunter2")
        credentials.remember_username("113224041083@vec")
        self.assertEqual(credentials.get_password(), "hunter2")

    def test_dual_store_is_readable_from_either_id(self) -> None:
        credentials.store_password("113224041083", "hunter2")
        credentials.store_password("113224041083@vec", "hunter2")
        self.assertEqual(credentials.get_password("113224041083"), "hunter2")
        self.assertEqual(credentials.get_password("113224041083@vec"), "hunter2")
        self.assertEqual(credentials.get_password(), "hunter2")

    def test_forget_removes_both_variants(self) -> None:
        credentials.store_password("113224041083", "one")
        credentials.store_password("113224041083@vec", "two")
        self.assertTrue(credentials.forget_password("113224041083@vec"))
        self.assertIsNone(credentials.get_password("113224041083"))
        self.assertIsNone(credentials.get_password("113224041083@vec"))

    def test_backend_name_is_specific(self) -> None:
        self.assertIn("SecretService", credentials.backend_name())


if __name__ == "__main__":
    unittest.main()
