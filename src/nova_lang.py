#!/usr/bin/env python3
"""Nova Lang: a very small, English-keyword language that becomes Python.

    python nova_lang.py main.nova            run a script
    python nova_lang.py main.nova --show     print the generated Python only

Syntax:
    x = 5                                # assignment (plain Python)
    say "hello", x                       print
    wait 0.5                             pause in seconds
    if x > 3 / else / end                condition
    while x > 0 / end                    loop
    repeat 3 / end                       fixed loop
    # comment
    open(sf[Test.py])                    file next to this script
    open(path[C:/Users/Beamo/Test.py])   file by full path
    close("notepat.exe")                 ask a program to close
    close("notepat.exe", force)          force it to close
"""
import contextlib
import hashlib
import json
import marshal
import os
import re
import secrets
import socket
import struct
import subprocess
import sys
import time
import traceback

import sys as _sys

# Make nova_runtime.py importable from wherever this file is started.
_sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nova_runtime
from nova_runtime import NOVA_FUNCTIONS, add_library_words


class NovaError(Exception):
    """A readable error in a Nova script."""


_user_names = set()  # names of functions the current script defines with func


def _rewrite(expr):
    """Apply path, sf, and force rules to a piece of code."""
    expr = re.sub(r"\bpath\[([^\]]*)\]", lambda m: 'r"' + m.group(1) + '"', expr)
    expr = re.sub(
        r"\bsf\[([^\]]*)\]",
        lambda m: 'os.path.join(SCRIPT_DIR, "' + m.group(1) + '")',
        expr,
    )
    expr = re.sub(r",\s*force\b", ", force=True", expr)
    expr = re.sub(r"\btrue\b", "True", expr)
    expr = re.sub(r"\bfalse\b", "False", expr)
    expr = re.sub(r"\bnothing\b", "None", expr)
    return _word_call_pattern().sub(_rename_call, expr)


_pattern_cache = {}


def _word_call_pattern():
    """One regex that matches any Nova word followed by '('. Built once per set of words."""
    names = tuple(sorted((n for n in NOVA_FUNCTIONS if n not in _user_names), key=len, reverse=True))
    if names not in _pattern_cache:
        alternatives = "|".join(re.escape(n) for n in names)
        _pattern_cache.clear()
        _pattern_cache[names] = re.compile(r"(?<![\w.])(" + alternatives + r")\(") if names else re.compile(r"(?!x)x")
    return _pattern_cache[names]


def _rename_call(match):
    return "nova_" + match.group(1) + "("


def _line_to_python(line):
    """Translate one ordinary (non-block) line.

    A built-in word followed by a space, like  say "hi"  or  window "Titel", 400, 300,
    gets its brackets added. Assignments such as  text = "a"  are left alone.
    """
    # "name args" is a call only if the rest is not an operator: "count += 1" is an assignment
    m = re.match(r"([A-Za-z_]\w*)\s+(?![=+\-*/%<>!&|^.,:)\]]|(?:in|and|or|if|else)\b)(.*)$", line)
    if m and m.group(1) in NOVA_FUNCTIONS:
        line = m.group(1) + "(" + m.group(2) + ")"
    return _rewrite(line)


HEADER_LINES = 3


TYPE_DECL = re.compile(r"^(int|float|double|string|bool)\s+([A-Za-z_]\w*)\s*=\s*(.+)$")
TYPE_CAST = {"int": "int", "float": "float", "double": "float", "string": "str", "bool": "bool"}
POST_INC = re.compile(r"^([A-Za-z_]\w*)\s*(\+\+|--)$")
PRE_INC = re.compile(r"^(\+\+|--)\s*([A-Za-z_]\w*)$")


def _statement(line):
    """One ordinary line: C-style declarations and ++/-- are changed, the rest goes to _line_to_python."""
    m = TYPE_DECL.match(line)
    if m:
        return f"{m.group(2)} = {TYPE_CAST[m.group(1)]}({_rewrite(m.group(3))})"
    m = POST_INC.match(line)
    if m:
        return f"{m.group(1)} {'+=' if m.group(2) == '++' else '-='} 1"
    m = PRE_INC.match(line)
    if m:
        return f"{m.group(2)} {'+=' if m.group(1) == '++' else '-='} 1"
    return _line_to_python(line)


