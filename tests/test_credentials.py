"""Offline credential precedence with temporary files and fake keys only."""
import contextlib
import io
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import openai
from openai import OpenAI

if int(openai.__version__.split('.')[0]) >= 3:
    import httpx2 as httpx
else:
    import httpx

from gpt_image_cli import cli


class CredentialTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.cwd = Path(self.tmp.name) / 'cwd'
        self.home = Path(self.tmp.name) / 'home'
        self.cwd.mkdir()
        self.home.mkdir()
        self.enterContext(patch.dict(os.environ, {}, clear=True))
        self.enterContext(patch.object(cli.Path, 'cwd', return_value=self.cwd))
        self.enterContext(patch.object(cli.Path, 'home', return_value=self.home))

    def write_key(self, folder, value):
        (folder / '.env').write_text(f'OPENAI_API_KEY={value}\n', encoding='utf-8')

    def assert_selected_key(self, expected):
        cli._load_env_chain()
        self.assertEqual(os.environ.get('OPENAI_API_KEY'), expected)
        if expected:
            # An in-process transport keeps this check independent of OS networking.
            transport = httpx.MockTransport(lambda request: self.fail('Unexpected HTTP request'))
            with OpenAI(http_client=httpx.Client(transport=transport), max_retries=0) as client:
                self.assertEqual(client.api_key, expected)
                self.assertEqual(client.max_retries, 0)

    def test_process_key_wins(self):
        os.environ['OPENAI_API_KEY'] = 'fake-process-key'
        self.write_key(self.cwd, 'fake-cwd-key')
        self.write_key(self.home, 'fake-home-key')

        self.assert_selected_key('fake-process-key')

    def test_cwd_key_wins_over_home(self):
        self.write_key(self.cwd, 'fake-cwd-key')
        self.write_key(self.home, 'fake-home-key')

        self.assert_selected_key('fake-cwd-key')

    def test_home_key_fallback(self):
        (self.cwd / '.env').write_text('OTHER_SETTING=fake\n', encoding='utf-8')
        self.write_key(self.home, 'fake-home-key')

        self.assert_selected_key('fake-home-key')

    def test_no_key_stays_absent(self):
        self.assert_selected_key(None)
        self.assertNotIn('OPENAI_API_KEY', os.environ)

    def test_existing_empty_key_does_not_fall_back(self):
        os.environ['OPENAI_API_KEY'] = ''
        self.write_key(self.cwd, 'fake-cwd-key')
        self.write_key(self.home, 'fake-home-key')

        self.assert_selected_key('')
        self.assertIn('OPENAI_API_KEY', os.environ)

    def test_cli_uses_selected_codex_gateway(self):
        config = '''model_provider = "one"
[model_providers.one]
base_url = "https://one.example/v1"
experimental_bearer_token = "fake-one"
[model_providers.two]
base_url = "https://two.example/proxy/v1"
experimental_bearer_token = "fake-two"
[profiles.work]
model_provider = "two"
'''
        for use_profile in (False, True):
            with self.subTest(profile=use_profile):
                if use_profile:
                    directory = self.cwd / 'custom-home'
                    os.environ['CODEX_HOME'] = str(directory)
                else:
                    directory = self.home / '.codex'
                directory.mkdir()
                contents = ('profile = "work"\n' if use_profile else '') + config
                (directory / 'config.toml').write_text(contents, encoding='utf-8')
                requests = []

                def respond(request):
                    requests.append(request)
                    return httpx.Response(200, json={'data': [{'b64_json': 'b2s='}]})

                with httpx.Client(transport=httpx.MockTransport(respond)) as transport:
                    def build_client(**kwargs):
                        return OpenAI(http_client=transport, **kwargs)

                    output = self.cwd / 'image.png'
                    with patch.object(cli, 'OpenAI', side_effect=build_client), \
                         patch.object(sys, 'argv', ['gpt-image', '-p', 'test', '-f', str(output)]), \
                         contextlib.redirect_stdout(io.StringIO()):
                        self.assertEqual(cli.main(), 0)
                prefix = 'https://two.example/proxy/v1' if use_profile else 'https://one.example/v1'
                self.assertEqual(str(requests[0].url), prefix + '/images/generations')
                auth = 'Bearer fake-two' if use_profile else 'Bearer fake-one'
                self.assertEqual(requests[0].headers['Authorization'], auth)
                self.assertEqual(output.read_bytes(), b'ok')
                self.assertNotIn('OPENAI_API_KEY', os.environ)

    def test_incomplete_explicit_settings_block_codex_lookup(self):
        for setting, value in [('OPENAI_BASE_URL', 'https://other.example'), ('OPENAI_API_KEY', '')]:
            with self.subTest(setting=setting), patch.dict(os.environ, {setting: value}), \
                 patch.object(sys, 'argv', ['gpt-image', '-p', 'test']), \
                 patch.object(cli, 'read_gateway') as lookup, patch.object(cli, 'OpenAI') as client, \
                 contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(cli.main(), 2)
                lookup.assert_not_called()
                client.assert_not_called()

    def test_unusable_codex_config_stops_before_request(self):
        directory = self.home / '.codex'
        directory.mkdir()
        for contents in ('fake-secret = [', 'model_provider = "absent"',
                         'model_provider = "one"\n[model_providers.one]\nexperimental_bearer_token = "fake-secret"'):
            (directory / 'config.toml').write_text(contents, encoding='utf-8')
            with self.subTest(contents=contents), patch.object(sys, 'argv', ['gpt-image', '-p', 'test']), \
                 patch.object(cli, 'OpenAI') as client, contextlib.redirect_stderr(io.StringIO()) as errors:
                self.assertEqual(cli.main(), 2)
                client.assert_not_called()
                self.assertNotIn('fake-secret', errors.getvalue())


if __name__ == '__main__':
    unittest.main()
