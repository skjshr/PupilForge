"""Output-volume checks run before FFmpeg and the first trace."""
import errno
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from pupilforge import tasks


class ExportStorageTests(unittest.TestCase):
    def test_missing_hard_links_stop_before_render(self):
        engine=Mock(scene="city-clear",max_frame=1)
        with tempfile.TemporaryDirectory() as folder:
            directory=Path(folder).resolve()
            def unsupported(source,target):
                self.assertEqual(source.parent.parent,directory)
                self.assertEqual(source.parent,target.parent)
                self.assertEqual(source.stat().st_size,0)
                raise OSError(errno.EPERM,"Operation not permitted")
            posix=SimpleNamespace(name="posix",link=unsupported)
            with patch.object(tasks,"os",posix),patch.object(tasks.shutil,"which",return_value="ffmpeg"), \
                    patch.object(tasks.subprocess,"Popen") as launch,patch.object(tasks,"_stream_frames") as draw:
                with self.assertRaisesRegex(ValueError,"hard link.*--output-dir"):
                    tasks.encode(engine,directory,{})
            launch.assert_not_called()
            draw.assert_not_called()
            self.assertEqual(list(directory.iterdir()),[])
