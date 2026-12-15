"""Keyring credential store tests (temp config dir + fake keyring)."""

from __future__ import annotations

import unittest

from tests.cred_support import CredentialStoreBase
from skillrack_cli import credentials


class KeyringCredentialTests(CredentialStoreBase):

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


