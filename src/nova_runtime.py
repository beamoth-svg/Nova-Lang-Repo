"""Built-in words for Nova scripts.

Every word here becomes a Python function. Only the standard library is used,
so nothing needs pip. Add a word by adding one line to NOVA_FUNCTIONS.
"""
import builtins
import importlib
import inspect
# Imported here on purpose: PyInstaller only bundles modules it can see.
import base64, calendar, csv, datetime, difflib, glob, getpass, hashlib
import json, platform, secrets, socket, statistics, string, textwrap, urllib.parse
import urllib.request, uuid, webbrowser, zipfile
import math
import os
import random
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime

# ---------- output and input ----------

def nova_say(*values):
    print(*values)

def nova_ask(question=""):
    return input(str(question) + " ")

def nova_wait(seconds):
    time.sleep(seconds)

# ---------- text ----------

def nova_text(value):
    return str(value)

def nova_number(value):
    return int(value)

def nova_decimal(value):
    return float(value)

def nova_length(value):
    return len(value)

def nova_upper(text):
    return str(text).upper()

def nova_lower(text):
    return str(text).lower()

def nova_trim(text):
    return str(text).strip()

def nova_replace(text, old, new):
    return str(text).replace(old, new)

def nova_split(text, separator=" "):
    return str(text).split(separator)

def nova_join(items, separator=""):
    return separator.join(str(i) for i in items)

def nova_find(text, part):
    return str(text).find(part)

def nova_contains(text, part):
    return part in text

# ---------- lists ----------

def nova_list(*items):
    return list(items)

def nova_add(items, item):
    items.append(item)

def nova_sort(items):
    return sorted(items)

def nova_reverse(items):
    return list(reversed(items))

def nova_total(items):
    return sum(items)

def nova_biggest(*values):
    return max(values)

def nova_smallest(*values):
    return min(values)

# ---------- math ----------

def nova_round(value, digits=0):
    return round(value, digits)

def nova_absolute(value):
    return abs(value)

def nova_power(base, exponent):
    return base ** exponent

def nova_squareroot(value):
    return math.sqrt(value)

def nova_sine(value):
    return math.sin(value)

def nova_cosine(value):
    return math.cos(value)

def nova_random_number(low, high):
    return random.randint(low, high)

def nova_random_decimal():
    return random.random()

# ---------- time ----------

def nova_now():
    return time.time()

def nova_today():
    return datetime.now().strftime("%Y-%m-%d")

def nova_clock():
    return datetime.now().strftime("%H:%M:%S")

# ---------- files and folders ----------

def nova_read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()

def nova_write(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(str(text))

def nova_add_text(path, text):
    with open(path, "a", encoding="utf-8") as f:
        f.write(str(text))

def nova_exists(path):
    return os.path.exists(path)

def nova_delete_file(path):
    os.remove(path)

def nova_copy_file(source, target):
    shutil.copy(source, target)

def nova_make_folder(path):
    os.makedirs(path, exist_ok=True)

def nova_list_folder(path):
    return os.listdir(path)

# ---------- programs ----------

def nova_open(path):
    """Open a file with its usual program (like a double-click)."""
    if not os.path.isfile(path):
        print(f"open: file not found: {path}")
        return
    if sys.platform.startswith("win"):
        os.startfile(path)
    elif sys.platform == "darwin":
        subprocess.run(["open", path], check=False)
    else:
        subprocess.run(["xdg-open", path], check=False)

def nova_close(name, force=False):
    """Close a running program by its name, e.g. "notepad.exe"."""
    if sys.platform.startswith("win"):
        command = ["taskkill", "/IM", name]
        if force:
            command.append("/F")
    else:
        command = ["pkill"]
        if force:
            command.append("-9")
        command.append(name)
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"close: could not close {name}: {result.stderr.strip() or result.stdout.strip()}")

def nova_run(command):
    """Run a command in the system shell and return its output."""
    result = subprocess.run(command, shell=True, capture_output=True, text=True)
    return result.stdout

# ---------- windows (tkinter) ----------

_window = None

def _tk():
    """Create the window the first time a window word is used."""
    global _window
    if _window is None:
        import tkinter
        _window = tkinter.Tk()
    return _window

def nova_window(title="Nova", width=640, height=480):
    root = _tk()
    root.title(str(title))
    root.geometry(f"{int(width)}x{int(height)}")

def nova_label(text, x=0, y=0):
    import tkinter
    widget = tkinter.Label(_tk(), text=str(text))
    widget.place(x=x, y=y)
    return widget