def translate_with_map(source, script_dir=".", consent=None, standalone=False):
    """Turn Nova source into Python source.

    Returns (python_code, line_map). line_map[python_line] = nova_line,
    so errors can be shown with the line number in the .nova file.
    """
    nova_runtime.load_python_words()
    _user_names.clear()
    _user_names.update(re.findall(r"^\s*func\s+(\w+)", source, re.M))
    # Load libraries before translating, so their words can be used in the script.
    for lib in re.findall(r'^\s*use\s+"([^"]+)"', source, re.M):
        add_library_words(lib, consent)
    assigned_names = set(re.findall(r"^\s*([A-Za-z_]\w*)\s*=(?!=)", source, re.M))

    out, origin = [], []  # python lines, and the .nova line each one came from
    blocks = []           # open blocks, innermost last
    depth = 0

    def emit(text, number):
        out.append(text)
        origin.append(number)

    def body_is_empty(block):
        return all((not l.strip()) or l.strip().startswith("#") for l in out[block["body"]:])

    def close_body(block, number):
        # Python needs at least one statement in every body
        if body_is_empty(block):
            emit("    " * (block["base"] + 1) + "pass", number)

    def open_block(kind, base, number):
        blocks.append({"kind": kind, "base": base, "body": len(out), "handled": False})

    for number, raw in enumerate(source.splitlines(), start=1):
        line = raw.strip()
        if line.endswith(";"):
            line = line[:-1].rstrip()          # C-style semicolon is optional
        if line.startswith("//"):
            line = "#" + line[2:]              # C-style comment
        pad = "    " * depth

        if not line:
            emit("", number)
        elif line.startswith("#"):
            emit(pad + line, number)
        elif line == "noConsole":
            emit(pad + "# noConsole: output goes to a log file, no console window", number)

        elif line == "end":
            if not blocks:
                raise NovaError(f"line {number}: 'end' without a block")
            block = blocks.pop()
            if block["kind"] == "do":
                raise NovaError(f"line {number}: a 'do' block closes with 'loop until' or 'loop while'")
            if block["kind"] == "try" and not block["handled"]:
                emit("    " * block["base"] + "except Exception:", number)
                emit("    " * (block["base"] + 1) + "pass", number)
            elif block["kind"] == "switch":
                if block.get("cases"):
                    close_body(block, number)
            else:
                close_body(block, number)
            depth = block["base"]

        elif line == "else" and blocks and blocks[-1]["kind"] == "if":
            block = blocks[-1]
            close_body(block, number)
            emit("    " * block["base"] + "else:", number)
            block["body"] = len(out)
            depth = block["base"] + 1
        elif line == "else":
            raise NovaError(f"line {number}: 'else' without an 'if'")

        elif re.match(r"switch\s+(?!=)", line):
            base = depth
            blocks.append({"kind": "switch", "base": base, "body": len(out), "handled": False,
                           "var": _rewrite(line.split(None, 1)[1]), "first": True, "cases": False})

        elif re.match(r"case\s+(?!=)", line) and blocks and blocks[-1]["kind"] == "switch":
            block = blocks[-1]
            if block["cases"]:
                close_body(block, number)
            keyword = "if" if block["first"] else "elif"
            block["first"] = False
            block["cases"] = True
            value = _rewrite(line.split(None, 1)[1])
            emit("    " * block["base"] + f"{keyword} {block['var']} == {value}:", number)
            block["body"] = len(out)
            depth = block["base"] + 1

        elif line == "default" and blocks and blocks[-1]["kind"] == "switch":
            block = blocks[-1]
            if block["cases"]:
                close_body(block, number)
            emit("    " * block["base"] + ("else:" if not block["first"] else "if True:"), number)
            block["first"] = False
            block["cases"] = True
            block["body"] = len(out)
            depth = block["base"] + 1

        elif line == "try":
            emit(pad + "try:", number)
            open_block("try", depth, number)
            depth += 1

        elif re.match(r"catch(\s|$)", line) and blocks and blocks[-1]["kind"] == "try":
            block = blocks[-1]
            close_body(block, number)
            rest = line[len("catch"):].strip()
            emit("    " * block["base"] + (f"except {rest}:" if rest else "except Exception:"), number)
            block["handled"] = True
            block["body"] = len(out)
            depth = block["base"] + 1

        elif line == "finally" and blocks and blocks[-1]["kind"] == "try":
            block = blocks[-1]
            close_body(block, number)
            emit("    " * block["base"] + "finally:", number)
            block["handled"] = True
            block["body"] = len(out)
            depth = block["base"] + 1

        elif line == "do":
            emit(pad + "while True:", number)
            open_block("do", depth, number)
            depth += 1

        elif re.match(r"loop\s+(until|while)\s+", line):
            if not blocks or blocks[-1]["kind"] != "do":
                raise NovaError(f"line {number}: 'loop until' without a 'do'")
            block = blocks.pop()
            keyword, condition = line.split(None, 2)[1], line.split(None, 2)[2]
            test = _rewrite(condition)
            body_pad = "    " * (block["base"] + 1)
            emit(body_pad + (f"if {test}: break" if keyword == "until" else f"if not ({test}): break"), number)
            depth = block["base"]

        elif re.match(r"(if|while)\s+", line):
            keyword, condition = line.split(None, 1)
            emit(pad + f"{keyword} {_rewrite(condition)}:", number)
            open_block(keyword, depth, number)
            depth += 1

        elif re.match(r"use\s+", line):
            if standalone:
                name = re.search(r'"([^"]+)"', line).group(1)
                emit(pad + f'nova_use("{name}")', number)
            else:
                emit("", number)  # already loaded above

        elif re.match(r"func\s+(?!=)", line):
            header = line.split(None, 1)[1]
            emit(pad + "def " + header + ":", number)
            open_block("func", depth, number)
            depth += 1
            # Variables that the script assigns are shared with functions,
            # so each function may change them (parameters are excluded).
            params = set(re.findall(r"\w+", header.split("(", 1)[1])) if "(" in header else set()
            shared = sorted(assigned_names - params)
            if shared:
                emit("    " * depth + "global " + ", ".join(shared), number)
                blocks[-1]["body"] = len(out)

        elif re.match(r"class\s+(?!=)", line):
            emit(pad + "class " + line.split(None, 1)[1] + ":", number)
            open_block("class", depth, number)
            depth += 1

        elif re.match(r"each\s+(?!=)", line):
            emit(pad + "for " + _rewrite(line.split(None, 1)[1]) + ":", number)
            open_block("each", depth, number)
            depth += 1

        elif re.match(r"repeat\s+(?!=)", line):
            emit(pad + f"for _ in range({_rewrite(line.split(None, 1)[1])}):", number)
            open_block("repeat", depth, number)
            depth += 1

        else:
            emit(pad + _statement(line), number)

    if blocks:
        raise NovaError("missing 'end' at the end of the file")

    # The built-in functions are passed in when the script runs (see main),
    # so the script never depends on which folder it is started from.
    header = [
        "import os",
        f"SCRIPT_DIR = {script_dir!r}",
        "",
    ]
    code = "\n".join(header + out) + "\n"
    line_map = {HEADER_LINES + i + 1: nova_line for i, nova_line in enumerate(origin)}
    return code, line_map


