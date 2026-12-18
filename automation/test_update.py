import unittest
from update import plan

D = 'sha256:' + 'a'*64
OLD = 'FROM nousresearch/hermes-agent:v1.0.6@' + D + '\nRUN true\n'
CFG = 'name: test\nversion: 0.2.1\n'


class UpdateTests(unittest.TestCase):
    def test_patch(self):
        docker, config = plan(OLD, CFG, 'v1.0.10', D)
        self.assertEqual(docker, OLD.replace('1.0.6', '1.0.10'))
        self.assertEqual(config, CFG.replace('0.2.1', '0.2.2'))
        self.assertIsNone(plan(docker, config, 'v1.0.10', D))

    def test_preserves_preceding_commented_from(self):
        comment = '# ' + OLD.splitlines(keepends=True)[0]
        docker, _ = plan(comment + OLD, CFG, 'v1.0.10', D)
        self.assertEqual(docker, comment + OLD.replace('1.0.6', '1.0.10'))

    def test_reject(self):
        for tag in ('v2.0.0', 'v1.0.7-rc1', 'v1.0.5', 'v1.0.7\nRUN foo'):
            with self.assertRaises(ValueError):
                plan(OLD, CFG, tag, D)
        for args in [(OLD, CFG, 'v1.0.6', D.replace('a'*64, 'b'*64)),
                     (OLD, CFG, 'v1.0.7', 'bad'), (OLD, '', 'v1.0.7', D),
                     (OLD*2, CFG, 'v1.0.7', D)]:
            with self.assertRaises(ValueError):
                plan(*args)
