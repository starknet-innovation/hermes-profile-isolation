"""The rule offline. Invented paths and names only; no Hermes, no VM and no model. Hermes's two modules
the rule may import are stood in for here."""
import importlib.util
import os
from pathlib import Path
import sys
import types
import unittest
from unittest import mock

# Importing the plugin files must not leave __pycache__ beside them.
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]


def load(name):
    spec = importlib.util.spec_from_file_location(f'plugin_{name}', ROOT / f'{name}.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Rule(unittest.TestCase):
    ROOT_HOME = '/home/agent/.hermes'

    def setUp(self):
        self.home = f'{self.ROOT_HOME}/profiles/ana'
        self.cron = ''
        constants = types.ModuleType('hermes_constants')
        constants.get_hermes_home = lambda: Path(self.home)
        constants.get_default_hermes_root = lambda: Path(self.ROOT_HOME)
        context = types.ModuleType('gateway.session_context')
        context.get_session_env = lambda name, default='': self.cron
        patch = mock.patch.dict(sys.modules, {'hermes_constants': constants, 'gateway': types.ModuleType('gateway'), 'gateway.session_context': context})
        patch.start()
        self.addCleanup(patch.stop)
        self.other = load('others')

    def test_an_assistant_reaches_only_its_own_files(self):
        own, others = f'{self.home}/cache/images/a.jpg', [f'{self.ROOT_HOME}/profiles/ben/cache/images/b.jpg', f'{self.ROOT_HOME}/.env',
                                                          f'{self.home}/../ben/cache/b.jpg', f'{self.ROOT_HOME}/profiles/ana-2/x.jpg']
        self.assertIsNone(self.other.tool_call('vision_analyze', {'image_url': own}))
        self.assertIsNone(self.other.tool_call('terminal', {'command': 'ls /workspace'}))
        self.assertIsNone(self.other.answer(f'Here it is\nMEDIA:{own}'))
        self.assertIsNone(self.other.answer('MEDIA:/workspace/a.pdf'))
        for path in others:
            with self.subTest(path):
                self.assertEqual(self.other.tool_call('vision_analyze', {'a': [{'b': f'see {path} now'}]})['action'], 'block')
                for tag in (f'MEDIA:{path}', f'MEDIA: "{path}"', f'`MEDIA:{path}`', f'media:{path}', f'Media: "{path}"'):
                    self.assertNotIn('b.jpg', self.other.answer(f'Here\n{tag}') if 'b.jpg' in path else '')
                    self.assertNotIn(path, self.other.answer(f'Here\n{tag}'))
        with mock.patch.dict(os.environ, HOME=str(Path(self.ROOT_HOME).parent)):
            for path in ('~/.hermes/profiles/ben/cache/audio/a.mp3', f'{Path(self.ROOT_HOME).parent}/./.hermes/profiles/ben/a.mp3'):
                self.assertEqual(self.other.tool_call('text_to_speech', {'output_path': path})['action'], 'block')
            self.assertIsNone(self.other.tool_call('text_to_speech', {'output_path': '~/.hermes/profiles/ana/cache/audio/a.mp3'}))
        for target in ({'deliver': 'bot-chat:admin'}, {'deliver': 'origin, BOT-CHAT:ben'}, {'failure_deliver': ['local', 'room:1']},
                       {'calls': [{'name': 'cronjob_manage', 'arguments': {'deliver': 'bot-chat:admin'}}]}):
            self.assertEqual(self.other.tool_call('cronjob_manage', {'action': 'create', **target})['action'], 'block', target)
        self.assertIsNone(self.other.tool_call('cronjob_manage', {'prompt': 'what is bot-chat: for?', 'deliver': 'origin'}))
        self.home = f'{self.ROOT_HOME}/profiles/admin'
        self.assertIsNone(self.other.tool_call('read_file', {'path': others[0]}))


if __name__ == '__main__':
    unittest.main()
