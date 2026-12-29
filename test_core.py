import unittest, tempfile
from pathlib import Path
import rin_download as r
class TestCore(unittest.TestCase):
    def test_hosts(self):
        for url,name in [("https://youtu.be/abc","YouTube"),("https://www.youtube.com/watch?v=abc","YouTube"),("https://www.instagram.com/reel/abc/","Instagram"),("https://v.redd.it/abcd","Reddit"),("https://www.reddit.com/r/test/comments/abc/","Reddit")]:
            self.assertEqual(r.platform(url),name)
        for url in ["http://youtube.com", "https://youtube.com.evil.com", "https://youtube.com@evil.com", "file:///C:/foo", "https://x.com", "https://reddit.com:8443"]:
            self.assertIsNone(r.platform(url))
    def test_cmd(self):
        url="https://youtu.be/abc"
        a=r.download_cmd(url,Path("C:/test"),2160,True)
        self.assertEqual(a[-2:],["--",url])
        self.assertIn("--ignore-config",a)
        self.assertIn("--no-playlist",a)
        self.assertIn("res:1080",a[a.index("-S")+1])
        self.assertIn("--no-cookies-from-browser",a)
        auth=r.download_cmd(url,Path("C:/test"),1080,False,"edge")
        self.assertEqual(auth[auth.index("--cookies-from-browser")+1],"edge")
        self.assertNotIn("--no-cookies-from-browser",auth)
        self.assertIn("--remux-video",a)
    def test_unicode_recovery(self):
        with tempfile.TemporaryDirectory() as d:
            stage=Path(d).resolve()
            final=stage/"#шутка #прикол.mp4";final.write_bytes(b"placeholder")
            (stage/"clip.f136.mp4").write_bytes(b"intermediate")
            self.assertEqual(r.resolve_finished_file(stage,'missing_����.mp4'),final)
            import json
            self.assertEqual(r.resolve_finished_file(stage,json.dumps(str(final))),final)
            (stage/"ambiguous.mp4").write_bytes(b"placeholder")
            with self.assertRaises(ValueError):r.resolve_finished_file(stage,"unreadable.mp4")
    def test_progress(self):
        self.assertEqual(r.parse_progress("RD_PROGRESS| 32.4%| 5 MB/s|00:02"),(32.4,"5 MB/s","00:02"))
        self.assertIsNone(r.parse_progress("noise"))
        self.assertEqual(r.parse_progress("RD_PROGRESS|NA|NA|NA")[0],0)
    def test_compat(self):
        a=r.compatible_cmd("foo.mp4","bar.mp4")
        self.assertIn("libx264",a);self.assertIn("aac",a);self.assertIn("-n",a)
if __name__=="__main__":unittest.main()
