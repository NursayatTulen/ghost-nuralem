"""
NURALEM v4.0 — Secret Universal Editor
"""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog, colorchooser, font as tkfont
from PIL import Image, ImageDraw, ImageTk, ImageGrab, ImageFont
import hashlib, base64, json, os, sys, datetime, io, zlib, mimetypes, tempfile, subprocess
try:
    import cv2
    HAS_CV2 = True
except ImportError:
    HAS_CV2 = False

# Support PyInstaller bundled exe
if getattr(sys, 'frozen', False):
    SCRIPT_DIR = sys._MEIPASS
else:
    SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

# === ENCRYPTION ===
class Cipher:
    @staticmethod
    def _key(pwd, length=256):
        key = bytearray()
        seed = hashlib.sha256(pwd.encode()).digest()
        while len(key) < length:
            seed = hashlib.sha256(seed).digest()
            key.extend(seed)
        return bytes(key[:length])

    @staticmethod
    def encrypt(data, pwd):
        if isinstance(data, str): data = data.encode('utf-8')
        comp = zlib.compress(data, 9)
        k = Cipher._key(pwd, len(comp))
        enc = bytes(b ^ k[i % len(k)] for i, b in enumerate(comp))
        return b'NRLM' + hashlib.sha256(data).digest()[:16] + enc

    @staticmethod
    def decrypt(data, pwd):
        if data[:4] != b'NRLM': raise ValueError("Not a NURALEM file!")
        chk, enc = data[4:20], data[20:]
        k = Cipher._key(pwd, len(enc))
        comp = bytes(b ^ k[i % len(k)] for i, b in enumerate(enc))
        try: dec = zlib.decompress(comp)
        except: raise ValueError("Wrong password!")
        if hashlib.sha256(dec).digest()[:16] != chk:
            raise ValueError("Wrong password or corrupted file!")
        return dec

# === COLORS ===
C = {
    "bg": "#0a0e17", "panel": "#0f1923", "card": "#151e2d",
    "surface": "#1a2536", "accent": "#4f9cf7", "accent2": "#6bb5ff",
    "purple": "#a78bfa", "danger": "#f87171", "success": "#4ade80",
    "warning": "#fbbf24", "text": "#d1d5db", "text2": "#6b7280",
    "white": "#f3f4f6", "border": "#1e2d3d", "editor_bg": "#0c1018",
    "glow": "#2563eb", "toolbar": "#131c2a", "gold": "#f59e0b",
    "sel": "#1e3a5f",
}

LEVELS = [
    ("OPEN", "#4ade80", "🟢"), ("SERVICE", "#4f9cf7", "🔵"),
    ("SECRET", "#fbbf24", "🟡"), ("TOP SECRET", "#f97316", "🟠"),
    ("CLASSIFIED", "#f87171", "🔴"),
]

def load_img(name, size):
    try:
        p = os.path.join(SCRIPT_DIR, name)
        return ImageTk.PhotoImage(Image.open(p).convert("RGBA").resize(size, Image.LANCZOS))
    except: return None

def load_pil(name):
    try: return Image.open(os.path.join(SCRIPT_DIR, name)).convert("RGBA")
    except: return None


