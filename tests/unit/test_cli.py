"""Komut satırı giriş noktaları ve yapılandırma testleri."""

import importlib
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch


class RunAppTests(unittest.TestCase):
    def test_argv_contains_app_path_and_safe_defaults(self):
        from metinkalkan import cli

        captured = {}

        def fake_main():
            captured['argv'] = list(sys.argv)
            return 0

        with (
            patch('streamlit.web.cli.main', side_effect=fake_main),
            patch.object(sys, 'argv', ['metinkalkan', '--server.port', '8502']),
            self.assertRaises(SystemExit),
        ):
            cli.run_app()

        argv = captured['argv']
        self.assertEqual(argv[:2], ['streamlit', 'run'])
        self.assertTrue(Path(argv[2]).is_file())
        self.assertTrue(argv[2].endswith('streamlit_app.py'))
        self.assertIn('--server.address=127.0.0.1', argv)
        self.assertIn('--browser.gatherUsageStats=false', argv)
        # Kullanıcının verdiği ek seçenekler sona eklenir.
        self.assertEqual(argv[-2:], ['--server.port', '8502'])


class ConfigTests(unittest.TestCase):
    def tearDown(self):
        import metinkalkan.config

        importlib.reload(metinkalkan.config)

    def test_env_variable_overrides_project_root(self):
        import metinkalkan.config

        with patch.dict(os.environ, {'METINKALKAN_HOME': str(Path('/tmp/mk-home'))}):
            config = importlib.reload(metinkalkan.config)
            self.assertEqual(config.PROJECT_ROOT, Path('/tmp/mk-home').resolve())
            self.assertEqual(config.MODELS_DIR, config.PROJECT_ROOT / 'models')

    def test_source_checkout_uses_repository_root(self):
        import metinkalkan.config

        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop('METINKALKAN_HOME', None)
            config = importlib.reload(metinkalkan.config)
            self.assertTrue((config.PROJECT_ROOT / 'pyproject.toml').is_file())
