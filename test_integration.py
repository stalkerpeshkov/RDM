import tempfile, threading, time, unittest
from pathlib import Path
import tkinter as tk
import subprocess
import rin_download as r

class AppIntegration(unittest.TestCase):
    def test_gui_queue_and_mock_download(self):
        with tempfile.TemporaryDirectory() as temp:
            r.APPDATA=Path(temp)/"settings"
            root=tk.Tk();root.withdraw()
            try:
                a=r.App(root);a.folder.set(temp)
                from types import SimpleNamespace
                from unittest.mock import patch
                with patch.object(root,"clipboard_get",return_value="https://www.youtube.com/watch?v=example"):
                    self.assertEqual(a.link_shortcut(SimpleNamespace(keycode=86,keysym="Cyrillic_em")),"break")
                    self.assertEqual(a.link.get(),"https://www.youtube.com/watch?v=example")
                a.add()
                self.assertEqual(len(a.tree.get_children()),1)
                iid=a.tree.get_children()[0]
                a.compat.set(False)
                def fake(args,callback):
                    # no web access: emulate result from downloader using synthetic media
                    output=Path(args[args.index("-P")+1])/"authorized-synthetic-test.mp4"
                    subprocess.run([r.exe("ffmpeg"),"-hide_banner","-loglevel","error","-f","lavfi","-i","color=c=blue:s=320x240:r=15:d=1","-an","-c:v","libx264","-pix_fmt","yuv420p",str(output)],check=True,creationflags=r.CREATE_FLAGS)
                    callback("RD_EXPECT|none")
                    callback("RD_PROGRESS|100%|1 MiB/s|00:00")
                    callback("RD_FILE|"+str(output))
                    return 0
                a.run_process=fake
                a.start()
                until=time.monotonic()+15
                while a.running and time.monotonic()<until:
                    root.update();time.sleep(.05)
                self.assertFalse(a.running)
                self.assertEqual(a.tree.set(iid,"status"),"Без звука")
                self.assertTrue(Path(a.outputs[iid]).is_file())
                source=Path(a.outputs[iid]);out=source.with_name("test-compat.mp4")
                subprocess.run(r.compatible_cmd(source,out),check=True,capture_output=True,creationflags=r.CREATE_FLAGS)
                self.assertGreater(out.stat().st_size,0)
            finally:root.destroy()
if __name__=="__main__":unittest.main()
