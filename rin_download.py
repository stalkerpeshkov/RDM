import os, sys, re, json, queue, threading, subprocess, shutil, tempfile, time, webbrowser
from pathlib import Path
from urllib.parse import urlsplit
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

NAME = "RDM"
REPO = "https://github.com/stalkerpeshkov/RDM"
BLOG = "https://t.me/blogpeshika"
VERSION = "0.2.0"
APPDATA = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / NAME
BIN = Path(getattr(sys, "_MEIPASS", Path(__file__).parent)) / "tools"
CREATE_FLAGS = getattr(subprocess, "CREATE_NO_WINDOW", 0)
SITES = {
    "YouTube": ("youtube.com", "youtu.be"),
    "Instagram": ("instagram.com",),
    "Reddit": ("reddit.com", "redd.it"),
}
QUALITY = {"Лучшее (до 4K)": 2160, "1440p": 1440, "1080p": 1080,
           "720p": 720, "480p": 480, "360p": 360, "Один MP4": 0}

def platform(url):
    try:
        u = urlsplit(url.strip())
        h = (u.hostname or "").lower().rstrip(".")
        if u.scheme != "https" or u.username or u.password or u.port not in (None, 443) or len(url) > 4096:
            return None
        for site, domains in SITES.items():
            if any(h == d or h.endswith("." + d) for d in domains):
                return site
    except ValueError:
        pass
    return None

def exe(name):
    bundled = BIN / (name + ".exe")
    if bundled.is_file():
        return str(bundled)
    return shutil.which(name) or str(bundled)

