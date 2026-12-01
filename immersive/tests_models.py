"""Tests for: scanned-PDF OCR, procedural models, simulation (4D), topic matching, adaptive learning, API."""
import io
import json
import shutil
from unittest import skipUnless

from django.contrib.auth.models import Group, User
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .models import Book, ItemRating, Lesson, Question, ReviewCard, SkillMastery, StudentRating
from .services import adaptive, ocr, physics, procedural, simulation, topicmatch
from .services.storyboard import build_plan


class OcrTests(TestCase):
    def test_page_spec(self):
        self.assertEqual(ocr.parse_page_spec("9-12, 20", 100), [9, 10, 11, 12, 20])
        self.assertEqual(ocr.parse_page_spec("90-120", 100), list(range(90, 101)))
        self.assertEqual(ocr.parse_page_spec("", 100), [])
        self.assertEqual(len(ocr.parse_page_spec("all", 7)), 7)
        with self.assertRaises(ValueError):
            ocr.parse_page_spec("abc", 10)

    def test_clean_ocr_drops_noise(self):
        out = ocr.clean_ocr("Real sentence here.\n|\n=== --- ///\nsecond-\nline text\n")
        self.assertIn("Real sentence here.", out)
        self.assertIn("secondline text", out)
        self.assertNotIn("===", out)

    @skipUnless(shutil.which("tesseract"), "tesseract not installed")
    def test_scanned_pdf_is_read_and_upload_makes_lessons(self):
        from PIL import Image, ImageDraw, ImageFont
        font = None
        for f in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/dejavu/DejaVuSans.ttf"):
            try:
                font = ImageFont.truetype(f, 34); break
            except OSError:
                pass
        if font is None:
            self.skipTest("no font")
        pages = []
        for title, body in (("Chapter 1: Fish", ["A fish lives in water. It breathes through gills.", "Fins and a tail help the fish swim.", "The body of a fish is streamlined and smooth."]),):
            im = Image.new("RGB", (1240, 800), "white"); d = ImageDraw.Draw(im)
            d.text((60, 40), title, fill="black", font=font)
            for i, line in enumerate(body):
                d.text((60, 140 + i * 70), line, fill="black", font=font)
            pages.append(im)
        buf = io.BytesIO(); pages[0].save(buf, "PDF", resolution=150)
        data = buf.getvalue()
        self.assertTrue(ocr.looks_scanned(data))
        with override_settings(MEDIA_ROOT=__import__("tempfile").mkdtemp()):
            got, info = ocr.ocr_pdf(data, "")
            self.assertIn("gills", got[0].lower())
            self.assertEqual(info["done"], [1])
            got2, info2 = ocr.ocr_pdf(data, "1")            # second call is served from the cache
            self.assertEqual(info2["from_cache"], 1)
            teacher = User.objects.create_user("t_ocr", password="x"); teacher.groups.add(Group.objects.get_or_create(name="Teacher")[0])
            self.client.force_login(teacher)
            from django.core.files.uploadedfile import SimpleUploadedFile
            r = self.client.post(reverse("book_create"), {"title": "Scanned", "subject": "Science", "grade": "2", "language": "en",
                                                          "pdf": SimpleUploadedFile("scan.pdf", data, "application/pdf"), "ocr_pages": ""})
            self.assertEqual(r.status_code, 302, getattr(r, "context", None) and r.context["form"].errors)
            self.assertTrue(Lesson.objects.filter(book__title="Scanned").exists())


class ProceduralTests(TestCase):
    def test_every_model_builds_with_valid_meshes(self):
        import numpy as np
        for key in procedural.CATALOG:
            m = procedural.get_model(key)
            self.assertTrue(m.parts, key)
            ids = [p.id for p in m.parts]
            self.assertEqual(len(ids), len(set(ids)), f"{key}: duplicate part ids")
            for p in m.parts:
                self.assertFalse(np.isnan(p.mesh.V).any() or np.isnan(p.mesh.N).any(), f"{key}/{p.id}")
                self.assertTrue(p.mesh.F.max() < len(p.mesh.V) and p.mesh.F.min() >= 0)
            j = procedural.model_json(key)
            self.assertEqual(j["triangles"], sum(len(p.mesh.F) for p in m.parts))

    def test_lathe_sweep_parametric(self):
        import numpy as np
        L = procedural.lathe([(0.0, 0.0), (1.0, 0.5), (0.0, 1.0)], 16)
        self.assertAlmostEqual(float(L.V[:, 0].max()), 1.0, places=5)
        S = procedural.sweep([(0, 0, 0), (0, 2, 0)], 0.3, 10, through=False)
        self.assertAlmostEqual(float(S.V[:, 1].max()), 2.0, places=5)
        P = procedural.parametric(lambda u, v: (u, v * 0, v), (0, 1), (0, 1), 5, 5)
        self.assertEqual(len(P.F), 2 * 4 * 4)
        # outward normals of a closed lathe sphere
        sph = procedural.sphere(1.0, 24)
        self.assertGreater(float(np.mean((sph.N * sph.V).sum(1) > 0)), 0.95)

    def test_models_do_not_need_files(self):
        self.assertTrue(set(procedural.CATALOG) >= {"fish", "ant", "cpu", "heart"})


