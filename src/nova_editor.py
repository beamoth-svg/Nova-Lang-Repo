"""Nova editor: colors, auto-complete, folder tree, menus, Run, and Convert to Python.

    python nova_editor.py                 start empty
    python nova_editor.py main.nova       open a file

Menus:
    File   -> New, Open file, Open folder, Save, Save as, Convert Nova to Python, Exit
    Run    -> Run file (F5)

Keys:
    Ctrl+N new, Ctrl+O open file, Ctrl+Shift+O open folder, Ctrl+S save
    F5 save and run
    Ctrl+Space suggestions (also appears while typing a word)
    Up/Down move in suggestions, Tab or Enter accept, Esc close
"""
import os
import queue
import re
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, ttk

from nova_lang import NovaError, translate, translate_with_map
from nova_runtime import NOVA_FUNCTIONS, load_python_words, resolve_word

HERE = os.path.dirname(os.path.abspath(__file__))

KEYWORDS = ["if", "else", "end", "while", "repeat", "func", "each", "in", "return", "noConsole",
            "switch", "case", "default", "do", "loop", "until", "class", "try", "catch", "finally",
            "int", "float", "double", "string", "bool",
            "break", "continue", "pass", "and", "or", "not", "true", "false", "nothing"]
EXTRA_WORDS = ["sf", "path", "force"]
load_python_words()  # the editor shows all words in its suggestions
ALL_WORDS = sorted(set(KEYWORDS + EXTRA_WORDS + list(NOVA_FUNCTIONS)))

# Dark theme colors used everywhere in the window
BG = "#1e1e1e"        # editor and window background
PANEL = "#252526"     # side panel and popups
OUTPUT = "#111111"    # output panel
FG = "#d4d4d4"        # normal text
ACCENT = "#094771"    # selection and highlight
STATUS = "#007acc"    # status bar

COLORS = {
    "keyword": "#569cd6",
    "builtin": "#4ec9b0",
    "string": "#ce9178",
    "comment": "#6a9955",
    "number": "#b5cea8",
    "option": "#dcdcaa",
}

TOKEN = re.compile(
    r'"[^"\n]*"'           # string
    r"|#[^\n]*"            # comment
    r"|\b\d+(?:\.\d+)?\b"  # number
    r"|\b[A-Za-z_]\w*\b"   # word
)


def highlight_spans(line):
    """Return (start, end, kind) for each colored piece of one line."""
    spans = []
    for m in TOKEN.finditer(line):
        text = m.group(0)
        if text.startswith('"'):
            kind = "string"
        elif text.startswith("#"):
            kind = "comment"
        elif text[0].isdigit():
            kind = "number"
        elif text in KEYWORDS:
            kind = "keyword"
        elif text in NOVA_FUNCTIONS:
            kind = "builtin"
        elif text in EXTRA_WORDS:
            kind = "option"
        else:
            continue
        spans.append((m.start(), m.end(), kind))
    return spans


def suggestions(prefix):
    """Words that start with the typed prefix (case-insensitive)."""
    prefix = prefix.lower()
    if not prefix:
        return []
    return [w for w in ALL_WORDS if w.lower().startswith(prefix) and w.lower() != prefix]


def current_word(text_before_cursor):
    """The word being typed just before the cursor, or ''."""
    m = re.search(r"[A-Za-z_]\w*$", text_before_cursor)
    return m.group(0) if m else ""


def list_folder(path):
    """Folders first, then files, both sorted by name. Returns (name, full_path, is_folder)."""
    entries = []
    for name in os.listdir(path):
        if name.startswith("__pycache__"):
            continue
        full = os.path.join(path, name)
        entries.append((name, full, os.path.isdir(full)))
    return sorted(entries, key=lambda e: (not e[2], e[0].lower()))


def convert_file(nova_path, consent=None):
    """Write an independent Python file next to a .nova file. Returns the Python path.

    The built-in words are copied into the output file, so it runs on its own
    without nova_runtime.py or any other Nova file.
    """
    with open(nova_path, encoding="utf-8") as f:
        source = f.read()
    translated = translate_with_map(source, ".", consent, standalone=True)[0]
    # Drop the 3 header lines of translate(); the runtime is added instead.
    body = translated.split("\n", 3)[3]
    words = sorted(set(re.findall(r"\bnova_(\w+)", body)))

    with open(os.path.join(HERE, "nova_runtime.py"), encoding="utf-8") as f:
        runtime = f.read()

    code = (
        "# Converted from Nova. Runs on its own, no other Nova file needed.\n"
        + runtime.rstrip() + "\n\n"
        + "# ---- converted script ----\n"
        + "_WORDS = " + repr(words) + "\n"
        + "for _w in _WORDS:\n"
        + "    if resolve_word(_w) is not None:\n"
        + "        globals()['nova_' + _w] = resolve_word(_w)\n"
        + "SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))\n\n"
        + body
    )
    py_path = os.path.splitext(nova_path)[0] + ".py"
    with open(py_path, "w", encoding="utf-8") as f:
        f.write(code)
    return py_path