def load_settings():
    try:
        return json.loads((APPDATA / "settings.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}

def save_settings(settings):
    try:
        APPDATA.mkdir(parents=True, exist_ok=True)
        p = APPDATA / "settings.json"
        p.with_suffix(".tmp").write_text(json.dumps(settings, ensure_ascii=False), encoding="utf-8")
        p.with_suffix(".tmp").replace(p)
    except OSError:
        pass

def format_selector(height):
    # Sort by resolution externally so portrait clips and 4K AV1/VP9 are not
    # accidentally degraded merely to prefer H.264. Keep silent clips usable.
    return "b[ext=mp4]/b" if height == 0 else "bv*+ba/b/bv"

def yt_base(browser=None):
    auth = ["--cookies-from-browser",browser] if browser in ("chrome","edge","firefox") else ["--no-cookies-from-browser"]
    return [exe("yt-dlp"), "--ignore-config", "--encoding", "utf-8", "--no-cache-dir",
            "--no-playlist", "--no-cookies", *auth,
            "--ffmpeg-location", str(Path(exe("ffmpeg")).parent),
            "--js-runtimes", "deno:" + exe("deno"),
            "--socket-timeout", "30", "--retries", "3", "--fragment-retries", "3"]

def download_cmd(url, folder, height, compat=False, browser=None, retry=False):
    if not platform(url):
        raise ValueError("Не поддерживается эта ссылка.")
    if compat:
        height = min(height,1080)
    selector = "bv*+ba[ext=webm]/bv*+ba/b" if retry else format_selector(height)
    return yt_base(browser) + (["--check-formats"] if retry else []) + [
        "--no-overwrites", "--windows-filenames", "--trim-filenames", "140",
        "--playlist-items", "1", "--newline", "--progress",
        "--progress-template", "download:RD_PROGRESS|%(progress._percent_str)s|%(progress._speed_str)s|%(progress._eta_str)s",
        "--print", "before_dl:RD_EXPECT|%(acodec)s",
        "--print", "after_move:RD_FILE|%(filepath)j", "--no-simulate",
        "--merge-output-format", "mp4", "--remux-video", "mp4",
        "-f", selector, "-S", f"res:{height or 1080},vcodec:h264,acodec:aac,ext:mp4:m4a", "-P", str(folder),
        "-o", "%(title).120B [%(id)s].%(ext)s", "--", url]

def stop_process(proc):
    if proc and proc.poll() is None:
        if os.name == "nt":
            try:
                subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"],
                               capture_output=True, timeout=8, creationflags=CREATE_FLAGS)
            except (OSError, subprocess.TimeoutExpired):
                pass
        if proc.poll() is None:
            proc.kill()

def parse_progress(line):
    if not line.startswith("RD_PROGRESS|"):
        return None
    fields = line.split("|")
    if len(fields) != 4:
        return None
    try:
        value = float(fields[1].strip().rstrip("%"))
    except ValueError:
        value = 0
    return max(0, min(value, 100)), fields[2].strip(), fields[3].strip()

def compatible_cmd(source, dest):
    return [exe("ffmpeg"), "-hide_banner", "-nostdin", "-n", "-i", str(source),
            "-map", "0:v:0", "-map", "0:a:0?", "-c:v", "libx264", "-preset", "fast",
            "-crf", "23", "-vf", r"scale=if(gt(iw\,ih)\,min(iw\,1920)\,min(iw\,1080)):if(gt(iw\,ih)\,min(ih\,1080)\,min(ih\,1920)):force_original_aspect_ratio=decrease:force_divisible_by=2", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
            "-movflags", "+faststart", str(dest)]

def unique_compat(source):
    out = source.with_stem(source.stem + " - Telegram")
    i = 2
    while out.exists():
        out = source.with_stem(source.stem + f" - Telegram {i}")
        i += 1
    return out

def resolve_finished_file(stage, reported):
    # yt-dlp stdout on Windows may use an OEM/ANSI code page, even when the
    # parent requests UTF-8. Never infer a filename solely from decoded output.
    try:
        decoded=json.loads(reported)
        if isinstance(decoded,str):reported=decoded
    except (ValueError,TypeError):
        pass
    try:
        candidate=Path(reported).resolve()
        if candidate.is_relative_to(stage) and candidate.is_file():
            return candidate
    except (OSError,ValueError):
        pass
    # This private per-job folder starts empty, and this function is reached
    # only after successful exit + after_move notification. Exclude yt-dlp
    # intermediate per-format files, and never guess between multiple outputs.
    finals=[x.resolve() for x in stage.iterdir()
            if x.is_file() and x.suffix.lower()==".mp4"
            and not re.search(r"\.f\d+(?:[-\w]+)?\.mp4$",x.name,re.I)]
    if len(finals)==1 and finals[0].is_relative_to(stage):
        return finals[0]
    raise ValueError("Загрузчик сообщил о завершении, но готовый MP4 не найден.")

def verify_media(path, expected_audio=True):
    if not path.is_file() or path.stat().st_size == 0 or path.suffix.lower() != ".mp4":
        raise ValueError("Готовый MP4 не найден.")
    probe=subprocess.run([exe("ffprobe"),"-v","error","-show_streams","-show_format","-of","json",str(path)],
                         capture_output=True,text=True,encoding="utf-8",errors="replace",
                         timeout=30,creationflags=CREATE_FLAGS)
    if probe.returncode:
        raise ValueError("Итоговый файл не прошёл проверку FFprobe.")
    info=json.loads(probe.stdout)
    streams=info.get("streams",[])
    if not any(x.get("codec_type")=="video" for x in streams):
        raise ValueError("В файле нет видеопотока.")
    audio=any(x.get("codec_type")=="audio" for x in streams)
    if expected_audio and not audio:
        raise ValueError("Звуковая дорожка не скачалась.")
    return audio

def publish_file(path, folder):
    # Stage and destination are on the same volume. Windows rename does not overwrite.
    dest=folder/path.name
    i=2
    while dest.exists():
        dest=folder/(path.stem+f" ({i})"+path.suffix)
        i+=1
    path.rename(dest)
    return dest

def error_hint(reason):
    lower=reason.lower()
    if "could not copy" in lower and "cookie" in lower:
        return "Chrome/Edge не дали прочитать cookies. Для открытого видео выбери «Без входа». Если необходима авторизация, попробуй свою сессию Firefox. "+reason
    if any(x in lower for x in ("login","sign in","authentication","cookies","403")):
        return "Площадка отклонила запрос или требует вход. "+reason
    if any(x in lower for x in ("unavailable","private","drm")):
        return "Ролик недоступен для сохранения. "+reason
    return reason

def can_retry(reason):
    return not any(x in reason.lower() for x in
                   ("login","sign in","authentication","cookie","private","drm","unavailable","paywall","members-only","age-restricted","copyright","403 forbidden"))

BG="#171521"; PANEL="#211e2c"; BORDER="#393246"; TEXT="#f2eef9"; MUTED="#a9a1b9"; ACCENT="#a58aff"
class App:
    def __init__(self, root):
        self.root = root
        self.events = queue.Queue()
        self.cancel = threading.Event()
        self.proc_lock = threading.Lock()
        self.proc = None
        self.active = None
        self.running = False
        self.urls = {}
        self.outputs = {}
        self.details = {}
        self.serial = 0
        self.settings = load_settings()
        root.title(f"{NAME}  |  {VERSION}")
        root.configure(bg=BG)
        root.geometry("1020x710")
        root.minsize(840, 620)
        root.protocol("WM_DELETE_WINDOW", self.close)
        try: root.iconbitmap(str(Path(getattr(sys,"_MEIPASS",Path(__file__).parent))/"rin.ico"))
        except tk.TclError: pass
        self.style()
        self.build()
        self.root.after(100, self.drain)

    def style(self):
        s = ttk.Style()
        s.theme_use("clam")
        s.configure(".", font=("Segoe UI", 10), background=BG, foreground=TEXT, fieldbackground=PANEL)
        s.configure("TFrame", background=BG)
        s.configure("Panel.TFrame", background=PANEL)
        s.configure("TLabel", background=BG, foreground=TEXT)
        s.configure("Muted.TLabel", foreground=MUTED)
        s.configure("Title.TLabel", font=("Segoe UI Semibold", 27), foreground=TEXT)
        s.configure("TButton", background=PANEL, foreground=TEXT, padding=(12,8), bordercolor=BORDER)
        s.map("TButton", background=[("active","#322b43"),("disabled",BG)], foreground=[("disabled","#777081")])
        s.configure("Accent.TButton", background=ACCENT, foreground="#15101f", font=("Segoe UI Semibold", 10))
        s.map("Accent.TButton", background=[("active","#c0adff"),("disabled","#514865")])
        s.configure("TEntry", fieldbackground=PANEL, foreground=TEXT, insertcolor=TEXT, bordercolor=BORDER, padding=8)
        s.configure("TCombobox", fieldbackground=PANEL, foreground=TEXT, arrowcolor=TEXT, padding=6)
        s.map("TCombobox", fieldbackground=[("readonly",PANEL)], foreground=[("readonly",TEXT)], selectbackground=[("readonly",PANEL)], selectforeground=[("readonly",TEXT)])
        s.configure("Treeview", fieldbackground=PANEL, background=PANEL, foreground=TEXT, rowheight=30, bordercolor=BORDER)
        s.configure("Treeview.Heading", background="#30293d", foreground=TEXT, font=("Segoe UI Semibold", 10), relief="flat")
        s.map("Treeview", background=[("selected","#5a4685")])
        s.configure("Horizontal.TProgressbar", troughcolor=PANEL, background=ACCENT, bordercolor=BORDER)
        s.configure("TCheckbutton", background=BG, foreground=TEXT)

    def build(self):
        r=self.root
        r.columnconfigure(0,weight=1)
        r.rowconfigure(4,weight=1)
        header=ttk.Frame(r,padding=(25,20,25,8))
        header.grid(row=0,column=0,sticky="ew")
        header.columnconfigure(0,weight=1)
        ttk.Label(header,text="RDM",style="Title.TLabel").grid(row=0,column=0,sticky="w")
        ttk.Label(header,text="Rin Download Manager  ·  YouTube  ·  Instagram  ·  Reddit",style="Muted.TLabel").grid(row=1,column=0,sticky="w")
        form=ttk.Frame(r,padding=(25,8))
        form.grid(row=1,column=0,sticky="ew"); form.columnconfigure(1,weight=1)
        self.link=tk.StringVar()
        ttk.Label(form,text="Ссылка").grid(row=0,column=0,sticky="w",padx=(0,12))
        self.entry=ttk.Entry(form,textvariable=self.link)
        self.entry.grid(row=0,column=1,sticky="ew",padx=(0,8))
        self.entry.bind("<Return>",lambda _: self.add())
        self.entry.bind("<Control-KeyPress>",self.link_shortcut)
        ttk.Button(form,text="Вставить",command=self.paste).grid(row=0,column=2,padx=(0,8))
        ttk.Button(form,text="В очередь  +",style="Accent.TButton",command=self.add).grid(row=0,column=3)
        self.folder=tk.StringVar(value=self.settings.get("folder",str(Path.home()/"Downloads")))
        ttk.Label(form,text="Папка").grid(row=1,column=0,sticky="w",pady=(10,0))
        ttk.Entry(form,textvariable=self.folder).grid(row=1,column=1,columnspan=2,sticky="ew",padx=(0,8),pady=(10,0))
        ttk.Button(form,text="Обзор...",command=self.choose_folder).grid(row=1,column=3,sticky="ew",pady=(10,0))
        opts=ttk.Frame(r,padding=(25,4))
        opts.grid(row=2,column=0,sticky="ew")
        ttk.Label(opts,text="Качество:").pack(side="left",padx=(0,8))
        q=self.settings.get("quality","1080p")
        self.quality=tk.StringVar(value=q if q in QUALITY else "1080p")
        ttk.Combobox(opts,textvariable=self.quality,values=list(QUALITY),state="readonly",width=20).pack(side="left",padx=(0,20))
        self.compat=tk.BooleanVar(value=bool(self.settings.get("compat",False)))
        ttk.Checkbutton(opts,text="Версия для Telegram (H.264/AAC, ≤1080p)",variable=self.compat).pack(side="left")
        permission=ttk.Frame(r,padding=(25,2,25,10))
        permission.grid(row=3,column=0,sticky="ew")
        ttk.Label(permission,text="Сохраняй только свои видео или материалы с разрешением.",style="Muted.TLabel").pack(side="left")
        self.browser=tk.StringVar(value="Без входа")
        ttk.Combobox(permission,textvariable=self.browser,values=("Без входа","Chrome","Edge","Firefox"),state="readonly",width=13).pack(side="right")
        ttk.Label(permission,text="Сессия:",style="Muted.TLabel").pack(side="right",padx=(0,8))
        pane=ttk.Frame(r,padding=(25,0,25,8));pane.grid(row=4,column=0,sticky="nsew")
        pane.columnconfigure(0,weight=1);pane.rowconfigure(1,weight=1)
        ttk.Label(pane,text="ОЧЕРЕДЬ ЗАГРУЗОК",font=("Segoe UI Semibold",11)).grid(row=0,column=0,sticky="w",pady=(0,6))
        self.tree=ttk.Treeview(pane,columns=("site","link","quality","status"),show="headings",selectmode="browse")
        for c,title,w in [("site","Площадка",100),("link","Ссылка / файл",420),("quality","Качество",105),("status","Статус",185)]:
            self.tree.heading(c,text=title);self.tree.column(c,width=w,minwidth=75,stretch=c=="link")
        self.tree.grid(row=1,column=0,sticky="nsew")
        scroll=ttk.Scrollbar(pane,orient="vertical",command=self.tree.yview);scroll.grid(row=1,column=1,sticky="ns")
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.tag_configure("done",foreground="#8ce4bf");self.tree.tag_configure("error",foreground="#ffadb2")
        self.tree.bind("<Double-1>",lambda _:self.open_selected())
        self.tree.bind("<<TreeviewSelect>>",self.show_detail)
        controls=ttk.Frame(r,padding=(25,0,25,8));controls.grid(row=5,column=0,sticky="ew")
        self.start_btn=ttk.Button(controls,text="▶  Начать загрузку",style="Accent.TButton",command=self.start); self.start_btn.pack(side="left",padx=(0,8))
        self.stop_btn=ttk.Button(controls,text="Остановить",command=self.stop,state="disabled");self.stop_btn.pack(side="left",padx=(0,8))
        ttk.Button(controls,text="Удалить выбранное",command=self.remove).pack(side="left",padx=(0,8))
        ttk.Button(controls,text="Открыть папку",command=self.open_folder).pack(side="right")
        bottom=ttk.Frame(r,padding=(25,4,25,20));bottom.grid(row=6,column=0,sticky="ew");bottom.columnconfigure(0,weight=1)
        self.bar=ttk.Progressbar(bottom,maximum=100);self.bar.grid(row=0,column=0,sticky="ew")
        self.info=tk.StringVar(value="Готова к работе. Добавь ссылку и нажми «Начать загрузку».")
        ttk.Label(bottom,textvariable=self.info,style="Muted.TLabel",wraplength=940).grid(row=1,column=0,sticky="w",pady=(8,0))
        footer=ttk.Frame(bottom,padding=(0,9,0,0));footer.grid(row=2,column=0,sticky="ew")
        for title,url in (("GitHub",REPO),("Telegram · Рин на связи!",BLOG)):
            link=tk.Label(footer,text=title,bg=BG,fg=ACCENT,cursor="hand2",font=("Segoe UI",10,"underline"),takefocus=True)
            link.pack(side="left",padx=(0,18))
            link.bind("<Button-1>",lambda _,u=url:webbrowser.open(u))
            link.bind("<Return>",lambda _,u=url:webbrowser.open(u))
        self.entry.focus_set()

    def link_shortcut(self,event):
        # Windows virtual-key codes stay stable even with the Russian layout.
        if event.keycode == 86 or event.keysym.lower() == "v":
            try:
                value=self.root.clipboard_get().strip()
                if self.entry.selection_present():self.entry.delete("sel.first","sel.last")
                self.entry.insert("insert",value)
            except tk.TclError:self.info.set("Буфер обмена пуст.")
            return "break"
        if event.keycode == 67 or event.keysym.lower() == "c":
            if self.entry.selection_present():
                self.root.clipboard_clear()
                self.root.clipboard_append(self.entry.get()[self.entry.index("sel.first"):self.entry.index("sel.last")])
            return "break"

    def paste(self):
        try:
            self.link.set(self.root.clipboard_get().strip())
        except tk.TclError:
            self.info.set("Буфер обмена пуст.")

    def choose_folder(self):
        p=filedialog.askdirectory(initialdir=self.folder.get())
        if p:self.folder.set(p)

    def add(self):
        url=self.link.get().strip()
        site=platform(url)
        if not site:
            self.info.set("Вставь HTTPS-ссылку на YouTube, Instagram или Reddit.");return
        if any(j[0]==url and (self.tree.set(i,"status")=="В очереди" or self.tree.set(i,"status").startswith("Загрузка")) for i,j in self.urls.items()):
            self.info.set("Эта ссылка уже в очереди.");return
        try:
            folder=Path(self.folder.get()).expanduser().resolve()
            if not folder.is_dir():raise ValueError()
        except (ValueError,OSError):
            self.info.set("Выбери существующую папку.");return
        browser=self.browser.get().lower() if self.browser.get()!="Без входа" else None
        if browser and not messagebox.askyesno(NAME, "Для этой загрузки yt-dlp прочитает cookies выбранного браузера на этом ПК. Пароли не запрашиваются; программа не выгружает cookies в файл. Продолжить со своей сессией?"):
            return
        self.serial+=1;iid=str(self.serial)
        label=self.quality.get()
        self.urls[iid]=(url,folder,QUALITY[label],self.compat.get(),browser)
        self.tree.insert("", "end", iid=iid, values=(site,url,label,"В очереди"))
        self.link.set("")
        self.browser.set("Без входа")
        self.info.set("Добавлено в очередь.")
        self.persist()

    def persist(self):
        save_settings({"folder":self.folder.get(),"quality":self.quality.get(),"compat":self.compat.get()})

    def start(self):
        if self.running:return
        if not any(self.tree.set(i,"status")=="В очереди" for i in self.tree.get_children()):
            self.info.set("Сначала добавь ссылку в очередь.");return
        self.running=True;self.cancel.clear();self.start_btn.configure(state="disabled")
        self.stop_btn.configure(state="normal")
        # Snapshot queue on UI thread; newly added links will run on the next start.
        tasks=[(i,self.urls[i]) for i in self.tree.get_children() if self.tree.set(i,"status")=="В очереди"]
        threading.Thread(target=self.worker,args=(tasks,),daemon=True).start()

    def run_process(self,args,callback):
        with self.proc_lock:
            if self.cancel.is_set():return -1
            self.proc=subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,
                    encoding="utf-8",errors="replace",creationflags=CREATE_FLAGS,bufsize=1,
                    env={**os.environ,"PYTHONIOENCODING":"utf-8","PYTHONUTF8":"1","NO_COLOR":"1"})
            proc=self.proc
        try:
            for line in proc.stdout:
                callback(line.strip())
            return proc.wait()
        finally:
            if proc.stdout:proc.stdout.close()
            with self.proc_lock:
                if self.proc is proc:self.proc=None

    def worker(self,tasks):
        try:
            for iid,(url,folder,height,compat,browser) in tasks:
                if self.cancel.is_set():break
                self.events.put(("begin",iid))
                published=None
                try:
                    # Only completed, checked media leaves this task-owned staging folder.
                    with tempfile.TemporaryDirectory(prefix=".RDM-",dir=folder) as tmp:
                        stage=Path(tmp).resolve()
                        found=[];errors=[];expected=[]
                        def line(msg):
                            p=parse_progress(msg)
                            if p:self.events.put(("progress",iid,p))
                            elif msg.startswith("RD_FILE|"):found.append(msg.split("|",1)[1])
                            elif msg.startswith("RD_EXPECT|"):expected.append(msg.split("|",1)[1])
                            else:
                                if msg.startswith("ERROR"):errors.append(msg)
                                if msg.startswith("[Merger]") or msg.startswith("[VideoRemuxer]"):
                                    self.events.put(("notice","Объединяю видео и звук…"))
                        for retry in (False,True):
                            if retry:
                                if height==0 or not can_retry(reason):
                                    break
                                self.events.put(("notice","Повторяю с проверкой форматов и альтернативным звуком…"))
                                found.clear();errors.clear();expected.clear()
                            code=self.run_process(download_cmd(url,stage,height,compat,browser,retry),line)
                            if self.cancel.is_set():break
                            if code or not found:
                                reason=errors[-1] if errors else f"Загрузчик завершился с кодом {code}; файл не подтверждён."
                                continue
                            try:
                                output=resolve_finished_file(stage,found[-1])
                                # Only explicitly silent source formats may be accepted without audio.
                                has_audio=verify_media(output,not expected or expected[-1]!="none")
                                published=publish_file(output,folder)
                                break
                            except (ValueError,OSError,subprocess.TimeoutExpired) as e:
                                reason=str(e)
                        if self.cancel.is_set():
                            self.events.put(("result",iid,"Остановлено","Остановлено. Временные файлы очищены.",None));break
                        if published is None:
                            self.events.put(("result",iid,"Ошибка",error_hint(reason)+" Неполные файлы не сохранены.",None))
                            continue
                        saved=published
                        if compat:
                            self.events.put(("notice","Создаю совместимую копию для Telegram…"))
                            dest=stage/(published.stem+" - Telegram.mp4")
                            c=self.run_process(compatible_cmd(published,dest),lambda _:None)
                            if self.cancel.is_set():
                                self.events.put(("result",iid,"Остановлено","Оригинал сохранён.",str(published)));break
                            try:
                                if c:raise ValueError("FFmpeg завершился с ошибкой.")
                                verify_media(dest,has_audio)
                                saved=publish_file(dest,folder)
                            except (ValueError,OSError,subprocess.TimeoutExpired):
                                self.events.put(("result",iid,"Скачано, без конв.","Оригинал сохранён; копия для Telegram не прошла проверку.",str(published)));continue
                        status="Готово" if has_audio else "Без звука"
                        msg="Сохранено: "+saved.name+("" if has_audio else " (выбранный формат не содержит звука).")
                        self.events.put(("result",iid,status,msg,str(saved)))
                except Exception as e:
                    self.events.put(("result",iid,"Ошибка",error_hint(str(e)),str(published) if published else None))
        finally:self.events.put(("idle",))

    def stop(self):
        self.cancel.set()
        self.info.set("Останавливаю текущую операцию…")
        def end():
            with self.proc_lock:proc=self.proc
            stop_process(proc)
        threading.Thread(target=end,daemon=True).start()

    def remove(self):
        for iid in self.tree.selection():
            # Never remove a row while a worker has a snapshot of the queue.
            if self.running:
                self.info.set("Удалять записи можно после остановки.");return
            self.tree.delete(iid);self.urls.pop(iid,None);self.outputs.pop(iid,None);self.details.pop(iid,None)

    def open_folder(self):
        try:os.startfile(self.folder.get())
        except (OSError,AttributeError):self.info.set("Папку открыть не удалось.")

    def show_detail(self,event=None):
        sel=self.tree.selection()
        if sel and sel[0] in self.details and not self.running:
            self.info.set(self.details[sel[0]])

    def open_selected(self):
        sel=self.tree.selection()
        if sel and sel[0] in self.outputs:
            try:os.startfile(self.outputs[sel[0]])
            except OSError:self.info.set("Не удалось открыть файл.")
        elif sel and sel[0] in self.details:
            messagebox.showinfo(NAME,self.details[sel[0]])

    def drain(self):
        try:
            while True:
                e=self.events.get_nowait()
                if e[0]=="begin":
                    self.active=e[1];self.bar["value"]=0
                    self.tree.set(e[1],"status","Загрузка…");self.tree.selection_set(e[1])
                    self.info.set("Подключаюсь к площадке…")
                elif e[0]=="progress":
                    _,iid,(n,speed,eta)=e;self.bar["value"]=n
                    self.info.set(f"{n:.1f}%  |  {speed}  |  осталось {eta}")
                    self.tree.set(iid,"status",f"Загрузка {n:.0f}%")
                elif e[0]=="notice":self.info.set(e[1])
                elif e[0]=="result":
                    _,iid,status,msg,out=e
                    self.tree.set(iid,"status",status)
                    self.tree.item(iid,tags=("error" if status=="Ошибка" else "done",))
                    self.details[iid]=msg or status
                    self.info.set(msg or status)
                    if out:
                        self.outputs[iid]=out;self.tree.set(iid,"link",Path(out).name)
                    self.bar["value"]=100 if status=="Готово" else 0
                    self.active=None
                elif e[0]=="idle":
                    self.running=False;self.active=None
                    self.start_btn.configure(state="normal");self.stop_btn.configure(state="disabled")
        except queue.Empty:pass
        self.root.after(100,self.drain)

    def close(self):
        if self.running:
            if not messagebox.askyesno(NAME,"Остановить операцию и закрыть программу?"):return
            self.stop()
            self.root.after(500,self.wait_close)
        else:self.persist();self.root.destroy()

    def wait_close(self):
        if self.running:self.root.after(300,self.wait_close)
        else:self.persist();self.root.destroy()

if __name__=="__main__":
    if "--self-test" in sys.argv:
        # Packaging smoke test; no web content is retrieved.
        for n in ("yt-dlp","ffmpeg","ffprobe","deno"):
            if not Path(exe(n)).exists():sys.exit(1)
            flag="-version" if n in ("ffmpeg","ffprobe") else "--version"
            if subprocess.run([exe(n),flag],capture_output=True,creationflags=CREATE_FLAGS,timeout=30).returncode:sys.exit(2)
        test_root=tk.Tk();test_root.withdraw();App(test_root);test_root.update();test_root.destroy()
        sys.exit(0)
    root=tk.Tk()
    App(root)
    root.mainloop()
