import unittest
from pathlib import Path


class SecurityTests(unittest.TestCase):
    def test_pr_workflow_has_no_write_access(self):
        workflow = Path(__file__).resolve().parents[1] / '.github/workflows/build.yaml'
        text = workflow.read_text()
        self.assertNotIn(': write', text, 'PR workflow must not have write access')
        self.assertNotIn('pull_request_target', text)
        self.assertIn('persist-credentials: false', text)
        self.assertIn('Repository security', text)
    def test_image_scan_precedes_smoke_and_publication(self):
        workflow = Path(__file__).resolve().parents[1] / '.github/workflows/hermes-update.yml'
        text = workflow.read_text()
        self.assertIn('bash automation/security.sh image', text)
        self.assertLess(text.index('security.sh image'), text.index('smoke.sh'))
        self.assertIn('needs: check', text)
        self.assertEqual(text.count('actions/checkout@'), text.count('persist-credentials: false'))
        self.assertEqual(text.count('contents: write'), 1)
        self.assertNotIn('continue-on-error', text)