def nova_button(text, x=0, y=0, action=None):
    """A clickable button. action is a Nova function, e.g. button("Go", 10, 10, go)."""
    import tkinter
    widget = tkinter.Button(_tk(), text=str(text), command=action)
    widget.place(x=x, y=y)
    return widget

def nova_entry(x=0, y=0):
    import tkinter
    box = tkinter.Entry(_tk())
    box.place(x=x, y=y)
    return box

def nova_text_of(entry):
    return entry.get()

def nova_message(text, title="Nova"):
    import tkinter
    from tkinter import messagebox
    _tk().withdraw()
    messagebox.showinfo(str(title), str(text))
    _tk().deiconify()

def nova_show():
    """Show the window and keep it open until it is closed."""
    if _window is not None:
        _window.mainloop()

# ---------- windows: more tkinter ----------

def nova_set_text(widget, text):
    widget.config(text=str(text))

def nova_set_color(widget, color):
    widget.config(bg=color)

def nova_set_text_color(widget, color):
    widget.config(fg=color)

def nova_set_size(widget, width, height):
    widget.config(width=int(width), height=int(height))

def nova_move(widget, x, y):
    widget.place(x=x, y=y)

def nova_hide(widget):
    widget.place_forget()

def nova_show_again(widget, x=0, y=0):
    widget.place(x=x, y=y)

def nova_on_click(widget, action):
    """Run a Nova function when a button is clicked."""
    widget.config(command=action)

def nova_on_key(key, action):
    """Run a Nova function when a key is pressed, e.g. on_key("<Return>", go)."""
    _tk().bind(key, lambda event: action())

def nova_after(milliseconds, action):
    """Run a Nova function after a delay in milliseconds."""
    _tk().after(int(milliseconds), action)

def nova_close_window():
    global _window
    if _window is not None:
        _window.destroy()
        _window = None

def nova_fullscreen(on=True):
    _tk().attributes("-fullscreen", bool(on))

def nova_checkbox(text, x=0, y=0):
    import tkinter
    var = tkinter.BooleanVar(_tk())
    tkinter.Checkbutton(_tk(), text=str(text), variable=var).place(x=x, y=y)
    return var

def nova_is_checked(var):
    return var.get()

def nova_slider(low, high, x=0, y=0):
    import tkinter
    scale = tkinter.Scale(_tk(), from_=low, to=high, orient="horizontal")
    scale.place(x=x, y=y)
    return scale

def nova_slider_value(scale):
    return scale.get()

def nova_list_box(items, x=0, y=0):
    import tkinter
    box = tkinter.Listbox(_tk())
    for item in items:
        box.insert("end", str(item))
    box.place(x=x, y=y)
    return box

def nova_selected(box):
    chosen = box.curselection()
    return box.get(chosen[0]) if chosen else None

def nova_ask_yes_no(text, title="Nova"):
    from tkinter import messagebox
    return messagebox.askyesno(str(title), str(text))

def nova_ask_text(text, title="Nova"):
    from tkinter import simpledialog
    return simpledialog.askstring(str(title), str(text))

# ---------- more Python: values, lists, dictionaries ----------

def nova_type_of(value):
    return type(value).__name__

def nova_is_number(value):
    return isinstance(value, (int, float))

def nova_is_text(value):
    return isinstance(value, str)

def nova_is_list(value):
    return isinstance(value, list)

def nova_item(items, index):
    return items[index]

def nova_set_item(items, index, value):
    items[index] = value

def nova_remove(items, value):
    items.remove(value)

def nova_remove_at(items, index):
    return items.pop(index)

def nova_index_of(items, value):
    return items.index(value)

def nova_count_of(items, value):
    return items.count(value)

def nova_range_list(start, stop, step=1):
    return list(range(start, stop, step))

def nova_empty():
    return {}

def nova_dictionary(**pairs):
    return dict(pairs)

def nova_get(table, key, default=None):
    return table.get(key, default)

def nova_put(table, key, value):
    table[key] = value

def nova_keys(table):
    return list(table.keys())

def nova_values(table):
    return list(table.values())

def nova_has_key(table, key):
    return key in table

def nova_char(code):
    return chr(int(code))

def nova_code(char):
    return ord(char)

def nova_hex(number):
    return hex(int(number))

def nova_binary(number):
    return bin(int(number))

def nova_floor(value):
    return math.floor(value)

def nova_ceiling(value):
    return math.ceil(value)

def nova_modulo(a, b):
    return a % b

