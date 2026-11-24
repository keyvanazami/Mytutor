"""Hosted server: one data folder per signed-in family (families.py)."""
from __future__ import annotations

import asyncio
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from python_backend import families as fam_mod
from python_backend.families import Families, NotAllowed

HEADER = "X-Goog-Authenticated-User-Email"


def write_families(root: Path, families: list[dict]) -> Path:
    path = root / "families.json"
    path.write_text(json.dumps({"families": families}), encoding="utf-8")
    return path


class FamiliesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.file = write_families(self.root, [
            {"id": "azami", "name": "Azami", "emails": ["Ann@Example.com", "bob@example.com"], "daily_minutes": 30},
            {"id": "lee", "emails": ["cy@example.com"]},
            {"id": "Bad Id!", "emails": ["dee@example.com"]},
        ])
        self.families = Families(str(self.file), str(self.root / "families"))

    def tearDown(self):
        self.tmp.cleanup()

    def test_iap_header_names_the_family(self):
        with mock.patch.object(fam_mod, "FAMILY_HEADER", HEADER):
            fam = self.families.for_headers({HEADER: "accounts.google.com:ann@example.com"})
        self.assertEqual(fam.id, "azami")
        self.assertEqual(fam.root, self.root / "families" / "azami")
        self.assertEqual(fam.daily_minutes, 30)

    def test_two_addresses_share_one_family(self):
        a = self.families.for_email("ann@example.com")
        b = self.families.for_email("bob@example.com")
        self.assertIs(a, b)
        self.assertEqual(len(a.learners.list()), 1)  # a default learner to start with

    def test_families_keep_their_own_learners(self):
        azami = self.families.for_email("ann@example.com")
        lee = self.families.for_email("cy@example.com")
        azami.learners.create("Ava")
        self.assertNotIn("Ava", [p["name"] for p in lee.learners.list()])
        self.assertTrue((self.root / "families" / "azami" / "learners").is_dir())

    def test_strangers_and_bad_ids_are_refused(self):
        for email in ("eve@example.com", "dee@example.com", ""):
            with self.assertRaises(NotAllowed):
                self.families.for_email(email)

    def test_no_file_lets_nobody_in(self):
        families = Families(str(self.root / "missing.json"), str(self.root / "families"))
        with self.assertRaises(NotAllowed):
            families.for_email("ann@example.com")

    def test_daily_minutes(self):
        fam = self.families.for_email("ann@example.com")
        self.assertEqual(fam.minutes_left(), 30)
        fam.add_usage(600)
        fam.add_usage(300)
        self.assertAlmostEqual(fam.minutes_left(), 15)
        fam.add_usage(9999)
        self.assertEqual(fam.minutes_left(), 0)
        # Another day starts fresh.
        self.assertEqual(fam.minutes_used("2000-01-01"), 0)

    def test_no_cap_by_default(self):
        self.assertIsNone(self.families.for_email("cy@example.com").minutes_left())


