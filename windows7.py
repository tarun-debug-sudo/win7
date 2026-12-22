import ast
import operator
import random
import os
import json
import tkinter as tk
from tkinter import messagebox, filedialog, scrolledtext
from time import strftime
from urllib.request import urlopen, Request
from urllib.error import URLError, HTTPError
from html.parser import HTMLParser
from html import unescape

# ---------- Windows 7 Aero theme ----------
DESKTOP = "#0a4d6e"             # Win7 default wallpaper base blue
GRAY = "#F0F0F0"                # Aero window / control background
TITLE_GLASS = "#6BA1C8"         # Aero glass title bar blue
TITLE_DEEP = "#1F5C8B"          # deeper glass edge
TASKBAR_BG = "#101418"          # translucent black Win7 taskbar
TEXT = "#1A1A1A"
FONT = ("Segoe UI", 10)

THEMES = {
    "Aero Blue": {"desktop": "#0a4d6e", "title_glass": "#6BA1C8", "title_deep": "#1F5C8B", "taskbar": "#101418"},
    "Dark": {"desktop": "#1B1B1B", "title_glass": "#3C3C3C", "title_deep": "#1E1E1E", "taskbar": "#000000"},
}

# Simulated hard drive (real folder next to the script)
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()

# ---------- Multi-user accounts: each user gets a saved desktop ----------
# Accounts are stored in users.json next to the script as:
# { "username": {"password": "...", "installed": ["snake", ...], "drive": "Win7_Drive_<username>"} }
USERS_FILE = os.path.join(SCRIPT_DIR, "users.json")

# Master password: logs in to any account without its password
MASTER_PASSWORD = "win"


