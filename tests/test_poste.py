"""La file de publication, sans réseau : rien n'est envoyé ici."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent


class File(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.d)
        shutil.copy(RACINE / "poste.py", self.d)
        (self.d / "a.mp4").write_bytes(b"a")

    def poste(self, *args):
        env = {k: v for k, v in os.environ.items() if k != "POSTFORME_API_KEY"}
        return subprocess.run([sys.executable, "poste.py", *args], cwd=self.d, env=env, capture_output=True, text=True)

    def ajoute(self):
        return self.poste("ajoute", "--reseau", "tiktok", "--compte", "spc_x", "--fichier", "a.mp4", "--titre", "T", "--legende", "L")

    def clips(self):
        return json.loads((self.d / "suivi" / "file.json").read_text())["clips"]

    def test_essai_ne_change_rien(self):
        self.ajoute()
        avant = self.clips()
        self.assertIn("partirait : tiktok-001", self.poste("tour", "--essai").stdout)
        self.assertEqual(self.clips(), avant)

    def test_sans_cle_le_clip_reste_en_attente(self):
        self.ajoute()
        self.assertNotEqual(self.poste("tour").returncode, 0)
        self.assertEqual(self.clips()[0]["statut"], "attente")

    def test_un_clip_refuse_peut_revenir(self):
        self.ajoute()
        self.assertNotEqual(self.ajoute().returncode, 0)
        f = self.d / "suivi" / "file.json"
        etat = json.loads(f.read_text())
        etat["clips"][0]["statut"] = "refusé"
        f.write_text(json.dumps(etat))
        self.assertEqual(self.ajoute().returncode, 0)
        self.assertEqual([c["statut"] for c in self.clips()], ["refusé", "attente"])


if __name__ == "__main__":
    unittest.main()
