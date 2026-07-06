import os
import sqlite3
import sys
import tempfile
import unittest
import uuid

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

os.environ["LEGAL_DRAFTING_DB_PATH"] = os.path.join(
    tempfile.gettempdir(),
    f"legal_drafting_{uuid.uuid4().hex}.db",
)

from app import DB_PATH, app, init_db


class LegalDraftingAppTests(unittest.TestCase):
    def setUp(self):
        init_db()
        self.client = app.test_client()
        app.config["TESTING"] = True

    def test_home_page_renders(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Legal Drafting Management System", response.data)

    def test_template_page_renders(self):
        response = self.client.get("/template/civil-plaint")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Civil Plaint", response.data)

    def test_save_draft_flow(self):
        self.client.post(
            "/register",
            data={"username": "advocate2", "email": "advocate2@example.com", "password": "secret123"},
            follow_redirects=True,
        )

        response = self.client.post(
            "/template/civil-plaint",
            data={
                "action": "save",
                "document_title": "Sample Plaint",
                "court_name": "Civil Court",
                "case_number": "CS 101",
                "plaintiff_name": "John Doe",
                "plaintiff_address": "Delhi",
                "defendant_name": "Jane Doe",
                "defendant_address": "Noida",
                "facts": "The dispute relates to unpaid rent.",
                "cause_of_action": "Failure to pay rent.",
                "relief_sought": "Recovery of rent and costs.",
            },
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Draft saved successfully.", response.data)
        self.assertIn(b"Sample Plaint", response.data)

    def test_register_and_login_flow(self):
        register_response = self.client.post(
            "/register",
            data={"username": "advocate1", "email": "advocate1@example.com", "password": "secret123"},
            follow_redirects=True,
        )
        self.assertEqual(register_response.status_code, 200)
        self.assertIn(b"Account created", register_response.data)

        login_response = self.client.post(
            "/login",
            data={"username": "advocate1", "password": "secret123"},
            follow_redirects=True,
        )
        self.assertEqual(login_response.status_code, 200)
        self.assertIn(b"Welcome", login_response.data)

    def test_pdf_export_route(self):
        self.client.post(
            "/register",
            data={"username": "advocate3", "email": "advocate3@example.com", "password": "secret123"},
            follow_redirects=True,
        )

        self.client.post(
            "/template/civil-plaint",
            data={
                "action": "save",
                "document_title": "Export Test",
                "court_name": "Civil Court",
                "case_number": "CS 300",
                "plaintiff_name": "John Doe",
                "plaintiff_address": "Delhi",
                "defendant_name": "Jane Doe",
                "defendant_address": "Noida",
                "facts": "The dispute is about rent.",
                "cause_of_action": "Non-payment of rent.",
                "relief_sought": "Recovery of rent.",
            },
            follow_redirects=True,
        )

        with open(os.path.join(os.path.dirname(__file__), "..", "test_legal_docs.db"), "r", encoding="utf-8") as handle:
            pass

        import sqlite3

        conn = sqlite3.connect(DB_PATH)
        document_id = conn.execute("SELECT id FROM saved_documents ORDER BY id DESC LIMIT 1").fetchone()[0]
        conn.close()

        response = self.client.get(f"/export-pdf/{document_id}")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.mimetype, "application/pdf")

    def test_edit_saved_draft(self):
        self.client.post(
            "/register",
            data={"username": "advocate4", "email": "advocate4@example.com", "password": "secret123"},
            follow_redirects=True,
        )

        self.client.post(
            "/template/civil-plaint",
            data={
                "action": "save",
                "document_title": "Original Draft",
                "court_name": "Civil Court",
                "case_number": "CS 400",
                "plaintiff_name": "John Doe",
                "plaintiff_address": "Delhi",
                "defendant_name": "Jane Doe",
                "defendant_address": "Noida",
                "facts": "Original facts.",
                "cause_of_action": "Original cause.",
                "relief_sought": "Original relief.",
            },
            follow_redirects=True,
        )

        conn = sqlite3.connect(DB_PATH)
        document_id = conn.execute("SELECT id FROM saved_documents ORDER BY id DESC LIMIT 1").fetchone()[0]
        conn.close()

        response = self.client.post(
            f"/template/civil-plaint?saved_id={document_id}",
            data={
                "action": "save",
                "document_title": "Updated Draft",
                "court_name": "Civil Court",
                "case_number": "CS 401",
                "plaintiff_name": "John Doe",
                "plaintiff_address": "Delhi",
                "defendant_name": "Jane Doe",
                "defendant_address": "Noida",
                "facts": "Updated facts.",
                "cause_of_action": "Updated cause.",
                "relief_sought": "Updated relief.",
            },
            follow_redirects=True,
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Updated Draft", response.data)

    def test_delete_and_duplicate_draft(self):
        self.client.post(
            "/register",
            data={"username": "advocate5", "email": "advocate5@example.com", "password": "secret123"},
            follow_redirects=True,
        )

        self.client.post(
            "/template/civil-plaint",
            data={
                "action": "save",
                "document_title": "Draft To Manage",
                "court_name": "Civil Court",
                "case_number": "CS 500",
                "plaintiff_name": "John Doe",
                "plaintiff_address": "Delhi",
                "defendant_name": "Jane Doe",
                "defendant_address": "Noida",
                "facts": "Manage this draft.",
                "cause_of_action": "Cause.",
                "relief_sought": "Relief.",
            },
            follow_redirects=True,
        )

        conn = sqlite3.connect(DB_PATH)
        draft_id = conn.execute("SELECT id FROM saved_documents ORDER BY id DESC LIMIT 1").fetchone()[0]
        conn.close()

        delete_response = self.client.post(f"/draft/{draft_id}/delete", follow_redirects=True)
        self.assertEqual(delete_response.status_code, 200)
        self.assertNotIn(b"Draft To Manage", delete_response.data)

        self.client.post(
            "/template/civil-plaint",
            data={
                "action": "save",
                "document_title": "Draft To Duplicate",
                "court_name": "Civil Court",
                "case_number": "CS 501",
                "plaintiff_name": "John Doe",
                "plaintiff_address": "Delhi",
                "defendant_name": "Jane Doe",
                "defendant_address": "Noida",
                "facts": "Duplicate this draft.",
                "cause_of_action": "Cause.",
                "relief_sought": "Relief.",
            },
            follow_redirects=True,
        )

        conn = sqlite3.connect(DB_PATH)
        duplicate_id = conn.execute("SELECT id FROM saved_documents ORDER BY id DESC LIMIT 1").fetchone()[0]
        conn.close()

        duplicate_response = self.client.post(f"/draft/{duplicate_id}/duplicate", follow_redirects=True)
        self.assertEqual(duplicate_response.status_code, 200)
        self.assertIn(b"Copy of Draft To Duplicate", duplicate_response.data)

    def test_client_cases_and_search(self):
        self.client.post(
            "/register",
            data={"username": "advocate6", "email": "advocate6@example.com", "password": "secret123"},
            follow_redirects=True,
        )

        self.client.post(
            "/case",
            data={"client_name": "Ravi Kumar", "case_title": "Property Dispute", "case_number": "CS-700"},
            follow_redirects=True,
        )

        response = self.client.get("/cases")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Ravi Kumar", response.data)

        search_response = self.client.get("/saved-documents?search=Property")
        self.assertEqual(search_response.status_code, 200)


if __name__ == "__main__":
    unittest.main()