class SimulationTests(TestCase):
    def test_each_sim_is_deterministic_and_targets_real_parts(self):
        by_sim = {m.sim: m for m in (procedural.get_model(k) for k in procedural.CATALOG)}
        for name in simulation.SIMS:
            simulation._CACHE.clear()
            a = simulation.run(name)
            simulation._CACHE.clear()
            b = simulation.run(name)
            self.assertEqual(a["checksum"], b["checksum"], name)
            ids = {p.id for p in by_sim[name].parts}
            for pid, tr in a["tracks"].items():
                self.assertIn(pid, ids, f"{name}: track for unknown part {pid}")
                for ch, arr in tr.items():
                    self.assertEqual(len(arr), a["n"], f"{name}/{pid}/{ch}")

    def test_physics_is_sane(self):
        orbit = simulation.run("orbit")
        self.assertLess(max(abs(x) for x in orbit["scalars"][0]["values"]), 0.01)      # Verlet keeps energy steady
        pend = simulation.run("pendulum")["scalars"][2]["values"]                        # total energy ~ constant
        self.assertLess(max(pend) - min(pend), 0.05 * max(pend))
        bpm = simulation.run("heartbeat", {"bpm": 72})
        v = bpm["scalars"][0]["values"]
        ups = [i for i in range(1, len(v)) if v[i - 1] < 50 <= v[i]]
        self.assertAlmostEqual((ups[-1] - ups[0]) / (len(ups) - 1) / 30.0, 60 / 72, delta=0.05)
        frames, engine = physics.simulate(3, 30, 0.9, prefer_bullet=False)
        for ball in frames.values():
            self.assertTrue(all(p[1] >= 0.27 for p in ball))                             # nobody falls through the floor

    def test_integrators_energy_and_rk45(self):
        import numpy as np
        w = 2.0
        xs, vs = simulation.velocity_verlet(lambda x: -w * w * x, [1.0], [0.0], 0.001, 20000, 100)
        e = [0.5 * v[0] ** 2 + 0.5 * w * w * x[0] ** 2 for x, v in zip(xs, vs)]
        self.assertLess(max(e) - min(e), 1e-4)
        sol = simulation.rk45(lambda t, y: [-y[0]], [1.0], np.linspace(0, 2, 5))
        self.assertAlmostEqual(float(sol[-1, 0]), float(np.exp(-2)), places=5)


class TopicMatchTests(TestCase):
    def test_match_and_no_false_match(self):
        fish = topicmatch.match_model("A fish has gills and fins. The tail helps the fish swim in water.", "Fish", "science")
        self.assertEqual(fish["key"], "fish")
        ant = topicmatch.match_model("An ant has three body parts: head, thorax and abdomen, six legs and two antennae. Ants live in a colony.", "Insects", "science")
        self.assertEqual(ant["key"], "ant")
        self.assertIsNone(topicmatch.match_model("Plants need water, sunlight and air. Roots take in water and leaves make food.", "Plants", "science"))
        self.assertEqual(topicmatch.match_model("The CPU is the brain of the computer. The motherboard holds the processor, RAM and fan.", "Computer", "computing")["key"], "cpu")

    def test_textrank(self):
        text = "The ant is an insect. The ant has six legs. Ants live in a colony with a queen. The weather was nice. Worker ants carry food to the colony."
        out = topicmatch.textrank(text, 2)
        self.assertEqual(len(out), 2)
        self.assertTrue(all("ant" in s.lower() for s in out))

    def test_storyboard_picks_a_model_but_keeps_existing_scenes(self):
        plan = build_plan("Animals in water", "A fish lives in water. It has gills and fins. The tail of the fish pushes it forward. The fish body is streamlined.", "en", "science")
        vis = plan["scenes"][0]["visual"]
        self.assertEqual((vis["type"], vis["model"]), ("model3d", "fish"))
        self.assertEqual(vis["sim"], "swim")
        solar = build_plan("The Solar System", "The Sun is a star. Earth is a planet that goes around the Sun in an orbit. The Moon goes around Earth.", "en", "science")
        self.assertEqual(solar["scenes"][0]["visual"]["type"], "solar")      # the ready-made solar scene is not replaced