def load_users():
    try:
        with open(USERS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_users(users):
    try:
        with open(USERS_FILE, "w", encoding="utf-8") as f:
            json.dump(users, f, indent=2)
    except Exception as e:
        print("Could not save users:", e)


def user_drive(username):
    """Each account has its own simulated hard drive folder."""
    return os.path.join(SCRIPT_DIR, "Win7_Drive_" + username)


# These stay as globals updated at login time; the default is used as a fallback.
SIM_DRIVE = user_drive("default")
os.makedirs(SIM_DRIVE, exist_ok=True)

# ---------- Real wallpaper (downloaded on first run) ----------
WALLPAPER_URL = "https://wallpaperaccess.com/full/7021.jpg"   # Windows 7 style wallpaper
wallpaper_path = os.path.join(SCRIPT_DIR, "win7_wallpaper.png")

if not os.path.exists(wallpaper_path):
    try:
        req = Request(WALLPAPER_URL, headers={"User-Agent": "Mozilla/5.0"})
        with urlopen(req, timeout=15) as resp, open(wallpaper_path, "wb") as f:
            f.write(resp.read())
        print("Wallpaper downloaded.")
    except Exception as e:
        print("Wallpaper download failed:", e)

# ---------- HTML text extractor for the browser ----------
class TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.result = []
        self.ignore = False

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript"):
            self.ignore = True
        if tag in ("br", "p", "div", "h1", "h2", "h3", "li", "tr"):
            self.result.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript"):
            self.ignore = False
        if tag in ("p", "div", "h1", "h2", "h3", "li"):
            self.result.append("\n")

    def handle_data(self, data):
        if not self.ignore:
            text = data.strip()
            if text:
                self.result.append(text + " ")

    def get_text(self):
        return unescape("".join(self.result)).strip()


def make_window(parent, title, size="500x350"):
    """Windows 7 Aero-style window: glass title bar with glow, thin light border."""
    win = tk.Toplevel(parent)
    win.title(title)
    win.geometry(size)
    win.configure(bg=GRAY)

    outer = tk.Frame(win, bg=TITLE_DEEP, bd=0)
    outer.pack(fill="both", expand=True, padx=1, pady=1)

    # Glass frame around the client area (the Aero border effect)
    inner = tk.Frame(outer, bg=TITLE_GLASS)
    inner.pack(fill="both", expand=True, padx=2, pady=2)

    # Title bar with soft gradient look (two-tone glass strip)
    title_bar = tk.Frame(inner, bg=TITLE_GLASS, height=30)
    title_bar.pack(fill="x", padx=1, pady=(1, 0))
    title_bar.pack_propagate(False)

    tk.Label(
        title_bar, text=title, bg=TITLE_GLASS, fg="white",
        font=("Segoe UI", 10, "bold")
    ).pack(side="left", padx=8)

    # Win7 caption buttons: minimize, maximize/restore, close
    def minimize():
        win.iconify()

    def maximize():
        win.state("zoomed") if win.state() != "zoomed" else win.state("normal")

    btn_holder = tk.Frame(title_bar, bg=TITLE_GLASS)
    btn_holder.pack(side="right", padx=4, pady=4)

    tk.Button(btn_holder, text="—", command=minimize,
              bg=TITLE_GLASS, fg="white", font=("Segoe UI", 8, "bold"),
              width=3, relief="flat", bd=0,
              activebackground="#8FC1E3", activeforeground="white").pack(side="left")
    tk.Button(btn_holder, text="❐", command=maximize,
              bg=TITLE_GLASS, fg="white", font=("Segoe UI", 8, "bold"),
              width=3, relief="flat", bd=0,
              activebackground="#8FC1E3", activeforeground="white").pack(side="left")
    tk.Button(btn_holder, text="✕", command=win.destroy,
              bg="#D9534F", fg="white", font=("Segoe UI", 8, "bold"),
              width=3, relief="flat", bd=0,
              activebackground="#C9302C", activeforeground="white").pack(side="left")

    # Client area
    client = tk.Frame(inner, bg=GRAY)
    client.pack(fill="both", expand=True, padx=1, pady=(1, 2))

    return win, client


def classic_button(parent, text, command, **kwargs):
    """Win7-style button: light Aero gray with subtle border."""
    return tk.Button(
        parent, text=text, command=command,
        bg=GRAY, fg=TEXT, font=FONT, relief="flat", bd=1,
        highlightbackground="#B8C4CE", highlightthickness=1,
        activebackground="#DCEBFA", activeforeground=TEXT,
        **kwargs
    )


def start_desktop(root, username="default"):
    """Build the full Windows 7 desktop after successful login.

    Each username gets its own simulated drive and its own saved app list,
    so the desktop is restored exactly as the user left it.
    """
    global SIM_DRIVE, DESKTOP, TITLE_GLASS, TITLE_DEEP, TASKBAR_BG
    SIM_DRIVE = user_drive(username)
    os.makedirs(SIM_DRIVE, exist_ok=True)

    users = load_users()
    if username not in users:
        users[username] = {"password": "", "installed": [], "theme": "Aero Blue",
                           "wallpaper": True, "drive": os.path.basename(SIM_DRIVE)}
        save_users(users)
    installed_extra = set(users[username].get("installed", []))

    theme = THEMES.get(users[username].get("theme", "Aero Blue"), THEMES["Aero Blue"])
    DESKTOP = theme["desktop"]
    TITLE_GLASS = theme["title_glass"]
    TITLE_DEEP = theme["title_deep"]
    TASKBAR_BG = theme["taskbar"]
    show_wallpaper = users[username].get("wallpaper", True)

    def persist_desktop():
        """Save this user's desktop state (installed apps) to disk."""
        users = load_users()
        if username in users:
            users[username]["installed"] = sorted(installed_extra)
            save_users(users)
        else:
            users[username] = {"password": "", "installed": sorted(installed_extra),
                               "drive": os.path.basename(SIM_DRIVE)}
            save_users(users)

    root.title("Windows 7")
    root.configure(bg=DESKTOP)
    root.attributes("-fullscreen", True)

    def toggle_fullscreen(event=None):
        root.attributes("-fullscreen", not root.attributes("-fullscreen"))

    root.bind("<Escape>", toggle_fullscreen)

    # --- Desktop canvas: wallpaper + icons drawn as text (no tiles) ---
    desktop = tk.Canvas(root, bg=DESKTOP, bd=0, highlightthickness=0)
    desktop.pack(fill="both", expand=True)

    wallpaper_photo = [None]
    wallpaper_item = [None]

    def set_wallpaper(event=None):
        if not show_wallpaper:
            return
        try:
            from PIL import Image, ImageTk   # import here so the error is visible
        except ImportError:
            print("Pillow is not installed - run:  pip install pillow")
            return
        try:
            if not os.path.isfile(wallpaper_path):
                print("Wallpaper file not found:", wallpaper_path)
                return
            # Wait until the canvas has a real size before scaling
            w = desktop.winfo_width()
            h = desktop.winfo_height()
            if w < 50 or h < 50:
                root.after(300, set_wallpaper)
                return
            img = Image.open(wallpaper_path).convert("RGB")
            img = img.resize((w, h), Image.LANCZOS)
            wallpaper_photo[0] = ImageTk.PhotoImage(img)
            if wallpaper_item[0] is None:
                wallpaper_item[0] = desktop.create_image(0, 0, anchor="nw", image=wallpaper_photo[0])
                desktop.tag_lower(wallpaper_item[0])
            else:
                desktop.itemconfig(wallpaper_item[0], image=wallpaper_photo[0])
            refresh_desktop_icons()   # redraw icons above the new wallpaper
        except Exception as e:
            print("Wallpaper load failed:", e)

    start_menu = None
    icon_items = []

    # ------------------------------------------------------------------
    # Built-in applications
    # ------------------------------------------------------------------
    def open_notepad(filepath=None):
        win, outer = make_window(root, "Notepad", "650x450")

        menubar = tk.Menu(win)
        win.config(menu=menubar)
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="File", menu=file_menu)

        text = tk.Text(
            outer, wrap="word", font=("Consolas", 11),
            relief="flat", bd=1, undo=True,
            bg="white", fg=TEXT
        )
        text.pack(fill="both", expand=True, padx=6, pady=6)

        current_file = [filepath]
        if filepath and os.path.isfile(filepath):
            try:
                with open(filepath, "r", encoding="utf-8", errors="replace") as f:
                    content = f.read()
                    text.insert("1.0", content)
                win.title(f"Notepad - {os.path.basename(filepath)}")
            except Exception as e:
                messagebox.showerror("Error", f"Could not open file:\n{e}")

        def do_new():
            if messagebox.askyesno("Notepad", "Clear the current document?"):
                text.delete("1.0", "end")
                current_file[0] = None
                win.title("Notepad")

        def do_open():
            path = filedialog.askopenfilename(
                initialdir=SIM_DRIVE,
                title="Open",
                filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
            )
            if path:
                try:
                    with open(path, "r", encoding="utf-8", errors="replace") as f:
                        text.delete("1.0", "end")
                        text.insert("1.0", f.read())
                    current_file[0] = path
                    win.title(f"Notepad - {os.path.basename(path)}")
                except Exception as e:
                    messagebox.showerror("Error", str(e))

        def do_save():
            if current_file[0]:
                try:
                    with open(current_file[0], "w", encoding="utf-8") as f:
                        f.write(text.get("1.0", "end-1c"))
                    messagebox.showinfo("Notepad", "File saved.")
                except Exception as e:
                    messagebox.showerror("Error", str(e))
            else:
                do_save_as()

        def do_save_as():
            path = filedialog.asksaveasfilename(
                initialdir=SIM_DRIVE,
                defaultextension=".txt",
                filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
            )
            if path:
                current_file[0] = path
                try:
                    with open(path, "w", encoding="utf-8") as f:
                        f.write(text.get("1.0", "end-1c"))
                    win.title(f"Notepad - {os.path.basename(path)}")
                    messagebox.showinfo("Notepad", "File saved.")
                except Exception as e:
                    messagebox.showerror("Error", str(e))

        file_menu.add_command(label="New", command=do_new)
        file_menu.add_command(label="Open...", command=do_open)
        file_menu.add_command(label="Save", command=do_save)
        file_menu.add_command(label="Save As...", command=do_save_as)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=win.destroy)

    def safe_calculate(expression):
        operations = {
            ast.Add: operator.add, ast.Sub: operator.sub,
            ast.Mult: operator.mul, ast.Div: operator.truediv,
            ast.USub: operator.neg, ast.UAdd: operator.pos,
        }

        def evaluate(node):
            if isinstance(node, ast.Expression):
                return evaluate(node.body)
            if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
                return node.value
            if isinstance(node, ast.BinOp) and type(node.op) in operations:
                return operations[type(node.op)](evaluate(node.left), evaluate(node.right))
            if isinstance(node, ast.UnaryOp) and type(node.op) in operations:
                return operations[type(node.op)](evaluate(node.operand))
            raise ValueError("Invalid expression")

        return evaluate(ast.parse(expression, mode="eval"))

    def open_calculator():
        win, outer = make_window(root, "Calculator", "280x340")
        display = tk.Entry(outer, justify="right", font=("Segoe UI", 18),
                           bd=1, relief="flat", bg="white")
        display.pack(fill="x", padx=8, pady=8)

        def press(value):
            if value == "C":
                display.delete(0, "end")
            elif value == "=":
                try:
                    answer = safe_calculate(display.get())
                    display.delete(0, "end")
                    display.insert(0, str(answer))
                except Exception:
                    display.delete(0, "end")
                    display.insert(0, "Error")
            else:
                display.insert("end", value)

        for row in [
            ("7", "8", "9", "/"),
            ("4", "5", "6", "*"),
            ("1", "2", "3", "-"),
            ("0", ".", "=", "+"),
            ("C",),
        ]:
            row_frame = tk.Frame(outer, bg=GRAY)
            row_frame.pack(fill="both", expand=True, padx=5)
            for value in row:
                classic_button(row_frame, value, lambda v=value: press(v)).pack(
                    side="left", fill="both", expand=True, padx=2, pady=2
                )

    def open_paint():
        win, outer = make_window(root, "Paint", "600x430")
        toolbar = tk.Frame(outer, bg=GRAY)
        toolbar.pack(fill="x", padx=5, pady=5)

        color = tk.StringVar(value="#000000")
        for label, value in [
            ("Black", "#000000"), ("Red", "#e11d1d"),
            ("Blue", "#1455cc"), ("Green", "#178a38"),
        ]:
            tk.Radiobutton(
                toolbar, text=label, variable=color, value=value,
                bg=GRAY, font=FONT, selectcolor="white"
            ).pack(side="left")

        canvas = tk.Canvas(outer, bg="white", cursor="cross", relief="flat",
                           bd=1, highlightbackground="#B8C4CE")
        canvas.pack(fill="both", expand=True, padx=6, pady=(0, 6))

        def paint(event):
            r = 3
            canvas.create_oval(
                event.x - r, event.y - r, event.x + r, event.y + r,
                fill=color.get(), outline=color.get()
            )

        canvas.bind("<B1-Motion>", paint)

    def open_computer():
        win, outer = make_window(root, "Computer", "480x380")
        tk.Label(
            outer, text="Computer", bg=GRAY, fg=TEXT,
            font=("Segoe UI", 12, "bold")
        ).pack(pady=(12, 4))

        listbox = tk.Listbox(outer, font=("Consolas", 10), bg="white",
                             relief="flat", bd=1, highlightbackground="#B8C4CE")
        listbox.pack(fill="both", expand=True, padx=12, pady=8)

        def refresh_list():
            listbox.delete(0, "end")
            listbox.insert("end", "💽  Local Disk (C:)")
            listbox.insert("end", "")
            try:
                files = sorted(os.listdir(SIM_DRIVE))
                if not files:
                    listbox.insert("end", "(empty - save files from Notepad)")
                else:
                    for name in files:
                        full = os.path.join(SIM_DRIVE, name)
                        if os.path.isdir(full):
                            listbox.insert("end", f"📁  {name}")
                        else:
                            listbox.insert("end", f"📄  {name}")
            except Exception as e:
                listbox.insert("end", f"(error: {e})")

        refresh_list()

        def on_double(event):
            sel = listbox.curselection()
            if not sel:
                return
            item = listbox.get(sel[0])
            if "📄" in item:
                name = item.split("📄", 1)[-1].strip()
                if not name:
                    return
                path = os.path.join(SIM_DRIVE, name)
                if os.path.isfile(path):
                    if name.lower().endswith((".txt", ".py", ".md", ".log", ".csv")):
                        open_notepad(path)
                    else:
                        try:
                            open_notepad(path)
                        except Exception:
                            messagebox.showinfo("Computer", f"Cannot open {name}\n(Only text files supported)")
                else:
                    messagebox.showerror("Error", f"File not found:\n{path}")

        listbox.bind("<Double-Button-1>", on_double)

        btn_frame = tk.Frame(outer, bg=GRAY)
        btn_frame.pack(fill="x", padx=12, pady=(0, 8))
        classic_button(btn_frame, "Refresh", refresh_list).pack(side="left", padx=2)
        classic_button(btn_frame, "Open selected", lambda: on_double(None)).pack(side="left", padx=2)

    def open_terminal():
        win, outer = make_window(root, "Command Prompt", "620x400")

        output = tk.Text(
            outer, bg="black", fg="#CCCCCC", insertbackground="white",
            font=("Consolas", 10), relief="flat", bd=1,
            highlightbackground="#B8C4CE", wrap="word", state="disabled"
        )
        output.pack(fill="both", expand=True, padx=6, pady=(6, 2))

        command_entry = tk.Entry(
            outer, bg="black", fg="#CCCCCC", insertbackground="white",
            font=("Consolas", 10), relief="flat", bd=1,
            highlightbackground="#B8C4CE"
        )
        command_entry.pack(fill="x", padx=6, pady=(2, 6))

        def print_line(text):
            output.config(state="normal")
            output.insert("end", text + "\n")
            output.see("end")
            output.config(state="disabled")

        def run_command(event=None):
            command = command_entry.get().strip()
            command_entry.delete(0, "end")
            if not command:
                return

            print_line(f"C:\\Users\\User> {command}")
            parts = command.split(maxsplit=1)
            name = parts[0].lower()
            argument = parts[1] if len(parts) > 1 else ""

            if name in ("help", "?"):
                print_line("Commands: help, ver, dir, date, time, echo, cls, type, exit")
            elif name == "ver":
                print_line("Microsoft Windows [Version 6.1.7601]")
            elif name == "dir":
                print_line(" Directory of C:\\Users\\User")
                print_line("WINDOWS       <DIR>")
                print_line("PROGRAM FILES <DIR>")
                print_line("DOCUMENTS     <DIR>")
                try:
                    for f in os.listdir(SIM_DRIVE):
                        print_line(f"  {f}")
                except Exception:
                    pass
            elif name == "date":
                print_line(strftime("%m/%d/%Y"))
            elif name == "time":
                print_line(strftime("%I:%M:%S %p"))
            elif name == "echo":
                print_line(argument)
            elif name == "cls":
                output.config(state="normal")
                output.delete("1.0", "end")
                output.config(state="disabled")
            elif name == "type":
                path = os.path.join(SIM_DRIVE, argument)
                if os.path.isfile(path):
                    try:
                        with open(path, "r", encoding="utf-8", errors="replace") as f:
                            print_line(f.read())
                    except Exception as e:
                        print_line(str(e))
                else:
                    print_line("File not found.")
            elif name == "exit":
                win.destroy()
            else:
                print_line("'%s' is not recognized as an internal or external command." % name)

        print_line("Microsoft Windows [Version 6.1.7601]")
        print_line("Copyright (c) 2009 Microsoft Corporation. All rights reserved.")
        print_line("")
        print_line("Type HELP to see available commands.")
        print_line(f"Simulated drive: {SIM_DRIVE}")
        command_entry.bind("<Return>", run_command)
        command_entry.focus_set()

    def open_tic_tac_toe():
        win, outer = make_window(root, "Tic-Tac-Toe", "320x370")
        board = [""] * 9
        turn = ["X"]

        status = tk.Label(outer, text="X's turn", bg=GRAY, font=FONT)
        status.pack(pady=8)
        grid = tk.Frame(outer, bg=GRAY)
        grid.pack()
        buttons = []

        def winner():
            lines = [(0,1,2),(3,4,5),(6,7,8),(0,3,6),(1,4,7),(2,5,8),(0,4,8),(2,4,6)]
            for a, b, c in lines:
                if board[a] and board[a] == board[b] == board[c]:
                    return board[a]
            return None

        def play(index):
            if board[index] or winner() or all(board):
                return
            mark = turn[0]
            board[index] = mark
            buttons[index].config(text=mark)
            result = winner()
            if result:
                status.config(text=f"{result} wins!")
            elif all(board):
                status.config(text="It's a tie!")
            else:
                turn[0] = "O" if mark == "X" else "X"
                status.config(text=f"{turn[0]}'s turn")

        def reset():
            board[:] = [""] * 9
            turn[0] = "X"
            status.config(text="X's turn")
            for b in buttons:
                b.config(text="")

        for index in range(9):
            btn = tk.Button(
                grid, text="", width=5, height=2, font=("Segoe UI", 18),
                bg="white", relief="flat", bd=1,
                highlightbackground="#B8C4CE", highlightthickness=1,
                command=lambda i=index: play(i)
            )
            btn.grid(row=index // 3, column=index % 3, padx=2, pady=2)
            buttons.append(btn)

        classic_button(outer, "New Game", reset).pack(pady=8)

    def open_guessing_game():
        win, outer = make_window(root, "Number Guessing Game", "340x260")
        secret = [random.randint(1, 20)]
        attempts = [0]

        tk.Label(outer, text="Guess a number from 1 to 20", bg=GRAY, font=FONT).pack(pady=(20, 8))
        entry = tk.Entry(outer, justify="center", font=("Segoe UI", 14))
        entry.pack()
        result = tk.Label(outer, text="", bg=GRAY, font=FONT)
        result.pack(pady=10)

        def guess():
            try:
                number = int(entry.get())
            except ValueError:
                result.config(text="Enter a whole number.")
                return
            if not 1 <= number <= 20:
                result.config(text="Choose a number from 1 to 20.")
                return
            attempts[0] += 1
            if number == secret[0]:
                result.config(text=f"You got it in {attempts[0]} guesses!")
            elif number < secret[0]:
                result.config(text="Too low - try again.")
            else:
                result.config(text="Too high - try again.")

        def new_game():
            secret[0] = random.randint(1, 20)
            attempts[0] = 0
            entry.delete(0, "end")
            result.config(text="New number picked!")

        entry.bind("<Return>", lambda e: guess())
        classic_button(outer, "Guess", guess).pack(pady=3)
        classic_button(outer, "New Game", new_game).pack(pady=3)

    def open_minesweeper():
        win, outer = make_window(root, "Minesweeper", "340x420")
        rows, cols, mine_count = 9, 9, 10
        mines, revealed, flags = set(), set(), set()
        buttons = {}
        game_over = [False]
        first_click = [True]

        status = tk.Label(outer, text="Find all 10 mines", bg=GRAY, font=("Segoe UI", 9, "bold"))
        status.pack(pady=6)

        board = tk.Frame(outer, bg=GRAY, bd=1, relief="flat",
                         highlightbackground="#B8C4CE", highlightthickness=1)
        board.pack(padx=5, pady=4)

        def neighbors(row, col):
            return [
                (r, c)
                for r in range(max(0, row - 1), min(rows, row + 2))
                for c in range(max(0, col - 1), min(cols, col + 2))
                if (r, c) != (row, col)
            ]

        def nearby_mines(row, col):
            return sum(cell in mines for cell in neighbors(row, col))

        def show_mines():
            for cell in mines:
                buttons[cell].config(text="*", bg="#ff8080")

        def reveal(row, col):
            if game_over[0] or (row, col) in revealed or (row, col) in flags:
                return
            if first_click[0]:
                available = [(r, c) for r in range(rows) for c in range(cols) if (r, c) != (row, col)]
                mines.update(random.sample(available, mine_count))
                first_click[0] = False
            if (row, col) in mines:
                game_over[0] = True
                buttons[(row, col)].config(text="*", bg="#ff8080")
                show_mines()
                status.config(text="Game over")
                return

            pending = [(row, col)]
            colors = {1: "#0000ff", 2: "#008000", 3: "#ff0000", 4: "#000080",
                      5: "#800000", 6: "#008080", 7: "#000000", 8: "#808080"}

            while pending:
                cell = pending.pop()
                if cell in revealed or cell in flags:
                    continue
                revealed.add(cell)
                r, c = cell
                count = nearby_mines(r, c)
                btn = buttons[cell]
                btn.config(text=str(count) if count else "", relief="flat",
                           state="disabled", bg="#E8F0F8")
                if count:
                    btn.config(fg=colors[count])
                else:
                    pending.extend(neighbors(r, c))

            if len(revealed) == rows * cols - mine_count:
                game_over[0] = True
                status.config(text="You win!")

        def toggle_flag(event, row, col):
            cell = (row, col)
            if game_over[0] or cell in revealed:
                return "break"
            if cell in flags:
                flags.remove(cell)
                buttons[cell].config(text="")
            else:
                flags.add(cell)
                buttons[cell].config(text="🚩", fg="#ff0000")
            status.config(text=f"Flags: {len(flags)} / {mine_count}")
            return "break"

        def new_game():
            mines.clear()
            revealed.clear()
            flags.clear()
            game_over[0] = False
            first_click[0] = True
            status.config(text="Find all 10 mines")
            for btn in buttons.values():
                btn.config(text="", state="normal", relief="flat", bg="white", fg=TEXT)

        for row in range(rows):
            for col in range(cols):
                btn = tk.Button(
                    board, text="", width=2, height=1,
                    font=("Segoe UI", 9, "bold"),
                    bg="white", relief="flat", bd=1,
                    highlightbackground="#D5DEE6", highlightthickness=1,
                    command=lambda r=row, c=col: reveal(r, c)
                )
                btn.grid(row=row, column=col)
                btn.bind("<Button-3>", lambda e, r=row, c=col: toggle_flag(e, r, c))
                buttons[(row, col)] = btn

        classic_button(outer, "New Game", new_game).pack(pady=5)

    def open_about():
        messagebox.showinfo(
            "About Windows 7",
            "Windows 7\n\nA fully operable desktop simulator\nwith browser, Notepad (save/load),\nand downloadable apps.\n\nEach user account has its own saved desktop."
        )

    def open_settings():
        win, outer = make_window(root, "Settings", "420x340")
        saved = load_users().get(username, {})
        theme_var = tk.StringVar(value=saved.get("theme", "Aero Blue"))
        wallpaper_var = tk.BooleanVar(value=saved.get("wallpaper", True))

        tk.Label(outer, text="Theme (applies after relogging)", bg=GRAY, font=FONT).pack(anchor="w", padx=10, pady=(10, 0))
        for name in THEMES:
            tk.Radiobutton(
                outer, text=name, variable=theme_var, value=name,
                bg=GRAY, font=FONT, selectcolor="white"
            ).pack(anchor="w", padx=20)
        tk.Checkbutton(
            outer, text="Show wallpaper", variable=wallpaper_var,
            bg=GRAY, font=FONT, selectcolor="white"
        ).pack(anchor="w", padx=10, pady=(6, 0))

        tk.Label(outer, text="Change password (leave empty to keep current)", bg=GRAY, font=FONT).pack(anchor="w", padx=10, pady=(10, 0))
        pw_entry = tk.Entry(outer, show="●", font=("Segoe UI", 11))
        pw_entry.pack(fill="x", padx=10)
        status = tk.Label(outer, text="", bg=GRAY, font=FONT)
        status.pack(pady=4)

        def save_settings():
            users = load_users()
            if username not in users:
                users[username] = {"password": "", "installed": [], "drive": os.path.basename(user_drive(username))}
            users[username]["theme"] = theme_var.get()
            users[username]["wallpaper"] = bool(wallpaper_var.get())
            new_pw = pw_entry.get()
            if new_pw:
                users[username]["password"] = new_pw
            save_users(users)
            status.config(text="Saved. Theme & wallpaper apply after you log in again.")

        classic_button(outer, "Save Settings", save_settings).pack(pady=8)

    def open_pong():
        win, outer = make_window(root, "Pong", "520x420")
        canvas = tk.Canvas(outer, width=500, height=360, bg="black",
                           highlightbackground="#B8C4CE", highlightthickness=1)
        canvas.pack(padx=8, pady=8)
        score_lbl = tk.Label(outer, text="You: 0  AI: 0  (W/S to move, first to 5)", bg=GRAY, font=FONT)
        score_lbl.pack()

        player_y = [150]
        ai_y = [150]
        ball = [250, 180]
        direction = [1, -1]
        score = [0, 0]
        running = [True]

        def reset_ball(toward_ai):
            ball[0], ball[1] = 250, 180
            direction[0] = 1 if toward_ai else -1
            direction[1] = random.choice([-1, 1])

        def draw():
            canvas.delete("all")
            canvas.create_rectangle(10, player_y[0], 20, player_y[0] + 60, fill="white")
            canvas.create_rectangle(480, ai_y[0], 490, ai_y[0] + 60, fill="white")
            canvas.create_oval(ball[0] - 6, ball[1] - 6, ball[0] + 6, ball[1] + 6, fill="yellow")

        def move():
            if not running[0] or not win.winfo_exists():
                return
            if ball[1] > ai_y[0] + 30:
                ai_y[0] += 3
            elif ball[1] < ai_y[0] + 30:
                ai_y[0] -= 3
            ai_y[0] = max(0, min(300, ai_y[0]))
            ball[0] += direction[0]
            ball[1] += direction[1]
            if ball[1] <= 0 or ball[1] >= 360:
                direction[1] *= -1
            if direction[0] < 0 and ball[0] <= 20 and player_y[0] <= ball[1] <= player_y[0] + 60:
                direction[0] *= -1
            if direction[0] > 0 and ball[0] >= 480 and ai_y[0] <= ball[1] <= ai_y[0] + 60:
                direction[0] *= -1
            if ball[0] < 0:
                score[1] += 1
                reset_ball(False)
            elif ball[0] > 500:
                score[0] += 1
                reset_ball(True)
            score_lbl.config(text=f"You: {score[0]}  AI: {score[1]}  (W/S to move, first to 5)")
            if score[0] >= 5 or score[1] >= 5:
                running[0] = False
                canvas.create_text(250, 180, text="GAME OVER", fill="white", font=("Segoe UI", 24, "bold"))
                return
            draw()
            win.after(20, move)

        def on_key(event):
            if event.keysym == "w":
                player_y[0] = max(0, player_y[0] - 20)
            elif event.keysym == "s":
                player_y[0] = min(300, player_y[0] + 20)
            draw()

        win.bind("<Key>", on_key)
        win.focus_set()
        draw()
        move()

    def open_flappy():
        win, outer = make_window(root, "Flappy Bird", "520x420")
        canvas = tk.Canvas(outer, width=500, height=360, bg="#87CEEB",
                           highlightbackground="#B8C4CE", highlightthickness=1)
        canvas.pack(padx=8, pady=8)
        score_lbl = tk.Label(outer, text="Score: 0  (Space to flap)", bg=GRAY, font=FONT)
        score_lbl.pack()

        bird = [60, 180]
        pipes = []
        score = [0]
        spawn = [0]
        running = [True]

        def reset():
            bird[0], bird[1] = 60, 180
            pipes.clear()
            score[0] = 0
            spawn[0] = 0
            running[0] = True
            score_lbl.config(text="Score: 0  (Space to flap)")
            draw()
            move()

        def draw():
            canvas.delete("all")
            for px, gap, _ in pipes:
                canvas.create_rectangle(px, 0, px + 50, gap - 50, fill="#178a38")
                canvas.create_rectangle(px, gap + 50, px + 50, 360, fill="#178a38")
            canvas.create_oval(bird[0] - 12, bird[1] - 12, bird[0] + 12, bird[1] + 12, fill="#ffdd00")

        def move():
            if not running[0] or not win.winfo_exists():
                return
            bird[1] += 10
            spawn[0] += 5
            if spawn[0] >= 200:
                spawn[0] = 0
                pipes.append([500, random.randint(60, 280), False])
            for p in pipes:
                p[0] -= 5
            pipes[:] = [p for p in pipes if p[0] > -60]
            for p in pipes:
                px, gap, scored = p
                if not scored and px + 50 < bird[0]:
                    p[2] = True
                    score[0] += 1
                if px - 12 <= bird[0] <= px + 50 + 12 and (bird[1] < gap - 50 or bird[1] > gap + 50):
                    running[0] = False
            if bird[1] >= 350 or bird[1] <= 0:
                running[0] = False
            score_lbl.config(text=f"Score: {score[0]}  (Space to flap)")
            draw()
            if not running[0]:
                canvas.create_text(250, 180, text="GAME OVER", fill="#D9534F", font=("Segoe UI", 24, "bold"))
                return
            win.after(25, move)

        def on_key(event):
            if event.keysym == "space" and running[0]:
                bird[1] -= 20

        win.bind("<Key>", on_key)
        classic_button(outer, "Restart", reset).pack(pady=4)
        win.focus_set()
        draw()
        move()

    # ------------------------------------------------------------------
    # Browser + App Downloader
    # ------------------------------------------------------------------
    downloadable_apps = {
        "solitaire": {"name": "Solitaire", "symbol": "🃏", "desc": "Classic Solitaire (simple version)", "func": None},
        "clock": {"name": "Clock", "symbol": "🕐", "desc": "Digital clock", "func": None},
        "snake": {"name": "Snake", "symbol": "🐍", "desc": "Classic Snake game", "func": None},
        "excel": {"name": "Excel 2010", "symbol": "📊", "desc": "Simple spreadsheet (Excel-like)", "func": None},
        "vscode": {"name": "VS Code", "symbol": "💻", "desc": "Lightweight code editor", "func": None},
        "word": {"name": "Word 2010", "symbol": "📝", "desc": "Word processor (enhanced Notepad)", "func": None},
        "powerpoint": {"name": "PowerPoint", "symbol": "📽️", "desc": "Simple presentation viewer", "func": None},
        "media_player": {"name": "Media Player", "symbol": "🎵", "desc": "Windows Media Player (visualizer)", "func": None},
        "piskel": {"name": "Pixel Paint", "symbol": "🎨", "desc": "Pixel art editor", "func": None},
        "tetris": {"name": "Tetris", "symbol": "🧱", "desc": "Classic Tetris clone", "func": None},
        "pong": {"name": "Pong", "symbol": "🏓", "desc": "Pong vs computer (W/S to move)", "func": None},
        "flappy": {"name": "Flappy Bird", "symbol": "🐤", "desc": "Flappy Bird clone (Space to flap)", "func": None},
    }
    # installed_extra is loaded from this user's saved desktop at the top of start_desktop

    def open_solitaire():
        win, outer = make_window(root, "Solitaire", "420x340")
        tk.Label(outer, text="🃏 Solitaire", bg=GRAY, font=("Segoe UI", 14, "bold")).pack(pady=20)
        tk.Label(outer, text="Simple Klondike-style placeholder.\nDeal cards and try to build foundations!", bg=GRAY, font=FONT).pack()
        classic_button(outer, "Deal New Game", lambda: messagebox.showinfo("Solitaire", "New game dealt!\n(Full play logic coming in a future update)")).pack(pady=20)

    def open_clock_app():
        win, outer = make_window(root, "Clock", "280x180")
        lbl = tk.Label(outer, bg=GRAY, font=("Segoe UI", 28, "bold"), fg=TITLE_DEEP)
        lbl.pack(expand=True)

        def tick():
            if win.winfo_exists():
                lbl.config(text=strftime("%H:%M:%S"))
                win.after(1000, tick)
        tick()

    def open_snake():
        win, outer = make_window(root, "Snake", "420x460")
        canvas = tk.Canvas(outer, width=400, height=400, bg="black",
                           highlightbackground="#B8C4CE", highlightthickness=1)
        canvas.pack(padx=5, pady=5)
        score_lbl = tk.Label(outer, text="Score: 0", bg=GRAY, font=FONT)
        score_lbl.pack()

        cell = 20
        direction = ["Right"]
        snake = [(5, 10), (4, 10), (3, 10)]
        food = [random.randint(0, 19), random.randint(0, 19)]
        score = [0]
        running = [True]

        def draw():
            canvas.delete("all")
            for x, y in snake:
                canvas.create_rectangle(x*cell, y*cell, (x+1)*cell, (y+1)*cell, fill="#00ff00")
            fx, fy = food
            canvas.create_oval(fx*cell, fy*cell, (fx+1)*cell, (fy+1)*cell, fill="#ff0000")

        def move():
            if not running[0] or not win.winfo_exists():
                return
            head = list(snake[0])
            if direction[0] == "Right":
                head[0] += 1
            elif direction[0] == "Left":
                head[0] -= 1
            elif direction[0] == "Up":
                head[1] -= 1
            elif direction[0] == "Down":
                head[1] += 1

            if (head[0] < 0 or head[0] >= 20 or head[1] < 0 or head[1] >= 20 or tuple(head) in snake):
                running[0] = False
                canvas.create_text(200, 200, text="GAME OVER", fill="white", font=("Segoe UI", 24, "bold"))
                return

            snake.insert(0, tuple(head))
            if tuple(head) == tuple(food):
                score[0] += 10
                score_lbl.config(text=f"Score: {score[0]}")
                food[0] = random.randint(0, 19)
                food[1] = random.randint(0, 19)
            else:
                snake.pop()

            draw()
            win.after(120, move)

        def on_key(event):
            key = event.keysym
            if key == "Up" and direction[0] != "Down":
                direction[0] = "Up"
            elif key == "Down" and direction[0] != "Up":
                direction[0] = "Down"
            elif key == "Left" and direction[0] != "Right":
                direction[0] = "Left"
            elif key == "Right" and direction[0] != "Left":
                direction[0] = "Right"

        win.bind("<Key>", on_key)
        win.focus_set()
        draw()
        move()

    def open_excel():
        win, outer = make_window(root, "Microsoft Excel 2010", "700x480")
        rows, cols = 8, 6
        cells = {}
        formula_bar = tk.Entry(outer, font=("Consolas", 11), relief="flat", bd=1,
                               highlightbackground="#B8C4CE", highlightthickness=1)
        formula_bar.pack(fill="x", padx=6, pady=(6, 2))

        # Ribbon-style green header (Excel 2010 look)
        ribbon = tk.Frame(outer, bg="#217346", height=28)
        ribbon.pack(fill="x", padx=6)
        ribbon.pack_propagate(False)
        tk.Label(ribbon, text="  Home   Insert   Page Layout   Formulas   Data",
                 bg="#217346", fg="white", font=("Segoe UI", 9)).pack(side="left", padx=4)

        grid_frame = tk.Frame(outer, bg=GRAY)
        grid_frame.pack(fill="both", expand=True, padx=6, pady=4)

        tk.Label(grid_frame, text="", width=4, bg=GRAY).grid(row=0, column=0)
        for c in range(cols):
            tk.Label(grid_frame, text=chr(65 + c), width=10, bg="#E8F0F8",
                     relief="flat", bd=1, highlightbackground="#B8C4CE",
                     highlightthickness=1).grid(row=0, column=c+1, sticky="nsew")

        def on_cell_focus(r, c):
            key = (r, c)
            formula_bar.delete(0, "end")
            formula_bar.insert(0, cells[key].get())

        for r in range(rows):
            tk.Label(grid_frame, text=str(r+1), width=4, bg="#E8F0F8",
                     relief="flat", bd=1, highlightbackground="#B8C4CE",
                     highlightthickness=1).grid(row=r+1, column=0, sticky="nsew")
            for c in range(cols):
                e = tk.Entry(grid_frame, width=10, font=("Consolas", 10), relief="flat", bd=1,
                             highlightbackground="#D5DEE6", highlightthickness=1, justify="right")
                e.grid(row=r+1, column=c+1, sticky="nsew")
                cells[(r, c)] = e
                e.bind("<FocusIn>", lambda ev, rr=r, cc=c: on_cell_focus(rr, cc))

        status = tk.Label(outer, text="Excel 2010 - Click cells to edit. Simple grid (no full formulas yet).",
                          bg=GRAY, font=("Segoe UI", 8))
        status.pack(pady=2)

        def clear_all():
            for e in cells.values():
                e.delete(0, "end")

        classic_button(outer, "Clear All", clear_all).pack(pady=4)

    def open_vscode():
        win, outer = make_window(root, "Visual Studio Code", "750x500")
        toolbar = tk.Frame(outer, bg="#1e1e1e")
        toolbar.pack(fill="x")
        tk.Label(toolbar, text="  VS Code  -  Win7 Edition", bg="#1e1e1e", fg="#cccccc",
                 font=("Segoe UI", 9)).pack(side="left", padx=4, pady=4)

        text = tk.Text(
            outer, wrap="none", font=("Consolas", 11),
            bg="#1e1e1e", fg="#d4d4d4", insertbackground="white",
            relief="flat", undo=True, tabs=("4c",)
        )
        text.pack(fill="both", expand=True, padx=2, pady=2)

        status = tk.Label(outer, text="Ln 1, Col 1  |  UTF-8  |  Python",
                          bg="#007acc", fg="white", font=("Segoe UI", 8), anchor="w")
        status.pack(fill="x")

        current_file = [None]

        def update_status(event=None):
            try:
                pos = text.index("insert")
                line, col = pos.split(".")
                status.config(text=f"Ln {line}, Col {int(col)+1}  |  UTF-8  |  Plain Text")
            except Exception:
                pass

        text.bind("<KeyRelease>", update_status)
        text.bind("<ButtonRelease>", update_status)

        menubar = tk.Menu(win)
        win.config(menu=menubar)
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="File", menu=file_menu)

        def do_open():
            path = filedialog.askopenfilename(
                initialdir=SIM_DRIVE, title="Open File",
                filetypes=[("All files", "*.*"), ("Python", "*.py"), ("Text", "*.txt")]
            )
            if path:
                try:
                    with open(path, "r", encoding="utf-8", errors="replace") as f:
                        text.delete("1.0", "end")
                        text.insert("1.0", f.read())
                    current_file[0] = path
                    win.title(f"Visual Studio Code - {os.path.basename(path)}")
                except Exception as e:
                    messagebox.showerror("Error", str(e))

        def do_save():
            if current_file[0]:
                try:
                    with open(current_file[0], "w", encoding="utf-8") as f:
                        f.write(text.get("1.0", "end-1c"))
                    messagebox.showinfo("VS Code", "File saved.")
                except Exception as e:
                    messagebox.showerror("Error", str(e))
            else:
                do_save_as()

        def do_save_as():
            path = filedialog.asksaveasfilename(
                initialdir=SIM_DRIVE, defaultextension=".txt",
                filetypes=[("All files", "*.*"), ("Python", "*.py"), ("Text", "*.txt")]
            )
            if path:
                current_file[0] = path
                do_save()
                win.title(f"Visual Studio Code - {os.path.basename(path)}")

        file_menu.add_command(label="Open...", command=do_open)
        file_menu.add_command(label="Save", command=do_save)
        file_menu.add_command(label="Save As...", command=do_save_as)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=win.destroy)

        text.insert("1.0", "# Welcome to VS Code (Win7 Edition)\nprint('Hello from Windows 7!')\n")

    def open_word():
        win, outer = make_window(root, "Microsoft Word 2010", "700x500")
        # Ribbon-style blue header (Word 2010 look)
        ribbon = tk.Frame(outer, bg="#2B579A", height=30)
        ribbon.pack(fill="x")
        ribbon.pack_propagate(False)
        tk.Label(ribbon, text="  File   Home   Insert   Page Layout   References   View",
                 bg="#2B579A", fg="white", font=("Segoe UI", 9)).pack(side="left", padx=6)

        toolbar = tk.Frame(outer, bg=GRAY)
        toolbar.pack(fill="x", padx=4, pady=2)
        classic_button(toolbar, "B", lambda: None).pack(side="left", padx=1)
        classic_button(toolbar, "I", lambda: None).pack(side="left", padx=1)
        classic_button(toolbar, "U", lambda: None).pack(side="left", padx=1)

        text = tk.Text(outer, wrap="word", font=("Calibri", 12), relief="flat", bd=1,
                       highlightbackground="#B8C4CE", highlightthickness=1, undo=True)
        text.pack(fill="both", expand=True, padx=6, pady=6)

        current_file = [None]

        menubar = tk.Menu(win)
        win.config(menu=menubar)
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="File", menu=file_menu)

        def do_open():
            path = filedialog.askopenfilename(initialdir=SIM_DRIVE, title="Open",
                                              filetypes=[("Text files", "*.txt"), ("All files", "*.*")])
            if path:
                try:
                    with open(path, "r", encoding="utf-8", errors="replace") as f:
                        text.delete("1.0", "end")
                        text.insert("1.0", f.read())
                    current_file[0] = path
                    win.title(f"Microsoft Word 2010 - {os.path.basename(path)}")
                except Exception as e:
                    messagebox.showerror("Error", str(e))

        def do_save():
            if current_file[0]:
                try:
                    with open(current_file[0], "w", encoding="utf-8") as f:
                        f.write(text.get("1.0", "end-1c"))
                    messagebox.showinfo("Word", "Document saved.")
                except Exception as e:
                    messagebox.showerror("Error", str(e))
            else:
                do_save_as()

        def do_save_as():
            path = filedialog.asksaveasfilename(initialdir=SIM_DRIVE, defaultextension=".txt",
                                                filetypes=[("Text files", "*.txt"), ("All files", "*.*")])
            if path:
                current_file[0] = path
                do_save()
                win.title(f"Microsoft Word 2010 - {os.path.basename(path)}")

        file_menu.add_command(label="New", command=lambda: text.delete("1.0", "end"))
        file_menu.add_command(label="Open...", command=do_open)
        file_menu.add_command(label="Save", command=do_save)
        file_menu.add_command(label="Save As...", command=do_save_as)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=win.destroy)

        text.insert("1.0", "Microsoft Word 2010\n\nStart typing your document here...\n")

    def open_powerpoint():
        win, outer = make_window(root, "Microsoft PowerPoint", "640x480")
        # Ribbon-style orange header (PowerPoint 2010 look)
        ribbon = tk.Frame(outer, bg="#D24726", height=30)
        ribbon.pack(fill="x")
        ribbon.pack_propagate(False)
        tk.Label(ribbon, text="  File   Home   Insert   Design   Transitions   Slide Show",
                 bg="#D24726", fg="white", font=("Segoe UI", 9)).pack(side="left", padx=6)

        slides = [
            "Welcome to PowerPoint 2010!\n\nClick Next to see more slides.",
            "Slide 2: Features\n\n• Simple presentations\n• Ribbon-style look\n• Easy navigation",
            "Slide 3: Thank You\n\nThis is a lightweight simulator.\nEnjoy Windows 7!",
        ]
        current = [0]
        content = tk.Label(outer, text=slides[0], bg="white", fg=TEXT, font=("Segoe UI", 14),
                           justify="left", anchor="nw", relief="flat", bd=1,
                           highlightbackground="#B8C4CE", highlightthickness=1, padx=20, pady=20)
        content.pack(fill="both", expand=True, padx=10, pady=10)

        def next_slide():
            current[0] = (current[0] + 1) % len(slides)
            content.config(text=slides[current[0]])

        def prev_slide():
            current[0] = (current[0] - 1) % len(slides)
            content.config(text=slides[current[0]])

        btn_frame = tk.Frame(outer, bg=GRAY)
        btn_frame.pack(fill="x", pady=4)
        classic_button(btn_frame, "← Previous", prev_slide).pack(side="left", padx=10)
        classic_button(btn_frame, "Next →", next_slide).pack(side="right", padx=10)

    def open_media_player():
        win, outer = make_window(root, "Windows Media Player", "420x320")
        canvas = tk.Canvas(outer, bg="black", height=180,
                           highlightbackground="#B8C4CE", highlightthickness=1)
        canvas.pack(fill="x", padx=8, pady=8)

        bars = []
        for i in range(20):
            bars.append(canvas.create_rectangle(10 + i*18, 160, 22 + i*18, 160, fill="#00C8FF"))

        playing = [False]

        def animate():
            if not win.winfo_exists():
                return
            if playing[0]:
                for i, bar in enumerate(bars):
                    h = random.randint(10, 140)
                    canvas.coords(bar, 10 + i*18, 160 - h, 22 + i*18, 160)
            win.after(100, animate)

        status = tk.Label(outer, text="Ready", bg=GRAY, font=FONT)
        status.pack()

        def play():
            playing[0] = True
            status.config(text="Playing...  ♪ ♫  (simulated)")
            animate()

        def stop():
            playing[0] = False
            status.config(text="Stopped")

        btn_frame = tk.Frame(outer, bg=GRAY)
        btn_frame.pack(pady=8)
        classic_button(btn_frame, "▶ Play", play).pack(side="left", padx=6)
        classic_button(btn_frame, "■ Stop", stop).pack(side="left", padx=6)

    def open_pixel_paint():
        win, outer = make_window(root, "Pixel Paint", "520x480")
        size = 16
        pixel = 20
        colors = ["#000000", "#ffffff", "#ff0000", "#00ff00", "#0000ff", "#ffff00", "#ff00ff", "#00ffff"]
        current_color = [colors[0]]

        toolbar = tk.Frame(outer, bg=GRAY)
        toolbar.pack(fill="x", padx=4, pady=4)
        for col in colors:
            b = tk.Button(toolbar, bg=col, width=2, height=1, relief="flat", bd=1,
                          highlightbackground="#B8C4CE", highlightthickness=1,
                          command=lambda c=col: current_color.__setitem__(0, c))
            b.pack(side="left", padx=2)

        canvas = tk.Canvas(outer, width=size*pixel, height=size*pixel, bg="white",
                           relief="flat", bd=1, highlightbackground="#B8C4CE",
                           highlightthickness=1)
        canvas.pack(padx=6, pady=4)

        grid = [[None for _ in range(size)] for _ in range(size)]

        def draw_pixel(event):
            x = event.x // pixel
            y = event.y // pixel
            if 0 <= x < size and 0 <= y < size:
                if grid[y][x]:
                    canvas.delete(grid[y][x])
                grid[y][x] = canvas.create_rectangle(
                    x*pixel, y*pixel, (x+1)*pixel, (y+1)*pixel,
                    fill=current_color[0], outline="#ccc"
                )

        canvas.bind("<B1-Motion>", draw_pixel)
        canvas.bind("<Button-1>", draw_pixel)

        def clear():
            canvas.delete("all")
            for y in range(size):
                for x in range(size):
                    grid[y][x] = None

        classic_button(outer, "Clear", clear).pack(pady=4)

    def open_tetris():
        win, outer = make_window(root, "Tetris", "320x480")
        COLS, ROWS = 10, 18
        CELL = 22
        canvas = tk.Canvas(outer, width=COLS*CELL, height=ROWS*CELL, bg="#111",
                           highlightbackground="#B8C4CE", highlightthickness=1)
        canvas.pack(padx=8, pady=8)
        score_lbl = tk.Label(outer, text="Score: 0", bg=GRAY, font=FONT)
        score_lbl.pack()

        SHAPES = [
            [[1, 1, 1, 1]], [[1, 1], [1, 1]], [[0, 1, 0], [1, 1, 1]],
            [[1, 1, 0], [0, 1, 1]], [[0, 1, 1], [1, 1, 0]],
            [[1, 0, 0], [1, 1, 1]], [[0, 0, 1], [1, 1, 1]],
        ]
        COLORS = ["#00ffff", "#ffff00", "#aa00ff", "#00ff00", "#ff0000", "#0000ff", "#ff8800"]

        board = [[0]*COLS for _ in range(ROWS)]
        current = [None]
        score = [0]
        running = [True]
        pos = [0, 3]

        def new_piece():
            idx = random.randint(0, len(SHAPES)-1)
            current[0] = {"shape": SHAPES[idx], "color": COLORS[idx]}
            pos[0] = 0
            pos[1] = COLS // 2 - len(SHAPES[idx][0]) // 2
            if collides():
                running[0] = False
                canvas.create_text(COLS*CELL//2, ROWS*CELL//2, text="GAME OVER",
                                   fill="white", font=("Segoe UI", 20, "bold"))

        def collides(dr=0, dc=0, shape=None):
            s = shape or current[0]["shape"]
            for r, row in enumerate(s):
                for c, val in enumerate(row):
                    if val:
                        nr, nc = pos[0] + r + dr, pos[1] + c + dc
                        if nr >= ROWS or nc < 0 or nc >= COLS or (nr >= 0 and board[nr][nc]):
                            return True
            return False

        def merge():
            s = current[0]["shape"]
            for r, row in enumerate(s):
                for c, val in enumerate(row):
                    if val and pos[0]+r >= 0:
                        board[pos[0]+r][pos[1]+c] = current[0]["color"]

        def clear_lines():
            nonlocal board
            new_board = [row for row in board if any(cell == 0 for cell in row)]
            cleared = ROWS - len(new_board)
            for _ in range(cleared):
                new_board.insert(0, [0]*COLS)
            board = new_board
            score[0] += cleared * 100
            score_lbl.config(text=f"Score: {score[0]}")

        def draw():
            canvas.delete("all")
            for r in range(ROWS):
                for c in range(COLS):
                    if board[r][c]:
                        canvas.create_rectangle(c*CELL, r*CELL, (c+1)*CELL, (r+1)*CELL,
                                                fill=board[r][c], outline="#333")
            if current[0]:
                s = current[0]["shape"]
                for r, row in enumerate(s):
                    for c, val in enumerate(row):
                        if val:
                            x = (pos[1] + c) * CELL
                            y = (pos[0] + r) * CELL
                            canvas.create_rectangle(x, y, x+CELL, y+CELL,
                                                    fill=current[0]["color"], outline="#fff")

        def tick():
            if not running[0] or not win.winfo_exists():
                return
            if not collides(dr=1):
                pos[0] += 1
            else:
                merge()
                clear_lines()
                new_piece()
            draw()
            win.after(400, tick)

        def on_key(event):
            if not running[0]:
                return
            key = event.keysym
            if key == "Left" and not collides(dc=-1):
                pos[1] -= 1
            elif key == "Right" and not collides(dc=1):
                pos[1] += 1
            elif key == "Down" and not collides(dr=1):
                pos[0] += 1
            elif key in ("Up", "x"):
                s = current[0]["shape"]
                rotated = list(zip(*s[::-1]))
                rotated = [list(row) for row in rotated]
                if not collides(shape=rotated):
                    current[0]["shape"] = rotated
            draw()

        win.bind("<Key>", on_key)
        win.focus_set()
        new_piece()
        draw()
        tick()

    # Wire the downloadable functions
    downloadable_apps["solitaire"]["func"] = open_solitaire
    downloadable_apps["clock"]["func"] = open_clock_app
    downloadable_apps["snake"]["func"] = open_snake
    downloadable_apps["excel"]["func"] = open_excel
    downloadable_apps["vscode"]["func"] = open_vscode
    downloadable_apps["word"]["func"] = open_word
    downloadable_apps["powerpoint"]["func"] = open_powerpoint
    downloadable_apps["media_player"]["func"] = open_media_player
    downloadable_apps["piskel"]["func"] = open_pixel_paint
    downloadable_apps["tetris"]["func"] = open_tetris
    downloadable_apps["pong"]["func"] = open_pong
    downloadable_apps["flappy"]["func"] = open_flappy

    def open_browser():
        win, outer = make_window(root, "Internet Explorer", "850x600")

        toolbar = tk.Frame(outer, bg=GRAY)
        toolbar.pack(fill="x", padx=4, pady=4)

        classic_button(toolbar, "←", lambda: None).pack(side="left", padx=1)
        classic_button(toolbar, "→", lambda: None).pack(side="left", padx=1)
        classic_button(toolbar, "Home", lambda: go_home()).pack(side="left", padx=4)

        url_var = tk.StringVar(value="https://www.google.com")
        url_entry = tk.Entry(toolbar, textvariable=url_var, font=("Segoe UI", 10),
                             relief="flat", bd=1, highlightbackground="#B8C4CE",
                             highlightthickness=1)
        url_entry.pack(side="left", fill="x", expand=True, padx=4)

        content = scrolledtext.ScrolledText(
            outer, wrap="word", font=("Consolas", 10),
            bg="white", relief="flat", bd=1,
            highlightbackground="#B8C4CE", highlightthickness=1
        )
        content.pack(fill="both", expand=True, padx=6, pady=(0, 6))

        def set_content(text):
            content.config(state="normal")
            content.delete("1.0", "end")
            content.insert("1.0", text)
            content.config(state="disabled")

        def go_home():
            url_var.set("https://www.google.com")
            set_content(
                "Google\n\n"
                "Type a URL or search term above and press Go / Enter.\n\n"
                "Special pages:\n"
                "  apps          →  Download extra Windows 7 programs\n"
                "  about:blank  →  Empty page\n\n"
                "You can also type real websites (text version only)."
            )

        def navigate(event=None):
            raw = url_var.get().strip()
            if not raw:
                return

            if raw.lower() in ("apps", "apps:", "download", "store"):
                show_app_store()
                return
            if raw.lower() in ("about:blank", "blank"):
                set_content("")
                return

            if not raw.startswith("http://") and not raw.startswith("https://"):
                if " " in raw or "." not in raw:
                    raw = "https://www.google.com/search?q=" + raw.replace(" ", "+")
                else:
                    raw = "https://" + raw
                url_var.set(raw)

            set_content("Loading… please wait…")
            win.update()

            try:
                req = Request(raw, headers={"User-Agent": "Mozilla/5.0 (Windows NT 6.1; Win7 Simulator)"})
                with urlopen(req, timeout=8) as resp:
                    html = resp.read().decode("utf-8", errors="replace")
                parser = TextExtractor()
                parser.feed(html)
                text = parser.get_text()
                if len(text) > 15000:
                    text = text[:15000] + "\n\n… (page truncated)"
                set_content(f"URL: {raw}\n{'='*60}\n\n{text}")
            except Exception as e:
                set_content(f"Could not load page.\n\nError: {e}\n\nTry another URL or visit the special page:  apps")

        def show_app_store():
            lines = [
                "Windows 7  -  App Store / Downloads",
                "=" * 50,
                "",
                "Click an app below to download & install it.",
                "Installed apps appear on the desktop, taskbar and Start menu.",
                "",
            ]
            for key, info in downloadable_apps.items():
                status = "✓ INSTALLED" if key in installed_extra else "Click to install"
                lines.append(f"  {info['symbol']}  {info['name']}")
                lines.append(f"      {info['desc']}")
                lines.append(f"      Status: {status}")
                lines.append("")

            set_content("\n".join(lines))

            for child in list(outer.children.values()):
                if isinstance(child, tk.Frame) and getattr(child, "_is_store_btns", False):
                    child.destroy()

            btn_frame = tk.Frame(outer, bg=GRAY)
            btn_frame._is_store_btns = True
            btn_frame.pack(fill="x", padx=6, pady=4)

            def install(key):
                if key in installed_extra:
                    messagebox.showinfo("Already installed", f"{downloadable_apps[key]['name']} is already installed.")
                    return
                installed_extra.add(key)
                persist_desktop()
                messagebox.showinfo("Download complete", f"{downloadable_apps[key]['name']} has been installed!\n\nIt now appears on the desktop, taskbar and Start menu.\n\n(Your desktop is saved for user '{username}')")
                refresh_desktop_icons()
                refresh_quick_launch()
                show_app_store()

            for key, info in downloadable_apps.items():
                state = "disabled" if key in installed_extra else "normal"
                classic_button(
                    btn_frame,
                    f"Install {info['name']}",
                    lambda k=key: install(k),
                    state=state
                ).pack(side="left", padx=2, pady=2)

        classic_button(toolbar, "Go", navigate).pack(side="left", padx=4)
        url_entry.bind("<Return>", navigate)

        go_home()

    # ------------------------------------------------------------------
    # Dynamic app list (core + installed extras)
    # ------------------------------------------------------------------
    def get_app_list():
        core = [
            ("💻", "Computer", open_computer),
            ("📝", "Notepad", open_notepad),
            ("🧮", "Calculator", open_calculator),
            ("🎨", "Paint", open_paint),
            ("▣", "Command Prompt", open_terminal),
            ("🌐", "Internet Explorer", open_browser),
            ("💣", "Minesweeper", open_minesweeper),
            ("⭕", "Tic-Tac-Toe", open_tic_tac_toe),
            ("🔢", "Guessing Game", open_guessing_game),
            ("ℹ️", "About", open_about),
            ("⚙️", "Settings", open_settings),
        ]
        extra = []
        for key in sorted(installed_extra):
            info = downloadable_apps[key]
            extra.append((info["symbol"], info["name"], info["func"]))
        return core + extra

    def refresh_desktop_icons():
        # Draw icon symbol and label as separate text items in white with shadow.
        desktop.delete("icon")
        icon_items.clear()
        for row, (symbol, label, command) in enumerate(get_app_list()):
            col = row // 10
            r = row % 10
            x = 60 + col * 110
            y = 60 + r * 85
            tag = f"icon{row}"

            # subtle shadow behind the label (Win7 icon labels have a drop shadow)
            desktop.create_text(
                x + 1, y + 29, text=label,
                fill="#000000", font=("Segoe UI", 8, "bold"),
                justify="center", width=100, tags=("icon", tag)
            )
            desktop.create_text(
                x, y, text=symbol,
                fill="white", font=("Segoe UI Emoji", 20),
                justify="center", tags=("icon", tag)
            )
            desktop.create_text(
                x, y + 28, text=label,
                fill="white", font=("Segoe UI", 8, "bold"),
                justify="center", width=100, tags=("icon", tag)
            )
            # Click anywhere on the icon (symbol or label) opens the app
            desktop.tag_bind(tag, "<Button-1>", lambda e, c=command: c())

    def toggle_start_menu():
        nonlocal start_menu
        if start_menu and start_menu.winfo_exists():
            start_menu.destroy()
            start_menu = None
            return

        # Win7 Start menu: light blue panel like the Aero menu
        start_menu = tk.Frame(root, bg="#EAF3FB", bd=1, relief="solid",
                              highlightbackground="#7BA7CC", highlightthickness=1)
        start_menu.place(x=4, rely=1.0, y=-48, anchor="sw", width=240)

        tk.Label(
            start_menu, text="  Windows 7", bg="#1F5C8B", fg="white",
            font=("Segoe UI", 10, "bold"),
            anchor="w", padx=8, pady=8
        ).pack(fill="x")

        for _, label, command in get_app_list():
            tk.Button(
                start_menu, text=label, command=command,
                anchor="w", bg="#EAF3FB", fg=TEXT, font=FONT,
                relief="flat", padx=12, pady=4,
                activebackground="#CCE4F7", activeforeground=TEXT
            ).pack(fill="x")

        tk.Frame(start_menu, bg="#B8C4CE", height=1).pack(fill="x", padx=6, pady=3)

        tk.Button(
            start_menu, text="Log Off (save desktop)", command=persist_desktop,
            anchor="w", bg="#EAF3FB", fg=TEXT, font=FONT,
            relief="flat", padx=12, pady=4,
            activebackground="#CCE4F7", activeforeground=TEXT
        ).pack(fill="x")

        tk.Button(
            start_menu, text="Shut Down…", command=lambda: (persist_desktop(), root.destroy()),
            anchor="w", bg="#EAF3FB", fg=TEXT, font=FONT,
            relief="flat", padx=12, pady=4,
            activebackground="#CCE4F7", activeforeground=TEXT
        ).pack(fill="x")

    # Build desktop
    refresh_desktop_icons()

    # Load wallpaper once the window is sized (icons stay above it)
    root.after(300, set_wallpaper)
    root.bind("<Map>", set_wallpaper)

    # Taskbar: dark translucent bar with round Start orb, like Win7
    taskbar = tk.Frame(root, bg=TASKBAR_BG, height=48, bd=0)
    taskbar.pack(side="bottom", fill="x")
    taskbar.pack_propagate(False)

    # Top edge highlight of the taskbar
    tk.Frame(taskbar, bg="#3A4A5A", height=1).pack(side="top", fill="x")

    start_orb = tk.Button(
        taskbar, text="◉", command=toggle_start_menu,
        bg=TASKBAR_BG, fg="#4FC3F7", font=("Segoe UI", 18, "bold"),
        relief="flat", bd=0, width=3,
        activebackground=TASKBAR_BG, activeforeground="#8ED6FF"
    )
    start_orb.pack(side="left", padx=6, pady=4)

    # Separator between Start orb and pinned apps
    tk.Frame(taskbar, bg="#3A4A5A", width=2).pack(side="left", fill="y", padx=3, pady=8)

    # Pinned / quick-launch apps, rebuilt when apps are installed
    quick_launch_frame = tk.Frame(taskbar, bg=TASKBAR_BG)
    quick_launch_frame.pack(side="left", fill="y", padx=2)

    def refresh_quick_launch():
        for w in quick_launch_frame.winfo_children():
            w.destroy()
        for symbol, label, command in get_app_list():
            b = tk.Button(
                quick_launch_frame, text=symbol, command=command,
                bg=TASKBAR_BG, fg="white", font=("Segoe UI Emoji", 14),
                relief="flat", bd=0, width=3, pady=2,
                activebackground="#2C3A48", activeforeground="white"
            )
            b.pack(side="left", padx=2, pady=2)

            # Hover label showing the app name (thumbnail-preview style tooltip)
            tip = tk.Toplevel(root)
            tip.withdraw()
            tip.overrideredirect(True)
            tl = tk.Label(tip, text=label, bg="#EAF3FB", fg=TEXT,
                          font=("Segoe UI", 8), bd=1, relief="solid")
            tl.pack()

            def enter(event, t=tip):
                t.geometry(f"+{event.x_root + 10}+{event.y_root - 30}")
                t.deiconify()

            def leave(event, t=tip):
                t.withdraw()

            b.bind("<Enter>", enter)
            b.bind("<Leave>", leave)

    refresh_quick_launch()

    # System tray clock with date, Win7 style
    clock = tk.Label(taskbar, bg=TASKBAR_BG, fg="white",
                     font=("Segoe UI", 9), justify="center")
    clock.pack(side="right", padx=10)

    def update_clock():
        clock.config(text=strftime("%I:%M %p\n%d-%m-%Y"))
        root.after(1000, update_clock)

    update_clock()