class HostedServerTest(unittest.TestCase):
    """The API and the tutor socket, with sign-in on."""

    def setUp(self):
        from fastapi.testclient import TestClient
        from python_backend import server

        self.server = server
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        path = write_families(root, [
            {"id": "azami", "emails": ["ann@example.com"]},
            {"id": "lee", "emails": ["cy@example.com"], "daily_minutes": 1},
        ])
        self.patches = [
            mock.patch.object(fam_mod, "FAMILY_HEADER", HEADER),
            mock.patch.object(server, "families", Families(str(path), str(root / "families"))),
        ]
        for p in self.patches:
            p.start()
        self.client = TestClient(server.app)

    def tearDown(self):
        for p in self.patches:
            p.stop()
        self.tmp.cleanup()

    def as_user(self, email: str) -> dict:
        return {HEADER: f"accounts.google.com:{email}"}

    def test_each_family_sees_its_own_learners(self):
        ann = self.client.get("/api/learners", headers=self.as_user("ann@example.com")).json()
        cy = self.client.get("/api/learners", headers=self.as_user("cy@example.com")).json()
        self.assertEqual(len(ann["learners"]), 1)
        self.assertNotEqual(ann["learners"][0]["id"], cy["learners"][0]["id"])

    def test_uninvited_get_403(self):
        for headers in (self.as_user("eve@example.com"), {}):
            r = self.client.get("/api/learners", headers=headers)
            self.assertEqual(r.status_code, 403)
            self.assertEqual(self.client.get("/api/captures", headers=headers).status_code, 403)

    def test_pin_is_per_family(self):
        r = self.client.post("/api/parent/setup", json={"pin": "1234"}, headers=self.as_user("ann@example.com"))
        self.assertEqual(r.status_code, 200)
        status = self.client.get("/api/parent/status", headers=self.as_user("cy@example.com")).json()
        self.assertFalse(status["pin_set"])

    def ws_messages(self, headers: dict) -> list[dict]:
        out = []
        with mock.patch.object(self.server, "agent", object()):
            with self.client.websocket_connect("/ws?mode=tutor", headers=headers) as ws:
                try:
                    while True:
                        out.append(json.loads(ws.receive_text()))
                except Exception:  # noqa: BLE001 - socket closed
                    pass
        return out

    def test_socket_refuses_strangers(self):
        msgs = self.ws_messages(self.as_user("eve@example.com"))
        self.assertIn("not invited", msgs[0]["message"])

    def test_socket_refuses_other_sites(self):
        msgs = self.ws_messages({**self.as_user("ann@example.com"), "origin": "https://evil.example"})
        self.assertIn("MyTutor page", msgs[0]["message"])

    def test_socket_says_when_the_day_is_used_up(self):
        fam = self.server.families.for_email("cy@example.com")
        fam.add_usage(120)
        msgs = self.ws_messages(self.as_user("cy@example.com"))
        self.assertEqual(msgs[0]["type"], "live_close")
        self.assertIn("today", msgs[0]["message"])


class SessionLimitTest(unittest.TestCase):
    def test_session_is_cut_off_with_a_message(self):
        from python_backend import server

        class Relay:
            noted: list[str] = []

            async def run(self, session, capture):
                await asyncio.sleep(10)

            async def note(self, text, source, **kw):
                self.noted.append(text)

        class WS:
            sent: list[dict] = []
            closed = False

            async def send_text(self, text):
                self.sent.append(json.loads(text))

            async def close(self, code=1000):
                self.closed = True

        ws = WS()
        asyncio.run(server.run_with_limit(Relay(), None, None, ws, 0.05))
        self.assertTrue(ws.closed)
        self.assertEqual(ws.sent[-1]["reason"], "time_limit")
        self.assertTrue(ws.sent[-1]["message"])

    def test_wrap_up_note_before_the_end(self):
        from python_backend import server

        noted = []

        class Relay:
            async def run(self, session, capture):
                await asyncio.sleep(10)

            async def note(self, text, source, **kw):
                noted.append(source)

        class WS:
            async def send_text(self, text):
                pass

            async def close(self, code=1000):
                pass

        with mock.patch.object(server, "WRAP_UP_SEC", 0.02):
            asyncio.run(server.run_with_limit(Relay(), None, None, WS(), 0.1))
        self.assertEqual(noted, ["time_limit"])

    def test_limit_is_smaller_of_session_and_day(self):
        from python_backend import server

        fam = mock.Mock()
        fam.minutes_left.return_value = 10
        with mock.patch.object(fam_mod, "SESSION_MAX_MINUTES", 55):
            self.assertEqual(server.session_limit(fam), 600)
        fam.minutes_left.return_value = None
        with mock.patch.object(fam_mod, "SESSION_MAX_MINUTES", 0):
            self.assertIsNone(server.session_limit(fam))


if __name__ == "__main__":
    unittest.main()