def nova_pi():
    return math.pi

def nova_minimum_of(items):
    return min(items)

def nova_maximum_of(items):
    return max(items)

def nova_random_pick(items):
    return random.choice(items)

def nova_shuffle(items):
    random.shuffle(items)

def nova_json_text(value):
    import json
    return json.dumps(value)

def nova_from_json(text):
    import json
    return json.loads(text)

# ---------- more Python: files, folders, system ----------

def nova_file_name(path):
    return os.path.basename(path)

def nova_folder_of(path):
    return os.path.dirname(path)

def nova_join_path(*parts):
    return os.path.join(*[str(p) for p in parts])

def nova_file_extension(path):
    return os.path.splitext(path)[1]

def nova_file_size(path):
    return os.path.getsize(path)

def nova_is_folder(path):
    return os.path.isdir(path)

def nova_is_file(path):
    return os.path.isfile(path)

def nova_current_folder():
    return os.getcwd()

def nova_change_folder(path):
    os.chdir(path)

def nova_rename(old, new):
    os.rename(old, new)

def nova_delete_folder(path):
    shutil.rmtree(path)

def nova_arguments():
    return sys.argv[1:]

def nova_environment(name, default=""):
    return os.environ.get(name, default)

def nova_exit_program(code=0):
    sys.exit(int(code))

def nova_python_version():
    return sys.version.split()[0]

def nova_timer_start():
    return time.perf_counter()

def nova_timer_seconds(start):
    return time.perf_counter() - start

def nova_format_number(value, digits=2):
    return f"{value:.{int(digits)}f}"

def nova_copy_text(text):
    _tk().clipboard_clear()
    _tk().clipboard_append(str(text))

NOVA_FUNCTIONS = {name[len("nova_"):]: obj for name, obj in list(globals().items())
                  if name.startswith("nova_") and callable(obj)}


# ---------- automatic words from Python ----------
# Every public function of the modules below becomes a Nova word.
# Words that are already taken keep their Nova meaning; the others get the
# module name in front, e.g. os_remove. Words that could hang or be dangerous
# to call by accident (help, input, exit, ...) are left out.

_PYTHON_MODULES = {
    "builtins": "",
    "math": "math",
    "os": "os",
    "os.path": "path",
    "shutil": "shutil",
    "time": "time",
    "random": "random",
    "json": "json",
    "string": "string",
    "statistics": "statistics",
    "subprocess": "subprocess",
    "platform": "platform",
    "glob": "glob",
    "calendar": "calendar",
    "textwrap": "textwrap",
    "base64": "base64",
    "hashlib": "hashlib",
    "uuid": "uuid",
    "csv": "csv",
    "zipfile": "zipfile",
    "webbrowser": "webbrowser",
    "datetime": "datetime",
    "difflib": "difflib",
    "secrets": "secrets",
    "getpass": "getpass",
    "socket": "socket",
    "urllib.request": "url",
    "urllib.parse": "urlparse",
}

_BLOCKED = {
    "help", "quit", "exit", "license", "copyright", "breakpoint", "input",
    "exec", "eval", "compile", "globals", "locals", "vars", "dir", "__import__",
    "fork", "abort", "_exit", "system",
}


def _add_python_words():
    import builtins
    import importlib
    import inspect

    added = 0
    for module_name, prefix in _PYTHON_MODULES.items():
        try:
            module = builtins if module_name == "builtins" else importlib.import_module(module_name)
        except ImportError:
            continue
        for name, value in vars(module).items():
            if name.startswith("_") or name in _BLOCKED:
                continue
            if inspect.ismodule(value) or not callable(value):
                continue
            word = name
            if word in NOVA_FUNCTIONS:
                if not prefix:
                    continue
                word = prefix + "_" + name
                if word in NOVA_FUNCTIONS:
                    continue
            NOVA_FUNCTIONS[word] = value
            added += 1
    return added


_PYTHON_WORDS_LOADED = False


def load_python_words():
    """Register the Python words once. Done only when a script actually needs them, so start-up stays fast."""
    global _PYTHON_WORDS_LOADED
    if _PYTHON_WORDS_LOADED:
        return 0
    _PYTHON_WORDS_LOADED = True
    return _add_python_words()


def resolve_word(name):
    """The function for a Nova word, loading the Python words if needed. None if unknown."""
    if name in NOVA_FUNCTIONS:
        return NOVA_FUNCTIONS[name]
    load_python_words()
    return NOVA_FUNCTIONS.get(name)