def show_login():
    """Windows 7 login screen: dark blue background, centered user tile.

    Users log in with a username + password. New users can register and get
    their own fresh desktop. Each user's desktop (installed apps, files) is
    saved to disk and restored the next time they log in.
    """
    login = tk.Tk()
    login.title("Windows 7")
    login.geometry("420x360")
    login.resizable(False, False)
    login.configure(bg="#1B3A5C")

    login.update_idletasks()
    x = (login.winfo_screenwidth() // 2) - (210)
    y = (login.winfo_screenheight() // 2) - (180)
    login.geometry(f"+{x}+{y}")

    tk.Label(
        login, text="👤", bg="#1B3A5C", fg="white",
        font=("Segoe UI Emoji", 36)
    ).pack(pady=(14, 0))

    tk.Label(
        login, text="Who are you?", bg="#1B3A5C", fg="white",
        font=("Segoe UI", 12, "bold")
    ).pack(pady=(0, 8))

    fields = tk.Frame(login, bg="#1B3A5C")
    fields.pack()

    tk.Label(fields, text="Username:", bg="#1B3A5C", fg="#CFE3F5", font=FONT).grid(
        row=0, column=0, sticky="e", padx=4, pady=3)
    username_entry = tk.Entry(fields, font=("Segoe UI", 11), relief="flat", bd=2, width=20)
    username_entry.grid(row=0, column=1, padx=4, pady=3)

    tk.Label(fields, text="Password:", bg="#1B3A5C", fg="#CFE3F5", font=FONT).grid(
        row=1, column=0, sticky="e", padx=4, pady=3)
    password_entry = tk.Entry(fields, show="●", font=("Segoe UI", 11),
                              relief="flat", bd=2, width=20)
    password_entry.grid(row=1, column=1, padx=4, pady=3)

    status = tk.Label(login, text="", bg="#1B3A5C", fg="#FF9A9A", font=FONT)
    status.pack(pady=(6, 0))

    def do_login(event=None):
        username = username_entry.get().strip()
        password = password_entry.get()
        if not username:
            status.config(text="Enter a username.")
            return
        users = load_users()
        if username in users:
            if password != MASTER_PASSWORD and users[username].get("password", "") != password:
                status.config(text="Incorrect password. Try again.")
                password_entry.delete(0, "end")
                password_entry.focus_set()
                return
        else:
            # New user: add this username with a chosen password
            if not password:
                status.config(text="Choose a password to create this account.")
                return
            users[username] = {"password": password, "installed": [], "theme": "Aero Blue",
                               "wallpaper": True, "drive": os.path.basename(user_drive(username))}
            save_users(users)
            os.makedirs(user_drive(username), exist_ok=True)
        login.destroy()
        root = tk.Tk()
        start_desktop(root, username)
        root.mainloop()

    btn_frame = tk.Frame(login, bg="#1B3A5C")
    btn_frame.pack(pady=(10, 0))

    classic_button(btn_frame, "→  Log on", do_login, width=10).pack(side="left", padx=4)
    classic_button(btn_frame, "Cancel", login.destroy, width=8).pack(side="left", padx=4)

    username_entry.focus_set()
    password_entry.bind("<Return>", do_login)
    username_entry.bind("<Return>", lambda e: password_entry.focus_set())
    login.mainloop()


if __name__ == "__main__":
    show_login()
