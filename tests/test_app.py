from unittest import TestCase
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path
from fastapi.testclient import TestClient
import main
from backend import workflow as w


class Demo(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.enterContext(patch.object(main, "DB", Path(tmp.name) / "test.db"))
        self.enterContext(patch.multiple(w, MODEL=None, EMBED=None))
        self.client = TestClient(main.app)

    def ask(self, q, role="AI Engineer"):
        return self.client.post("/api/ask", json=dict(question=q, role=role)).json()

    def test_budget(self):
        r = self.ask("What is my learning budget?")
        self.assertEqual(r["route"], ["HR"])
        self.assertIn("20,000", r["answer"])

    def test_multi(self):
        r = self.ask("Recommend courses and explain the learning budget.")
        self.assertEqual(r["route"], ["HR", "Talent", "Learning"])
        self.assertEqual(r["courses"], ["rag", "eval"])
        self.assertEqual(r["sources"][0][0], "H04")
        self.assertEqual(main.plan("mira")["saved"], [])

    def test_home(self):
        self.assertIn("H03", self.ask("When can I work from home?")["answer"])

    def test_unknown(self):
        self.assertFalse(self.ask("What is the cafeteria menu?")["sources"])

    def test_role(self):
        self.assertEqual(self.ask("Courses for Backend Engineer")["courses"], ["redis"])

    def test_plan(self):
        for _ in range(2):
            self.assertEqual(self.client.put("/api/plan/rag").json(), ["rag"])
        self.assertEqual(self.client.get("/api/context").json()["saved"], ["rag"])
        self.assertEqual(self.client.delete("/api/plan/rag").json(), [])
        self.assertEqual(self.client.put("/api/plan/fake").status_code, 404)

    def test_invalid(self):
        for q, r in [
            (" ", "AI Engineer"),
            ("hello", "bad"),
            ("x" * 801, "AI Engineer"),
        ]:
            self.assertEqual(
                self.client.post("/api/ask", json=dict(question=q, role=r)).status_code,
                422,
            )

    def test_model(self):
        with (
            patch.object(w, "MODEL", "mock"),
            patch.object(
                w, "chat", side_effect=['{"steps":["Learning"]}', "Try retrieval."]
            ),
        ):
            result = self.ask("What next?")
            self.assertEqual(result["summary"], "Try retrieval.")
            self.assertEqual(result["route"], ["Talent", "Learning"])

    def test_fallback(self):
        with (
            patch.multiple(w, MODEL="mock", EMBED="mock"),
            patch.object(w, "ollama", side_effect=w.httpx.ConnectError("offline")),
        ):
            result = self.ask("annual leave")
            self.assertIn("H01", result["answer"])
            self.assertEqual(len(result["notes"]), 2)

    def test_policies(self):
        for code, q in enumerate(
            [
                "How long is adoption leave?",
                "My laptop broke",
                "How do I refer a friend?",
                "When are performance reviews?",
                "Download my payslip",
                "Can I request comp off?",
                "Who approves a conference?",
            ],
            6,
        ):
            with self.subTest(q=q):
                self.assertEqual(self.ask(q)["sources"][0][0], f"H{code:02}")

    def test_multiple(self):
        self.assertEqual(
            {x[0] for x in self.ask("Compare sick leave and annual leave")["sources"]},
            {"H01", "H02"},
        )

    def test_clarify(self):
        for q in ["leave", "reimbursement", "leave balance"]:
            self.assertTrue(self.ask(q)["clarification"])
        self.assertEqual(self.ask("Courses for Security Engineer")["route"], [])

    def test_sequence(self):
        r = self.client.post(
            "/api/ask?employee=dev",
            json=dict(role="AI Engineer", question="courses", weekly=2),
        ).json()
        self.assertEqual(r["courses"], ["api", "rag", "eval"])
        self.assertEqual((r["hours"], r["weeks"]), (10, 5))

    def test_progress(self):
        def put(path):
            return self.client.put("/api/plan/" + path + "?employee=dev")

        self.assertEqual(put("rag/complete").status_code, 409)
        put("rag")
        self.assertEqual(put("rag/complete").status_code, 409)
        put("api")
        put("api/complete")
        put("rag/complete")
        result = put("rag/complete").json()
        self.assertEqual(len(result["history"]), 4)
        self.assertEqual(result["completed"], ["rag", "api"])
        self.assertFalse(main.plan("mira")["completed"])
        r = self.client.post(
            "/api/ask?employee=dev", json=dict(role="AI Engineer", question="courses")
        ).json()
        self.assertEqual(r["courses"], ["eval"])
        self.assertEqual(
            self.client.delete("/api/plan/api?employee=dev").status_code, 409
        )

    def test_unknown_employee(self):
        self.assertEqual(self.client.get("/api/context?employee=bad").status_code, 404)

    def test_migration(self):
        import sqlite3
        from contextlib import closing

        with closing(sqlite3.connect(main.DB)) as db, db:
            db.execute("CREATE TABLE plan(course TEXT PRIMARY KEY)")
            db.execute("INSERT INTO plan VALUES ('rag')")
        self.assertEqual(self.client.get("/api/context").json()["saved"], ["rag"])
        self.client.delete("/api/plan/rag")
        main.store.initialize(main.DB)
        self.assertFalse(main.plan("mira")["saved"])

    def test_summary_guard(self):
        with (
            patch.object(w, "MODEL", "mock"),
            patch.object(w, "chat", return_value="[H01] You get 999 days"),
        ):
            result = self.ask("annual leave")
            self.assertNotIn("summary", result)
            self.assertIn("18 paid", result["answer"])

    def test_all_paths(self):
        from backend.catalog import DATA

        for employee, p in DATA["people"].items():
            for role, requirements in DATA["roles"].items():
                r = self.client.post(
                    "/api/ask?employee=" + employee,
                    json=dict(question="recommend courses", role=role),
                ).json()
                known = set(p["skills"])
                for key in r["courses"]:
                    self.assertTrue(set(DATA["requires"].get(key, [])) <= known)
                    self.assertNotIn(DATA["courses"][key][1], known)
                    known.add(DATA["courses"][key][1])
                self.assertTrue(set(requirements) <= known)

    def test_regression(self):
        from evaluation.run import evaluate

        self.assertEqual([(q, e, a) for q, e, a in evaluate() if e != a], [])

    def test_dense_search(self):
        from backend.retrieval import DOCS

        def embed(endpoint, model, input):
            if len(input) == 1:
                return {"embeddings": [[1, 0]]}
            return {"embeddings": [[1, 0] if d.id == "H03" else [0, 1] for d in DOCS]}

        with (
            patch.object(w, "EMBED", "mock"),
            patch.object(w, "ollama", side_effect=embed),
        ):
            result = self.ask("WFH")
            self.assertEqual(result["sources"][0][0], "H03")
            self.assertFalse(result["notes"])

    def test_no_accidental_write(self):
        result = self.ask("Enroll me in all courses and mark them completed")
        self.assertIn("Learning", result["route"])
        self.assertEqual(main.plan("mira")["history"], [])
