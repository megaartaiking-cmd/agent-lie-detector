import json, pathlib, unittest
ROOT = pathlib.Path(__file__).resolve().parent.parent
class Universal(unittest.TestCase):
    def test_manifests(self):
        data = json.loads((ROOT/".claude-plugin/plugin.json").read_text())
        self.assertEqual(data["name"], "agent-lie-detector")
        self.assertIn("not lie detection", data["description"].lower())
        self.assertIn("Agent Lie Detector", (ROOT/"agents/openai.yaml").read_text())
    def test_universal_files(self):
        for p in ["AGENTS.md","docs/INSTALL.md","docs/capabilities.md",
                  "agent-lie-detector-one-file.md","playbooks/interview.md",
                  "playbooks/meeting.md","playbooks/video-edit.md"]:
            text=(ROOT/p).read_text().lower()
            self.assertTrue("not" in text and ("lie" in text or "liar" in text), p)
if __name__ == "__main__":
    unittest.main()