def translate(source, script_dir="."):
    """Turn Nova source text into Python source text."""
    return translate_with_map(source, script_dir)[0]


USE_LINE = re.compile(r'^\s*use\s+"([^"]+)"', re.M)
NO_CONSOLE_LINE = re.compile(r"^\s*noConsole\s*$", re.M)
_OWN_CONSOLE = False  # True when this run opened a console window itself


def _ensure_output():
    """A windowed exe has no console. Use the pipe if one was given (the editor does this),
    otherwise open a console window, so normal scripts can print."""
    global _OWN_CONSOLE
    if sys.stdout is not None:
        return
    try:
        os.fstat(1)
        sys.stdout = os.fdopen(1, "w", encoding="utf-8", buffering=1, closefd=False)
        sys.stderr = os.fdopen(2, "w", encoding="utf-8", buffering=1, closefd=False)
        return
    except OSError:
        pass
    if os.name == "nt":
        import ctypes
        if ctypes.windll.kernel32.AllocConsole():
            sys.stdout = open("CONOUT$", "w", encoding="utf-8", buffering=1)
            sys.stderr = sys.stdout
            sys.stdin = open("CONIN$", "r", encoding="utf-8")
            _OWN_CONSOLE = True


def _open_log(script_path):
    """The log file for a noConsole script: next to the script, or in the user folder if that is read-only."""
    name = os.path.splitext(os.path.basename(script_path))[0] + ".log"
    base = os.environ.get("LOCALAPPDATA") or os.path.join(os.path.expanduser("~"), ".cache")
    candidates = [os.path.join(os.path.dirname(script_path), name),
                  os.path.join(base, "nova-lang", "logs", name)]
    for candidate in candidates:
        try:
            os.makedirs(os.path.dirname(candidate), exist_ok=True)
            return candidate, open(candidate, "w", encoding="utf-8", buffering=1)
        except OSError:
            continue
    return None, open(os.devnull, "w", encoding="utf-8")