# ---------- libraries that may need installing: use "numpy" ----------
# Each entry: name the user writes -> (pip package, import name, word prefix).
LIBRARIES = {
    "numpy": ("numpy", "numpy", "np"),
    "pandas": ("pandas", "pandas", "pd"),
    "scipy": ("scipy", "scipy", "scipy"),
    "scikit-learn": ("scikit-learn", "sklearn", "sk"),
    "tensorflow": ("tensorflow", "tensorflow", "tf"),
    "keras": ("keras", "keras", "keras"),
    "pytorch": ("torch", "torch", "torch"),
    "lightgbm": ("lightgbm", "lightgbm", "lgbm"),
    "eli5": ("eli5", "eli5", "eli5"),
    "theano": ("theano", "theano", "theano"),
}

ALLOW_INSTALL = False  # set to True by nova_lang --allow-install after the user agreed


def _ask_install(pip_name):
    """Ask in the terminal before pip installs anything."""
    if ALLOW_INSTALL:
        return True
    if sys.stdin is None or not sys.stdin.isatty():
        return False
    answer = input(f'Install "{pip_name}" with pip? (y/n) ')
    return answer.strip().lower() in ("y", "yes", "j", "ja")


def _app_folder():
    """The folder of the exe, or of this file when run as a script."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def _pip_folder_candidates():
    """Preferred: a pip folder next to the exe. Fallback: a folder in the user's profile
    (Program Files needs administrator rights to write, the profile never does)."""
    candidates = [os.path.join(_app_folder(), "pip")]
    local = os.environ.get("LOCALAPPDATA")
    if local:
        candidates.append(os.path.join(local, "nova-lang", "pip"))
    return candidates


def _is_writable(folder):
    try:
        os.makedirs(folder, exist_ok=True)
        test = os.path.join(folder, ".write_test")
        with open(test, "w") as f:
            f.write("ok")
        os.remove(test)
        return True
    except OSError:
        return False


def _use_pip_folder():
    """Let Python find the packages that were installed into any pip folder."""
    for folder in _pip_folder_candidates():
        if os.path.isdir(folder) and folder not in sys.path:
            sys.path.append(folder)
    importlib.invalidate_caches()


_use_pip_folder()


def _system_python_command():
    """A Python that can run pip. Needed when running as an exe, because the exe is not Python."""
    if not getattr(sys, "frozen", False):
        return [sys.executable]
    for command in (["py", "-3"], ["python"]):
        if shutil.which(command[0]):
            return command
    return None


def _install_elevated(base, target, pip_name):
    """Install with administrator rights: Windows shows its own "allow" prompt (UAC)."""
    exe = shutil.which(base[0])
    args = base[1:] + ["-m", "pip", "install", "--target", target, pip_name]
    arg_text = " ".join('"' + a + '"' for a in args)
    script = (
        f"$p = Start-Process -FilePath '{exe}' -ArgumentList '{arg_text}' "
        "-Verb RunAs -Wait -PassThru; exit $p.ExitCode"
    )
    result = subprocess.run(["powershell.exe", "-NoProfile", "-Command", script])
    return result.returncode == 0


def _install_package(pip_name):
    """Install a package. Returns True when it worked."""
    if not getattr(sys, "frozen", False):
        result = subprocess.run([sys.executable, "-m", "pip", "install", pip_name])
        return result.returncode == 0

    base = _system_python_command()
    if base is None:
        raise RuntimeError("Python was not found on this PC. Install Python from python.org first.")

    program_files = _pip_folder_candidates()[0]
    if _is_writable(program_files):
        print(f"Installing into: {program_files}")
        result = subprocess.run(base + ["-m", "pip", "install", "--target", program_files, pip_name])
        _use_pip_folder()
        return result.returncode == 0

    # Program Files is locked: ask Windows for administrator rights (UAC)
    print("Administrator rights are needed for the nova-lang folder. Windows will ask now.")
    if _install_elevated(base, program_files, pip_name):
        _use_pip_folder()
        return True

    # Prompt refused: install into the user's own folder instead
    fallback = _pip_folder_candidates()[-1]
    print(f"No administrator rights. Installing into: {fallback}")
    result = subprocess.run(base + ["-m", "pip", "install", "--target", fallback, pip_name])
    _use_pip_folder()
    return result.returncode == 0


def _library_info(name):
    """(pip name, import name, word prefix) for a library.
    Known libraries use the table above. Any other name is treated as a pip package:
    use "requests" -> pip installs requests, import requests, words like requests_get."""
    key = str(name).strip().lower()
    if key in LIBRARIES:
        return LIBRARIES[key]
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", key):
        raise RuntimeError(f'"{name}" is not a valid package name')
    import_name = key.replace("-", "_").replace(".", "_")
    return key, import_name, import_name


def _load_library(name, consent=None):
    pip_name, import_name, prefix = _library_info(name)
    try:
        module = importlib.import_module(import_name)
    except ImportError:
        if not (consent or _ask_install)(pip_name):
            raise RuntimeError(f'"{name}" is not installed and the install was not allowed')
        if not _install_package(pip_name):
            raise RuntimeError(f'pip could not install "{pip_name}"')
        importlib.invalidate_caches()
        module = importlib.import_module(import_name)
    return module, prefix


def add_library_words(name, consent=None):
    """Load a library and register its functions and classes as Nova words.

    Words get the prefix from LIBRARIES, e.g. np_array, pd_read_csv, tf_constant.
    Returns the list of new word names.
    """
    module, prefix = _load_library(name, consent)
    added = []
    for word_name, value in vars(module).items():
        if word_name.startswith("_") or word_name in _BLOCKED:
            continue
        if inspect.ismodule(value) or not callable(value):
            continue
        word = prefix + "_" + word_name
        NOVA_FUNCTIONS[word] = value
        added.append(word)
    return added


def nova_use(name):
    """use "numpy": load a library, ask before installing it, and add its words."""
    for word in add_library_words(name):
        globals()["nova_" + word] = NOVA_FUNCTIONS[word]


NOVA_FUNCTIONS["use"] = nova_use


# ---------- AI: ask a Claude model from a script ----------
# Needs your own API key in the environment variable ANTHROPIC_API_KEY.
# Optional: NOVA_AI_MODEL (default claude-haiku-5-5).

AI_API_URL = "https://api.anthropic.com/v1/messages"


def nova_ai_ask(prompt, system=""):
    """Send a question to Claude and return the answer as text."""
    import json
    import urllib.error
    import urllib.request

    key = os.environ.get("ANTHROPIC_API_KEY", "")
    if not key:
        raise RuntimeError("ai_ask needs the environment variable ANTHROPIC_API_KEY")

    body = {
        "model": os.environ.get("NOVA_AI_MODEL", "claude-haiku-5-5"),
        "max_tokens": 1024,
        "messages": [{"role": "user", "content": str(prompt)}],
    }
    if system:
        body["system"] = str(system)

    request = urllib.request.Request(
        AI_API_URL,
        data=json.dumps(body).encode("utf-8"),
        headers={
            "content-type": "application/json",
            "x-api-key": key,
            "anthropic-version": "2023-06-01",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        raise RuntimeError(f"AI request failed: {error.code} {error.read().decode('utf-8', 'replace')}")

    return "".join(block.get("text", "") for block in data.get("content", []))


NOVA_FUNCTIONS["ai_ask"] = nova_ai_ask
globals()["nova_ai_ask"] = nova_ai_ask


# ---------- AI words: create, train, and use neural networks with PyTorch ----------
# Needs PyTorch: the first AI word installs it after you agree (use "pytorch" also works).
# Data is a list of lists of numbers, the answers are a list of whole numbers (classes 0, 1, 2 ...).

def _torch():
    module, _ = _load_library("pytorch")
    try:
        import torch.nn  # loads the neural network part explicitly
    except (ImportError, AttributeError) as error:
        raise RuntimeError(
            f"PyTorch is installed but broken ({error}). Delete the folders named 'pip' "
            f"in '{_app_folder()}' and in '{os.environ.get('LOCALAPPDATA', '')}\\nova-lang', "
            "then run the script again to install it cleanly."
        )
    return module


def nova_ai_new(inputs, hidden, outputs):
    """Create a new neural network: inputs -> hidden layer -> outputs."""
    torch = _torch()
    nn = torch.nn
    return nn.Sequential(
        nn.Linear(int(inputs), int(hidden)),
        nn.ReLU(),
        nn.Linear(int(hidden), int(outputs)),
    )


def nova_ai_train(model, data, answers, epochs=200, rate=0.05):
    """Train a network. Returns the final loss (smaller is better)."""
    torch = _torch()
    x = torch.tensor(data, dtype=torch.float32)
    y = torch.tensor(answers, dtype=torch.long)
    optimizer = torch.optim.Adam(model.parameters(), lr=float(rate))
    loss_function = torch.nn.CrossEntropyLoss()
    model.train()
    loss = None
    for _ in range(int(epochs)):
        optimizer.zero_grad()
        loss = loss_function(model(x), y)
        loss.backward()
        optimizer.step()
    return float(loss.item()) if loss is not None else 0.0


def nova_ai_predict(model, values):
    """Return the most likely answer (a whole number) for one list of values."""
    torch = _torch()
    model.eval()
    with torch.no_grad():
        scores = model(torch.tensor([values], dtype=torch.float32))
    return int(scores.argmax(dim=1).item())


def nova_ai_scores(model, values):
    """Return the chance of each answer for one list of values, e.g. [0.2, 0.8]."""
    torch = _torch()
    model.eval()
    with torch.no_grad():
        scores = model(torch.tensor([values], dtype=torch.float32))
        return [float(p) for p in torch.softmax(scores, dim=1)[0]]


def nova_ai_accuracy(model, data, answers):
    """Share of right answers on a list of examples, from 0.0 to 1.0."""
    torch = _torch()
    model.eval()
    with torch.no_grad():
        predicted = model(torch.tensor(data, dtype=torch.float32)).argmax(dim=1)
    correct = (predicted == torch.tensor(answers, dtype=torch.long)).float().mean()
    return float(correct.item())


def nova_ai_save(model, path):
    """Save a trained network to a file."""
    _torch().save(model, str(path))


def nova_ai_load(path):
    """Load a network saved with ai_save."""
    torch = _torch()
    try:
        return torch.load(str(path), weights_only=False)
    except TypeError:  # older PyTorch versions
        return torch.load(str(path))


for _word in ["ai_new", "ai_train", "ai_predict", "ai_scores", "ai_accuracy", "ai_save", "ai_load"]:
    NOVA_FUNCTIONS[_word] = globals()["nova_" + _word]
    globals()["nova_" + _word] = NOVA_FUNCTIONS[_word]


# ---------- C and C++: build, run, and load compiled libraries ----------
# Needs a compiler on the PC: g++ / gcc (MinGW), clang, or cl (Visual Studio Build Tools).
# Output files are placed next to the source file.

def _c_compiler(cpp):
    names = ["g++", "clang++", "cl"] if cpp else ["gcc", "clang", "cl"]
    for name in names:
        if shutil.which(name):
            return name
    raise RuntimeError(
        "no C/C++ compiler found. Install MinGW (g++) or Visual Studio Build Tools (cl)."
    )


def _c_build(source, cpp, output=None):
    compiler = _c_compiler(cpp)
    source = str(source)
    if output is None:
        base = os.path.splitext(source)[0]
        output = base + (".exe" if sys.platform.startswith("win") else "")
    output = str(output)
    if compiler == "cl":
        command = [compiler, "/nologo", source, f"/Fe:{output}"]
    else:
        command = [compiler, source, "-o", output]
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError("compile failed:\n" + (result.stdout + result.stderr).strip())
    return output


def nova_c_build(source):
    """Compile a C file to a program. Returns the program path."""
    return _c_build(source, cpp=False)


def nova_cpp_build(source):
    """Compile a C++ file to a program. Returns the program path."""
    return _c_build(source, cpp=True)


def _c_run(source, cpp, *arguments):
    program = _c_build(source, cpp)
    result = subprocess.run([program] + [str(a) for a in arguments], capture_output=True, text=True)
    print(result.stdout, end="")
    if result.stderr:
        print(result.stderr, end="")
    return result.returncode


def nova_c_run(source, *arguments):
    """Compile and run a C file. Returns the program's exit code."""
    return _c_run(source, False, *arguments)


def nova_cpp_run(source, *arguments):
    """Compile and run a C++ file. Returns the program's exit code."""
    return _c_run(source, True, *arguments)


def nova_c_load(path):
    """Load a compiled library (.dll, .so). Call its functions as lib.function(args)."""
    import ctypes
    return ctypes.CDLL(str(path))


for _word in ["c_build", "cpp_build", "c_run", "cpp_run", "c_load"]:
    NOVA_FUNCTIONS[_word] = globals()["nova_" + _word]
    globals()["nova_" + _word] = NOVA_FUNCTIONS[_word]


# ---------- C-style printing ----------

def nova_printf(text, *values):
    """printf("x = %d", x): Python's % formatting (%d, %s, %.2f, %x)."""
    print(str(text) % values if values else str(text))


NOVA_FUNCTIONS["printf"] = nova_printf
globals()["nova_printf"] = nova_printf
