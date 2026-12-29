import unittest, tempfile, subprocess, time
from pathlib import Path
import tkinter as tk
import rin_download as r

class RetryTests(unittest.TestCase):
    def run_case(self, mode):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)
            r.APPDATA=folder/"settings"
            root=tk.Tk();root.withdraw()
            try:
                a=r.App(root);a.folder.set(tmp);a.link.set("https://www.youtube.com/shorts/example")
                a.add();iid=a.tree.get_children()[0];calls=[]
                def fake(args,cb):
                    calls.append(args)
                    stage=Path(args[args.index("-P")+1])
                    self.assertTrue(stage.name.startswith(".RDM-"))
                    self.assertEqual(stage.parent,folder)
                    if len(calls)==1:
                        (stage/"incomplete.f136.mp4").write_bytes(b"partial")
                        cb("ERROR: network connection reset")
                        return 1
                    if mode=="fail":
                        (stage/"broken.mp4").write_bytes(b"corrupt")
                        cb("RD_EXPECT|aac");cb("RD_FILE|"+str(stage/"broken.mp4"))
                        return 0
                    output=stage/"result.mp4"
                    subprocess.run([r.exe("ffmpeg"),"-hide_banner","-loglevel","error","-f","lavfi","-i","color=c=blue:s=320x240:r=15:d=1","-f","lavfi","-i","sine=frequency=440:duration=1","-c:v","libx264","-c:a","aac","-shortest",str(output)],check=True,creationflags=r.CREATE_FLAGS)
                    cb("RD_EXPECT|aac");cb("RD_FILE|"+str(output))
                    return 0
                a.run_process=fake;a.start()
                limit=time.monotonic()+20
                while a.running and time.monotonic()<limit:
                    root.update();time.sleep(.03)
                self.assertFalse(a.running)
                self.assertEqual(len(calls),2)
                self.assertIn("--check-formats",calls[1])
                self.assertFalse(any(folder.glob(".RDM-*")))
                self.assertFalse(any(folder.glob("*.f136.mp4")))
                if mode=="fail":
                    self.assertEqual(a.tree.set(iid,"status"),"Ошибка")
                    self.assertFalse(any(folder.glob("*.mp4")))
                else:
                    self.assertEqual(a.tree.set(iid,"status"),"Готово")
                    self.assertTrue(r.verify_media(folder/"result.mp4",True))
            finally:root.destroy()
    def test_retry_and_valid_audio(self):self.run_case("ok")
    def test_no_partial_on_failure(self):self.run_case("fail")
    def test_single_mp4_and_cookie_error(self):
        self.assertEqual(r.format_selector(0),"b[ext=mp4]/b")
        self.assertFalse(r.can_retry("ERROR: Could not copy Chrome cookie database"))
        self.assertIn("Без входа",r.error_hint("ERROR: Could not copy Chrome cookie database"))
if __name__=="__main__":unittest.main()