def _show_error_box(script_name, log_path):
    """On Windows, show the end of the log in a message box (used for noConsole scripts)."""
    if os.name != "nt" or not log_path:
        return
    try:
        with open(log_path, encoding="utf-8", errors="replace") as f:
            tail = f.read()[-1200:]
        import ctypes
        text = f"The Nova script {script_name} stopped with an error.\n\n{tail}\n\nFull log: {log_path}"
        ctypes.windll.user32.MessageBoxW(0, text, "Nova", 0x10)
    except Exception:
        pass


def _translator_fingerprint():
    """Changes when this translator changes (a new .py file, or a rebuilt exe)."""
    try:
        with open(__file__, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()
    except OSError:
        exe = sys.executable
        return f"exe-{os.path.getsize(exe)}-{os.path.getmtime(exe)}"


def _cache_file(script_path, key):
    """Cache file for one script. Kept in the user's own folder, which is always writable."""
    base = os.environ.get("LOCALAPPDATA") or os.path.join(os.path.expanduser("~"), ".cache")
    name = hashlib.sha1(script_path.encode("utf-8")).hexdigest() + ".bin"
    return os.path.join(base, "nova-lang", "cache", name)


def _cache_key(source, script_path):
    digest = hashlib.sha256()
    for part in (_translator_fingerprint(), sys.version, script_path, source):
        digest.update(part.encode("utf-8") if isinstance(part, str) else part)
    return digest.hexdigest()


def _load_cache(cache_file, key):
    """Return (code_object, line_map, words) if the cache matches, otherwise None."""
    try:
        with open(cache_file, "rb") as f:
            stored_key, line_map, code, words = marshal.load(f)
        if stored_key == key:
            return code, line_map, words
    except (OSError, EOFError, ValueError, TypeError):
        pass
    return None


def _save_cache(cache_file, key, line_map, code, words):
    """Write the cache. If it fails, the script still runs; only the speed-up is lost."""
    try:
        os.makedirs(os.path.dirname(cache_file), exist_ok=True)
        temporary = cache_file + ".tmp"
        with open(temporary, "wb") as f:
            marshal.dump((key, line_map, code, words), f)
        os.replace(temporary, cache_file)
    except (OSError, ValueError):
        pass


def _words_used(code):
    """The Nova words a translated script calls, e.g. {'say', 'getcwd'}."""
    return sorted(set(re.findall(r"\bnova_(\w+)", code)))


def _bind_words(words, namespace):
    """Give the script every Nova word it uses. Python words load only when needed."""
    for word in words:
        value = nova_runtime.resolve_word(word)
        if value is not None:
            namespace["nova_" + word] = value


SERVER_IDLE_SECONDS = 15 * 60   # the background process stops after this long without scripts
WAIT_FOR_SERVER_SECONDS = 30   # first start may need time (onefile unpacking)

# Scripts that need a window or typed input cannot run in the background process
# (it has no terminal and the window must run on the main thread). They run directly.
NEEDS_OWN_PROCESS = re.compile(
    r"\b(ask|getpass|window|message|ask_text|ask_yes_no|show)\s*\(|^\s*(show|window)\b", re.M)


def run_file(path, flags):
    """Translate (or load from cache) and run one .nova file. Returns an exit code."""
    with open(path, encoding="utf-8") as f:
        source = f.read()
    if flags.get("allow_install"):
        nova_runtime.ALLOW_INSTALL = True
    show_only = flags.get("show", False)
    no_cache = flags.get("no_cache", False) or show_only

    try:
        for lib in USE_LINE.findall(source):
            add_library_words(lib)
    except Exception as error:
        print(f"Nova error in {os.path.basename(path)}: {error}")
        return 1

    key = _cache_key(source, path)
    cache_file = _cache_file(path, key)
    cached = None if no_cache else _load_cache(cache_file, key)
    if cached is not None:
        code_object, line_map, words = cached
        code = None
    else:
        try:
            code, line_map = translate_with_map(source, os.path.dirname(path))
        except Exception as error:  # NovaError and library problems
            print(f"Nova error in {os.path.basename(path)}: {error}")
            return 1
        words = _words_used(code)
        try:
            code_object = compile(code, path, "exec")
        except SyntaxError as error:
            line = line_map.get(error.lineno)
            print(f"Nova error in {os.path.basename(path)}, line {line or '?'}: {error.msg}")
            return 1
        if not no_cache:
            _save_cache(cache_file, key, line_map, code_object, words)

    if show_only:
        print(code if code is not None else "(from cache: run once without --show to see the code)")
        return 0

    namespace = {"__name__": "__nova__", "__file__": path}
    _bind_words(words, namespace)
    try:
        exec(code_object, namespace)
    except SystemExit as stop:
        return int(stop.code or 0)
    except Exception as error:  # report problems in the Nova file's own terms
        return report_runtime_error(error, path, line_map)
    return 0


# ---------- background process ----------
# The background process is this same program started with --serve. It listens on
# 127.0.0.1 with a secret token. Output is sent back in frames: b"O" + length + text,
# and at the end b"E" + length + exit code.

_FINGERPRINT = None


def _server_file():
    """One info file per program version, so an old background process is never reused."""
    global _FINGERPRINT
    if _FINGERPRINT is None:
        _FINGERPRINT = _translator_fingerprint()
    base = os.environ.get("LOCALAPPDATA") or os.path.join(os.path.expanduser("~"), ".cache")
    return os.path.join(base, "nova-lang", f"server-{hashlib.sha1(_FINGERPRINT.encode()).hexdigest()[:12]}.json")


def _recv_exact(sock, count):
    data = b""
    while len(data) < count:
        chunk = sock.recv(count - len(data))
        if not chunk:
            raise ConnectionError("connection closed")
        data += chunk
    return data


def _send_frame(sock, kind, payload):
    sock.sendall(kind + struct.pack(">I", len(payload)) + payload)


class _FrameWriter:
    """Looks like a text file to the script; sends everything it writes to the client."""

    def __init__(self, sock):
        self.sock = sock

    def write(self, text):
        if text:
            _send_frame(self.sock, b"O", text.encode("utf-8", "replace"))
        return len(text)

    def flush(self):
        pass


def _handle_request(conn, token, state):
    line = b""
    while not line.endswith(b"\n"):
        char = conn.recv(1)
        if not char:
            return
        line += char
    request = json.loads(line.decode("utf-8"))
    if request.get("token") != token:
        return
    if request.get("ping"):
        conn.sendall(b"PONG\n")
        return

    state["last"] = time.time()
    previous_folder = os.getcwd()
    code = 1
    try:
        folder = request.get("cwd") or previous_folder
        if os.path.isdir(folder):
            os.chdir(folder)
        writer = _FrameWriter(conn)
        with contextlib.redirect_stdout(writer), contextlib.redirect_stderr(writer):
            code = run_file(request["path"], request.get("flags", {}))
    except Exception as error:
        try:
            _send_frame(conn, b"O", f"Nova background error: {error}\n".encode("utf-8"))
        except OSError:
            pass
        code = 1
    finally:
        nova_runtime.ALLOW_INSTALL = False
        os.chdir(previous_folder)
    _send_frame(conn, b"E", struct.pack(">i", code))


def serve():
    """Run the background process until it is idle for a while."""
    token = secrets.token_hex(16)
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind(("127.0.0.1", 0))
    server.listen(8)
    server.settimeout(5)
    info_file = _server_file()
    os.makedirs(os.path.dirname(info_file), exist_ok=True)
    with open(info_file, "w", encoding="utf-8") as f:
        json.dump({"port": server.getsockname()[1], "token": token, "pid": os.getpid()}, f)
    state = {"last": time.time()}
    try:
        while time.time() - state["last"] < SERVER_IDLE_SECONDS:
            try:
                conn, _ = server.accept()
            except socket.timeout:
                continue
            with conn:
                try:
                    _handle_request(conn, token, state)
                except (OSError, ValueError):
                    pass
    finally:
        server.close()
        info = _server_info()
        if info and info.get("pid") == os.getpid():
            try:
                os.remove(info_file)
            except OSError:
                pass
    return 0


def _server_info():
    try:
        with open(_server_file(), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _server_alive(info):
    try:
        with socket.create_connection(("127.0.0.1", info["port"]), timeout=2) as sock:
            sock.sendall((json.dumps({"token": info["token"], "ping": True}) + "\n").encode("utf-8"))
            return _recv_exact(sock, 5) == b"PONG\n"
    except (OSError, KeyError, ValueError, ConnectionError):
        return False


def _start_server():
    """Start the background process without a window. Returns its info, or None."""
    if getattr(sys, "frozen", False):
        command = [sys.executable, "--serve"]
    else:
        command = [sys.executable, os.path.abspath(__file__), "--serve"]
    creation = 0x00000008 | 0x00000200 | 0x08000000 if os.name == "nt" else 0  # detached, no window
    subprocess.Popen(
        command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        creationflags=creation, start_new_session=(os.name != "nt"),
    )
    deadline = time.time() + WAIT_FOR_SERVER_SECONDS
    while time.time() < deadline:
        info = _server_info()
        if info and _server_alive(info):
            return info
        time.sleep(0.2)
    return None


def run_via_server(path, flags):
    """Run through the background process. Returns the exit code, or None if it is not possible."""
    info = _server_info()
    if not (info and _server_alive(info)):
        info = _start_server()
        if info is None:
            return None
    started = False
    try:
        with socket.create_connection(("127.0.0.1", info["port"]), timeout=10) as sock:
            sock.settimeout(None)
            request = {"token": info["token"], "path": path, "flags": flags,
                       "cwd": os.path.dirname(path)}
            sock.sendall((json.dumps(request) + "\n").encode("utf-8"))
            while True:
                kind = _recv_exact(sock, 1)
                length = struct.unpack(">I", _recv_exact(sock, 4))[0]
                payload = _recv_exact(sock, length)
                started = True
                if kind == b"O":
                    sys.stdout.write(payload.decode("utf-8", "replace"))
                    sys.stdout.flush()
                elif kind == b"E":
                    return struct.unpack(">i", payload)[0]
    except (OSError, ConnectionError, struct.error, KeyError, ValueError) as error:
        if not started:
            return None  # nothing ran yet: the caller may run it directly
        print(f"Nova: the background process stopped during the run ({error})")
        return 1


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 1
    if argv[1] == "--serve":
        return serve()

    path = os.path.abspath(argv[1])
    if not os.path.isfile(path):
        print(f"Nova error: file not found: {path}")
        print("Check the file name and the folder. The .nova file must exist there.")
        return 1

    flags = {
        "allow_install": "--allow-install" in argv,
        "show": "--show" in argv,
        "no_cache": "--no-cache" in argv,
    }
    if flags["show"] or "--local" in argv:
        return run_file(path, flags)

    with open(path, encoding="utf-8") as f:
        source = f.read()

    log_path, log = None, None
    if NO_CONSOLE_LINE.search(source):
        log_path, log = _open_log(path)
        sys.stdout = sys.stderr = log
    else:
        _ensure_output()

    code = None
    if not NEEDS_OWN_PROCESS.search(source):
        code = run_via_server(path, flags)
    if code is None:
        code = run_file(path, flags)

    if log is not None:
        log.close()
        if code != 0:
            _show_error_box(os.path.basename(path), log_path)
    return code


def report_runtime_error(error, path, line_map):
    """Print a runtime error with the line number from the .nova file."""
    line = None
    for frame in reversed(traceback.extract_tb(error.__traceback__)):
        if os.path.abspath(frame.filename) == path:
            line = line_map.get(frame.lineno)
            break
    where = f"line {line}" if line else "unknown line"
    print(f"Nova error in {os.path.basename(path)}, {where}: {type(error).__name__}: {error}")
    return 1


if __name__ == "__main__":
    code = main(sys.argv)
    # A console window opened just for this run stays open until Enter is pressed.
    if _OWN_CONSOLE:
        try:
            input("\nPress Enter to close...")
        except (EOFError, OSError):
            pass
    sys.exit(code)