class GoogleSigninTest(unittest.TestCase):
    """The app's own Sign in with Google (google_signin.py)."""

    def test_cookie_round_trip(self):
        from python_backend import google_signin as gs

        cookie = gs.make_cookie("Ann@Example.com", now=1000)
        self.assertEqual(gs.email_from_cookie(cookie, now=2000), "ann@example.com")
        self.assertEqual(gs.email_from_cookie(cookie, now=1000 + gs.SESSION_DAYS * 86400 + 1), "")
        body, sig = cookie.rsplit(".", 1)
        self.assertEqual(gs.email_from_cookie(body + "." + "0" * len(sig), now=2000), "")
        forged = gs.make_cookie("eve@example.com", now=1000).split(".")[0] + "." + sig
        self.assertEqual(gs.email_from_cookie(forged, now=2000), "")
        self.assertEqual(gs.email_from_cookie("junk"), "")
        self.assertEqual(gs.email_from_cookie(None), "")

    def test_token_checks(self):
        from python_backend import google_signin as gs
        import httpx

        def client(info, status=200):
            return httpx.AsyncClient(transport=httpx.MockTransport(lambda req: httpx.Response(status, json=info)))

        good = {"aud": "cid", "iss": "https://accounts.google.com", "email_verified": "true",
                "exp": "9999999999", "email": "Ann@Example.com"}
        with mock.patch.object(gs, "GOOGLE_CLIENT_ID", "cid"):
            self.assertEqual(asyncio.run(gs.verify_id_token("t", client(good))), "ann@example.com")
            for bad in ({"aud": "other"}, {"iss": "evil"}, {"email_verified": "false"}, {"exp": "1"}):
                with self.assertRaises(gs.BadToken):
                    asyncio.run(gs.verify_id_token("t", client({**good, **bad})))
            with self.assertRaises(gs.BadToken):
                asyncio.run(gs.verify_id_token("t", client({}, status=400)))


class SigninServerTest(unittest.TestCase):
    def setUp(self):
        from fastapi.testclient import TestClient
        from python_backend import google_signin as gs
        from python_backend import server

        self.server, self.gs = server, gs
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        path = write_families(root, [{"id": "azami", "emails": ["ann@example.com"]}])
        self.patches = [
            mock.patch.object(fam_mod, "FAMILY_HEADER", ""),
            mock.patch.object(gs, "GOOGLE_CLIENT_ID", "cid"),
            mock.patch.object(server, "families", Families(str(path), str(root / "families"))),
        ]
        for p in self.patches:
            p.start()
        self.client = TestClient(server.app, base_url="https://testserver")

    def tearDown(self):
        for p in self.patches:
            p.stop()
        self.tmp.cleanup()

    def sign_in(self, email):
        async def verify(token, http=None):
            return email

        with mock.patch.object(self.gs, "verify_id_token", verify):
            return self.client.post("/api/auth/google", json={"credential": "x"})

    def test_pages_send_strangers_to_sign_in(self):
        r = self.client.get("/", follow_redirects=False)
        self.assertEqual(r.status_code, 302)
        self.assertEqual(r.headers["location"], "/signin.html")
        self.assertEqual(self.client.get("/signin.html").status_code, 200)
        self.assertEqual(self.client.get("/api/learners").status_code, 403)

    def test_invited_family_signs_in(self):
        r = self.sign_in("ann@example.com")
        self.assertEqual(r.status_code, 200)
        self.assertIn(self.gs.COOKIE, r.cookies)
        self.assertEqual(self.client.get("/", follow_redirects=False).status_code, 200)
        self.assertEqual(self.client.get("/api/learners").status_code, 200)
        self.assertEqual(self.client.get("/api/auth/config").json()["email"], "ann@example.com")
        self.client.post("/api/auth/signout")
        self.client.cookies.clear()
        self.assertEqual(self.client.get("/api/learners").status_code, 403)

    def test_uninvited_account_is_refused(self):
        r = self.sign_in("eve@example.com")
        self.assertEqual(r.status_code, 403)
        self.assertNotIn(self.gs.COOKIE, r.cookies)
