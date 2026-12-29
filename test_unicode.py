import unittest, tempfile, subprocess, time, threading, functools
from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
import tkinter as tk
from urllib.parse import quote
import rin_download as r

class EndToEnd(unittest.TestCase):
    def test_real_downloader_local_authorized_video(self):
        with tempfile.TemporaryDirectory() as temp:
            base=Path(temp);src=base/"serve";out=base/"downloads_тест";src.mkdir();out.mkdir()
            # A synthetic blue frame and a test tone generated locally.
            f=src/"#шутка #прикол #смешно.mp4"
            subprocess.run([r.exe("ffmpeg"),"-hide_banner","-loglevel","error","-f","lavfi","-i","color=c=blue:s=320x240:r=15:d=1","-f","lavfi","-i","sine=frequency=440:duration=1","-c:v","libx264","-c:a","aac","-shortest",str(f)],check=True,creationflags=r.CREATE_FLAGS)
            class Quiet(SimpleHTTPRequestHandler):
                def log_message(self,*args):pass
            server=ThreadingHTTPServer(("127.0.0.1",0),functools.partial(Quiet,directory=str(src)))
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            # Override URL allowlist only in this test; production keeps strict site allowlist.
            real=r.platform;r.platform=lambda url:"Local test" if url.startswith("http://127.0.0.1:") else real(url)
            r.APPDATA=base/"settings"
            root=tk.Tk();root.withdraw()
            try:
                a=r.App(root);a.folder.set(str(out));a.link.set(f"http://127.0.0.1:{server.server_port}/{quote(f.name)}")
                a.add();iid=a.tree.get_children()[0]
                orig=a.run_process
                def capture(args,cb):
                    def record(line):
                        if line.startswith("RD_FILE|") or line.startswith("ERROR"):
                            print(ascii(line))
                        cb(line)
                    result=orig(args,record)
                    if "-P" in args:
                        print("Stage:",[ascii(str(x)) for x in Path(args[args.index("-P")+1]).glob("*")])
                    return result
                a.run_process=capture
                a.start()
                until=time.monotonic()+40
                while a.running and time.monotonic()<until:
                    root.update();time.sleep(.03)
                self.assertFalse(a.running)
                self.assertEqual(a.tree.set(iid,"status"),"Готово",a.info.get())
                final=Path(a.outputs[iid]);self.assertTrue(final.is_file())
                self.assertTrue(r.verify_media(final,True))
                self.assertFalse(any(out.glob(".RDM-*")))
            finally:
                root.destroy();r.platform=real;server.shutdown();server.server_close()
if __name__=="__main__":unittest.main()