class NovaEditor(tk.Tk):
    def __init__(self, start_file=None):
        super().__init__()
        self.title("Nova Editor")
        self.geometry("1100x700")
        self.configure(bg=BG)
        self.style_dark()
        self.file_path = None
        self.folder = None
        self.popup = None
        self.popup_word = ""
        self.process = None  # the running script, if any
        self.output_queue = queue.Queue()

        self.build_menu()
        self.build_layout()
        self.bind_keys()

        if start_file:
            self.load(start_file)
        elif os.path.isdir(os.path.join(HERE, "test")):
            self.open_folder(os.path.join(HERE, "test"))
        self.recolor()
        self.set_status()

    # ---------- layout ----------

    def style_dark(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("Treeview", background=PANEL, foreground=FG, fieldbackground=PANEL,
                        borderwidth=0, rowheight=22)
        style.map("Treeview", background=[("selected", ACCENT)], foreground=[("selected", "white")])
        style.configure("Vertical.TScrollbar", background=PANEL, troughcolor=BG, arrowcolor=FG)

    def menu(self, parent):
        return tk.Menu(parent, tearoff=0, bg=PANEL, fg=FG, activebackground=ACCENT,
                       activeforeground="white", bd=0)

    def build_menu(self):
        menubar = self.menu(self)

        file_menu = self.menu(menubar)
        file_menu.add_command(label="New", accelerator="Ctrl+N", command=self.new_file)
        file_menu.add_command(label="Open file...", accelerator="Ctrl+O", command=self.open_file)
        file_menu.add_command(label="Open folder...", accelerator="Ctrl+Shift+O", command=self.open_folder_dialog)
        file_menu.add_separator()
        file_menu.add_command(label="Save", accelerator="Ctrl+S", command=self.save)
        file_menu.add_command(label="Save as...", command=self.save_as)
        file_menu.add_separator()
        file_menu.add_command(label="Convert Nova to Python", command=self.convert)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.destroy)
        menubar.add_cascade(label="File", menu=file_menu)

        run_menu = self.menu(menubar)
        run_menu.add_command(label="Run file", accelerator="F5", command=self.run)
        run_menu.add_command(label="Stop", accelerator="F6", command=self.stop_run)
        run_menu.add_command(label="Open log of last noConsole run", command=self.open_log)
        menubar.add_cascade(label="Run", menu=run_menu)

        self.config(menu=menubar)

    def build_layout(self):
        self.paned = tk.PanedWindow(self, orient="horizontal", bg=BG, sashwidth=4)
        self.paned.pack(fill="both", expand=True)

        # left: folder tree
        left = tk.Frame(self.paned, bg=PANEL)
        self.tree = ttk.Treeview(left, show="tree")
        self.tree.pack(fill="both", expand=True)
        self.tree.bind("<Double-1>", self.on_tree_open)
        self.tree_paths = {}
        self.paned.add(left, width=240)

        # right: editor and output
        right = tk.PanedWindow(self.paned, orient="vertical", bg=BG, sashwidth=4)
        self.editor = tk.Text(
            right, wrap="none", undo=True, font=("Consolas", 12),
            bg=BG, fg=FG, insertbackground="white",
            selectbackground=ACCENT, relief="flat", padx=8, pady=6,
        )
        self.output = scrolledtext.ScrolledText(
            right, height=10, font=("Consolas", 10), bg=OUTPUT, fg="#cccccc", relief="flat",
            insertbackground="white",
        )
        right.add(self.editor, stretch="always")
        right.add(self.output, height=180)
        self.paned.add(right)

        for kind, color in COLORS.items():
            self.editor.tag_configure(kind, foreground=color)

        self.status = tk.Label(self, text="", anchor="w", bg=STATUS, fg="white")
        self.status.pack(fill="x", side="bottom")

    def bind_keys(self):
        self.bind("<Control-n>", lambda e: self.new_file())
        self.bind("<Control-o>", lambda e: self.open_file())
        self.bind("<Control-O>", lambda e: self.open_folder_dialog())
        self.bind("<Control-s>", lambda e: self.save())
        self.bind("<F5>", lambda e: self.run())
        self.bind("<F6>", lambda e: self.stop_run())
        self.bind("<Control-space>", lambda e: self.show_suggestions(force=True))
        self.editor.bind("<KeyRelease>", self.on_key)
        self.editor.bind("<Down>", lambda e: self.move_popup(1))
        self.editor.bind("<Up>", lambda e: self.move_popup(-1))
        self.editor.bind("<Tab>", lambda e: self.accept_popup())
        self.editor.bind("<Return>", self.on_return)
        self.editor.bind("<Escape>", lambda e: self.close_popup())

    # ---------- files and folders ----------

    def new_file(self):
        self.editor.delete("1.0", "end")
        self.file_path = None
        self.recolor()
        self.set_status("New file")

    def load(self, path):
        with open(path, encoding="utf-8") as f:
            text = f.read()
        self.editor.delete("1.0", "end")
        self.editor.insert("1.0", text)
        self.file_path = os.path.abspath(path)
        self.reveal(self.file_path)
        self.recolor()
        self.set_status()

    def reveal(self, path):
        """Show a file in the left panel: open its folder if it is not shown yet."""
        if not any(p == path for p, _ in self.tree_paths.values()):
            self.open_folder(os.path.dirname(path))
        # Find the item for the file, open its parent folders and highlight it
        for item, (p, _) in self.tree_paths.items():
            if p == path:
                parent = self.tree.parent(item)
                while parent:
                    self.tree.item(parent, open=True)
                    parent = self.tree.parent(parent)
                self.tree.selection_set(item)
                self.tree.focus(item)
                self.tree.see(item)
                break

    def open_file(self):
        path = filedialog.askopenfilename(filetypes=[("Nova files", "*.nova"), ("All files", "*.*")])
        if path:
            self.load(path)

    def open_folder_dialog(self):
        path = filedialog.askdirectory()
        if path:
            self.open_folder(path)

    def open_folder(self, path):
        self.folder = os.path.abspath(path)
        self.tree.delete(*self.tree.get_children())
        self.tree_paths = {}
        root = self.tree.insert("", "end", text=os.path.basename(self.folder) or self.folder, open=True)
        self.tree_paths[root] = (self.folder, True)
        self.fill_tree(root, self.folder, depth=0)
        self.set_status(f"Folder: {self.folder}")

    def fill_tree(self, parent, path, depth):
        """Show the folder structure, two levels deep, opened on demand."""
        try:
            entries = list_folder(path)
        except OSError:
            return
        for name, full, is_folder in entries:
            item = self.tree.insert(parent, "end", text=name, open=False)
            self.tree_paths[item] = (full, is_folder)
            if is_folder and depth < 1:
                self.fill_tree(item, full, depth + 1)

    def on_tree_open(self, event):
        item = self.tree.focus()
        if item not in self.tree_paths:
            return
        path, is_folder = self.tree_paths[item]
        if not is_folder and path.endswith(".nova"):
            self.load(path)

    def save(self):
        if not self.file_path:
            return self.save_as()
        with open(self.file_path, "w", encoding="utf-8") as f:
            f.write(self.editor.get("1.0", "end-1c"))
        self.set_status("Saved")
        return True

    def save_as(self):
        path = filedialog.asksaveasfilename(defaultextension=".nova", filetypes=[("Nova files", "*.nova")])
        if not path:
            return False
        self.file_path = os.path.abspath(path)
        return self.save()

    def ask_install(self, pip_name):
        return messagebox.askyesno("Install library", f'Install "{pip_name}" with pip?')

    def convert(self):
        if not self.save():
            return
        try:
            py_path = convert_file(self.file_path, consent=self.ask_install)
        except NovaError as error:
            messagebox.showerror("Convert failed", str(error))
            return
        self.output.insert("end", f"Converted to: {py_path}\n")
        self.output.see("end")
        self.set_status("Converted to Python")

    # ---------- run ----------

    def run(self):
        """Run the script in the background. The window stays usable; output appears live."""
        if self.process is not None and self.process.poll() is None:
            self.set_status("Already running. F6 stops it.")
            return
        if not self.save():
            return
        self.output.delete("1.0", "end")
        nova_lang = os.path.join(HERE, "nova_lang.py")
        if getattr(sys, "frozen", False):
            # Packaged app: the same program runs scripts with --nova-run
            args = [sys.executable, "--nova-run", self.file_path]
        else:
            args = [sys.executable, nova_lang, self.file_path]
        if "use " in self.editor.get("1.0", "end") and messagebox.askyesno(
                "Libraries", "This script loads libraries. Allow pip to install missing ones?"):
            args.append("--allow-install")
        self.process = subprocess.Popen(
            args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace",
            bufsize=1, cwd=os.path.dirname(self.file_path),
        )
        self.quiet_log = None
        if re.search(r"^\s*noConsole\s*$", self.editor.get("1.0", "end"), re.M):
            # noConsole scripts write their output to a log file next to the script
            name = os.path.splitext(os.path.basename(self.file_path))[0] + ".log"
            self.quiet_log = os.path.join(os.path.dirname(self.file_path), name)
            self.output.insert("end", f"noConsole: no console window. Output goes to:\n{self.quiet_log}\n\n")
        self.set_status("Running in the background. F6 stops it.")
        threading.Thread(target=self._read_output, args=(self.process,), daemon=True).start()
        self.after(50, self._check_run)

    def _read_output(self, process):
        """Runs in a background thread: passes each output line to the window."""
        for line in process.stdout:
            self.output_queue.put(line)

    def _check_run(self):
        """Runs in the window thread: shows new output and reports when the script ends."""
        try:
            while True:
                self.output.insert("end", self.output_queue.get_nowait())
                self.output.see("end")
        except queue.Empty:
            pass
        if self.process is not None and self.process.poll() is None:
            self.after(50, self._check_run)
            return
        # Script finished: show anything still left in the queue
        while not self.output_queue.empty():
            self.output.insert("end", self.output_queue.get_nowait())
        self.output.see("end")
        code = self.process.returncode if self.process is not None else -1
        self.set_status("Run finished" if code == 0 else f"Run ended with code {code}")

    def open_log(self):
        """Open the log of the last noConsole run in the default program."""
        path = getattr(self, "quiet_log", None)
        if not path or not os.path.isfile(path):
            self.set_status("No log yet. Run a noConsole script first.")
            return
        if sys.platform.startswith("win"):
            os.startfile(path)
        else:
            subprocess.run(["xdg-open", path], check=False)

    def stop_run(self):
        if self.process is not None and self.process.poll() is None:
            self.process.kill()
            self.output.insert("end", "\n[stopped]\n")
            self.set_status("Stopped")
        else:
            self.set_status("Nothing is running")

    # ---------- colors ----------

    def recolor(self):
        for kind in COLORS:
            self.editor.tag_remove(kind, "1.0", "end")
        for row, line in enumerate(self.editor.get("1.0", "end-1c").split("\n"), start=1):
            for start, end, kind in highlight_spans(line):
                self.editor.tag_add(kind, f"{row}.{start}", f"{row}.{end}")

    # ---------- auto-complete ----------

    def on_key(self, event):
        if event.keysym in ("Up", "Down", "Tab", "Return", "Escape", "Control_L", "Control_R",
                            "Shift_L", "Shift_R"):
            return
        self.recolor()
        self.set_status()
        self.show_suggestions()

    def on_return(self, event):
        if self.popup is not None:
            self.accept_popup()
            return "break"
        return None

    def show_suggestions(self, force=False):
        word = current_word(self.editor.get("insert linestart", "insert"))
        items = ALL_WORDS if (force and not word) else suggestions(word)
        self.close_popup()
        if not items:
            return
        bbox = self.editor.bbox("insert")
        if bbox is None:
            return
        x, y, _, height = bbox
        self.popup = tk.Listbox(
            self.editor, height=min(8, len(items)), font=("Consolas", 11),
            bg=PANEL, fg=FG, selectbackground=ACCENT, relief="solid", bd=1,
        )
        for item in items:
            self.popup.insert("end", item)
        self.popup.selection_set(0)
        self.popup.place(x=x, y=y + height)
        self.popup.lift()
        self.popup_word = word

    def move_popup(self, step):
        if self.popup is None:
            return None
        current = self.popup.curselection()
        index = max(0, min((current[0] if current else 0) + step, self.popup.size() - 1))
        self.popup.selection_clear(0, "end")
        self.popup.selection_set(index)
        self.popup.see(index)
        return "break"

    def accept_popup(self):
        if self.popup is None:
            return None
        selection = self.popup.curselection()
        if selection:
            choice = self.popup.get(selection[0])
            self.editor.insert("insert", choice[len(self.popup_word):])
        self.close_popup()
        self.recolor()
        return "break"

    def close_popup(self):
        if self.popup is not None:
            self.popup.destroy()
            self.popup = None

    def set_status(self, message=""):
        name = self.file_path or "untitled"
        self.status.config(text=f"  {name}    {message}    F5 run   Ctrl+S save   Ctrl+Space suggestions")


if __name__ == "__main__":
    if "--serve" in sys.argv:
        # Packaged app: background process for running scripts
        import nova_lang
        sys.exit(nova_lang.serve())
    if "--nova-run" in sys.argv:
        # Used by Run inside the exe: run a .nova file without opening the window
        import nova_lang
        rest = [a for a in sys.argv[1:] if a != "--nova-run"]
        sys.exit(nova_lang.main(["nova"] + rest))
    NovaEditor(sys.argv[1] if len(sys.argv) > 1 else None).mainloop()