class NuralemApp:
    def __init__(self, root):
        self.root = root
        self.root.title("NURALEM v4.0 — Secret Universal Editor")
        self.root.geometry("1400x900")
        self.root.configure(bg=C["bg"])
        self.root.minsize(1100, 700)
        try:
            self.root.iconbitmap(os.path.join(SCRIPT_DIR, "nuralem.ico"))
        except:
            pass

        self.current_level = 2
        self.current_file = None
        self.img_counter = 0
        self.master_pwd = "nuralem2026"
        self.font_family = "Georgia"
        self.font_size = 13
        self.text_color = C["text"]
        self.doc_stickers = []
        self.embedded_images = {}
        self.embedded_data = {}
        self.attached_files = {}  # tag -> {name, data_b64, mime}

        # Drawing overlay
        self.overlay_mode = False
        self.overlay_color = "#f87171"
        self.overlay_size = 3
        self.overlay_items = []
        self.overlay_last = None

        # Draw canvas mode
        self.draw_mode = False
        self.draw_color = "#4f9cf7"
        self.draw_size = 3
        self.draw_image = None
        self.draw_draw = None
        self.draw_last = None
        self.draw_history = []

        self.app_images = {}
        self.stamp_pil = load_pil("Secret Stamp.png")
        self._show_login()

    # === LOGIN (SECRET TERMINAL STYLE) ===
    def _show_login(self):
        self.login_fr = tk.Frame(self.root, bg=C["bg"])
        self.login_fr.place(relx=0.5, rely=0.5, anchor="center")

        # Container with a glowing border effect
        box = tk.Frame(self.login_fr, bg=C["border"], bd=2)
        box.pack(pady=10)
        inner = tk.Frame(box, bg=C["card"], padx=50, pady=40)
        inner.pack()

        self.app_images["logo_big"] = load_img("nuralemlogo.png", (140, 140))
        if self.app_images.get("logo_big"):
            tk.Label(inner, image=self.app_images["logo_big"], bg=C["card"]).pack(pady=(0, 20))

        tk.Label(inner, text="N U R A L E M   O S", font=("Orbitron", 28, "bold"),
                 fg=C["accent2"], bg=C["card"]).pack()
        tk.Label(inner, text="CLASSIFIED DOCUMENT SYSTEM v4.0",
                 font=("Consolas", 12, "bold"), fg=C["danger"], bg=C["card"]).pack(pady=(5, 20))
        
        # Cyber separating line
        c = tk.Canvas(inner, width=400, height=2, bg=C["card"], highlightthickness=0)
        c.pack(pady=10)
        c.create_line(0, 1, 200, 1, fill=C["accent"], width=2)
        c.create_line(200, 1, 400, 1, fill=C["purple"], width=2)

        tk.Label(inner, text="[ ENTER DECRYPTION KEY ]", font=("Consolas", 12),
                 fg=C["text2"], bg=C["card"]).pack(pady=(20, 10))
        
        # Input terminal style
        pf = tk.Frame(inner, bg=C["border"], bd=1)
        pf.pack()
        self.pwd_e = tk.Entry(pf, show="█", font=("Consolas", 20, "bold"), bg=C["bg"],
                              fg=C["success"], insertbackground=C["success"],
                              width=22, relief="flat", justify="center")
        self.pwd_e.pack(padx=2, pady=2, ipady=8)
        self.pwd_e.focus()
        self.pwd_e.bind("<Return>", lambda e: self._login())

        tk.Button(inner, text="INITIATE LOGIN SEQUENCE", font=("Consolas", 14, "bold"),
                  bg=C["accent"], fg="white", activebackground=C["accent2"], activeforeground="white",
                  relief="flat", cursor="target", width=28, command=self._login).pack(pady=(25, 10), ipady=10)
        
        tk.Button(inner, text="[ ABORT ]", font=("Consolas", 10, "bold"),
                  bg=C["card"], fg=C["text2"], activebackground=C["bg"], activeforeground=C["danger"],
                  relief="flat", cursor="hand2", command=self.root.destroy).pack(pady=(0, 10))

        self.login_msg = tk.Label(inner, text="", font=("Consolas", 11, "bold"),
                                   fg=C["danger"], bg=C["card"])
        self.login_msg.pack()

    def _login(self):
        if self.pwd_e.get() == self.master_pwd:
            self.login_fr.destroy()
            self._build_ui()
        else:
            self.login_msg.config(text="⚠ ACCESS DENIED: INVALID KEY")
            self.pwd_e.delete(0, 'end')
            self.root.after(3000, lambda: self.login_msg.config(text=""))

    # === MAIN UI ===
    def _build_ui(self):
        self.app_images["stamp"] = load_img("Secret Stamp.png", (48, 48))
        self.app_images["star"] = load_img("Staricon.png", (48, 48))
        self.app_images["logo_sm"] = load_img("nuralemlogo.png", (36, 36))

        # Top bar
        top = tk.Frame(self.root, bg=C["panel"], height=52)
        top.pack(fill="x"); top.pack_propagate(False)
        if self.app_images.get("logo_sm"):
            tk.Label(top, image=self.app_images["logo_sm"], bg=C["panel"]).pack(side="left", padx=(12, 6))
        tk.Label(top, text="NURALEM v4", font=("Georgia", 15, "bold"),
                 fg=C["accent2"], bg=C["panel"]).pack(side="left", padx=5)
        self.level_lbl = tk.Label(top, font=("Consolas", 11, "bold"), bg=C["panel"])
        self.level_lbl.pack(side="left", padx=15)
        self._upd_level()
        self.clock_lbl = tk.Label(top, font=("Consolas", 10), fg=C["text2"], bg=C["panel"])
        self.clock_lbl.pack(side="right", padx=15)
        self._tick()

        main = tk.Frame(self.root, bg=C["bg"])
        main.pack(fill="both", expand=True)

        # === SIDEBAR ===
        sb = tk.Frame(main, bg=C["panel"], width=200)
        sb.pack(side="left", fill="y", padx=(6, 0), pady=6); sb.pack_propagate(False)

        self._section(sb, "FILE")
        for t, c in [("📄 New Document", self.new_doc), ("📂 Open File", self.open_doc),
                     ("💾 Save", self.save_doc), ("🔐 Save Encrypted", self.save_nuralem),
                     ("🔓 Open Encrypted", self.open_nuralem), ("📤 Export TXT", self.export_txt),
                     ("📜 Export Letter", self.export_letter)]:
            self._sbtn(sb, t, c)

        self._section(sb, "INSERT")
        for t, c in [("🖼 Insert Image", self.insert_image),
                     ("🎬 Insert Video", self.insert_video),
                     ("📎 Attach File", self.attach_file),
                     ("📋 Paste from Clipboard", self.paste_image)]:
            self._sbtn(sb, t, c)

        self._section(sb, "GHOST NETWORK")
        for t, c in [("🌐 Ghost Send", self.ghost_send),
                     ("📥 Ghost Receive", self.ghost_receive)]:
            self._sbtn(sb, t, c)

        self._section(sb, "DRAW")
        for t, c in [("✏️ Draw on Canvas", self.toggle_draw),
                     ("🖊 Draw Over Text", self.toggle_overlay),
                     ("🔏 Auto Stamp", self.auto_stamp)]:
            self._sbtn(sb, t, c)

        self._section(sb, "AI TOOLS")
        for t, c in [("🤖 Import AI JSON", self.import_ai),
                     ("📝 Generate Prompt", self.auto_prompt)]:
            self._sbtn(sb, t, c)

        self._section(sb, "CLASSIFICATION")
        for i, (n, cl, ic) in enumerate(LEVELS):
            b = tk.Button(sb, text=f"{ic} {n}", font=("Georgia", 9), bg=C["card"],
                          fg=cl, relief="flat", anchor="w", cursor="hand2",
                          command=lambda x=i: self._set_level(x))
            b.pack(fill="x", padx=8, pady=1, ipady=2)

        # === CENTER ===
        center = tk.Frame(main, bg=C["bg"])
        center.pack(side="left", fill="both", expand=True, padx=6, pady=6)

        # Title bar
        tf = tk.Frame(center, bg=C["card"], bd=1, relief="solid")
        tf.pack(fill="x", pady=(0, 6), ipady=5)
        if self.app_images.get("star"):
            tk.Label(tf, image=self.app_images["star"], bg=C["card"]).pack(side="left", padx=(15, 8))
        self.title_e = tk.Entry(tf, font=("Georgia", 16, "bold"), bg=C["card"],
                                 fg=C["white"], insertbackground=C["accent2"], relief="flat")
        self.title_e.pack(side="left", fill="x", expand=True, ipady=4, padx=5)
        self.title_e.insert(0, "New Classified Document")

        # Toolbar
        tb = tk.Frame(center, bg=C["toolbar"], bd=1, relief="solid")
        tb.pack(fill="x", pady=(0, 6))

        self.font_var = tk.StringVar(value=self.font_family)
        fonts = sorted(["Arial", "Georgia", "Times New Roman", "Consolas", "Courier New",
                        "Segoe UI", "Calibri", "Verdana", "Tahoma", "Trebuchet MS"])
        fc = ttk.Combobox(tb, textvariable=self.font_var, values=fonts,
                          width=14, state="readonly", font=("Segoe UI", 9))
        fc.pack(side="left", padx=(8, 4), pady=4)
        fc.bind("<<ComboboxSelected>>", lambda e: self._apply_font())

        self.size_var = tk.StringVar(value=str(self.font_size))
        sc = ttk.Combobox(tb, textvariable=self.size_var,
                          values=[str(s) for s in [8,9,10,11,12,13,14,16,18,20,24,28,32,36,48,72]],
                          width=4, state="readonly", font=("Segoe UI", 9))
        sc.pack(side="left", padx=(0, 6), pady=4)
        sc.bind("<<ComboboxSelected>>", lambda e: self._apply_font())

        for txt, cmd, f in [("B", self._toggle_bold, ("Georgia", 10, "bold")),
                             ("I", self._toggle_italic, ("Georgia", 10, "italic")),
                             ("U", self._toggle_underline, ("Georgia", 10, "underline"))]:
            self._tbtn(tb, txt, cmd, f)
        self._sep(tb)
        self._tbtn(tb, "🎨", self._pick_color)
        self._sep(tb)
        self._tbtn(tb, "🖼", self.insert_image)
        self._tbtn(tb, "📎", self.attach_file)
        self._sep(tb)
        self._tbtn(tb, "✏️", self.toggle_draw)
        self._tbtn(tb, "🖊", self.toggle_overlay)
        self._tbtn(tb, "🔏", self.auto_stamp)
        self._sep(tb)

        # Image size controls
        tk.Label(tb, text="Img:", font=("Segoe UI", 8), fg=C["text2"], bg=C["toolbar"]).pack(side="left", padx=(4, 2))
        for txt, sz in [("S", 200), ("M", 400), ("L", 600)]:
            b = tk.Button(tb, text=txt, font=("Segoe UI", 8, "bold"), bg=C["toolbar"],
                          fg=C["text"], relief="flat", width=2, cursor="hand2",
                          command=lambda s=sz: setattr(self, '_img_max_w', s))
            b.pack(side="left", padx=1)

        self._img_max_w = 450

        self.mode_lbl = tk.Label(tb, text="📝 Editor", font=("Segoe UI", 9),
                                  fg=C["success"], bg=C["toolbar"])
        self.mode_lbl.pack(side="right", padx=10)

        # Content wrapper
        self.content = tk.Frame(center, bg=C["border"], bd=2)
        self.content.pack(fill="both", expand=True)

        # Editor + overlay
        self.editor_fr = tk.Frame(self.content, bg=C["editor_bg"])
        self.editor = tk.Text(self.editor_fr, font=(self.font_family, self.font_size),
                              bg=C["editor_bg"], fg=C["text"], insertbackground=C["accent2"],
                              selectbackground=C["sel"], wrap="word", relief="flat",
                              padx=40, pady=40, undo=True, spacing1=4, spacing3=4)
        esc = ttk.Scrollbar(self.editor_fr, command=self.editor.yview)
        esc.pack(side="right", fill="y")
        self.editor.config(yscrollcommand=esc.set)
        self.editor.pack(fill="both", expand=True)

        # Overlay canvas (drawing on top of text)
        self.overlay_canvas = tk.Canvas(self.editor_fr, bg=C["editor_bg"], highlightthickness=0)
        # Don't pack/place until overlay mode is on

        self.editor_fr.pack(fill="both", expand=True)

        # Draw canvas (separate)
        self.draw_fr = tk.Frame(self.content, bg=C["border"], bd=1)
        self.draw_canvas = tk.Canvas(self.draw_fr, bg="white", cursor="crosshair", highlightthickness=0)
        self.draw_canvas.pack(fill="both", expand=True)
        self.draw_canvas.bind("<Button-1>", self._d_start)
        self.draw_canvas.bind("<B1-Motion>", self._d_move)
        self.draw_canvas.bind("<ButtonRelease-1>", self._d_end)

        # Draw controls bar
        self.draw_ctl = tk.Frame(tb, bg=C["toolbar"])
        for clr, em in [("#f87171", "🔴"), ("#4f9cf7", "🔵"), ("#4ade80", "🟢"),
                         ("#fbbf24", "🟡"), ("#f3f4f6", "⚪"), ("#0a0e17", "⚫")]:
            self._tbtn(self.draw_ctl, em, lambda c=clr: self._set_dcolor(c))
        self.brush_var = tk.IntVar(value=3)
        tk.Scale(self.draw_ctl, from_=1, to=25, orient="horizontal", variable=self.brush_var,
                 length=80, bg=C["toolbar"], fg=C["text"], highlightthickness=0,
                 troughcolor=C["card"], command=lambda v: setattr(self, 'draw_size', int(v))
                 ).pack(side="left", padx=2)
        self._tbtn(self.draw_ctl, "🧹", self._clear_draw)
        self._tbtn(self.draw_ctl, "↩", self._undo_draw)
        self._tbtn(self.draw_ctl, "📥", self._drawing_to_doc)

        # Bottom
        bot = tk.Frame(self.root, bg=C["panel"], height=30)
        bot.pack(fill="x"); bot.pack_propagate(False)
        if self.app_images.get("stamp"):
            tk.Label(bot, image=self.app_images["stamp"], bg=C["panel"]).pack(side="left", padx=(8, 4))
        self.status = tk.Label(bot, text="✅ System Ready — Start typing",
                               font=("Consolas", 9), fg=C["text2"], bg=C["panel"])
        self.status.pack(side="left", padx=5)
        self._status_timer = None
        self.file_lbl = tk.Label(bot, text="No file", font=("Consolas", 9),
                                  fg=C["text2"], bg=C["panel"])
        self.file_lbl.pack(side="right", padx=15)

        # Shortcuts
        self.root.bind("<Control-s>", lambda e: self.save_doc())
        self.root.bind("<Control-o>", lambda e: self.open_doc())
        self.root.bind("<Control-n>", lambda e: self.new_doc())
        self.root.bind("<Control-b>", lambda e: self._toggle_bold())
        self.root.bind("<Control-i>", lambda e: self._toggle_italic())
        self.root.bind("<Control-u>", lambda e: self._toggle_underline())

        # Right-click context menu
        self.ctx_menu = tk.Menu(self.root, tearoff=0, bg=C["card"], fg=C["text"],
                                font=("Georgia", 10), activebackground=C["accent"])
        self.ctx_menu.add_command(label="💾 Save Image As...", command=self._ctx_save_image)
        self.ctx_menu.add_command(label="💾 Save Attached File...", command=self._ctx_save_file)
        self.ctx_menu.add_separator()
        self.ctx_menu.add_command(label="📂 Open Attached File", command=self._ctx_open_file)
        self.ctx_menu.add_separator()
        self.ctx_menu.add_command(label="✂ Cut", command=lambda: self.editor.event_generate("<<Cut>>"))
        self.ctx_menu.add_command(label="📋 Copy", command=lambda: self.editor.event_generate("<<Copy>>"))
        self.ctx_menu.add_command(label="📋 Paste", command=lambda: self.editor.event_generate("<<Paste>>"))
        self.editor.bind("<Button-3>", self._show_ctx_menu)
        self._ctx_click_pos = None

    # === CUSTOM DIALOGS ===
    def _ask_string(self, title, prompt, show=None):
        dlg = tk.Toplevel(self.root)
        dlg.title(title)
        dlg.geometry("400x180")
        dlg.configure(bg=C["card"])
        dlg.resizable(False, False)
        try: dlg.iconbitmap(os.path.join(SCRIPT_DIR, "nuralem.ico"))
        except: pass
        dlg.transient(self.root)
        
        # Center dialog
        self.root.update_idletasks()
        x = self.root.winfo_x() + (self.root.winfo_width() // 2) - 200
        y = self.root.winfo_y() + (self.root.winfo_height() // 2) - 90
        dlg.geometry(f"+{x}+{y}")

        result = [None]
        
        tk.Label(dlg, text=prompt, font=("Consolas", 11, "bold"), fg=C["text"], bg=C["card"]).pack(pady=(25,10))
        # Container frame for border
        pf = tk.Frame(dlg, bg=C["border"], bd=1)
        pf.pack(padx=30, fill="x")
        ent = tk.Entry(pf, show=show or "", font=("Consolas", 14), bg=C["bg"], fg=C["accent2"], insertbackground=C["accent2"], relief="flat", justify="center")
        ent.pack(padx=2, pady=2, fill="x", ipady=6)
        ent.focus_set()

        def submit(e=None):
            result[0] = ent.get()
            dlg.destroy()

        def cancel(e=None):
            dlg.destroy()

        ent.bind("<Return>", submit)
        dlg.bind("<Escape>", cancel)
        dlg.protocol("WM_DELETE_WINDOW", cancel)

        btn_fr = tk.Frame(dlg, bg=C["card"])
        btn_fr.pack(pady=(15, 0))
        tk.Button(btn_fr, text="✔ OK", font=("Consolas", 10, "bold"), bg=C["accent"], fg="white", activebackground=C["accent2"], relief="flat", cursor="hand2", command=submit, width=12).pack(side="left", padx=5)
        tk.Button(btn_fr, text="✖ CANCEL", font=("Consolas", 10, "bold"), bg=C["bg"], fg=C["danger"], activebackground=C["border"], relief="flat", cursor="hand2", command=cancel, width=10).pack(side="left", padx=5)
        
        dlg.grab_set()
        self.root.wait_window(dlg)
        return result[0]

    # === UI HELPERS ===
    def _section(self, p, t):
        tk.Label(p, text="", bg=C["panel"]).pack(pady=1)
        c = tk.Canvas(p, height=1, bg=C["panel"], highlightthickness=0)
        c.pack(fill="x", padx=10); c.create_line(0, 0, 200, 0, fill=C["border"])
        tk.Label(p, text=t, font=("Consolas", 8, "bold"), fg=C["text2"], bg=C["panel"]).pack(pady=(4, 2))

    def _sbtn(self, p, t, c):
        b = tk.Button(p, text=t, font=("Georgia", 10), bg=C["panel"], fg=C["text"],
                      relief="flat", anchor="w", cursor="hand2", command=c)
        b.pack(fill="x", padx=8, pady=1, ipady=2)
        b.bind("<Enter>", lambda e: b.config(bg=C["surface"], fg=C["accent2"]))
        b.bind("<Leave>", lambda e: b.config(bg=C["panel"], fg=C["text"]))

    def _tbtn(self, p, t, c, f=("Segoe UI", 10)):
        b = tk.Button(p, text=t, font=f, bg=C["toolbar"], fg=C["text"],
                      relief="flat", width=3, cursor="hand2", command=c)
        b.pack(side="left", padx=1, pady=2)
        b.bind("<Enter>", lambda e: b.config(bg=C["surface"]))
        b.bind("<Leave>", lambda e: b.config(bg=C["toolbar"]))
        return b

    def _sep(self, p):
        tk.Frame(p, width=1, bg=C["border"]).pack(side="left", fill="y", padx=3, pady=6)

    def _tick(self):
        self.clock_lbl.config(text=datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        self.root.after(1000, self._tick)

    def _set_level(self, i):
        self.current_level = i; self._upd_level()
        self._set_status(f"Classification changed to: {LEVELS[i][0]}")

    def _upd_level(self):
        n, cl, ic = LEVELS[self.current_level]
        self.level_lbl.config(text=f"{ic} {n}", fg=cl)

    def _set_status(self, text, fg=None):
        if not hasattr(self, 'status'): return
        self.status.config(text=text, fg=fg or C["text2"])
        tag = getattr(self, '_status_timer', None)
        if tag is not None:
            try: self.root.after_cancel(tag)
            except: pass
        self._status_timer = self.root.after(8000, lambda: self.status.config(text="✅ System Ready"))

    # === FORMATTING ===
    def _apply_font(self):
        self.font_family = self.font_var.get()
        try: self.font_size = int(self.size_var.get())
        except: pass
        if hasattr(self, 'editor'):
            self.editor.config(font=(self.font_family, self.font_size))

    def _toggle_bold(self):
        self._format_sel("bold")

    def _toggle_italic(self):
        self._format_sel("italic")

    def _toggle_underline(self):
        self._format_sel("underline")

    def _format_sel(self, tt):
        try:
            s, e = self.editor.index("sel.first"), self.editor.index("sel.last")
        except: return
        tag = f"{tt}_{datetime.datetime.now().timestamp()}"
        if tt == "bold":
            f = tkfont.Font(self.editor, self.editor.cget("font"))
            self.editor.tag_configure(tag, font=tkfont.Font(family=f.actual()["family"],
                                      size=f.actual()["size"], weight="bold"))
        elif tt == "italic":
            f = tkfont.Font(self.editor, self.editor.cget("font"))
            self.editor.tag_configure(tag, font=tkfont.Font(family=f.actual()["family"],
                                      size=f.actual()["size"], slant="italic"))
        elif tt == "underline":
            self.editor.tag_configure(tag, underline=True)
        self.editor.tag_add(tag, s, e)

    def _pick_color(self):
        c = colorchooser.askcolor(title="Text Color", color=self.text_color)
        if c[1]:
            self.text_color = c[1]
            try:
                s, e = self.editor.index("sel.first"), self.editor.index("sel.last")
                tag = f"clr_{c[1]}_{id(self)}"
                self.editor.tag_configure(tag, foreground=c[1])
                self.editor.tag_add(tag, s, e)
            except:
                self.editor.config(fg=self.text_color)

    # === IMAGES ===
    def insert_image(self):
        path = filedialog.askopenfilename(title="Select Image",
            filetypes=[("Images", "*.png *.jpg *.jpeg *.gif *.bmp *.webp"), ("All", "*.*")])
        if not path: return
        try:
            self._embed_img(Image.open(path))
            self.status.config(text=f"🖼 Image added: {os.path.basename(path)}")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def paste_image(self):
        try:
            img = ImageGrab.grabclipboard()
            if img:
                self._embed_img(img)
                self.status.config(text="📋 Image pasted from clipboard!")
            else:
                messagebox.showinfo("Clipboard", "No image in clipboard!")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def _embed_img(self, pil_img):
        mw = self._img_max_w
        if pil_img.width > mw:
            r = mw / pil_img.width
            pil_img = pil_img.resize((mw, int(pil_img.height * r)), Image.LANCZOS)
        if pil_img.mode != 'RGBA': pil_img = pil_img.convert('RGBA')
        buf = io.BytesIO(); pil_img.save(buf, format='PNG')
        b64 = base64.b64encode(buf.getvalue()).decode()
        tk_img = ImageTk.PhotoImage(pil_img)
        self.img_counter += 1
        tag = f"img_{self.img_counter}"
        self.embedded_images[tag] = tk_img
        self.embedded_data[tag] = b64
        self.editor.insert("insert", "\n")
        self.editor.image_create("insert", image=tk_img, padx=10, pady=8)
        self.editor.insert("insert", "\n")

    # === FILE ATTACHMENT ===
    def attach_file(self):
        path = filedialog.askopenfilename(title="Attach File",
            filetypes=[("All Files", "*.*"), ("Video", "*.mp4 *.avi *.mkv *.mov"),
                       ("Archives", "*.zip *.rar *.7z"), ("Documents", "*.pdf *.docx")])
        if not path: return
        try:
            fname = os.path.basename(path)
            fsize = os.path.getsize(path)
            if fsize > 50 * 1024 * 1024:
                messagebox.showwarning("Too Large", "File must be under 50MB!")
                return
            with open(path, "rb") as f:
                data = base64.b64encode(f.read()).decode()
            mime = mimetypes.guess_type(path)[0] or "application/octet-stream"
            self.img_counter += 1
            tag = f"file_{self.img_counter}"
            self.attached_files[tag] = {"name": fname, "data": data, "mime": mime, "size": fsize}

            # Insert visual marker with double-click support
            size_str = f"{fsize / 1024:.0f}KB" if fsize < 1024 * 1024 else f"{fsize / 1024 / 1024:.1f}MB"
            icon = "📹" if "video" in mime else "📦" if "zip" in mime or "rar" in mime else "📎"
            marker = f"\n{'─'*40}\n{icon} ATTACHED: {fname} ({size_str}) — Double-click to open, Right-click to save\n{'─'*40}\n"
            self.editor.insert("insert", marker)

            # Make clickable
            self.editor.tag_add(tag, "insert-3l", "insert")
            self.editor.tag_bind(tag, "<Double-Button-1>", lambda e, t=tag: self._open_attached(t))
            self.editor.tag_configure(tag, foreground=C["accent"])
            self.status.config(text=f"📎 File attached: {fname} — Double-click to open")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    # === OVERLAY DRAWING (over text — screenshot based) ===
    def toggle_overlay(self):
        self.overlay_mode = not self.overlay_mode
        if self.overlay_mode:
            # Capture editor as background image
            self.root.update_idletasks()
            x = self.editor.winfo_rootx()
            y = self.editor.winfo_rooty()
            w = self.editor.winfo_width()
            h = self.editor.winfo_height()
            try:
                screenshot = ImageGrab.grab(bbox=(x, y, x + w, y + h))
                self._ov_bg_pil = screenshot.copy()
                self._ov_draw = ImageDraw.Draw(self._ov_bg_pil)
                self._ov_bg_tk = ImageTk.PhotoImage(screenshot)
                self.overlay_canvas.delete("all")
                self.overlay_canvas.create_image(0, 0, anchor="nw", image=self._ov_bg_tk)
            except:
                pass
            self.overlay_canvas.place(relx=0, rely=0, relwidth=1, relheight=1)
            self.overlay_canvas.config(cursor="crosshair")
            self.overlay_canvas.bind("<Button-1>", self._ov_start)
            self.overlay_canvas.bind("<B1-Motion>", self._ov_move)
            self.overlay_canvas.bind("<ButtonRelease-1>", self._ov_end)
            self.overlay_canvas.bind("<Button-3>", lambda e: self._ov_save_and_exit())
            self.mode_lbl.config(text="\U0001f58a Drawing on Text", fg=C["danger"])
            self._set_status("\U0001f58a Draw over text! Right-click = save as image. Click \U0001f58a to cancel.")
        else:
            self.overlay_canvas.place_forget()
            self.overlay_canvas.delete("all")
            self.mode_lbl.config(text="\U0001f4dd Editor", fg=C["success"])
            self._set_status("\U0001f4dd Editor mode")

    def _ov_start(self, e):
        self.overlay_last = (e.x, e.y)

    def _ov_move(self, e):
        if self.overlay_last:
            x0, y0 = self.overlay_last
            # Draw on canvas (visual)
            self.overlay_canvas.create_line(x0, y0, e.x, e.y,
                fill=self.overlay_color, width=self.overlay_size, smooth=True, capstyle="round")
            # Draw on PIL image (for saving)
            if hasattr(self, '_ov_draw'):
                self._ov_draw.line([(x0, y0), (e.x, e.y)],
                    fill=self.overlay_color, width=self.overlay_size)
            self.overlay_last = (e.x, e.y)

    def _ov_end(self, e):
        self.overlay_last = None

    def _ov_save_and_exit(self):
        """Save drawing over text as image and insert into document"""
        if hasattr(self, '_ov_bg_pil'):
            self._embed_img(self._ov_bg_pil.copy())
            self._set_status("\U0001f4f8 Drawing saved as image in document!", fg=C["success"])
        self.overlay_mode = False
        self.overlay_canvas.place_forget()
        self.overlay_canvas.delete("all")
        self.mode_lbl.config(text="\U0001f4dd Editor", fg=C["success"])

    # === CONTEXT MENU & FILE EXTRACT ===
    def _show_ctx_menu(self, event):
        self._ctx_click_pos = f"@{event.x},{event.y}"
        self.ctx_menu.tk_popup(event.x_root, event.y_root)

    def _find_tag_at_pos(self, prefix):
        """Find a tag with given prefix at current right-click position"""
        if not self._ctx_click_pos: return None
        tags = self.editor.tag_names(self._ctx_click_pos)
        for t in tags:
            if t.startswith(prefix):
                return t
        return None

    def _ctx_save_image(self):
        """Save embedded image to file"""
        # Try to find image tag nearby
        for tag, b64 in self.embedded_data.items():
            path = filedialog.asksaveasfilename(
                defaultextension=".png",
                initialfile=f"nuralem_image_{tag}",
                filetypes=[("PNG", "*.png"), ("JPEG", "*.jpg"), ("All", "*.*")])
            if path:
                with open(path, "wb") as f:
                    f.write(base64.b64decode(b64))
                self.status.config(text=f"\U0001f4be Image saved: {os.path.basename(path)}")
            return
        messagebox.showinfo("Info", "No images found in document.")

    def _ctx_save_file(self):
        """Save attached file (ZIP, video, etc.)"""
        if not self.attached_files:
            messagebox.showinfo("Info", "No attached files in document.")
            return

        # If multiple files, let user choose
        if len(self.attached_files) == 1:
            tag = list(self.attached_files.keys())[0]
        else:
            # Show selection dialog
            names = {v["name"]: k for k, v in self.attached_files.items()}
            dlg = tk.Toplevel(self.root)
            dlg.title("Select File to Save")
            dlg.geometry("400x300")
            dlg.configure(bg=C["bg"])
            dlg.transient(self.root); dlg.grab_set()

            tk.Label(dlg, text="Select file to save:", font=("Georgia", 12, "bold"),
                     fg=C["accent2"], bg=C["bg"]).pack(pady=10)

            selected = [None]
            lb = tk.Listbox(dlg, font=("Consolas", 11), bg=C["card"], fg=C["text"],
                            selectbackground=C["accent"], relief="flat")
            for name in names:
                finfo = self.attached_files[names[name]]
                sz = finfo.get("size", 0)
                sz_str = f"{sz/1024:.0f}KB" if sz < 1024*1024 else f"{sz/1024/1024:.1f}MB"
                lb.insert("end", f"{name} ({sz_str})")
            lb.pack(fill="both", expand=True, padx=15, pady=5)

            def on_select():
                sel = lb.curselection()
                if sel:
                    selected[0] = list(names.values())[sel[0]]
                dlg.destroy()

            tk.Button(dlg, text="\U0001f4be Save Selected", font=("Georgia", 11, "bold"),
                      bg=C["success"], fg="white", relief="flat",
                      command=on_select).pack(pady=10, ipady=5)
            dlg.wait_window()
            tag = selected[0]
            if not tag: return

        finfo = self.attached_files[tag]
        path = filedialog.asksaveasfilename(
            initialfile=finfo["name"],
            filetypes=[("All Files", "*.*")])
        if path:
            with open(path, "wb") as f:
                f.write(base64.b64decode(finfo["data"]))
            self.status.config(text=f"\U0001f4be File saved: {os.path.basename(path)}")
            messagebox.showinfo("Saved!", f"File saved to:\n{path}")

    def _ctx_open_file(self):
        """Open attached file with system default app"""
        tag = self._find_tag_at_pos("file_") or self._find_tag_at_pos("video_")
        if tag:
            self._open_attached(tag)
        elif self.attached_files:
            # Open the first one
            tag = list(self.attached_files.keys())[0]
            self._open_attached(tag)
        else:
            messagebox.showinfo("Info", "No attached files found.")

    def _open_attached(self, tag):
        """Extract and open file with system default application"""
        finfo = self.attached_files.get(tag)
        if not finfo: return
        try:
            # Save to temp
            ext = os.path.splitext(finfo["name"])[1] or ".tmp"
            tmp = tempfile.NamedTemporaryFile(suffix=ext, delete=False, prefix="nuralem_")
            tmp.write(base64.b64decode(finfo["data"]))
            tmp.close()
            # Open with system default
            os.startfile(tmp.name)
            self._set_status(f"\U0001f4c2 Opened: {finfo['name']}")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    # === VIDEO INSERTION & PLAYBACK ===
    def insert_video(self):
        """Insert video file — plays in popup on double-click"""
        path = filedialog.askopenfilename(title="Select Video",
            filetypes=[("Video", "*.mp4 *.avi *.mkv *.mov *.webm"), ("All", "*.*")])
        if not path: return
        try:
            fname = os.path.basename(path)
            fsize = os.path.getsize(path)
            if fsize > 100 * 1024 * 1024:
                messagebox.showwarning("Too Large", "Video must be under 100MB!"); return

            # Read video data
            with open(path, "rb") as f:
                vdata = base64.b64encode(f.read()).decode()

            # Get thumbnail from first frame
            thumb_img = None
            if HAS_CV2:
                cap = cv2.VideoCapture(path)
                ret, frame = cap.read()
                if ret:
                    frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    thumb_img = Image.fromarray(frame)
                    # Resize thumbnail
                    if thumb_img.width > 400:
                        r = 400 / thumb_img.width
                        thumb_img = thumb_img.resize((400, int(thumb_img.height * r)), Image.LANCZOS)
                cap.release()

            # Store video
            self.img_counter += 1
            tag = f"video_{self.img_counter}"
            self.attached_files[tag] = {"name": fname, "data": vdata, "mime": "video/mp4", "size": fsize}

            # Insert thumbnail or text marker
            size_str = f"{fsize/1024/1024:.1f}MB"
            self.editor.insert("insert", f"\n")
            if thumb_img:
                # Add play button overlay on thumbnail
                draw = ImageDraw.Draw(thumb_img)
                cx, cy = thumb_img.width // 2, thumb_img.height // 2
                # Semi-circle play button
                draw.ellipse([cx-30, cy-30, cx+30, cy+30], fill="#000000")
                draw.ellipse([cx-28, cy-28, cx+28, cy+28], fill="#333333")
                draw.polygon([(cx-10, cy-18), (cx-10, cy+18), (cx+18, cy)], fill="white")
                tk_thumb = ImageTk.PhotoImage(thumb_img)
                self.embedded_images[tag] = tk_thumb
                self.editor.image_create("insert", image=tk_thumb, padx=10, pady=8)
            self.editor.insert("insert", f"\n\U0001f3ac VIDEO: {fname} ({size_str}) — Double-click to play\n")

            # Bind double-click to play
            self.editor.tag_add(tag, "insert-2l", "insert")
            self.editor.tag_bind(tag, "<Double-Button-1>", lambda e, t=tag: self._play_video(t))
            self.editor.tag_configure(tag, foreground=C["accent"])

            self._set_status(f"\U0001f3ac Video added: {fname}")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def _play_video(self, tag):
        """Play video in a popup window using cv2"""
        vinfo = self.attached_files.get(tag)
        if not vinfo: return

        # Extract to temp file
        tmp = tempfile.NamedTemporaryFile(suffix=".mp4", delete=False)
        tmp.write(base64.b64decode(vinfo["data"]))
        tmp.close()

        if HAS_CV2:
            self._play_cv2(tmp.name, vinfo["name"])
        else:
            # Fallback: open with system player
            subprocess.Popen(["cmd", "/c", "start", "", tmp.name], shell=True)

    def _play_cv2(self, path, title):
        """Play video in a Tkinter popup with cv2"""
        cap = cv2.VideoCapture(path)
        if not cap.isOpened(): return

        fps = cap.get(cv2.CAP_PROP_FPS) or 30
        delay = int(1000 / fps)
        w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

        # Scale down if too large
        scale = min(1.0, 800/w, 600/h)
        nw, nh = int(w*scale), int(h*scale)

        win = tk.Toplevel(self.root)
        win.title(f"\U0001f3ac {title}")
        win.geometry(f"{nw}x{nh+40}")
        win.configure(bg="black")

        canvas = tk.Canvas(win, width=nw, height=nh, bg="black", highlightthickness=0)
        canvas.pack()

        ctrl = tk.Frame(win, bg="#111", height=40)
        ctrl.pack(fill="x")
        playing = {"val": True}

        def toggle_play():
            playing["val"] = not playing["val"]
            pbtn.config(text="▶" if not playing["val"] else "⏸")

        def stop():
            playing["val"] = False
            cap.release()
            try: os.unlink(path)
            except: pass
            win.destroy()

        pbtn = tk.Button(ctrl, text="⏸", font=("Segoe UI", 14), bg="#222", fg="white",
                         relief="flat", command=toggle_play, width=4)
        pbtn.pack(side="left", padx=10)
        tk.Button(ctrl, text="⏹", font=("Segoe UI", 14), bg="#222", fg="#f87171",
                  relief="flat", command=stop, width=4).pack(side="left")

        win.protocol("WM_DELETE_WINDOW", stop)
        _frame_ref = [None]

        def update_frame():
            if not playing["val"]:
                win.after(50, update_frame); return
            ret, frame = cap.read()
            if not ret:
                cap.set(cv2.CAP_PROP_POS_FRAMES, 0)  # Loop
                ret, frame = cap.read()
                if not ret: stop(); return
            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            img = Image.fromarray(frame).resize((nw, nh), Image.LANCZOS)
            _frame_ref[0] = ImageTk.PhotoImage(img)
            canvas.delete("all")
            canvas.create_image(0, 0, anchor="nw", image=_frame_ref[0])
            win.after(delay, update_frame)

        update_frame()

    # === AUTO STAMP ===
    def auto_stamp(self):
        if not self.stamp_pil:
            messagebox.showinfo("Stamp", "Secret Stamp.png not found!")
            return
        # Create stamped version
        stamp = self.stamp_pil.copy()
        # Resize stamp to fit nicely
        stamp = stamp.resize((180, 180), Image.LANCZOS)
        # Rotate slightly for realism
        stamp = stamp.rotate(-15, expand=True, resample=Image.BICUBIC)

        # Add to document
        tk_img = ImageTk.PhotoImage(stamp)
        self.img_counter += 1
        tag = f"stamp_{self.img_counter}"
        self.embedded_images[tag] = tk_img
        buf = io.BytesIO(); stamp.save(buf, format='PNG')
        self.embedded_data[tag] = base64.b64encode(buf.getvalue()).decode()

        # Insert at end with stamp text
        lvl = LEVELS[self.current_level]
        ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
        self.editor.insert("end", f"\n\n{'═'*45}\n")
        self.editor.insert("end", f"  {lvl[1]}  CLASSIFICATION: {lvl[0]}\n")
        self.editor.insert("end", f"  STAMPED: {ts}\n")
        self.editor.insert("end", f"  SYSTEM: NURALEM v4.0\n")
        self.editor.insert("end", f"{'═'*45}\n\n")
        self.editor.image_create("end", image=tk_img, padx=20, pady=10)
        self.editor.insert("end", "\n")
        self.doc_stickers.append(f"STAMP [{ts}]")
        self._set_status("🔏 Document stamped with official seal!", fg=C["purple"])

    # === DRAW CANVAS ===
    def toggle_draw(self):
        self.draw_mode = not self.draw_mode
        if self.draw_mode:
            self.editor_fr.pack_forget()
            self.draw_fr.pack(fill="both", expand=True)
            self.draw_ctl.pack(side="left", padx=4)
            self.mode_lbl.config(text="🎨 Canvas", fg=C["warning"])
            self._init_draw()
            self._set_status("🎨 Draw on canvas! Use toolbar for colors & brush.")
        else:
            self.draw_fr.pack_forget()
            self.editor_fr.pack(fill="both", expand=True)
            self.draw_ctl.pack_forget()
            self.mode_lbl.config(text="📝 Editor", fg=C["success"])
            self._set_status("📝 Editor mode")

    def _init_draw(self):
        self.root.update_idletasks()
        w = max(self.draw_canvas.winfo_width(), 800)
        h = max(self.draw_canvas.winfo_height(), 500)
        if self.draw_image is None or self.draw_image.size != (w, h):
            old = self.draw_image.copy() if self.draw_image else None
            self.draw_image = Image.new("RGB", (w, h), "white")
            if old: self.draw_image.paste(old, (0, 0))
            self.draw_draw = ImageDraw.Draw(self.draw_image)
            self._refresh_draw()

    def _d_start(self, e):
        self.draw_last = (e.x, e.y)
        self.draw_history.append(self.draw_image.copy())
        if len(self.draw_history) > 30: self.draw_history.pop(0)

    def _d_move(self, e):
        if self.draw_last:
            x0, y0 = self.draw_last
            self.draw_draw.line([(x0, y0), (e.x, e.y)], fill=self.draw_color, width=self.draw_size)
            r = self.draw_size // 2
            self.draw_draw.ellipse([e.x-r, e.y-r, e.x+r, e.y+r], fill=self.draw_color)
            self.draw_last = (e.x, e.y)
            self._refresh_draw()

    def _d_end(self, e): self.draw_last = None

    def _refresh_draw(self):
        self._dtk = ImageTk.PhotoImage(self.draw_image)
        self.draw_canvas.delete("all")
        self.draw_canvas.create_image(0, 0, anchor="nw", image=self._dtk)

    def _set_dcolor(self, c):
        self.draw_color = c; self.overlay_color = c
        self.status.config(text=f"🖌 Brush color: {c}")

    def _clear_draw(self):
        if self.draw_image:
            self.draw_history.append(self.draw_image.copy())
            w, h = self.draw_image.size
            self.draw_image = Image.new("RGB", (w, h), "white")
            self.draw_draw = ImageDraw.Draw(self.draw_image)
            self._refresh_draw()

    def _undo_draw(self):
        if self.draw_history:
            self.draw_image = self.draw_history.pop()
            self.draw_draw = ImageDraw.Draw(self.draw_image)
            self._refresh_draw()

    def _drawing_to_doc(self):
        if self.draw_image:
            self._embed_img(self.draw_image.copy())
            self.toggle_draw()
            self._set_status("📥 Drawing inserted into document!", fg=C["success"])

    # === DOCUMENT OPS ===
    def _get_doc(self):
        return {
            "title": self.title_e.get(),
            "content": self.editor.get("1.0", "end-1c"),
            "level": self.current_level,
            "stickers": self.doc_stickers,
            "font_family": self.font_family,
            "font_size": self.font_size,
            "text_color": self.text_color,
            "images": self.embedded_data,
            "files": {k: {"name": v["name"], "data": v["data"], "mime": v["mime"]}
                      for k, v in self.attached_files.items()},
            "drawing": self._draw_b64(),
            "date": datetime.datetime.now().isoformat(),
            "app": "NURALEM", "version": "4.0"
        }

    def _draw_b64(self):
        if not self.draw_image: return None
        buf = io.BytesIO(); self.draw_image.save(buf, format='PNG')
        return base64.b64encode(buf.getvalue()).decode()

    def _load_doc(self, doc):
        self.editor.delete("1.0", "end")
        self.embedded_images.clear(); self.embedded_data.clear()
        self.attached_files.clear()
        self.editor.insert("1.0", doc.get("content", ""))
        self.title_e.delete(0, "end"); self.title_e.insert(0, doc.get("title", ""))
        self.current_level = doc.get("level", 2); self._upd_level()
        if "font_family" in doc:
            self.font_family = doc["font_family"]; self.font_var.set(self.font_family)
        if "font_size" in doc:
            self.font_size = doc["font_size"]; self.size_var.set(str(self.font_size))
        if hasattr(self, 'editor'):
            self.editor.config(font=(self.font_family, self.font_size))
        if "text_color" in doc:
            self.text_color = doc["text_color"]; self.editor.config(fg=self.text_color)
        for tag, b64 in doc.get("images", {}).items():
            try:
                img = Image.open(io.BytesIO(base64.b64decode(b64)))
                tk_img = ImageTk.PhotoImage(img)
                self.embedded_images[tag] = tk_img
                self.embedded_data[tag] = b64
                self.editor.insert("end", "\n")
                self.editor.image_create("end", image=tk_img, padx=10, pady=8)
                self.editor.insert("end", "\n")
            except: pass
        # Restore attached files (video, zip, etc.)
        for tag, finfo in doc.get("files", {}).items():
            try:
                self.attached_files[tag] = finfo
                fname = finfo.get("name", "unknown")
                mime = finfo.get("mime", "")
                fsize = len(base64.b64decode(finfo.get("data", "")))
                size_str = f"{fsize/1024:.0f}KB" if fsize < 1024*1024 else f"{fsize/1024/1024:.1f}MB"

                # For videos with cv2, show thumbnail
                if "video" in tag or "video" in mime:
                    if HAS_CV2:
                        try:
                            tmp = tempfile.NamedTemporaryFile(suffix=".mp4", delete=False)
                            tmp.write(base64.b64decode(finfo["data"]))
                            tmp.close()
                            cap = cv2.VideoCapture(tmp.name)
                            ret, frame = cap.read()
                            if ret:
                                frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                                thumb = Image.fromarray(frame)
                                if thumb.width > 400:
                                    r = 400 / thumb.width
                                    thumb = thumb.resize((400, int(thumb.height * r)), Image.LANCZOS)
                                draw = ImageDraw.Draw(thumb)
                                cx, cy = thumb.width // 2, thumb.height // 2
                                draw.ellipse([cx-30, cy-30, cx+30, cy+30], fill="#000000")
                                draw.ellipse([cx-28, cy-28, cx+28, cy+28], fill="#333333")
                                draw.polygon([(cx-10, cy-18), (cx-10, cy+18), (cx+18, cy)], fill="white")
                                tk_thumb = ImageTk.PhotoImage(thumb)
                                self.embedded_images[tag] = tk_thumb
                                self.editor.insert("end", "\n")
                                self.editor.image_create("end", image=tk_thumb, padx=10, pady=8)
                            cap.release()
                            try: os.unlink(tmp.name)
                            except: pass
                        except: pass
                    icon = "\U0001f3ac"
                    self.editor.insert("end", f"\n{icon} VIDEO: {fname} ({size_str}) \u2014 Double-click to play\n")
                else:
                    icon = "\U0001f4e6" if "zip" in mime or "rar" in mime else "\U0001f4ce"
                    self.editor.insert("end", f"\n{'─'*40}\n{icon} ATTACHED: {fname} ({size_str}) \u2014 Double-click to open\n{'─'*40}\n")

                # Make clickable
                end_idx = self.editor.index("end-1c")
                start_line = max(1, int(end_idx.split('.')[0]) - 3)
                self.editor.tag_add(tag, f"{start_line}.0", "end-1c")
                if "video" in tag or "video" in mime:
                    self.editor.tag_bind(tag, "<Double-Button-1>", lambda e, t=tag: self._play_video(t))
                else:
                    self.editor.tag_bind(tag, "<Double-Button-1>", lambda e, t=tag: self._open_attached(t))
                self.editor.tag_configure(tag, foreground=C["accent"])
            except: pass
        if doc.get("drawing"):
            try:
                self.draw_image = Image.open(io.BytesIO(base64.b64decode(doc["drawing"]))).convert("RGB")
                self.draw_draw = ImageDraw.Draw(self.draw_image)
                self.draw_history.clear()
            except: pass
        self.doc_stickers = doc.get("stickers", [])

    def new_doc(self):
        if self.editor.get("1.0", "end-1c").strip():
            if not messagebox.askyesno("New", "Unsaved changes will be lost. Continue?"): return
        self.editor.delete("1.0", "end")
        self.title_e.delete(0, "end"); self.title_e.insert(0, "New Document")
        self.embedded_images.clear(); self.embedded_data.clear()
        self.attached_files.clear(); self.doc_stickers.clear()
        self.current_file = None; self.file_lbl.config(text="No file")
        self.overlay_canvas.delete("all")
        self.status.config(text="📄 New document created")

    def save_doc(self):
        path = filedialog.asksaveasfilename(defaultextension=".nrlm",
            filetypes=[("Nuralem", "*.nrlm"), ("JSON", "*.json")])
        if not path: return
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self._get_doc(), f, ensure_ascii=False, indent=2)
        self.current_file = path
        self.file_lbl.config(text=f"📁 {os.path.basename(path)}")
        self.status.config(text="💾 Saved!")

    def open_doc(self):
        path = filedialog.askopenfilename(
            filetypes=[("Nuralem", "*.nrlm"), ("JSON", "*.json"), ("All", "*.*")])
        if not path: return
        try:
            with open(path, "r", encoding="utf-8") as f: self._load_doc(json.load(f))
            self.current_file = path
            self.file_lbl.config(text=f"📁 {os.path.basename(path)}")
            self.status.config(text="📂 File opened")
        except Exception as e: messagebox.showerror("Error", str(e))

    def save_nuralem(self):
        pwd = self._ask_string("Encrypt", "Set password:", show="●")
        if not pwd: return
        pwd2 = self._ask_string("Confirm", "Repeat password:", show="●")
        if pwd != pwd2:
            messagebox.showerror("Error", "Passwords don't match!"); return
        path = filedialog.asksaveasfilename(defaultextension=".nuralem",
            filetypes=[("NURALEM Encrypted", "*.nuralem")])
        if not path: return
        raw = json.dumps(self._get_doc(), ensure_ascii=False)
        with open(path, "wb") as f: f.write(Cipher.encrypt(raw, pwd))
        self.current_file = path
        self.file_lbl.config(text=f"🔐 {os.path.basename(path)}")
        self.status.config(text="🔐 Encrypted and saved!")
        messagebox.showinfo("Success", f"Saved: {os.path.basename(path)}\n\n⚠️ Don't forget your password!")

    def open_nuralem(self):
        path = filedialog.askopenfilename(filetypes=[("NURALEM", "*.nuralem"), ("All", "*.*")])
        if not path: return
        pwd = self._ask_string("Decrypt", "Password:", show="●")
        if not pwd: return
        try:
            with open(path, "rb") as f: enc = f.read()
            self._load_doc(json.loads(Cipher.decrypt(enc, pwd).decode('utf-8')))
            self.current_file = path
            self.file_lbl.config(text=f"🔓 {os.path.basename(path)}")
            self.status.config(text="🔓 Decrypted successfully!")
        except ValueError as e: messagebox.showerror("Error", str(e))
        except Exception as e: messagebox.showerror("Error", str(e))

    def export_txt(self):
        path = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Text", "*.txt")])
        if not path: return
        lvl = LEVELS[self.current_level]
        hdr = (f"{'═'*60}\n  NURALEM v4.0 | {lvl[2]} {lvl[0]}\n"
               f"  {self.title_e.get()}\n"
               f"  Date: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}\n{'═'*60}\n\n")
        with open(path, "w", encoding="utf-8") as f:
            f.write(hdr + self.editor.get("1.0", "end-1c"))
        self.status.config(text="📤 Exported as TXT!")

    def export_letter(self):
        path = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Text", "*.txt")])
        if not path: return
        lvl = LEVELS[self.current_level]
        d = datetime.datetime.now().strftime('%Y-%m-%d')
        stk = ', '.join(self.doc_stickers) if self.doc_stickers else 'none'
        txt = (f"\n{'':>20}NURALEM SECRET OFFICE SYSTEM\n{'':>20}{d}\n\n"
               f"{'─'*60}\n  DOCUMENT / {self.title_e.get().upper()}\n{'─'*60}\n\n"
               f"{self.editor.get('1.0', 'end-1c')}\n\n"
               f"{'─'*60}\n  Classification: {lvl[2]} {lvl[0]}\n"
               f"  Stamps: {stk}\n  System: NURALEM v4.0\n{'─'*60}\n")
        with open(path, "w", encoding="utf-8") as f: f.write(txt)
        self.status.config(text="📜 Exported as official letter!")

    # === GHOST DROP ===
    def ghost_send(self):
        pwd = self._ask_string("Ghost Send", "Create a password for this Ghost Drop:", show='●')
        if not pwd: return
        
        try:
            doc_data = json.dumps(self._get_doc())
        except Exception as e:
            messagebox.showerror("Error", "Could not prepare document: " + str(e))
            return

        enc = Cipher.encrypt(doc_data.encode('utf-8'), pwd)
        self._set_status("🌐 Establishing secure ghost link... (Uploading)")
        self.root.update_idletasks()
        try:
            import urllib.request
            import uuid
            
            boundary = uuid.uuid4().hex
            body = (
                f"--{boundary}\r\n"
                f"Content-Disposition: form-data; name=\"reqtype\"\r\n\r\n"
                f"fileupload\r\n"
                f"--{boundary}\r\n"
                f"Content-Disposition: form-data; name=\"fileToUpload\"; filename=\"classified.nrlm\"\r\n"
                f"Content-Type: application/octet-stream\r\n\r\n"
            ).encode('utf-8') + enc + f"\r\n--{boundary}--\r\n".encode('utf-8')

            req = urllib.request.Request("https://catbox.moe/user/api.php", data=body, method="POST")
            req.add_header("Content-Type", f"multipart/form-data; boundary={boundary}")
            req.add_header("User-Agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) NURALEM")
            
            with urllib.request.urlopen(req) as resp:
                resp_text = resp.read().decode('utf-8').strip()
                # URL like: https://files.catbox.moe/abcdef.nrlm
                if "catbox.moe" in resp_text:
                    short_code = resp_text.split("/")[-1].split(".")[0]
                    self._set_status(f"🌐 Sent successfully! Code: {short_code}", fg=C["success"])
                    messagebox.showinfo("Ghost Drop", f"File uploaded securely.\n\nSecret Code: {short_code}\n\nGive this code and the document password to the receiver.")
                else:
                    self._set_status("❌ Ghost Drop upload rejected by server.", fg=C["danger"])
                    messagebox.showerror("Error", "Upload failed: " + resp_text)
        except Exception as e:
            self._set_status("❌ Ghost Drop connection error.", fg=C["danger"])
            messagebox.showerror("Error", "Ghost Drop connection error:\n" + str(e))

    def ghost_receive(self):
        code = self._ask_string("Ghost Receive", "Enter the exact Ghost Code (e.g. w7n3qs):")
        if not code: return
        pwd = self._ask_string("Unlock", "Enter Document Password:", show='●')
        if not pwd: return
        
        self._set_status("🌐 Fetching ghost file... (Downloading)")
        self.root.update_idletasks()
        try:
            import urllib.request
            req = urllib.request.Request(f"https://files.catbox.moe/{code}.nrlm", method="GET")
            req.add_header("User-Agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) NURALEM")
            with urllib.request.urlopen(req) as resp:
                enc = resp.read()
                
            self._load_doc(json.loads(Cipher.decrypt(enc, pwd).decode('utf-8')))
            self.current_file = None
            self.file_lbl.config(text="🌐 Ghost File Read")
            self._set_status("🌐 Decrypted successfully from Ghost Drop!", fg=C["success"])
        except Exception as e: 
            self._set_status("❌ Decryption or Download failed.", fg=C["danger"])
            messagebox.showerror("Error", str(e) + "\n\n1. Wrong Password?\n2. Wrong Code?\n3. File expired or does not exist.")

    # === AI TOOLS ===
    def import_ai(self):
        dlg = tk.Toplevel(self.root)
        dlg.title("🤖 AI JSON Import"); dlg.geometry("680x580"); dlg.configure(bg=C["bg"])
        dlg.transient(self.root); dlg.grab_set()

        tk.Label(dlg, text="Paste AI-generated JSON below:", font=("Georgia", 13, "bold"),
                 fg=C["accent2"], bg=C["bg"]).pack(pady=(15, 5))
        tk.Label(dlg, text="Paste with Ctrl+V, then click ✅ ACCEPT", font=("Georgia", 10),
                 fg=C["text2"], bg=C["bg"]).pack(pady=(0, 8))

        # Buttons FIRST (always visible at bottom)
        bf = tk.Frame(dlg, bg=C["bg"])
        bf.pack(side="bottom", fill="x", padx=15, pady=12)

        txt_ref = [None]
        def accept():
            raw = txt_ref[0].get("1.0", "end-1c").strip()
            if not raw:
                messagebox.showwarning("Warning", "JSON is empty!", parent=dlg); return
            try:
                self._load_doc(json.loads(raw))
                self.status.config(text="🤖 AI document loaded!")
                dlg.destroy()
            except json.JSONDecodeError as e:
                messagebox.showerror("JSON Error", f"Invalid format!\n\n{e}", parent=dlg)
            except Exception as e:
                messagebox.showerror("Error", str(e), parent=dlg)

        tk.Button(bf, text="✅  ACCEPT", font=("Georgia", 13, "bold"), bg=C["success"],
                  fg="white", relief="flat", cursor="hand2", command=accept,
                  width=18).pack(side="left", padx=5, ipady=8)
        tk.Button(bf, text="❌  CANCEL", font=("Georgia", 13), bg=C["danger"],
                  fg="white", relief="flat", cursor="hand2", command=dlg.destroy,
                  width=18).pack(side="right", padx=5, ipady=8)

        # Text area AFTER buttons
        tf = tk.Frame(dlg, bg=C["border"], bd=1)
        tf.pack(fill="both", expand=True, padx=15, pady=5)
        txt = tk.Text(tf, font=("Consolas", 11), bg=C["card"], fg=C["text"],
                      insertbackground=C["accent2"], wrap="word", relief="flat", padx=12, pady=12)
        sr = ttk.Scrollbar(tf, command=txt.yview)
        sr.pack(side="right", fill="y")
        txt.config(yscrollcommand=sr.set)
        txt.pack(fill="both", expand=True); txt.focus()
        txt_ref[0] = txt

    def auto_prompt(self):
        dlg = tk.Toplevel(self.root)
        dlg.title("📝 AI Prompt Generator"); dlg.geometry("620x580")
        dlg.configure(bg=C["bg"]); dlg.transient(self.root); dlg.grab_set()

        tk.Label(dlg, text="📝 AI Prompt Generator", font=("Georgia", 15, "bold"),
                 fg=C["accent2"], bg=C["bg"]).pack(pady=(15, 12))

        # Doc type
        tk.Label(dlg, text="Document Type:", font=("Georgia", 11),
                 fg=C["text"], bg=C["bg"]).pack(anchor="w", padx=20)
        type_var = tk.StringVar(value="Report")
        tf = tk.Frame(dlg, bg=C["bg"]); tf.pack(fill="x", padx=20, pady=5)
        for t in ["Letter", "Certificate", "Order", "Report", "Memo", "Essay", "Contract"]:
            tk.Radiobutton(tf, text=t, variable=type_var, value=t, font=("Georgia", 9),
                           fg=C["text"], bg=C["bg"], selectcolor=C["card"],
                           activebackground=C["bg"]).pack(side="left", padx=3)

        # Level
        tk.Label(dlg, text="Classification:", font=("Georgia", 11),
                 fg=C["text"], bg=C["bg"]).pack(anchor="w", padx=20, pady=(10, 0))
        lvl_var = tk.StringVar(value="SECRET")
        lf = tk.Frame(dlg, bg=C["bg"]); lf.pack(fill="x", padx=20, pady=5)
        for n, cl, ic in LEVELS:
            tk.Radiobutton(lf, text=f"{ic} {n}", variable=lvl_var, value=n, font=("Georgia", 9),
                           fg=cl, bg=C["bg"], selectcolor=C["card"],
                           activebackground=C["bg"]).pack(side="left", padx=3)

        # Description
        tk.Label(dlg, text="Brief Description:", font=("Georgia", 11),
                 fg=C["text"], bg=C["bg"]).pack(anchor="w", padx=20, pady=(10, 0))
        desc = tk.Text(dlg, font=("Georgia", 11), bg=C["card"], fg=C["text"],
                       insertbackground=C["accent2"], wrap="word", relief="flat",
                       height=4, padx=10, pady=10)
        desc.pack(fill="x", padx=20, pady=5)
        desc.insert("1.0", "e.g. Write a report about yesterday's security meeting")

        # Result
        tk.Label(dlg, text="Generated Prompt:", font=("Georgia", 11, "bold"),
                 fg=C["success"], bg=C["bg"]).pack(anchor="w", padx=20, pady=(10, 0))
        result = tk.Text(dlg, font=("Consolas", 10), bg=C["card"], fg=C["accent2"],
                         wrap="word", relief="flat", height=5, padx=10, pady=10, state="disabled")
        result.pack(fill="x", padx=20, pady=5)

        def generate():
            dt, dl, dd = type_var.get(), lvl_var.get(), desc.get("1.0", "end-1c").strip()
            li = next((i for i, (n, _, _) in enumerate(LEVELS) if n == dl), 2)
            p = (f'You are NURALEM document system analyst. '
                 f'Write a "{dt}" document.\n\nContent: {dd}\n\n'
                 f'Classification: {dl}\n\nWrite in formal style.\n\n'
                 f'Return ONLY JSON:\n{{\n'
                 f'  "title": "Document title",\n  "content": "Full text with paragraphs",\n'
                 f'  "level": {li},\n  "stickers": [],\n'
                 f'  "font_size": 13,\n  "text_color": "#d1d5db"\n}}')
            result.config(state="normal"); result.delete("1.0", "end")
            result.insert("1.0", p); result.config(state="disabled")

        def copy_p():
            result.config(state="normal")
            t = result.get("1.0", "end-1c"); result.config(state="disabled")
            if t.strip():
                self.root.clipboard_clear(); self.root.clipboard_append(t)
                messagebox.showinfo("Copied!", "Prompt copied to clipboard!\n\nPaste into ChatGPT/Claude/Gemini.", parent=dlg)

        bf = tk.Frame(dlg, bg=C["bg"]); bf.pack(fill="x", padx=20, pady=10)
        tk.Button(bf, text="⚡ Generate", font=("Georgia", 11, "bold"), bg=C["accent"],
                  fg="white", relief="flat", command=generate, width=14).pack(side="left", padx=5, ipady=5)
        tk.Button(bf, text="📋 Copy", font=("Georgia", 11), bg=C["purple"],
                  fg="white", relief="flat", command=copy_p, width=10).pack(side="left", padx=5, ipady=5)
        tk.Button(bf, text="Close", font=("Georgia", 11), bg=C["danger"],
                  fg="white", relief="flat", command=dlg.destroy, width=8).pack(side="right", padx=5, ipady=5)


if __name__ == "__main__":
    root = tk.Tk()
    style = ttk.Style(); style.theme_use("clam")
    style.configure("TScrollbar", background="#1a2536", troughcolor="#0a0e17", arrowcolor="#4f9cf7")
    style.configure("TCombobox", fieldbackground="#151e2d", background="#1a2536",
                    foreground="#d1d5db", arrowcolor="#4f9cf7")
    app = NuralemApp(root)
    root.mainloop()