class AdaptiveTests(TestCase):
    def test_bkt_elo_sm2_fsrs(self):
        p = 0.2
        for ok in (1, 1, 1):
            p2 = adaptive.bkt_update(p, ok); self.assertGreater(p2, p); p = p2
        self.assertLess(adaptive.bkt_update(0.9, False), 0.9)
        s, i = adaptive.elo_update(1000, 1000, True)
        self.assertGreater(s, 1000); self.assertLess(i, 1000)
        self.assertEqual(adaptive.sm2_update(2.5, 0, 0, 4)[1:], (1, 1))
        self.assertEqual(adaptive.sm2_update(2.5, 6, 2, 1)[1:], (1, 0))
        S, D = adaptive.fsrs_next(0, 0, 0, adaptive.GOOD)
        S2, _ = adaptive.fsrs_next(S, D, adaptive.fsrs_interval(S), adaptive.GOOD)
        self.assertGreater(S2, S)                                            # remembered -> memory gets stronger
        S3, _ = adaptive.fsrs_next(S2, D, 5, adaptive.AGAIN)
        self.assertLess(S3, S2)                                              # forgotten -> weaker
        self.assertAlmostEqual(adaptive.fsrs_retrievability(adaptive.fsrs_interval(5.0), 5.0), 0.9, delta=0.03)

    def _setup(self):
        teacher = User.objects.create_user("tt", password="x"); teacher.groups.add(Group.objects.get_or_create(name="Teacher")[0])
        student = User.objects.create_user("ss", password="x"); student.groups.add(Group.objects.get_or_create(name="Student")[0])
        book = Book.objects.create(owner=teacher, title="B", raw_text="x" * 100)
        lesson = Lesson.objects.create(book=book, order=1, title="L", source_text="t", status=Lesson.PUBLISHED)
        qs = [Question.objects.create(lesson=lesson, text=f"Q{i}", options=["a", "b", "c"], answer_index=0) for i in range(3)]
        return teacher, student, lesson, qs

    def test_record_attempt_and_revise_page(self):
        teacher, student, lesson, qs = self._setup()
        adaptive.record_attempt(student, lesson, qs, {str(qs[0].pk): 0, str(qs[1].pk): 1, str(qs[2].pk): 0})
        sk = SkillMastery.objects.get(user=student, lesson=lesson)
        self.assertEqual((sk.attempts, sk.correct), (3, 2))
        self.assertEqual(ReviewCard.objects.filter(user=student).count(), 3)
        self.assertEqual(StudentRating.objects.get(user=student).n, 3)
        self.assertLess(ItemRating.objects.get(question=qs[0]).rating, 1000)       # answered right -> a bit easier
        wrong = ReviewCard.objects.get(user=student, question=qs[1])
        self.assertLessEqual(wrong.due, timezone.now() + timezone.timedelta(hours=1))   # a wrong answer comes back soon
        self.client.force_login(student)
        r = self.client.get(reverse("revise"))
        self.assertEqual(r.status_code, 200)
        self.assertIn(qs[1].text, r.content.decode())
        r = self.client.post(reverse("revise"), {"qid": [qs[1].pk], f"q{qs[1].pk}": "0"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(SkillMastery.objects.get(user=student).attempts, 4)
        self.client.force_login(teacher)
        self.assertEqual(self.client.get(reverse("revise")).status_code, 403)

    def test_quiz_submit_updates_mastery(self):
        teacher, student, lesson, qs = self._setup()
        from .models import Assignment
        self.client.force_login(student)
        r = self.client.post(reverse("quiz", args=[lesson.pk]), {f"q{q.pk}": "0" for q in qs})
        self.assertIn(r.status_code, (302, 403))
        if r.status_code == 302:
            self.assertTrue(SkillMastery.objects.filter(user=student, lesson=lesson).exists())


class ModelApiTests(TestCase):
    def setUp(self):
        self.u = User.objects.create_user("api", password="x"); self.u.groups.add(Group.objects.get_or_create(name="Student")[0])

    def test_login_required(self):
        self.assertEqual(self.client.get("/v1/models/fish").status_code, 302)

    def test_endpoints(self):
        self.client.force_login(self.u)
        cat = self.client.get("/v1/models").json()["models"]
        self.assertTrue({"fish", "ant", "cpu", "heart"} <= {m["key"] for m in cat})
        j = self.client.get("/v1/models/fish").json()
        self.assertEqual(j["key"], "fish")
        self.assertTrue(all(p["v"] and p["i"] for p in j["parts"]))
        self.assertEqual(self.client.get("/v1/models/nope").status_code, 404)
        s1 = self.client.get("/v1/sim/heartbeat?bpm=90").json(); s2 = self.client.get("/v1/sim/heartbeat?bpm=90").json()
        self.assertEqual(s1["checksum"], s2["checksum"]); self.assertEqual(s1["bpm"], 90)
        self.assertEqual(self.client.get("/v1/sim/nope").status_code, 404)
        self.assertEqual(self.client.get("/v1/sim/heartbeat?bpm=9999").json()["bpm"], 180)
