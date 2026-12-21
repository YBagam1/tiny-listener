import hashlib
import io
import os
import sys
import zipfile
import windows_tools
import importlib.util
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

spec=importlib.util.spec_from_file_location('llr_setup',Path(__file__).with_name('setup.py'))
setup=importlib.util.module_from_spec(spec)
spec.loader.exec_module(setup)


class SetupChecks(unittest.TestCase):
    def test_install_preserves_library_and_calibration_and_is_repeatable(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);bundle=root/'bundle';destination=root/'Downloads'
            (bundle/'baby-player'/'assets').mkdir(parents=True)
            for name in ['shorten_audio.py','setup.py','Setup and Start.command']:(bundle/name).write_text('code')
            (bundle/'baby-player'/'server.py').write_text('server')
            (bundle/'baby-player'/'assets'/'model.bin').write_bytes(b'model')
            (bundle/'baby-player'/'clock-correction.json').write_text('new calibration')
            (destination/'baby-player').mkdir(parents=True)
            (destination/'baby-player'/'clock-correction.json').write_text('existing calibration')
            (destination/'processed').mkdir();(destination/'processed'/'original.wav').write_bytes(b'original')
            setup.install_files(bundle,destination);setup.install_files(bundle,destination)
            self.assertEqual((destination/'baby-player'/'clock-correction.json').read_text(),'existing calibration')
            self.assertEqual((destination/'processed'/'original.wav').read_bytes(),b'original')
            self.assertEqual((destination/'baby-player'/'assets'/'model.bin').read_bytes(),b'model')
            self.assertTrue((destination/'Setup and Start.command').is_file())

    @unittest.skipUnless(sys.version_info >= (3,12), 'Windows setup needs Python 3.12+')
    def test_windows_bad_checksum_rejected_then_install_and_relaunch_offline(self):
        archive = io.BytesIO()
        with zipfile.ZipFile(archive, 'w') as files:
            files.writestr('Release/app.exe', b'player')
            files.writestr('Release/required.dll', b'dependency')
            files.writestr('Release/other.exe', b'other')
        data = archive.getvalue()
        spec = ('https://example.com/package.zip', hashlib.sha256(data).hexdigest(), 'Release/app.exe')
        with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ, LOCALAPPDATA=temp), \
                patch.object(windows_tools, 'ARCHIVES', {'app': spec}), \
                patch.object(windows_tools.urllib.request, 'urlopen', side_effect=[io.BytesIO(b'bad'),io.BytesIO(data)]) as get:
            path = windows_tools.tool_path('app')
            with self.assertRaisesRegex(RuntimeError, 'checksum'):
                windows_tools.install()
            self.assertFalse(path.exists())
            windows_tools.install()
            windows_tools.install()
            self.assertEqual(get.call_count, 2)
            self.assertEqual(path.read_bytes(), b'player')
            self.assertEqual((path.parent/'required.dll').read_bytes(), b'dependency')
            self.assertFalse((path.parent/'other.exe').exists())

    def test_existing_server_reused_and_foreign_server_refused(self):
        destination=Path('/tmp/setup-library').resolve()
        with patch.object(setup,'health',return_value={'directory':str(destination/'final')}),patch.object(setup,'open_player') as opened,patch.object(setup.subprocess,'Popen') as launch:
            setup.start(destination)
            launch.assert_not_called();opened.assert_called_once_with('http://127.0.0.1:8765/')
        with patch.object(setup,'health',return_value={'directory':'/other/final'}),patch.object(setup.subprocess,'Popen') as launch:
            with self.assertRaises(RuntimeError):setup.start(destination)
            launch.assert_not_called()
        with patch.object(setup,'health',return_value=None),patch.object(setup,'port_busy',return_value=True),patch.object(setup.subprocess,'Popen') as launch:
            with self.assertRaises(RuntimeError):setup.start(destination)
            launch.assert_not_called()

    def test_check_mode_does_not_install_or_start(self):
        with patch.object(setup.sys,'argv',['setup.py','--check']),patch.object(setup,'verify') as verified,patch.object(setup,'install_files') as install,patch.object(setup,'start') as start:
            setup.main()
            verified.assert_called_once();install.assert_not_called();start.assert_not_called()

    @unittest.skipUnless(sys.platform=='darwin','Homebrew is macOS-only')
    def test_missing_dependencies_use_homebrew(self):
        with tempfile.TemporaryDirectory() as folder:
            missing=Path(folder)/'missing'
            processor=type('Processor',(),dict(FFMPEG=missing,VAD=missing))()
            with patch.object(setup.sys,'argv',['setup.py','--brew','/usr/local/bin/brew','--no-browser']),patch.object(setup,'load_processor',return_value=processor),patch.object(setup,'verify'),patch.object(setup,'install_files'),patch.object(setup,'start'),patch.object(setup.subprocess,'run') as run:
                setup.main()
                run.assert_called_once_with(['/usr/local/bin/brew','install','ffmpeg','whisper.cpp'],check=True)

    def test_model_checksum_checked_before_execution(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);model=root/'model.bin';model.write_bytes(b'corrupt')
            processor=type('Processor',(),dict(MODEL=model,FFMPEG=model,VAD=model))()
            with patch.object(setup,'load_processor',return_value=processor),patch.object(setup.subprocess,'run') as run:
                with self.assertRaisesRegex(RuntimeError,'checksum'):setup.verify(root)
                run.assert_not_called()

    @unittest.skipUnless(sys.platform=='darwin','Homebrew is macOS-only')
    def test_detects_intel_homebrew_tools_without_path_entries(self):
        processor=setup.load_processor(Path(__file__).resolve().parent)
        with patch.object(processor.shutil,'which',return_value=None),patch.object(Path,'is_file',lambda p:str(p).startswith('/usr/local/bin/')):
            self.assertEqual(processor.tool_path('whisper-vad-speech-segments'),Path('/usr/local/bin/whisper-vad-speech-segments'))
            self.assertEqual(processor.tool_path('ffmpeg'),Path('/usr/local/bin/ffmpeg'))


if __name__=='__main__':unittest.main()
