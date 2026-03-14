"""
COMP1021 Practice Question Generator
Generates exam-style questions based on past exam patterns (2018-2024).
Each generator returns: {code, question_text, answer, marks, difficulty, topic, explanation, trace_table}
Visual turtle questions include rendered images via TurtleSim + matplotlib.
"""

import random
import math
import textwrap
import io


# ═══════════════════════════════════════════
# TURTLE SIMULATOR — renders turtle code to image
# ═══════════════════════════════════════════

class TurtleSim:
    """Lightweight turtle simulator that records line segments for rendering."""

    def __init__(self):
        self.x = 0.0
        self.y = 0.0
        self.heading = 0.0  # degrees, 0=East, 90=North (standard turtle)
        self.pen_down = True
        self.pen_color = "black"
        self.pen_size = 2
        self.segments = []  # [(x1, y1, x2, y2, color, width), ...]
        self.dots = []      # [(x, y, size, color), ...]

    def forward(self, dist):
        rad = math.radians(self.heading)
        nx = self.x + dist * math.cos(rad)
        ny = self.y + dist * math.sin(rad)
        if self.pen_down:
            self.segments.append((self.x, self.y, nx, ny,
                                  self.pen_color, self.pen_size))
        self.x, self.y = nx, ny

    def backward(self, dist):
        self.forward(-dist)

    def right(self, angle):
        self.heading -= angle

    def left(self, angle):
        self.heading += angle

    def penup(self):
        self.pen_down = False

    def pendown(self):
        self.pen_down = True

    def pencolor(self, color):
        self.pen_color = color

    def pensize(self, size):
        self.pen_size = size

    def goto(self, x, y):
        if self.pen_down:
            self.segments.append((self.x, self.y, x, y,
                                  self.pen_color, self.pen_size))
        self.x, self.y = float(x), float(y)

    def circle(self, radius, extent=360, steps=36):
        """Approximate circle with line segments."""
        step_angle = extent / steps
        step_len = 2 * math.pi * abs(radius) * (abs(extent) / 360) / steps
        sign = 1 if radius > 0 else -1
        for _ in range(steps):
            self.forward(step_len)
            self.left(sign * step_angle) if extent > 0 else self.right(sign * abs(step_angle))

    def dot(self, size=5, color=None):
        self.dots.append((self.x, self.y, size, color or self.pen_color))

    def render(self, title="", figsize=(4, 4)):
        """Render recorded segments to a matplotlib figure, return PNG bytes."""
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        import matplotlib.patches as patches

        fig, ax = plt.subplots(1, 1, figsize=figsize)

        if not self.segments and not self.dots:
            ax.text(0.5, 0.5, "(no drawing)", ha="center", va="center",
                    transform=ax.transAxes, fontsize=14, color="gray")
        else:
            for x1, y1, x2, y2, color, width in self.segments:
                ax.plot([x1, x2], [y1, y2], color=color,
                        linewidth=max(1, width * 0.8), solid_capstyle="round")
            for dx, dy, sz, color in self.dots:
                ax.plot(dx, dy, "o", color=color, markersize=sz)

        ax.set_aspect("equal")
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.axis("off")
        fig.tight_layout(pad=0.5)

        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=100, bbox_inches="tight",
                    facecolor="white", edgecolor="none")
        plt.close(fig)
        buf.seek(0)
        return buf.getvalue()


def run_turtle_sim(code_str):
    """Execute turtle code on TurtleSim and return the simulator instance."""
    sim = TurtleSim()

    # Build a safe namespace mapping turtle calls to our simulator
    class _Screen:
        def bgcolor(self, *a): pass
        def setup(self, *a, **kw): pass
        def title(self, *a): pass
        def tracer(self, *a): pass
        def update(self): pass

    class _TurtleProxy:
        def __init__(self, s): self._s = s
        def forward(self, d): self._s.forward(d)
        def fd(self, d): self._s.forward(d)
        def backward(self, d): self._s.backward(d)
        def bk(self, d): self._s.backward(d)
        def right(self, a): self._s.right(a)
        def rt(self, a): self._s.right(a)
        def left(self, a): self._s.left(a)
        def lt(self, a): self._s.left(a)
        def penup(self): self._s.penup()
        def pu(self): self._s.penup()
        def up(self): self._s.penup()
        def pendown(self): self._s.pendown()
        def pd(self): self._s.pendown()
        def down(self): self._s.pendown()
        def pencolor(self, c): self._s.pencolor(c)
        def color(self, c, *a): self._s.pencolor(c)
        def pensize(self, s): self._s.pensize(s)
        def width(self, s): self._s.pensize(s)
        def goto(self, x, y=None):
            if y is None: x, y = x
            self._s.goto(x, y)
        def setpos(self, x, y=None): self.goto(x, y)
        def setposition(self, x, y=None): self.goto(x, y)
        def circle(self, r, extent=360): self._s.circle(r, extent)
        def dot(self, size=5, color=None): self._s.dot(size, color)
        def speed(self, *a): pass
        def hideturtle(self): pass
        def ht(self): pass
        def showturtle(self): pass
        def st(self): pass
        def setheading(self, angle): self._s.heading = angle
        def seth(self, angle): self._s.heading = angle
        def heading(self): return self._s.heading
        def position(self): return (self._s.x, self._s.y)
        def pos(self): return (self._s.x, self._s.y)
        def xcor(self): return self._s.x
        def ycor(self): return self._s.y
        def begin_fill(self): pass
        def end_fill(self): pass
        def fillcolor(self, *a): pass
        def shape(self, *a): pass

    class _TurtleModule:
        def Turtle(self_m): return _TurtleProxy(sim)
        def Screen(self_m): return _Screen()
        def done(self_m): pass
        def mainloop(self_m): pass
        def exitonclick(self_m): pass

    mock_turtle = _TurtleModule()

    # Custom __import__ that intercepts "import turtle"
    _real_import = __builtins__.__import__ if hasattr(__builtins__, '__import__') else __import__

    def _mock_import(name, *args, **kwargs):
        if name == "turtle":
            return mock_turtle
        return _real_import(name, *args, **kwargs)

    # Strip "import turtle" lines and pre-inject the mock
    import re
    cleaned = re.sub(r'^\s*import\s+turtle\s*$', '', code_str, flags=re.MULTILINE)
    cleaned = re.sub(r'^\s*from\s+turtle\s+import\s+.*$', '', cleaned, flags=re.MULTILINE)

    ns = {"turtle": mock_turtle, "random": random, "math": math,
          "__builtins__": {"range": range, "len": len, "int": int,
                          "float": float, "str": str, "abs": abs,
                          "print": lambda *a, **kw: None,
                          "round": round, "min": min, "max": max,
                          "True": True, "False": False, "None": None,
                          "list": list, "tuple": tuple, "enumerate": enumerate,
                          "__import__": _mock_import}}
    try:
        exec(cleaned, ns)
    except Exception:
        pass
    return sim


def validate_syntax(code_str):
    """Check if generated Python code is syntactically valid."""
    try:
        compile(code_str, "<generated>", "exec")
        return True
    except SyntaxError:
        return False


def safe_exec(code_str):
    """Execute code and capture printed output. Returns (output_str, local_vars)."""
    import io
    import contextlib
    local_vars = {}
    f = io.StringIO()
    try:
        with contextlib.redirect_stdout(f):
            exec(code_str, {"__builtins__": __builtins__}, local_vars)
        return f.getvalue().rstrip("\n"), local_vars
    except Exception as e:
        return f"ERROR: {e}", local_vars


# ═══════════════════════════════════════════
# QUESTION GENERATORS (one per topic category)
# ═══════════════════════════════════════════

def gen_arithmetic():
    """Arithmetic multi-step computation (pattern: 2024 Q1, 2023 Q1, 2021 Q1, 2022 Q10)"""
    style = random.choice(["multi_step", "int_float_div", "precedence", "formula"])

    if style == "multi_step":
        # Pattern: 2021 Q1 (Squaring ID), 2022 Q10 (Exponentiation/Formula)
        x = random.randint(3, 15)
        m = random.randint(2, 5)
        a = random.randint(1, 10)
        d = random.randint(2, 4)
        s = random.randint(1, 8)

        code = f"""x = {x}
y = x * {m} + {a}
z = y // {d}
w = z - x % {s}
print(w)"""
        y = x * m + a
        z = y // d
        w = z - x % s
        answer = str(w)

        trace = [
            ["Step", "Expression", "Value"],
            ["x", str(x), str(x)],
            ["y", f"{x} * {m} + {a}", str(y)],
            ["z", f"{y} // {d}", str(z)],
            ["x % {0}".format(s), f"{x} % {s}", str(x % s)],
            ["w", f"{z} - {x % s}", str(w)],
        ]
        explanation = (
            f"`x = {x}`\n"
            f"`y = {x} * {m} + {a} = {y}`\n"
            f"`z = {y} // {d} = {z}` (integer division)\n"
            f"`w = {z} - ({x} % {s}) = {z} - {x % s} = **{w}**`"
        )

    elif style == "int_float_div":
        # Pattern: 2024 Q1 (Quadrillion Division), 2023 Q1 (Division Accuracy)
        a = random.randint(15, 50)
        b = random.randint(3, 9)
        code = f"""a = {a}
b = {b}
print(a // b)
print(a / b)
print(a % b)"""
        r1 = a // b
        r2 = a / b
        r3 = a % b
        answer = f"{r1}\n{r2}\n{r3}"

        trace = [
            ["Expression", "Operation", "Result"],
            [f"{a} // {b}", "Integer division", str(r1)],
            [f"{a} / {b}", "Float division", str(r2)],
            [f"{a} % {b}", "Modulo (remainder)", str(r3)],
        ]
        explanation = (
            f"`{a} // {b} = {r1}` (floor division)\n"
            f"`{a} / {b} = {r2}` (true division)\n"
            f"`{a} % {b} = {r3}` (remainder)\n\n"
            f"Note: `{a} = {b} * {r1} + {r3}`"
        )

    elif style == "precedence":
        # Order of operations with mixed operators
        a = random.randint(2, 8)
        b = random.randint(2, 6)
        c = random.randint(1, 5)
        d = random.randint(2, 4)
        e = random.randint(3, 9)

        code = f"""result = {a} + {b} * {c} - {e} // {d}
print(result)"""
        result = a + b * c - e // d
        answer = str(result)

        trace = [
            ["Step", "Operation (by precedence)", "Value"],
            ["1", f"{b} * {c}", str(b * c)],
            ["2", f"{e} // {d}", str(e // d)],
            ["3", f"{a} + {b * c} - {e // d}", str(result)],
        ]
        explanation = (
            f"Python follows operator precedence (PEMDAS):\n\n"
            f"1. `{b} * {c} = {b * c}` (multiplication first)\n"
            f"2. `{e} // {d} = {e // d}` (integer division)\n"
            f"3. `{a} + {b * c} - {e // d} = {result}`\n\n"
            f"Result: **{result}**"
        )

    else:  # formula
        # Pattern: 2022 Q10 (Exponentiation), 2024 Q7 (Cat Age Formula)
        x = random.randint(3, 12)
        code = f"""x = {x}
step1 = x ** 2
step2 = step1 + x * 3
step3 = step2 // 7
print(step3)
print(step2 % 7)"""
        step1 = x ** 2
        step2 = step1 + x * 3
        step3 = step2 // 7
        r2 = step2 % 7
        answer = f"{step3}\n{r2}"

        trace = [
            ["Variable", "Expression", "Value"],
            ["x", str(x), str(x)],
            ["step1", f"{x} ** 2", str(step1)],
            ["x * 3", f"{x} * 3", str(x * 3)],
            ["step2", f"{step1} + {x * 3}", str(step2)],
            ["step3", f"{step2} // 7", str(step3)],
            ["step2 % 7", f"{step2} % 7", str(r2)],
        ]
        explanation = (
            f"`step1 = {x}^2 = {step1}`\n"
            f"`step2 = {step1} + {x}*3 = {step2}`\n"
            f"`step3 = {step2} // 7 = {step3}`\n"
            f"`step2 % 7 = {step2} % 7 = {r2}`"
        )

    return {
        "topic": "Arithmetic",
        "marks": random.choice([4, 5, 6, 8]),
        "difficulty": random.choice(["Low", "Medium"]),
        "code": code,
        "question_text": "What does the program print? Enter the **exact output**.",
        "answer": answer,
        "answer_type": "text",
        "explanation": explanation,
        "trace_table": trace,
    }


def gen_random_max_min():
    """Random module max/min value (pattern: 2024 Demo Q3, 2021 Practice Q2)"""
    choose_max = random.choice([True, False])
    num_vars = random.randint(2, 4)
    var_names = ["a", "b", "c", "d"][:num_vars]
    ranges = []
    code_lines = ["import random"]
    for v in var_names:
        lo = random.randint(1, 10)
        hi = lo + random.randint(2, 15)
        ranges.append((lo, hi))
        code_lines.append(f"{v} = random.randint({lo}, {hi})")

    ops = random.choice([
        ("+", "-"),
        ("*", "-"),
        ("*", "+"),
        ("+", "+"),
    ])

    if num_vars == 2:
        expr = f"{var_names[0]} {ops[0]} {var_names[1]}"
    elif num_vars == 3:
        expr = f"{var_names[0]} {ops[0]} {var_names[1]} {ops[1]} {var_names[2]}"
    else:
        expr = f"{var_names[0]} {ops[0]} {var_names[1]} {ops[1]} {var_names[2]} + {var_names[3]}"

    code_lines.append(f"result = {expr}")
    code = "\n".join(code_lines)

    # Calculate answer
    if choose_max:
        target = "maximum"
        vals = []
        for i, (v, (lo, hi)) in enumerate(zip(var_names, ranges)):
            op_before = None
            if i == 0:
                vals.append(hi)  # maximize first
            else:
                # determine if this var is added or subtracted
                # simplified: check the expression structure
                if f"- {v}" in expr:
                    vals.append(lo)  # minimize subtracted terms
                else:
                    vals.append(hi)  # maximize added/multiplied terms
        # Actually compute properly
        env = {}
        for v, (lo, hi) in zip(var_names, ranges):
            env[v] = hi
        max_val = eval(expr, {}, env)
        for v, (lo, hi) in zip(var_names, ranges):
            env[v] = lo
        min_val = eval(expr, {}, env)
        # Try all combinations of min/max for each variable
        best = float('-inf')
        best_combo = {}
        for combo in range(2 ** num_vars):
            env = {}
            for i, (v, (lo, hi)) in enumerate(zip(var_names, ranges)):
                env[v] = hi if (combo >> i) & 1 else lo
            val = eval(expr, {}, env)
            if val > best:
                best = val
                best_combo = dict(env)
        answer = str(best)
    else:
        target = "minimum"
        best = float('inf')
        best_combo = {}
        for combo in range(2 ** num_vars):
            env = {}
            for i, (v, (lo, hi)) in enumerate(zip(var_names, ranges)):
                env[v] = hi if (combo >> i) & 1 else lo
            val = eval(expr, {}, env)
            if val < best:
                best = val
                best_combo = dict(env)
        answer = str(best)

    trace_rows = [["Variable", "Range", "Optimal Value"]]
    for v, (lo, hi) in zip(var_names, ranges):
        trace_rows.append([v, f"randint({lo}, {hi})", str(best_combo[v])])
    trace_rows.append(["result", expr, str(best)])

    return {
        "topic": "Random Module",
        "marks": random.choice([7, 8, 10]),
        "difficulty": random.choice(["Medium", "High"]),
        "code": code,
        "question_text": (
            f"After the following code is executed, what is the **{target} possible value** "
            f"for the variable `result`?\n\n"
            f"**Enter one integer.**"
        ),
        "answer": answer,
        "answer_type": "text",
        "explanation": (
            f"To find the {target}, we try all combinations of min/max for each variable:\n\n"
            + "\n".join(f"- `{v}` = {best_combo[v]} (from range {lo}-{hi})"
                        for v, (lo, hi) in zip(var_names, ranges))
            + f"\n\n`result = {expr}` = **{best}**"
        ),
        "trace_table": trace_rows,
    }


def gen_list_sum():
    """List + sum() (pattern: 2022 Final Q1)"""
    visible = [random.randint(50, 500) for _ in range(random.randint(2, 4))]
    total = random.randint(max(visible) + 100, sum(visible) + 800)
    hidden = total - sum(visible)

    items_str = ", ".join(str(v) for v in visible)
    code = f"numbers = [SEE_QUESTION, {items_str}]\nprint(sum(numbers))"

    return {
        "topic": "Lists",
        "marks": random.choice([4, 6, 8]),
        "difficulty": random.choice(["Low", "Medium"]),
        "code": code,
        "question_text": (
            f"For this question you need to know that `sum()` adds up the numbers in a list.\n\n"
            f"When you run the above program, it prints: **{total}**\n\n"
            f"What is the **integer number** which needs to replace `SEE_QUESTION`?"
        ),
        "answer": str(hidden),
        "answer_type": "text",
        "explanation": (
            f"We need: `SEE_QUESTION + {' + '.join(str(v) for v in visible)} = {total}`\n\n"
            f"`SEE_QUESTION = {total} - {' - '.join(str(v) for v in visible)} = **{hidden}**`"
        ),
        "trace_table": [
            ["Known values", "Sum of known", "Target total", "Missing value"],
            [items_str, str(sum(visible)), str(total), str(hidden)],
        ],
    }


def gen_string_slicing():
    """String slicing - multiple operations, negative indices (pattern: 2018 Q8, 2019 Q8, 2020 B-Q4, 2023 Q6)"""
    style = random.choice(["multi_slice", "negative_complex", "slice_concat", "count_and_slice"])

    if style == "multi_slice":
        # Pattern: 2019 Q8 (15 marks) — multiple print statements with different slices
        words = ["watermelon", "pineapple", "strawberry", "basketball", "programming"]
        word = random.choice(words)
        n = len(word)

        s1_start = random.randint(0, 3)
        s1_end = random.randint(s1_start + 3, n - 1)
        s2_neg = random.randint(-5, -2)
        s3_step = random.choice([2, 3])

        r1 = word[s1_start:s1_end]
        r2 = word[s2_neg:]
        r3 = word[::s3_step]

        code = f"""s = "{word}"
print(s[{s1_start}:{s1_end}])
print(s[{s2_neg}:])
print(s[::{s3_step}])"""
        answer = f"{r1}\n{r2}\n{r3}"

        idx_line = " ".join(f"`[{i}]='{c}'`" for i, c in enumerate(word))
        neg_line = " ".join(f"`[{i-n}]='{c}'`" for i, c in enumerate(word))

        trace = [
            ["Expression", "Indices", "Result"],
            [f"s[{s1_start}:{s1_end}]", f"positions {s1_start} to {s1_end-1}", r1],
            [f"s[{s2_neg}:]", f"position {n + s2_neg} to end", r2],
            [f"s[::{s3_step}]", f"every {s3_step}th char: {list(range(0, n, s3_step))}", r3],
        ]
        explanation = (
            f"String: `\"{word}\"` (length {n})\n\n"
            f"Positive indices: {idx_line}\n\n"
            f"1. `s[{s1_start}:{s1_end}]` = `\"{r1}\"`\n"
            f"2. `s[{s2_neg}:]` = last {abs(s2_neg)} chars = `\"{r2}\"`\n"
            f"3. `s[::{s3_step}]` = every {s3_step}th char = `\"{r3}\"`"
        )

    elif style == "negative_complex":
        # Pattern: 2018 Q8 (16 marks, "eat melon"), 2020 B-Q4 (10 marks)
        words = ["eat melon", "python is cool", "hello world", "data science"]
        word = random.choice(words)
        n = len(word)

        # Generate 3-4 complex slicing operations
        ops = []
        results = []

        # Slice with negative start and end
        ns = random.randint(-n + 1, -(n // 2))
        ne = random.randint(ns + 2, -1)
        ops.append(f"s[{ns}:{ne}]")
        results.append(word[ns:ne])

        # Reverse slice
        ops.append("s[::-1]")
        results.append(word[::-1])

        # Step with negative
        step = random.choice([-2, -3])
        ops.append(f"s[::{step}]")
        results.append(word[::step])

        code_lines = [f's = "{word}"']
        for op in ops:
            code_lines.append(f"print({op})")
        code = "\n".join(code_lines)
        answer = "\n".join(results)

        trace = [["Expression", "Result"]]
        for op, r in zip(ops, results):
            trace.append([op, r])

        explanation = (
            f"String: `\"{word}\"` (length {n})\n\n"
            + "\n".join(f"- `{op}` = `\"{r}\"`" for op, r in zip(ops, results))
        )

    elif style == "slice_concat":
        # Concatenation of sliced parts
        words = ["computer", "elephant", "mountain", "football"]
        word = random.choice(words)
        n = len(word)
        mid = n // 2

        code = f"""s = "{word}"
a = s[:{mid}]
b = s[{mid}:]
c = s[-1] + s[0]
print(a)
print(b)
print(a + c + b)"""
        a = word[:mid]
        b = word[mid:]
        c = word[-1] + word[0]
        answer = f"{a}\n{b}\n{a + c + b}"

        trace = [
            ["Variable", "Expression", "Value"],
            ["a", f"s[:{mid}]", a],
            ["b", f"s[{mid}:]", b],
            ["c", f"s[-1] + s[0]", c],
            ["a + c + b", f'"{a}" + "{c}" + "{b}"', a + c + b],
        ]
        explanation = (
            f"`s = \"{word}\"`\n\n"
            f"`a = s[:{mid}]` = `\"{a}\"`\n"
            f"`b = s[{mid}:]` = `\"{b}\"`\n"
            f"`c = s[-1] + s[0]` = `\"{word[-1]}\" + \"{word[0]}\"` = `\"{c}\"`\n"
            f"`a + c + b` = `\"{a + c + b}\"`"
        )

    else:  # count_and_slice — combines count() with slicing (2023 Q6)
        words = ["mississippi", "abracadabra", "programming", "entertainment"]
        word = random.choice(words)
        target = random.choice([c for c in set(word) if word.count(c) >= 2])
        sl_start = random.randint(0, 3)
        sl_end = random.randint(len(word) - 3, len(word))

        code = f"""s = "{word}"
print(s.count("{target}"))
print(s[{sl_start}:{sl_end}])
sub = s[{sl_start}:{sl_end}]
print(sub.count("{target}"))"""
        cnt1 = word.count(target)
        sub = word[sl_start:sl_end]
        cnt2 = sub.count(target)
        answer = f"{cnt1}\n{sub}\n{cnt2}"

        trace = [
            ["Expression", "Result"],
            [f's.count("{target}")', str(cnt1)],
            [f"s[{sl_start}:{sl_end}]", sub],
            [f'sub.count("{target}")', str(cnt2)],
        ]
        explanation = (
            f"`\"{word}\".count(\"{target}\")` = **{cnt1}**\n"
            f"`s[{sl_start}:{sl_end}]` = `\"{sub}\"`\n"
            f"`\"{sub}\".count(\"{target}\")` = **{cnt2}**"
        )

    return {
        "topic": "String Slicing",
        "marks": random.choice([8, 10, 15, 16]),
        "difficulty": "High",
        "code": code,
        "question_text": "What does the program print? Enter the **exact output** (one value per line).",
        "answer": answer,
        "answer_type": "text",
        "explanation": explanation,
        "trace_table": trace,
    }


def gen_conditionals():
    """Nested conditionals with variable modification (pattern: 2024 Q3, 2019 Q1, 2021 Q10)"""
    style = random.choice(["nested_modify", "cascading", "multi_variable"])

    if style == "nested_modify":
        # Pattern: 2024 Q3 (Nested Conditionals, 6 marks, High)
        x = random.randint(5, 25)
        y = random.randint(3, 15)
        t1 = random.randint(8, 18)
        t2 = random.randint(15, 30)
        add_v = random.randint(2, 10)
        sub_v = random.randint(1, 8)

        code = f"""x = {x}
y = {y}
if x > {t1}:
    y = y + x
    if y > {t2}:
        x = x - {sub_v}
    else:
        x = x + {add_v}
else:
    y = y - x
    x = x * 2
print(x)
print(y)"""

        # Trace
        ox, oy = x, y
        if x > t1:
            y = y + x
            if y > t2:
                x = x - sub_v
            else:
                x = x + add_v
        else:
            y = y - ox
            x = ox * 2
        answer = f"{x}\n{y}"

        trace = [
            ["Step", "Condition", "x", "y"],
            ["Start", "-", str(ox), str(oy)],
        ]
        # Re-trace
        cx, cy = ox, oy
        if ox > t1:
            cy = oy + ox
            trace.append([f"x > {t1}? True", f"y = y + x = {oy}+{ox}", str(cx), str(cy)])
            if cy > t2:
                cx = ox - sub_v
                trace.append([f"y > {t2}? True", f"x = x - {sub_v}", str(cx), str(cy)])
            else:
                cx = ox + add_v
                trace.append([f"y > {t2}? False", f"x = x + {add_v}", str(cx), str(cy)])
        else:
            cy = oy - ox
            cx = ox * 2
            trace.append([f"x > {t1}? False", f"y=y-x, x=x*2", str(cx), str(cy)])

        explanation = (
            f"Starting: x={ox}, y={oy}\n\n"
            f"{'x > ' + str(t1) + '? ' + str(ox > t1)}\n"
            f"Final: x={x}, y={y}"
        )

    elif style == "cascading":
        # Variables modified in branches affect later comparisons
        a = random.randint(10, 50)
        b = random.randint(10, 40)
        t1 = random.randint(20, 40)
        sub = random.randint(10, 25)
        add = random.randint(5, 15)

        code = f"""a = {a}
b = {b}
if a > b:
    a = a - {sub}
    if a < b:
        b = b + {add}
elif a == b:
    a = 0
else:
    b = 0
print(a + b)"""

        oa, ob = a, b
        if a > b:
            a = a - sub
            if a < b:
                b = b + add
        elif oa == ob:
            a = 0
        else:
            b = 0
        answer = str(a + b)

        trace = [
            ["Step", "Condition", "a", "b"],
            ["Start", "-", str(oa), str(ob)],
        ]
        ca, cb = oa, ob
        if oa > ob:
            ca = oa - sub
            trace.append([f"a > b? True", f"a = {oa} - {sub} = {ca}", str(ca), str(cb)])
            if ca < cb:
                cb = ob + add
                trace.append([f"a < b? True", f"b = {ob} + {add} = {cb}", str(ca), str(cb)])
            else:
                trace.append([f"a < b? False", "no change", str(ca), str(cb)])
        elif oa == ob:
            ca = 0
            trace.append([f"a == b? True", "a = 0", str(ca), str(cb)])
        else:
            cb = 0
            trace.append([f"else", "b = 0", str(ca), str(cb)])
        trace.append(["Output", f"a + b = {ca} + {cb}", "", str(ca + cb)])

        explanation = (
            f"Start: a={oa}, b={ob}\n\n"
            f"After conditionals: a={a}, b={b}\n"
            f"a + b = **{a + b}**"
        )

    else:  # multi_variable — track 3 variables through if/else
        x = random.randint(1, 10)
        y = random.randint(1, 10)
        z = random.randint(1, 10)
        code = f"""x = {x}
y = {y}
z = {z}
if x > y:
    z = z + x
    x = y
else:
    z = z + y
    y = x
if z > {x + y + z // 2}:
    print(z - x)
else:
    print(z + y)"""

        ox, oy, oz = x, y, z
        if x > y:
            z = z + x
            x = y
        else:
            z = z + y
            y = x
        threshold = ox + oy + oz // 2
        if z > threshold:
            answer = str(z - x)
        else:
            answer = str(z + y)

        trace = [
            ["Step", "x", "y", "z"],
            ["Start", str(ox), str(oy), str(oz)],
        ]
        cx, cy, cz = ox, oy, oz
        if ox > oy:
            cz = oz + ox
            cx = oy
            trace.append([f"x>y? True: z=z+x, x=y", str(cx), str(cy), str(cz)])
        else:
            cz = oz + oy
            cy = ox
            trace.append([f"x>y? False: z=z+y, y=x", str(cx), str(cy), str(cz)])
        trace.append([f"z > {threshold}? {cz > threshold}", str(cx), str(cy), str(cz)])
        trace.append(["Output", "", "", answer])

        explanation = (
            f"Start: x={ox}, y={oy}, z={oz}\n\n"
            f"After first if: x={x}, y={y}, z={z}\n"
            f"z > {threshold}? {z > threshold}\n"
            f"Output: **{answer}**"
        )

    return {
        "topic": "Conditionals",
        "marks": random.choice([6, 7, 8]),
        "difficulty": random.choice(["Medium", "High"]),
        "code": code,
        "question_text": "What does the program print? Enter the **exact output**.",
        "answer": answer,
        "answer_type": "text",
        "explanation": explanation,
        "trace_table": trace,
    }


def gen_modulo_cycling():
    """Modulo list cycling (pattern: 2022 Midterm Q4, 2024 Demo Q2)"""
    colors = random.sample(["black", "blue", "red", "green", "white", "yellow", "brown", "pink"], 4)
    n = len(colors)
    iterations = random.randint(6, 12)

    code_lines = [
        f'colors = {colors}',
        f'index = 0',
        f'',
        f'for i in range({iterations}):',
        f'    print(colors[index])',
        f'    index = (index + 1) % {n}',
    ]
    code = "\n".join(code_lines)

    output_lines = []
    idx = 0
    for i in range(iterations):
        output_lines.append(colors[idx])
        idx = (idx + 1) % n

    # Ask about a specific iteration
    ask_iter = random.randint(iterations - 3, iterations - 1)
    answer = output_lines[ask_iter]

    trace = [["Iteration (i)", "index before", "colors[index]", "index after"]]
    idx = 0
    for i in range(min(iterations, 8)):
        trace.append([str(i), str(idx), colors[idx], str((idx + 1) % n)])
        idx = (idx + 1) % n

    return {
        "topic": "Modulo Operator",
        "marks": random.choice([7, 8]),
        "difficulty": random.choice(["Medium", "High"]),
        "code": code,
        "question_text": (
            f"What is the **last** color printed by the program?\n\n"
            f"Enter the exact word."
        ),
        "answer": output_lines[-1],
        "answer_type": "text",
        "explanation": (
            f"The list has {n} colors. The index cycles: 0, 1, ..., {n-1}, 0, 1, ...\n"
            f"Using `(index + 1) % {n}` wraps around.\n\n"
            f"After {iterations} iterations, the last printed color is: **\"{output_lines[-1]}\"**"
        ),
        "trace_table": trace,
    }


def gen_function_trace():
    """Function trace — nested calls, global vars, persistence (pattern: 2022 Q11, 2018 Q2, 2021 Q8, 2022 Final Q6)"""
    style = random.choice(["nested_calls", "global_persistence", "multi_call", "chained"])

    if style == "nested_calls":
        # Pattern: 2022 Q11 (Nested Function Counting, 9 marks, High)
        a1 = random.randint(1, 5)
        m1 = random.randint(2, 4)
        a2 = random.randint(1, 3)
        test = random.randint(2, 8)

        code = f"""def f(x):
    return x + {a1}

def g(x):
    return f(x) * {m1}

def h(x):
    return g(x) + f(x) - {a2}

print(h({test}))"""

        f_val = test + a1
        g_val = f_val * m1
        h_val = g_val + f_val - a2
        answer = str(h_val)

        trace = [
            ["Call", "Expression", "Value"],
            [f"h({test})", f"calls g({test}) + f({test}) - {a2}", ""],
            [f"  g({test})", f"calls f({test}) * {m1}", ""],
            [f"    f({test})", f"{test} + {a1}", str(f_val)],
            [f"  g({test})", f"{f_val} * {m1}", str(g_val)],
            [f"  f({test})", f"{test} + {a1}", str(f_val)],
            [f"h({test})", f"{g_val} + {f_val} - {a2}", str(h_val)],
        ]
        explanation = (
            f"Tracing `h({test})`:\n\n"
            f"1. `f({test})` = {test} + {a1} = {f_val}\n"
            f"2. `g({test})` = f({test}) * {m1} = {f_val} * {m1} = {g_val}\n"
            f"3. `h({test})` = g({test}) + f({test}) - {a2} = {g_val} + {f_val} - {a2} = **{h_val}**"
        )

    elif style == "global_persistence":
        # Pattern: 2018 Q2 (Function Variable Persistence, "Girlfriends count")
        start = random.randint(0, 3)
        inc = random.randint(1, 3)
        n_calls = random.randint(2, 4)

        code_lines = [f"count = {start}", "", f"def increment():", f"    global count",
                      f"    count = count + {inc}", f"    return count", ""]
        results = []
        val = start
        for i in range(n_calls):
            val += inc
            results.append(val)
            code_lines.append(f"print(increment())")
        code_lines.append("print(count)")
        code = "\n".join(code_lines)
        answer = "\n".join(str(r) for r in results) + f"\n{val}"

        trace = [["Call #", "count before", f"count + {inc}", "returns"]]
        cv = start
        for i in range(n_calls):
            trace.append([str(i + 1), str(cv), str(cv + inc), str(cv + inc)])
            cv += inc
        trace.append(["final print", "", "", str(cv)])

        explanation = (
            f"Global variable `count` starts at {start}.\n"
            f"Each call to `increment()` adds {inc} and returns the new value.\n\n"
            + "\n".join(f"- Call {i+1}: count = {start + inc * (i+1)}" for i in range(n_calls))
            + f"\n\nFinal `count` = **{val}**"
        )

    elif style == "multi_call":
        # Pattern: 2022 Final Q6 (Step-by-Step Computation)
        a = random.randint(2, 5)
        b = random.randint(1, 4)
        x1 = random.randint(2, 8)
        x2 = random.randint(2, 8)

        code = f"""def compute(x, y):
    return x * y + x

a = compute({x1}, {a})
b = compute({x2}, {b})
print(a)
print(b)
print(compute(a, b))"""

        ra = x1 * a + x1
        rb = x2 * b + x2
        rc = ra * rb + ra
        answer = f"{ra}\n{rb}\n{rc}"

        trace = [
            ["Call", "x", "y", "x*y+x", "Result"],
            [f"compute({x1},{a})", str(x1), str(a), f"{x1}*{a}+{x1}", str(ra)],
            [f"compute({x2},{b})", str(x2), str(b), f"{x2}*{b}+{x2}", str(rb)],
            [f"compute({ra},{rb})", str(ra), str(rb), f"{ra}*{rb}+{ra}", str(rc)],
        ]
        explanation = (
            f"`compute(x, y)` returns `x * y + x`\n\n"
            f"1. `compute({x1}, {a})` = {x1}*{a}+{x1} = {ra}\n"
            f"2. `compute({x2}, {b})` = {x2}*{b}+{x2} = {rb}\n"
            f"3. `compute({ra}, {rb})` = {ra}*{rb}+{ra} = **{rc}**"
        )

    else:  # chained — function modifying and returning, used in expression
        m = random.randint(2, 4)
        a = random.randint(1, 5)
        test = random.randint(3, 10)

        code = f"""def double(n):
    return n * {m}

def add(n):
    return n + {a}

x = {test}
x = double(x)
x = add(x)
x = double(x)
print(x)"""

        x = test
        x = x * m
        x = x + a
        x = x * m
        answer = str(x)

        trace = [
            ["Step", "Function", "Input", "Output", "x"],
            ["Start", "-", "-", "-", str(test)],
            ["1", f"double({test})", str(test), str(test * m), str(test * m)],
            ["2", f"add({test * m})", str(test * m), str(test * m + a), str(test * m + a)],
            ["3", f"double({test * m + a})", str(test * m + a), str((test * m + a) * m), str((test * m + a) * m)],
        ]
        explanation = (
            f"Starting x = {test}\n\n"
            f"1. `double({test})` = {test} * {m} = {test * m}\n"
            f"2. `add({test * m})` = {test * m} + {a} = {test * m + a}\n"
            f"3. `double({test * m + a})` = {test * m + a} * {m} = **{x}**"
        )

    return {
        "topic": "Functions",
        "marks": random.choice([7, 8, 9]),
        "difficulty": random.choice(["Medium", "High"]),
        "code": code,
        "question_text": "What does the program print? Enter the **exact output**.",
        "answer": answer,
        "answer_type": "text",
        "explanation": explanation,
        "trace_table": trace,
    }


def gen_nested_loop_count():
    """Nested loop counting — while loops, dependent bounds (pattern: 2023 Q8, 2019 Q2, 2021 Q9)"""
    style = random.choice(["nested_while", "dependent_inner", "hello_counting", "conditional_count"])

    if style == "nested_while":
        # Pattern: 2023 Q8 (Multiple Nested While Loops, 9 marks, High)
        outer_limit = random.randint(2, 4)
        inner_mult = random.randint(1, 2)

        code = f"""i = 1
count = 0
while i <= {outer_limit}:
    j = 1
    while j <= i * {inner_mult}:
        count = count + 1
        j = j + 1
    i = i + 1
print(count)"""

        count = 0
        trace = [["i", "j range", "iterations", "count after"]]
        for i in range(1, outer_limit + 1):
            inner_iters = i * inner_mult
            count += inner_iters
            trace.append([str(i), f"1 to {inner_iters}", str(inner_iters), str(count)])

        answer = str(count)
        explanation = (
            f"Outer: i goes from 1 to {outer_limit}\n"
            f"Inner: j goes from 1 to i*{inner_mult}\n\n"
            + "\n".join(f"- i={i}: inner runs {i*inner_mult} times" for i in range(1, outer_limit + 1))
            + f"\n\nTotal: **{count}**"
        )

    elif style == "dependent_inner":
        # Inner loop depends on outer variable (triangle pattern)
        n = random.randint(4, 7)
        code = f"""total = 0
for i in range({n}):
    for j in range(i, {n}):
        total = total + 1
print(total)"""

        total = sum(n - i for i in range(n))
        trace = [["i", f"j range (i to {n-1})", "# iterations", "total"]]
        t = 0
        for i in range(n):
            iters = n - i
            t += iters
            trace.append([str(i), f"{i} to {n-1}", str(iters), str(t)])

        answer = str(total)
        explanation = (
            f"For each i, j runs from i to {n-1}:\n\n"
            + "\n".join(f"- i={i}: {n-i} iterations" for i in range(n))
            + f"\n\nTotal: {' + '.join(str(n-i) for i in range(n))} = **{total}**"
        )

    elif style == "hello_counting":
        # Pattern: 2019 Q2 (Nested Loops Hello Counting)
        outer = random.randint(3, 5)
        inner = random.randint(2, 4)
        word = random.choice(["Hello", "Hi", "Yes", "OK"])

        code = f"""for i in range(1, {outer + 1}):
    for j in range({inner}):
        if (i + j) % 2 == 0:
            print("{word}")"""

        count = 0
        trace = [["i", "j", "i+j", "(i+j)%2==0?", "prints?"]]
        for i in range(1, outer + 1):
            for j in range(inner):
                hits = (i + j) % 2 == 0
                if hits:
                    count += 1
                if len(trace) <= 16:
                    trace.append([str(i), str(j), str(i+j), str(hits),
                                  "Yes" if hits else "No"])

        answer = str(count)
        explanation = (
            f"Print \"{word}\" when `(i + j) % 2 == 0`:\n"
            f"i from 1 to {outer}, j from 0 to {inner - 1}\n\n"
            f"Total prints: **{count}**"
        )

    else:  # conditional_count — nested with conditional accumulation
        n = random.randint(3, 5)
        m = random.randint(3, 5)
        mod = random.randint(2, 3)

        code = f"""count = 0
for i in range({n}):
    for j in range({m}):
        if i + j < {n}:
            count = count + 1
print(count)"""

        count = 0
        trace = [["i", "j", f"i+j < {n}?", "count"]]
        for i in range(n):
            for j in range(m):
                hits = i + j < n
                if hits:
                    count += 1
                if len(trace) <= 16:
                    trace.append([str(i), str(j), str(hits), str(count)])

        answer = str(count)
        explanation = (
            f"Count when `i + j < {n}` for i in range({n}), j in range({m}):\n\n"
            f"Total: **{count}**"
        )

    return {
        "topic": "Nested Loops",
        "marks": random.choice([7, 8, 9, 10]),
        "difficulty": random.choice(["Medium", "High"]),
        "code": code,
        "question_text": "What does the program print? **Enter one integer.**",
        "answer": answer,
        "answer_type": "text",
        "explanation": explanation,
        "trace_table": trace,
    }


def gen_while_loop_list():
    """While loop with list operations (pattern: 2023 Q5 Voting, 2020 A-Q1 List Modification)"""
    style = random.choice(["voting_logic", "list_modify", "accumulate_condition", "pop_append"])

    if style == "voting_logic":
        # Pattern: 2023 Q5 (Lists, Append, While Loop, Voting Logic)
        votes = [random.randint(1, 9) for _ in range(random.randint(6, 8))]
        threshold = random.randint(3, 6)

        code = f"""votes = {votes}
result = []
i = 0
while i < len(votes):
    if votes[i] >= {threshold}:
        result.append(votes[i])
    i = i + 1
print(result)
print(len(result))"""

        result = [v for v in votes if v >= threshold]
        answer = f"{result}\n{len(result)}"

        trace = [["i", f"votes[i]", f">= {threshold}?", "result"]]
        res = []
        for i, v in enumerate(votes):
            if v >= threshold:
                res.append(v)
            trace.append([str(i), str(v), str(v >= threshold), str(list(res))])

        explanation = (
            f"Filter votes >= {threshold} from {votes}:\n"
            f"Passing: {result}\n"
            f"Count: **{len(result)}**"
        )

    elif style == "list_modify":
        # Pattern: 2020 A-Q1 (List Modification, While Loop, 10 marks)
        data = [random.randint(10, 50) for _ in range(5)]
        threshold = random.randint(20, 35)

        code = f"""data = {data}
i = 0
while i < len(data):
    if data[i] < {threshold}:
        data[i] = data[i] * 2
    else:
        data[i] = data[i] - {random.randint(5, 15)}
    i = i + 1
print(data)"""

        # Parse the subtraction value from the generated code
        sub_val = int(code.split("data[i] - ")[1].split("\n")[0])
        result = []
        trace = [["i", "data[i]", f"< {threshold}?", "new value"]]
        for i, v in enumerate(data):
            if v < threshold:
                nv = v * 2
                trace.append([str(i), str(v), "True: *2", str(nv)])
            else:
                nv = v - sub_val
                trace.append([str(i), str(v), f"False: -{sub_val}", str(nv)])
            result.append(nv)

        answer = str(result)
        explanation = (
            f"For each element: if < {threshold}, double it; else subtract {sub_val}.\n\n"
            + "\n".join(f"- data[{i}] = {data[i]} -> {result[i]}" for i in range(len(data)))
            + f"\n\nResult: **{result}**"
        )

    elif style == "accumulate_condition":
        # While loop with accumulation until condition
        limit = random.randint(30, 80)
        step = random.randint(3, 8)

        code = f"""total = 0
count = 0
i = {step}
while total < {limit}:
    total = total + i
    count = count + 1
    i = i + {step}
print(count)
print(total)"""

        total = 0
        count = 0
        i = step
        trace = [["iteration", "i", "total before", "total after", "count"]]
        while total < limit:
            total += i
            count += 1
            trace.append([str(count), str(i), str(total - i), str(total), str(count)])
            i += step
        answer = f"{count}\n{total}"

        explanation = (
            f"i starts at {step} and increases by {step} each iteration.\n"
            f"total accumulates until >= {limit}.\n\n"
            f"Took **{count}** iterations, final total = **{total}**"
        )

    else:  # pop_append
        data = list(range(1, random.randint(5, 7)))
        n_ops = random.randint(3, 4)

        code_lines = [f"data = {data}"]
        trace = [["Operation", "data after"]]
        trace.append(["initial", str(list(data))])
        state = list(data)
        for _ in range(n_ops):
            op = random.choice(["pop0", "pop_last", "append_sum"])
            if op == "pop0" and len(state) > 2:
                code_lines.append("data.pop(0)")
                state.pop(0)
            elif op == "pop_last" and len(state) > 2:
                code_lines.append("data.pop()")
                state.pop()
            else:
                val = state[-1] + state[0]
                code_lines.append(f"data.append(data[-1] + data[0])")
                state.append(val)
            trace.append([code_lines[-1], str(list(state))])

        code_lines.append("print(data)")
        code_lines.append("print(len(data))")
        code = "\n".join(code_lines)
        answer = f"{state}\n{len(state)}"

        explanation = (
            "Tracing list operations:\n\n"
            + "\n".join(f"- {trace[i+1][0]} -> {trace[i+1][1]}" for i in range(len(trace) - 1))
            + f"\n\nFinal: **{state}**, length **{len(state)}**"
        )

    return {
        "topic": "While Loop",
        "marks": random.choice([7, 8, 10]),
        "difficulty": random.choice(["Medium", "High"]),
        "code": code,
        "question_text": "What does the program print? Enter the **exact output**.",
        "answer": answer,
        "answer_type": "text",
        "explanation": explanation,
        "trace_table": trace,
    }


def gen_boolean_logic():
    """Boolean logic — complex operators, precedence, chains (pattern: 2022 Q7, 2023 Q2-Q3)"""
    style = random.choice(["complex_ops", "comparison_chain", "assignment_chain", "precedence"])

    if style == "complex_ops":
        # Pattern: 2022 Q7 (Boolean Logic Complex Operators, 8 marks)
        a = random.randint(2, 10)
        b = random.randint(2, 10)
        c = random.randint(2, 10)

        code = f"""a = {a}
b = {b}
c = {c}
x = a > b and b < c
y = not (a > c) or b == {b}
z = a >= {a} and not (b > c)
print(x)
print(y)
print(z)"""
        x = a > b and b < c
        y = not (a > c) or b == b
        z = a >= a and not (b > c)
        answer = f"{x}\n{y}\n{z}"

        trace = [
            ["Expression", "Evaluation", "Result"],
            [f"a > b", f"{a} > {b} = {a > b}", ""],
            [f"b < c", f"{b} < {c} = {b < c}", ""],
            [f"x = a>b and b<c", f"{a > b} and {b < c}", str(x)],
            [f"a > c", f"{a} > {c} = {a > c}", ""],
            [f"not (a > c)", f"not {a > c} = {not (a > c)}", ""],
            [f"y = not(a>c) or b=={b}", f"{not (a > c)} or True", str(y)],
            [f"b > c", f"{b} > {c} = {b > c}", ""],
            [f"z = a>={a} and not(b>c)", f"True and {not (b > c)}", str(z)],
        ]
        explanation = (
            f"a={a}, b={b}, c={c}\n\n"
            f"x = ({a}>{b})={a>b} and ({b}<{c})={b<c} => **{x}**\n"
            f"y = not({a}>{c})={not(a>c)} or ({b}=={b})=True => **{y}**\n"
            f"z = ({a}>={a})=True and not({b}>{c})={not(b>c)} => **{z}**"
        )

    elif style == "comparison_chain":
        # Pattern: 2023 Q2 (Precision Comparison)
        a = round(random.uniform(0.1, 0.5), 1)
        b = round(random.uniform(0.1, 0.5), 1)
        c = round(a + b, 2)  # might have float precision issue

        code = f"""a = {a}
b = {b}
c = a + b
print(c)
print(c == {c})
print(round(c, 1) == round({c}, 1))"""

        actual_c = a + b
        eq1 = actual_c == c
        eq2 = round(actual_c, 1) == round(c, 1)
        answer = f"{actual_c}\n{eq1}\n{eq2}"

        trace = [
            ["Expression", "Value"],
            [f"a + b", str(actual_c)],
            [f"c == {c}", str(eq1)],
            [f"round(c,1) == round({c},1)", str(eq2)],
        ]
        explanation = (
            f"Float arithmetic: {a} + {b} = {actual_c}\n"
            f"Due to float precision, c == {c} is **{eq1}**\n"
            f"But rounded comparison is **{eq2}**"
        )

    elif style == "assignment_chain":
        # Pattern: 2023 Q3 (Variable Assignment, Logical Not)
        p = random.choice([True, False])
        q_init = random.choice([True, False])

        code = f"""p = {p}
q = {q_init}
r = not p
s = p and q
t = r or s
q = not t
print(p, q)
print(r, s, t)"""

        r = not p
        s = p and q_init
        t = r or s
        q = not t
        answer = f"{p} {q}\n{r} {s} {t}"

        trace = [
            ["Variable", "Expression", "Value"],
            ["p", str(p), str(p)],
            ["q (initial)", str(q_init), str(q_init)],
            ["r", f"not {p}", str(r)],
            ["s", f"{p} and {q_init}", str(s)],
            ["t", f"{r} or {s}", str(t)],
            ["q (updated)", f"not {t}", str(q)],
        ]
        explanation = (
            f"p={p}, q={q_init}\n"
            f"r = not {p} = {r}\n"
            f"s = {p} and {q_init} = {s}\n"
            f"t = {r} or {s} = {t}\n"
            f"q = not {t} = {q}\n\n"
            f"Output: `{p} {q}` and `{r} {s} {t}`"
        )

    else:  # precedence — and before or
        a = random.choice([True, False])
        b = random.choice([True, False])
        c = random.choice([True, False])

        code = f"""a = {a}
b = {b}
c = {c}
print(a or b and c)
print(not a or b)
print(not (a or b))
print(a and b or c and not a)"""

        r1 = a or (b and c)  # and before or
        r2 = (not a) or b    # not before or
        r3 = not (a or b)
        r4 = (a and b) or (c and (not a))
        answer = f"{r1}\n{r2}\n{r3}\n{r4}"

        trace = [
            ["Expression", "Precedence", "Result"],
            [f"a or b and c", f"{a} or ({b} and {c})={b and c}", str(r1)],
            [f"not a or b", f"(not {a})={not a} or {b}", str(r2)],
            [f"not (a or b)", f"not ({a} or {b})={a or b}", str(r3)],
            [f"a and b or c and not a",
             f"({a} and {b})={a and b} or ({c} and {not a})={c and not a}", str(r4)],
        ]
        explanation = (
            f"a={a}, b={b}, c={c}\n\n"
            f"Precedence: `not` > `and` > `or`\n\n"
            f"1. `a or b and c` = {a} or ({b} and {c}) = {a} or {b and c} = **{r1}**\n"
            f"2. `not a or b` = {not a} or {b} = **{r2}**\n"
            f"3. `not (a or b)` = not {a or b} = **{r3}**\n"
            f"4. `a and b or c and not a` = {a and b} or {c and not a} = **{r4}**"
        )

    return {
        "topic": "Boolean Logic",
        "marks": random.choice([6, 7, 8]),
        "difficulty": random.choice(["Medium", "High"]),
        "code": code,
        "question_text": "What does the program print? Enter the **exact output**.",
        "answer": answer,
        "answer_type": "text",
        "explanation": explanation,
        "trace_table": trace,
    }


def gen_math_module():
    """Math module usage (pattern: 2024 Q5, 2023 Q1-Q2)"""
    style = random.choice(["area", "precision"])

    if style == "area":
        radius = random.randint(3, 15)
        code = f"""import math
r = {radius}
area = math.pi * r ** 2
print(round(area, 2))"""
        answer = str(round(math.pi * radius ** 2, 2))
        explanation = (
            f"`math.pi = {math.pi}`\n"
            f"`area = {math.pi} * {radius}^2 = {math.pi} * {radius**2} = {math.pi * radius**2}`\n"
            f"`round(..., 2) = **{answer}**`"
        )
        trace = [
            ["Step", "Expression", "Value"],
            ["r", str(radius), str(radius)],
            ["r ** 2", f"{radius} ** 2", str(radius ** 2)],
            ["math.pi * r**2", f"{math.pi:.6f} * {radius**2}", f"{math.pi * radius**2:.6f}"],
            ["round(..., 2)", "", answer],
        ]
    else:
        a = random.randint(200, 500)
        b = random.randint(50, 150)
        val = a / b
        code = f"""import math
approx = {a} / {b}
accurate = math.pi
print(round(approx, 4))
print(round(accurate, 4))"""
        answer = f"{round(val, 4)}\n{round(math.pi, 4)}"
        explanation = (
            f"`{a} / {b} = {val}`\n"
            f"`round({val}, 4) = {round(val, 4)}`\n"
            f"`math.pi = {math.pi}`\n"
            f"`round({math.pi}, 4) = {round(math.pi, 4)}`"
        )
        trace = [
            ["Expression", "Value"],
            [f"{a} / {b}", str(val)],
            [f"round(approx, 4)", str(round(val, 4))],
            ["math.pi", str(math.pi)],
            ["round(accurate, 4)", str(round(math.pi, 4))],
        ]

    return {
        "topic": "Math Module",
        "marks": 6,
        "difficulty": "Medium",
        "code": code,
        "question_text": "What does the program print? Enter the **exact output**.",
        "answer": answer,
        "answer_type": "text",
        "explanation": explanation,
        "trace_table": trace,
    }


def gen_range_function():
    """range() counting or reverse (pattern: 2022 Midterm Q2, 2022 Final Q2)"""
    style = random.choice(["count", "reverse"])

    if style == "count":
        start = random.randint(0, 1000)
        stop = random.randint(-10000, start - 100)
        step = -random.randint(50, 200)
        count = len(list(range(start, stop, step)))

        code = f"range({start}, {stop}, {step})"
        answer = str(count)

        return {
            "topic": "range() Function",
            "marks": 6,
            "difficulty": "Medium",
            "code": code,
            "question_text": (
                f"Here is a range command:\n\n`range({start}, {stop}, {step})`\n\n"
                f"When the command is executed, **how many numbers** are generated? "
                f"Enter an integer."
            ),
            "answer": answer,
            "answer_type": "text",
            "explanation": (
                f"Starting from {start}, going down by {abs(step)} each time, until reaching {stop}.\n\n"
                f"Formula: `ceil(({stop} - {start}) / {step})` if positive, or equivalent.\n"
                f"`len(list(range({start}, {stop}, {step})))` = **{count}**"
            ),
            "trace_table": [
                ["Start", "Stop", "Step", "Count"],
                [str(start), str(stop), str(step), str(count)],
            ],
        }
    else:
        start = random.randint(1, 10)
        stop = random.randint(start + 30, start + 100)
        step = random.randint(2, 5)
        fwd = list(range(start, stop, step))
        rev = list(reversed(fwd))
        rev_start = fwd[-1]
        rev_stop = fwd[0] - step
        rev_step = -step

        code = f"range({start}, {stop}, {step})"

        return {
            "topic": "range() Function",
            "marks": 5,
            "difficulty": "Medium",
            "code": code,
            "question_text": (
                f"Here is a range command: `range({start}, {stop}, {step})`\n\n"
                f"How would you use range to generate **exactly the same numbers in the opposite order**?\n\n"
                f"Your answer must be a `range()` command which uses 3 integer numbers."
            ),
            "answer": f"range({rev_start}, {rev_stop}, {-step})",
            "answer_type": "text",
            "explanation": (
                f"Original: `range({start}, {stop}, {step})` produces first={fwd[0]}, last={fwd[-1]}\n\n"
                f"Reversed: start from last ({fwd[-1]}), go backwards by {step}, "
                f"stop before {fwd[0] - step}.\n\n"
                f"Answer: **`range({rev_start}, {rev_stop}, {-step})`**"
            ),
            "trace_table": [
                ["Direction", "Start", "Stop", "Step", "First 5 values"],
                ["Forward", str(start), str(stop), str(step), str(fwd[:5])],
                ["Reverse", str(rev_start), str(rev_stop), str(-step), str(rev[:5])],
            ],
        }


def gen_pattern_printing():
    """Pattern printing with nested loops (pattern: 2022 Final Q7)"""
    size = random.randint(4, 6)
    char = random.choice(["#", "*", "X", "@"])

    pattern_type = random.choice(["right_triangle", "square_border"])

    if pattern_type == "right_triangle":
        code = f"""for row in range({size}):
    for col in range(row + 1):
        print("{char}", end="")
    print()"""
        lines = []
        for row in range(size):
            lines.append(char * (row + 1))
        output = "\n".join(lines)

        return {
            "topic": "Pattern/Grid",
            "marks": 6,
            "difficulty": "Medium",
            "code": code,
            "question_text": (
                f"What pattern does the program produce? "
                f"How many `{char}` characters are printed in total? **Enter one integer.**"
            ),
            "answer": str(sum(range(1, size + 1))),
            "answer_type": "text",
            "explanation": (
                f"Row 0: {1} char, Row 1: {2} chars, ..., Row {size-1}: {size} chars\n\n"
                f"Total: 1+2+...+{size} = **{sum(range(1, size+1))}**\n\n"
                f"Pattern:\n```\n{output}\n```"
            ),
            "trace_table": [
                ["Row", "Columns (0 to row)", f"# of '{char}'"],
            ] + [[str(r), f"0..{r}", str(r + 1)] for r in range(size)],
        }
    else:
        code = f"""for row in range({size}):
    for col in range({size}):
        if row == 0 or row == {size - 1} or col == 0 or col == {size - 1}:
            print("{char}", end="")
        else:
            print(" ", end="")
    print()"""
        border_count = size * 4 - 4

        return {
            "topic": "Pattern/Grid",
            "marks": 7,
            "difficulty": "High",
            "code": code,
            "question_text": (
                f"How many `{char}` characters are printed in total? **Enter one integer.**"
            ),
            "answer": str(border_count),
            "answer_type": "text",
            "explanation": (
                f"This prints a {size}x{size} border (hollow square).\n\n"
                f"Top row: {size}, Bottom row: {size}, Left/Right sides: 2 x ({size}-2) = {2*(size-2)}\n"
                f"Total: {size} + {size} + {2*(size-2)} = **{border_count}**"
            ),
            "trace_table": [
                ["Part", "Count"],
                ["Top row", str(size)],
                ["Bottom row", str(size)],
                ["Left side (middle)", str(size - 2)],
                ["Right side (middle)", str(size - 2)],
                ["Total", str(border_count)],
            ],
        }


def gen_debugging():
    """Find the bug — logic errors, off-by-one, wrong ops (pattern: 2022 Q8, 2023 Q7, 2020 A-Q5)"""
    style = random.choice(["assign_vs_compare", "logic_error", "off_by_one", "accumulator_bug"])

    if style == "assign_vs_compare":
        # Classic = vs == bug (2022 Q8 Passcode Validation)
        passcodes = random.sample(["1234", "0000", "1111", "4444", "9999"], 3)
        bug_line = random.choice([5, 6])

        if bug_line == 5:
            code = f"""1  bad_passcodes = {passcodes}
2  entered = input("Enter passcode: ")
3  result = "Good passcode"
4  for p in bad_passcodes:
5      if p = entered:
6          result = "Bad passcode!"
7  print(result)"""
            answer = "5"
            explanation = (
                "Line 5: `=` (assignment) instead of `==` (comparison).\n\n"
                "**Fix:** `if p = entered:` -> `if p == entered:`"
            )
        else:
            code = f"""1  bad_passcodes = {passcodes}
2  entered = input("Enter passcode: ")
3  result = "Good passcode"
4  for p in bad_passcodes:
5      if p == entered:
6          result == "Bad passcode!"
7  print(result)"""
            answer = "6"
            explanation = (
                "Line 6: `==` (comparison) instead of `=` (assignment).\n"
                "`result == \"Bad passcode!\"` evaluates but doesn't assign.\n\n"
                "**Fix:** `result == \"Bad passcode!\"` -> `result = \"Bad passcode!\"`"
            )

    elif style == "logic_error":
        # Pattern: 2023 Q7 (Logic Debugging) — wrong condition
        threshold = random.randint(50, 80)
        code = f"""1  scores = [85, 42, 91, 67, 38, 73]
2  passed = 0
3  failed = 0
4  for score in scores:
5      if score > {threshold}:
6          passed = passed + 1
7      if score < {threshold}:
8          failed = failed + 1
9  print(passed, failed)"""

        # Bug: lines 5 and 7 use > and < but miss the == case
        # Check if any score == threshold
        scores = [85, 42, 91, 67, 38, 73]
        has_exact = threshold in scores
        if has_exact:
            answer = "7"
            explanation = (
                f"Lines 5 and 7: scores equal to {threshold} are neither counted as passed nor failed.\n"
                f"Line 7 should use `<= {threshold}` or line 5 should use `>= {threshold}`.\n\n"
                f"**Fix:** Line 7: `if score < {threshold}:` -> `if score <= {threshold}:` "
                f"(or use elif/else)"
            )
        else:
            # Make it a different bug: should use elif
            answer = "7"
            explanation = (
                f"Line 7: should use `elif` instead of `if`. With two separate `if` statements, "
                f"every score is checked twice. While the output may be correct in this case, "
                f"the logic is inefficient and could cause bugs if conditions overlap.\n\n"
                f"**Fix:** Line 7: `if` -> `elif` (or `else:`)"
            )

    elif style == "off_by_one":
        # Range off by one
        n = random.randint(5, 8)
        code = f"""1  total = 0
2  for i in range(1, {n}):
3      total = total + i
4  print("Sum of 1 to {n}:", total)"""
        # Bug: range(1, n) goes to n-1, not n
        answer = "2"
        explanation = (
            f"Line 2: `range(1, {n})` produces 1 to {n-1}, missing {n}.\n"
            f"The code claims to sum 1 to {n}, but gets {sum(range(1, n))} instead of {sum(range(1, n+1))}.\n\n"
            f"**Fix:** `range(1, {n})` -> `range(1, {n + 1})`"
        )

    else:  # accumulator_bug
        items = random.sample(["apple", "banana", "cherry", "date", "elderberry"], 4)
        target_char = random.choice(["a", "e"])
        code = f"""1  fruits = {items}
2  count = 0
3  for fruit in fruits:
4      for ch in fruit:
5          if ch == "{target_char}":
6              count = count + 1
7      print(count)"""
        # Bug: count is not reset between fruits, AND print is inside the outer loop
        # The question is: which line has the bug?
        # Actually the "bug" depends on intent. Let's frame it:
        answer = "7"
        explanation = (
            "Line 7: `print(count)` is inside the loop, printing after each fruit.\n"
            "If the intent is to print the total count of all '" + target_char + "' characters, "
            "the print should be outside the loop (unindented).\n\n"
            "**Fix:** Unindent `print(count)` to be outside the for loop."
        )

    return {
        "topic": "Debugging",
        "marks": random.choice([6, 7, 8, 10]),
        "difficulty": random.choice(["Medium", "High"]),
        "code": code,
        "question_text": (
            "This code has a bug. **Which line needs to be edited?** Enter the line number."
        ),
        "answer": answer,
        "answer_type": "text",
        "explanation": explanation,
        "trace_table": [
            ["Line", "Issue"],
            [answer, "See explanation"],
        ],
    }


def gen_indentation():
    """Indentation / code structure (pattern: 2024 Q8)"""
    indent_size = random.choice([2, 4])
    levels = random.randint(2, 4)

    lines = [f"x = {random.randint(1, 10)}"]
    current_indent = 0
    for lv in range(levels):
        lines.append(" " * (indent_size * (lv + 1)) + f"if x > {random.randint(0, 5)}:")
        lines.append(" " * (indent_size * (lv + 2)) + f"print({lv + 1})")

    code = "\n".join(lines)
    answer = str(indent_size)

    return {
        "topic": "Indentation",
        "marks": random.choice([5, 7]),
        "difficulty": random.choice(["Medium", "High"]),
        "code": code,
        "question_text": (
            "Look at the code structure carefully.\n\n"
            f"How many **spaces** are used for each indentation level? **Enter one integer.**"
        ),
        "answer": answer,
        "answer_type": "text",
        "explanation": (
            f"Looking at the indentation pattern:\n"
            f"- Level 0: 0 spaces\n"
            f"- Level 1: {indent_size} spaces\n"
            f"- Level 2: {indent_size * 2} spaces\n\n"
            f"Each level adds **{indent_size} spaces**."
        ),
        "trace_table": [
            ["Level", "Spaces", "Example"],
            ["0", "0", "x = ..."],
            ["1", str(indent_size), "if x > ...:"],
            ["2", str(indent_size * 2), "print(...)"],
        ],
    }


def gen_list_operations():
    """List methods — sort/reverse/insert/pop (pattern: 2018 Q4, 2019 Q4, 2024 Q4)"""
    style = random.choice(["multi_ops", "insert_pop", "index_modify"])

    if style == "multi_ops":
        # Pattern: 2018 Q4 (List sort/reverse/remove, 10 marks)
        animals = random.sample(["cat", "dog", "bird", "fish", "frog", "ant", "bee", "cow"], 5)
        ops = random.sample([
            ("sort", None),
            ("reverse", None),
            ("append", random.choice(["rat", "fox", "pig"])),
            ("remove", None),
        ], random.randint(3, 4))

        code_lines = [f"data = {animals}"]
        state = list(animals)
        trace = [["Operation", "List After"]]
        trace.append(["initial", str(state)])

        for op_name, op_arg in ops:
            if op_name == "sort":
                code_lines.append("data.sort()")
                state.sort()
            elif op_name == "reverse":
                code_lines.append("data.reverse()")
                state.reverse()
            elif op_name == "append":
                code_lines.append(f'data.append("{op_arg}")')
                state.append(op_arg)
            elif op_name == "remove":
                to_remove = state[0]
                code_lines.append(f'data.remove("{to_remove}")')
                state.remove(to_remove)
            trace.append([code_lines[-1], str(state)])

        code_lines.append("print(data)")
        code_lines.append("print(len(data))")
        code = "\n".join(code_lines)
        answer = f"{state}\n{len(state)}"

    elif style == "insert_pop":
        # Pattern: 2019 Q4 (List reverse/insert)
        nums = list(range(random.randint(1, 3), random.randint(7, 10)))
        code_lines = [f"nums = {nums}"]
        state = list(nums)
        trace = [["Operation", "List After"]]
        trace.append(["initial", str(state)])

        # Do 3-4 operations
        n_ops = random.randint(3, 4)
        for _ in range(n_ops):
            op = random.choice(["insert", "pop", "reverse", "pop_idx"])
            if op == "insert":
                idx = random.randint(0, len(state))
                val = random.randint(10, 50)
                code_lines.append(f"nums.insert({idx}, {val})")
                state.insert(idx, val)
            elif op == "pop" and len(state) > 2:
                code_lines.append("nums.pop()")
                state.pop()
            elif op == "pop_idx" and len(state) > 2:
                idx = random.randint(0, len(state) - 1)
                code_lines.append(f"nums.pop({idx})")
                state.pop(idx)
            else:
                code_lines.append("nums.reverse()")
                state.reverse()
            trace.append([code_lines[-1], str(state)])

        code_lines.append("print(nums[0])")
        code_lines.append("print(nums[-1])")
        code = "\n".join(code_lines)
        answer = f"{state[0]}\n{state[-1]}"

    else:  # index_modify — modifying values by index (2024 Q4)
        data = [random.randint(1, 20) for _ in range(5)]
        code_lines = [f"data = {data}"]
        state = list(data)
        trace = [["Operation", "List After"]]
        trace.append(["initial", str(state)])

        # Perform indexed modifications
        idx1 = random.randint(0, 3)
        idx2 = random.randint(0, 4)
        code_lines.append(f"data[{idx1}] = data[{idx1}] + data[{idx2}]")
        state[idx1] = state[idx1] + data[idx2]  # use original data for idx2
        trace.append([code_lines[-1], str(state)])

        code_lines.append(f"data[-1] = data[0] * 2")
        state[-1] = state[0] * 2
        trace.append([code_lines[-1], str(state)])

        code_lines.append("data.sort()")
        state.sort()
        trace.append(["data.sort()", str(state)])

        code_lines.append("print(data)")
        code = "\n".join(code_lines)
        answer = str(state)

    explanation = (
        "Tracing list operations step by step:\n\n"
        + "\n".join(f"- {trace[i+1][0]} -> {trace[i+1][1]}" for i in range(len(trace) - 1))
        + f"\n\nFinal: **{answer}**"
    )

    return {
        "topic": "Lists",
        "marks": random.choice([8, 10]),
        "difficulty": "Medium",
        "code": code,
        "question_text": "What does the program print? Enter the **exact output**.",
        "answer": answer,
        "answer_type": "text",
        "explanation": explanation,
        "trace_table": trace,
    }


# ═══════════════════════════════════════════
# NEW GENERATORS (fixing coverage gaps)
# ═══════════════════════════════════════════

def gen_turtle_graphics():
    """
    Turtle Graphics (covers 30 real exam questions across 2018-2024).
    Real exam patterns:
      - Visual output selection: "Which picture matches?" (2021 Q3/Q6/Q13, 2020 A-Q2)
      - Shape counting: "How many squares/rectangles?" (2019 Q3, 2018 Q1, 2022 Final Q4)
      - forward() call counting: "How many times?" (2021 Q12)
      - Color/gradient analysis: color list trace (2021 Q5, 2020 A-Q4/B-Q3, 2018 Q6)
      - Modulo + turtle patterns (2024 Demo Q2, 2023 Q4, 2021 Prac Q4)
      - Angle/geometry calculation (2024 Q2, 2022 Final Q3)
      - Position/heading trace (2020 B-Q1)
      - Turtle code debugging (2019 Q5, 2020 B-Q3)
    """
    style = random.choice([
        "shape_counting",
        "shape_counting",         # extra weight - very common
        "forward_counting",
        "visual_description",
        "visual_description",     # extra weight - very common
        "color_list_trace",
        "color_list_trace",       # extra weight
        "modulo_turtle",
        "angle_geometry",
        "position_trace",
        "turtle_debugging",
    ])

    if style == "shape_counting":
        # Pattern: 2019 Q3 (Square/Rectangle counting), 2018 Q1, 2022 Final Q4
        shape_type = random.choice(["square", "triangle", "circle"])

        if shape_type == "square":
            outer = random.randint(2, 5)
            size = random.randint(30, 80)
            turn_after = random.choice([60, 72, 90, 120])
            code = f"""import turtle
t = turtle.Turtle()
for i in range({outer}):
    for j in range(4):
        t.forward({size})
        t.right(90)
    t.right({turn_after})"""
            answer = str(outer)
            shape_name = "squares"

            return {
                "topic": "Turtle Graphics",
                "_style": "shape_counting",
                "marks": random.choice([6, 7, 8]),
                "difficulty": random.choice(["Medium", "High"]),
                "code": code,
                "question_text": (
                    f"How many **{shape_name}** does the turtle draw? **Enter one integer.**"
                ),
                "answer": answer,
                "answer_type": "text",
                "explanation": (
                    f"The outer loop runs {outer} times.\n"
                    f"Each iteration: inner loop draws a square (4 sides, right(90)).\n"
                    f"Then turtle turns {turn_after} degrees before next square.\n\n"
                    f"Total squares: **{outer}**"
                ),
                "trace_table": [
                    ["Outer i", "Shape drawn", "Turn after", "Squares so far"],
                ] + [[str(i), f"square ({size}px)", f"right({turn_after})", str(i+1)]
                     for i in range(outer)],
            }

        elif shape_type == "triangle":
            outer = random.randint(3, 6)
            size = random.randint(40, 100)
            code = f"""import turtle
t = turtle.Turtle()
for i in range({outer}):
    for j in range(3):
        t.forward({size})
        t.right(120)
    t.right({360 // outer})"""
            answer = str(outer)

            return {
                "topic": "Turtle Graphics",
                "_style": "shape_counting",
                "marks": random.choice([6, 7]),
                "difficulty": "Medium",
                "code": code,
                "question_text": (
                    f"How many **triangles** does the turtle draw? **Enter one integer.**"
                ),
                "answer": answer,
                "answer_type": "text",
                "explanation": (
                    f"Outer loop = {outer} iterations, each draws a triangle (3 sides, right(120)).\n"
                    f"Total triangles: **{outer}**"
                ),
                "trace_table": [
                    ["Outer i", "Shape", "Extra turn", "Triangles so far"],
                ] + [[str(i), "triangle", f"right({360 // outer})", str(i+1)]
                     for i in range(outer)],
            }

        else:  # circle pattern (2022 Final Q4)
            num_circles = random.randint(4, 8)
            radius = random.randint(30, 60)
            code = f"""import turtle
t = turtle.Turtle()
for i in range({num_circles}):
    t.circle({radius})
    t.right({360 // num_circles})"""
            answer = str(num_circles)

            return {
                "topic": "Turtle Graphics",
                "_style": "shape_counting",
                "marks": random.choice([6, 8]),
                "difficulty": "Medium",
                "code": code,
                "question_text": (
                    "How many **circles** does the turtle draw? **Enter one integer.**"
                ),
                "answer": answer,
                "answer_type": "text",
                "explanation": (
                    f"The loop runs {num_circles} times, drawing one circle per iteration.\n"
                    f"After each circle, turtle turns {360 // num_circles} degrees.\n"
                    f"Total circles: **{num_circles}**"
                ),
                "trace_table": [
                    ["i", "circle()", "right()", "Circles drawn"],
                ] + [[str(i), f"radius={radius}", f"{360 // num_circles}", str(i+1)]
                     for i in range(num_circles)],
            }

    elif style == "forward_counting":
        # Pattern: 2021 Q12 (Turtle Loop Iteration Counting)
        variant = random.choice(["nested_conditional", "penup_down"])

        if variant == "nested_conditional":
            outer = random.randint(3, 6)
            inner = random.randint(3, 5)
            condition_mod = random.randint(2, 3)
            code = f"""import turtle
t = turtle.Turtle()
count = 0
for i in range({outer}):
    for j in range({inner}):
        if j % {condition_mod} == 0:
            t.forward(20)
            count = count + 1
        t.right(90)
print(count)"""
            # Count forward calls
            count = 0
            for i in range(outer):
                for j in range(inner):
                    if j % condition_mod == 0:
                        count += 1

            trace = [["i", "j", f"j % {condition_mod} == 0?", "forward?", "count"]]
            c = 0
            for i in range(outer):
                for j in range(inner):
                    hits = j % condition_mod == 0
                    if hits:
                        c += 1
                    if c <= 15:
                        trace.append([str(i), str(j), str(hits),
                                      "Yes" if hits else "No", str(c)])

            return {
                "topic": "Turtle Graphics",
                "_style": "forward_counting",
                "marks": random.choice([8, 10]),
                "difficulty": "High",
                "code": code,
                "question_text": (
                    "How many times is `t.forward(20)` called? "
                    "(What does `print(count)` output?) **Enter one integer.**"
                ),
                "answer": str(count),
                "answer_type": "text",
                "explanation": (
                    f"Outer loop: {outer} iterations. Inner loop: {inner} iterations.\n"
                    f"`forward()` is called only when `j % {condition_mod} == 0`.\n"
                    f"For each outer iteration, j values where j%{condition_mod}==0: "
                    f"{[j for j in range(inner) if j % condition_mod == 0]}\n"
                    f"= {len([j for j in range(inner) if j % condition_mod == 0])} calls per outer.\n"
                    f"Total: {outer} x {len([j for j in range(inner) if j % condition_mod == 0])} = **{count}**"
                ),
                "trace_table": trace,
            }

        else:  # penup/pendown counting
            moves = random.randint(6, 10)
            code_lines = ["import turtle", "t = turtle.Turtle()", "lines = 0"]
            trace = [["Step", "Pen state", "Action", "Lines drawn"]]
            pen_down = True
            lines = 0
            for i in range(moves):
                action = random.choice(["forward", "forward", "penup", "pendown", "right"])
                if action == "forward":
                    dist = random.choice([30, 50, 80])
                    code_lines.append(f"t.forward({dist})")
                    if pen_down:
                        lines += 1
                    trace.append([str(i+1), "down" if pen_down else "up",
                                  f"forward({dist})", str(lines)])
                elif action == "penup":
                    code_lines.append("t.penup()")
                    pen_down = False
                    trace.append([str(i+1), "up", "penup()", str(lines)])
                elif action == "pendown":
                    code_lines.append("t.pendown()")
                    pen_down = True
                    trace.append([str(i+1), "down", "pendown()", str(lines)])
                else:
                    angle = random.choice([90, 45, 120])
                    code_lines.append(f"t.right({angle})")
                    trace.append([str(i+1), "down" if pen_down else "up",
                                  f"right({angle})", str(lines)])

            code = "\n".join(code_lines)

            return {
                "topic": "Turtle Graphics",
                "_style": "forward_counting",
                "marks": random.choice([8, 10]),
                "difficulty": "High",
                "code": code,
                "question_text": (
                    "How many **visible lines** does the turtle draw? "
                    "(Lines drawn while pen is down.) **Enter one integer.**"
                ),
                "answer": str(lines),
                "answer_type": "text",
                "explanation": (
                    "The turtle only draws when the pen is down.\n"
                    "`penup()` lifts the pen (no drawing), `pendown()` puts it back.\n"
                    f"Count `forward()` calls while pen is down: **{lines}**"
                ),
                "trace_table": trace,
            }

    elif style == "visual_description":
        # Pattern: 2021 Q3/Q6/Q13 (Visual selection - "Which picture matches?")
        # Renders actual images using TurtleSim + matplotlib
        variant = random.choice(["which_picture", "which_code", "what_draws"])

        if variant == "which_picture":
            # Generate 4 different turtle codes, show all images, ask which matches given code
            code_templates = []

            # Correct answer: a specific pattern
            pattern = random.choice(["squares", "star", "spiral", "zigzag"])

            if pattern == "squares":
                n = random.randint(2, 4)
                size = random.randint(40, 80)
                turn = random.choice([30, 45, 60, 90])
                correct_code = f"""import turtle
t = turtle.Turtle()
for i in range({n}):
    for j in range(4):
        t.forward({size})
        t.right(90)
    t.right({turn})"""
                wrong_codes = [
                    f"""import turtle
t = turtle.Turtle()
for i in range({n}):
    for j in range(3):
        t.forward({size})
        t.right(120)
    t.right({turn})""",
                    f"""import turtle
t = turtle.Turtle()
for i in range({n + 2}):
    t.forward({size})
    t.right(90)""",
                    f"""import turtle
t = turtle.Turtle()
for i in range({n}):
    t.forward({size})
    t.right({turn})
    t.forward({size // 2})
    t.right(90)""",
                ]
            elif pattern == "star":
                points = random.choice([5, 8])
                angle = {5: 144, 8: 135}[points]
                length = random.randint(80, 120)
                correct_code = f"""import turtle
t = turtle.Turtle()
for i in range({points}):
    t.forward({length})
    t.right({angle})"""
                wrong_codes = [
                    f"""import turtle
t = turtle.Turtle()
for i in range({points}):
    t.forward({length})
    t.right({360 // points})""",
                    f"""import turtle
t = turtle.Turtle()
for i in range({points * 2}):
    t.forward({length // 2})
    t.right(90)""",
                    f"""import turtle
t = turtle.Turtle()
for i in range({points}):
    t.forward(i * 15)
    t.right({angle})""",
                ]
            elif pattern == "spiral":
                iters = random.randint(15, 25)
                angle = random.choice([91, 89, 121])
                correct_code = f"""import turtle
t = turtle.Turtle()
for i in range({iters}):
    t.forward(i * 5)
    t.right({angle})"""
                wrong_codes = [
                    f"""import turtle
t = turtle.Turtle()
for i in range({iters}):
    t.forward(50)
    t.right({angle})""",
                    f"""import turtle
t = turtle.Turtle()
for i in range({iters}):
    t.forward(i * 5)
    t.right(90)""",
                    f"""import turtle
t = turtle.Turtle()
for i in range({iters // 2}):
    t.forward(i * 10)
    t.right(60)""",
                ]
            else:  # zigzag
                n = random.randint(5, 8)
                length = random.randint(40, 60)
                angle = random.choice([60, 120])
                correct_code = f"""import turtle
t = turtle.Turtle()
for i in range({n}):
    t.forward({length})
    if i % 2 == 0:
        t.right({angle})
    else:
        t.left({angle})"""
                wrong_codes = [
                    f"""import turtle
t = turtle.Turtle()
for i in range({n}):
    t.forward({length})
    t.right({angle})""",
                    f"""import turtle
t = turtle.Turtle()
for i in range({n}):
    t.forward({length})
    t.right(90)
    t.forward({length // 2})""",
                    f"""import turtle
t = turtle.Turtle()
for i in range({n}):
    t.forward(i * 10)
    if i % 2 == 0:
        t.right(90)
    else:
        t.left(90)""",
                ]

            # Pick 3 wrong + 1 correct, shuffle
            wrong_sample = random.sample(wrong_codes, min(3, len(wrong_codes)))
            all_codes = [correct_code] + wrong_sample
            random.shuffle(all_codes)
            correct_idx = all_codes.index(correct_code)
            correct_letter = chr(65 + correct_idx)

            # Render all 4 images
            images = []
            for i, c in enumerate(all_codes):
                sim = run_turtle_sim(c)
                img_bytes = sim.render(title=f"Option {chr(65 + i)}")
                images.append(img_bytes)

            return {
                "topic": "Turtle Graphics",
                "_style": "visual_description",
                "marks": random.choice([5, 7, 8]),
                "difficulty": "Medium",
                "code": correct_code,
                "question_text": (
                    "Which of the following pictures (A, B, C, D) shows the output "
                    "of the code above?\n\n**Enter the letter (A, B, C, or D).**"
                ),
                "answer": correct_letter,
                "answer_type": "text",
                "images": images,  # list of PNG bytes
                "explanation": (
                    f"Running the code produces the pattern shown in **Option {correct_letter}**.\n\n"
                    f"The code draws: {pattern}"
                ),
                "trace_table": [
                    ["Option", "Matches?"],
                    ["A", "Yes" if correct_idx == 0 else "No"],
                    ["B", "Yes" if correct_idx == 1 else "No"],
                    ["C", "Yes" if correct_idx == 2 else "No"],
                    ["D", "Yes" if correct_idx == 3 else "No"],
                ],
            }

        elif variant == "which_code":
            # Show one image, give 3 code options, ask which code produces it
            pattern = random.choice(["triangle", "hexagon", "squares_rotated"])

            if pattern == "triangle":
                size = random.randint(80, 120)
                correct_code = f"""import turtle
t = turtle.Turtle()
for i in range(3):
    t.forward({size})
    t.right(120)"""
                wrong1 = f"""import turtle
t = turtle.Turtle()
for i in range(3):
    t.forward({size})
    t.right(90)"""
                wrong2 = f"""import turtle
t = turtle.Turtle()
for i in range(4):
    t.forward({size})
    t.right(120)"""
                shape_name = "triangle"
            elif pattern == "hexagon":
                size = random.randint(60, 100)
                correct_code = f"""import turtle
t = turtle.Turtle()
for i in range(6):
    t.forward({size})
    t.right(60)"""
                wrong1 = f"""import turtle
t = turtle.Turtle()
for i in range(6):
    t.forward({size})
    t.right(90)"""
                wrong2 = f"""import turtle
t = turtle.Turtle()
for i in range(5):
    t.forward({size})
    t.right(60)"""
                shape_name = "hexagon"
            else:
                size = random.randint(50, 80)
                correct_code = f"""import turtle
t = turtle.Turtle()
for i in range(3):
    for j in range(4):
        t.forward({size})
        t.right(90)
    t.right(120)"""
                wrong1 = f"""import turtle
t = turtle.Turtle()
for i in range(4):
    for j in range(4):
        t.forward({size})
        t.right(90)
    t.right(90)"""
                wrong2 = f"""import turtle
t = turtle.Turtle()
for i in range(3):
    t.forward({size})
    t.right(90)
    t.forward({size})
    t.right(120)"""
                shape_name = "3 rotated squares"

            options_code = [correct_code, wrong1, wrong2]
            random.shuffle(options_code)
            correct_letter = chr(65 + options_code.index(correct_code))

            # Render the correct image
            sim = run_turtle_sim(correct_code)
            target_img = sim.render(title="Target Drawing")

            # Format options
            options_text = ""
            for i, c in enumerate(options_code):
                # Strip import/turtle lines, show just the logic
                lines = c.strip().split("\n")
                options_text += f"\n**{chr(65 + i)})**\n```python\n{c}\n```\n"

            return {
                "topic": "Turtle Graphics",
                "_style": "visual_description",
                "marks": random.choice([7, 8, 10]),
                "difficulty": random.choice(["Medium", "High"]),
                "code": "",  # No code shown at top - the image is the question
                "question_text": (
                    f"The picture above shows a drawing made by a turtle program.\n"
                    f"Which code produces this drawing?\n{options_text}\n"
                    f"**Enter the letter (A, B, or C).**"
                ),
                "answer": correct_letter,
                "answer_type": "text",
                "images": [target_img],  # single image shown as the question
                "explanation": (
                    f"The drawing shows a **{shape_name}**.\n\n"
                    f"Option {correct_letter} is correct because it uses the right "
                    f"number of sides and angle."
                ),
                "trace_table": [
                    ["Option", "Sides/Loops", "Angle", "Correct?"],
                ] + [[chr(65+i), "?", "?",
                      "Yes" if chr(65+i) == correct_letter else "No"]
                     for i in range(3)],
            }

        else:  # what_draws — show code, render the answer image in explanation
            pattern = random.choice(["nested_squares", "circle_pattern", "staircase"])

            if pattern == "nested_squares":
                n = random.randint(3, 5)
                start = random.randint(30, 50)
                grow = random.randint(20, 30)
                code = f"""import turtle
t = turtle.Turtle()
for i in range({n}):
    size = {start} + i * {grow}
    for j in range(4):
        t.forward(size)
        t.right(90)
    t.penup()
    t.goto(-i * {grow // 2}, i * {grow // 2})
    t.pendown()"""
                answer = str(n)
                q_text = "How many **squares** does this code draw? **Enter one integer.**"
                expl = (
                    f"The outer loop runs {n} times, each drawing a square.\n"
                    f"Sizes: {', '.join(str(start + i * grow) for i in range(n))}\n"
                    f"Answer: **{n}**"
                )
            elif pattern == "circle_pattern":
                n = random.randint(4, 8)
                r = random.randint(30, 60)
                code = f"""import turtle
t = turtle.Turtle()
for i in range({n}):
    t.circle({r})
    t.right({360 // n})"""
                answer = str(n)
                q_text = "How many **circles** does this code draw? **Enter one integer.**"
                expl = (
                    f"Loop runs {n} times, each drawing a circle of radius {r}.\n"
                    f"Answer: **{n}**"
                )
            else:  # staircase
                steps = random.randint(4, 7)
                size = random.randint(20, 40)
                code = f"""import turtle
t = turtle.Turtle()
for i in range({steps}):
    t.forward({size})
    t.right(90)
    t.forward({size})
    t.left(90)"""
                answer = str(steps)
                q_text = (
                    "This code draws a staircase pattern. "
                    "How many **steps** does it draw? **Enter one integer.**"
                )
                expl = (
                    f"Each iteration draws one step (forward + down + forward + turn back).\n"
                    f"Loop runs {steps} times = **{steps} steps**."
                )

            # Render the answer image
            sim = run_turtle_sim(code)
            result_img = sim.render(title="Output")

            return {
                "topic": "Turtle Graphics",
                "_style": "visual_description",
                "marks": random.choice([6, 8, 10]),
                "difficulty": random.choice(["Medium", "High"]),
                "code": code,
                "question_text": q_text,
                "answer": answer,
                "answer_type": "text",
                "images": [result_img],  # show the drawing in explanation/solution
                "explanation": expl,
                "trace_table": [
                    ["i", "Action", "Shapes drawn so far"],
                ] + [[str(i), f"Draw {pattern.replace('_', ' ')}", str(i + 1)]
                     for i in range(int(answer))],
            }

    elif style == "color_list_trace":
        # Pattern: 2021 Q5 (Color List Analysis), 2020 A-Q4, B-Q3, 2018 Q6
        variant = random.choice(["pencolor_trace", "bgcolor_trace", "color_list_debug"])

        if variant == "pencolor_trace":
            colors = random.sample(["red", "blue", "green", "orange", "purple",
                                    "black", "yellow", "brown"], random.randint(3, 5))
            n = len(colors)
            total_iter = random.randint(n + 2, n * 3)
            ask_at = random.randint(3, total_iter - 1)

            code = f"""import turtle
t = turtle.Turtle()
colors = {colors}
for i in range({total_iter}):
    t.pencolor(colors[i % {n}])
    t.forward(30)
    t.right({360 // random.choice([4, 6, 8])})"""

            target_color = colors[ask_at % n]

            trace = [["i", f"i % {n}", "pencolor"]]
            for i in range(min(total_iter, 12)):
                trace.append([str(i), str(i % n), colors[i % n]])

            return {
                "topic": "Turtle Graphics",
                "_style": "color_list_trace",
                "marks": random.choice([8, 10]),
                "difficulty": random.choice(["Medium", "High"]),
                "code": code,
                "question_text": (
                    f"What color is the pen when `i = {ask_at}`?\n\n"
                    f"Enter the exact color name."
                ),
                "answer": target_color,
                "answer_type": "text",
                "explanation": (
                    f"`colors` has {n} elements: {colors}\n"
                    f"At i={ask_at}: index = {ask_at} % {n} = {ask_at % n}\n"
                    f"colors[{ask_at % n}] = **{target_color}**"
                ),
                "trace_table": trace,
            }

        elif variant == "bgcolor_trace":
            colors = random.sample(["red", "blue", "green", "white", "yellow", "cyan"], 3)
            thresholds = sorted(random.sample(range(2, 8), 2))
            loop_count = random.randint(thresholds[-1] + 1, thresholds[-1] + 4)
            code = f"""import turtle
s = turtle.Screen()
t = turtle.Turtle()
for i in range({loop_count}):
    if i < {thresholds[0]}:
        s.bgcolor("{colors[0]}")
    elif i < {thresholds[1]}:
        s.bgcolor("{colors[1]}")
    else:
        s.bgcolor("{colors[2]}")
    t.forward(20)
    t.right(90)"""

            # What's the bgcolor at the end?
            if loop_count - 1 < thresholds[0]:
                final_bg = colors[0]
            elif loop_count - 1 < thresholds[1]:
                final_bg = colors[1]
            else:
                final_bg = colors[2]

            trace = [["i", f"i < {thresholds[0]}?", f"i < {thresholds[1]}?", "bgcolor"]]
            for i in range(loop_count):
                if i < thresholds[0]:
                    bg = colors[0]
                elif i < thresholds[1]:
                    bg = colors[1]
                else:
                    bg = colors[2]
                if i < 10:
                    trace.append([str(i), str(i < thresholds[0]),
                                  str(i < thresholds[1]), bg])

            return {
                "topic": "Turtle Graphics",
                "_style": "color_list_trace",
                "marks": random.choice([8, 10, 15]),
                "difficulty": "High",
                "code": code,
                "question_text": (
                    "What is the **final background color** when the loop finishes?\n\n"
                    "Enter the exact color name."
                ),
                "answer": final_bg,
                "answer_type": "text",
                "explanation": (
                    f"Last iteration: i = {loop_count - 1}\n"
                    f"i < {thresholds[0]}? {loop_count - 1 < thresholds[0]}\n"
                    f"i < {thresholds[1]}? {loop_count - 1 < thresholds[1]}\n"
                    f"Final bgcolor: **{final_bg}**"
                ),
                "trace_table": trace,
            }

        else:  # color_list_debug (2020 B-Q3 Rainbow debugging)
            colors = random.sample(["red", "orange", "yellow", "green", "blue", "purple"], 4)
            bug_type = random.choice(["wrong_index", "off_by_one"])

            if bug_type == "wrong_index":
                code = f"""1  import turtle
2  t = turtle.Turtle()
3  colors = {colors}
4  for i in range(len(colors)):
5      t.pencolor(colors[i + 1])
6      t.forward(50)
7      t.right(90)"""
                answer = "5"
                explanation = (
                    "Line 5: `colors[i + 1]` will cause IndexError on the last iteration.\n"
                    f"When i = {len(colors) - 1}, `colors[{len(colors)}]` is out of range.\n\n"
                    "**Fix:** Change `colors[i + 1]` to `colors[i]`"
                )
            else:
                code = f"""1  import turtle
2  t = turtle.Turtle()
3  colors = {colors}
4  for i in range(1, len(colors)):
5      t.pencolor(colors[i])
6      t.forward(50)
7      t.right(90)"""
                answer = "4"
                explanation = (
                    f"Line 4: `range(1, len(colors))` skips index 0, so the first color "
                    f"(\"{colors[0]}\") is never used.\n\n"
                    "**Fix:** Change `range(1, len(colors))` to `range(len(colors))`"
                )

            return {
                "topic": "Turtle Graphics",
                "_style": "color_list_trace",
                "marks": random.choice([7, 8, 10]),
                "difficulty": "High",
                "code": code,
                "question_text": (
                    "This code is supposed to draw lines using all colors in the list, "
                    "but it has a bug.\n\n"
                    "**Which line needs to be fixed?** Enter the line number."
                ),
                "answer": answer,
                "answer_type": "text",
                "explanation": explanation,
                "trace_table": [
                    ["Line", "Issue", "Fix"],
                    [answer,
                     "Wrong index" if bug_type == "wrong_index" else "Skips first color",
                     "colors[i]" if bug_type == "wrong_index" else "range(len(colors))"],
                ],
            }

    elif style == "modulo_turtle":
        # Pattern: 2024 Demo Q2, 2023 Q4, 2021 Practice Q4
        colors = random.sample(["red", "blue", "green", "black", "orange"], random.randint(3, 4))
        n = len(colors)
        total_sides = random.randint(8, 16)
        mod_val = random.randint(2, 4)

        code = f"""import turtle
t = turtle.Turtle()
colors = {colors}
for i in range({total_sides}):
    t.pencolor(colors[i % {n}])
    if i % {mod_val} == 0:
        t.forward(80)
    else:
        t.forward(40)
    t.right({360 / total_sides:.0f})"""

        long_count = sum(1 for i in range(total_sides) if i % mod_val == 0)
        short_count = total_sides - long_count

        return {
            "topic": "Turtle Graphics",
            "_style": "modulo_turtle",
            "marks": random.choice([8, 10]),
            "difficulty": "High",
            "code": code,
            "question_text": (
                f"How many **long lines** (forward(80)) and how many **short lines** "
                f"(forward(40)) does the turtle draw?\n\n"
                f"Enter as `long short` (e.g. `4 8`)."
            ),
            "answer": f"{long_count} {short_count}",
            "answer_type": "text",
            "explanation": (
                f"Long lines: when `i % {mod_val} == 0`.\n"
                f"i values: 0..{total_sides - 1}\n"
                f"i % {mod_val} == 0 at: {[i for i in range(total_sides) if i % mod_val == 0]}\n"
                f"Long: **{long_count}**, Short: **{short_count}**"
            ),
            "trace_table": [
                ["i", f"i % {mod_val}", "forward()", f"i % {n}", "color"],
            ] + [[str(i), str(i % mod_val),
                  "80" if i % mod_val == 0 else "40",
                  str(i % n), colors[i % n]]
                 for i in range(min(total_sides, 12))],
        }

    elif style == "angle_geometry":
        # Pattern: 2024 Q2, 2022 Final Q3
        variant = random.choice(["polygon_angle", "while_polygon"])

        if variant == "polygon_angle":
            sides = random.choice([3, 4, 5, 6, 8, 10])
            angle = 360 / sides
            shape = {3: "triangle", 4: "square", 5: "pentagon",
                     6: "hexagon", 8: "octagon", 10: "decagon"}
            length = random.randint(50, 150)
            code = f"""import turtle
t = turtle.Turtle()
for i in range({sides}):
    t.forward({length})
    t.right({angle:.0f})"""

            interior = (sides - 2) * 180 / sides

            return {
                "topic": "Turtle Graphics",
                "_style": "angle_geometry",
                "marks": random.choice([5, 6, 7]),
                "difficulty": "Medium",
                "code": code,
                "question_text": (
                    f"What shape does the turtle draw?\n\n"
                    f"  A) Triangle\n  B) Square\n  C) Pentagon\n"
                    f"  D) Hexagon\n  E) Octagon\n\n"
                    f"**Enter the letter.**"
                ),
                "answer": {"triangle": "A", "square": "B", "pentagon": "C",
                           "hexagon": "D", "octagon": "E"}.get(shape[sides], "B"),
                "answer_type": "text",
                "explanation": (
                    f"Exterior angle = {angle:.0f} degrees.\n"
                    f"Number of sides = 360 / {angle:.0f} = {sides}\n"
                    f"Shape: **{shape[sides]}**\n"
                    f"Interior angle: {interior:.0f} degrees"
                ),
                "trace_table": [
                    ["Property", "Value"],
                    ["Exterior angle (right turn)", f"{angle:.0f}"],
                    ["Number of sides (360/angle)", str(sides)],
                    ["Shape name", shape[sides]],
                    ["Interior angle", f"{interior:.0f}"],
                ],
            }

        else:  # while_polygon (2022 Final Q3)
            target_angle = 360
            turn = random.choice([40, 45, 60, 72, 90, 120])
            sides_needed = target_angle // turn
            length = random.randint(40, 100)

            code = f"""import turtle
t = turtle.Turtle()
total_angle = 0
count = 0
while total_angle < {target_angle}:
    t.forward({length})
    t.right({turn})
    total_angle = total_angle + {turn}
    count = count + 1
print(count)"""

            trace = [["Iteration", "total_angle before", f"+{turn}", "total_angle after", f"< {target_angle}?"]]
            ta = 0
            for i in range(sides_needed):
                trace.append([str(i+1), str(ta), str(turn), str(ta + turn), str(ta + turn < target_angle)])
                ta += turn

            return {
                "topic": "Turtle Graphics",
                "_style": "angle_geometry",
                "marks": random.choice([6, 8]),
                "difficulty": random.choice(["Medium", "High"]),
                "code": code,
                "question_text": "What does `print(count)` output? **Enter one integer.**",
                "answer": str(sides_needed),
                "answer_type": "text",
                "explanation": (
                    f"The while loop adds {turn} to total_angle each iteration until >= {target_angle}.\n"
                    f"{target_angle} / {turn} = {sides_needed} iterations.\n"
                    f"count = **{sides_needed}**"
                ),
                "trace_table": trace,
            }

    elif style == "position_trace":
        # Pattern: 2020 B-Q1 (Nested While Loop Trace, Final Position)
        moves = random.randint(4, 6)
        x, y = 0.0, 0.0
        heading = 0  # 0=East
        code_lines = ["import turtle", "t = turtle.Turtle()"]
        trace = [["Step", "Command", "Heading", "Position (x, y)"]]
        trace.append(["Start", "-", "0 (East)", "(0, 0)"])

        # Use only 90-degree turns to keep positions as integers
        for i in range(moves):
            action = random.choice(["forward", "forward", "left", "right"])
            if action == "forward":
                dist = random.choice([50, 100, 150])
                code_lines.append(f"t.forward({dist})")
                if heading == 0:
                    x += dist
                elif heading == 90:
                    y += dist
                elif heading == 180:
                    x -= dist
                elif heading == 270:
                    y -= dist
                trace.append([str(i+1), f"forward({dist})",
                              f"{heading}", f"({int(x)}, {int(y)})"])
            elif action == "left":
                code_lines.append("t.left(90)")
                heading = (heading + 90) % 360
                trace.append([str(i+1), "left(90)",
                              f"{heading}", f"({int(x)}, {int(y)})"])
            else:
                code_lines.append("t.right(90)")
                heading = (heading - 90) % 360
                trace.append([str(i+1), "right(90)",
                              f"{heading}", f"({int(x)}, {int(y)})"])

        code = "\n".join(code_lines)
        answer = f"({int(x)}, {int(y)})"

        return {
            "topic": "Turtle Graphics",
            "_style": "position_trace",
            "marks": random.choice([8, 10]),
            "difficulty": "High",
            "code": code,
            "question_text": (
                "What is the turtle's **final position** (x, y)?\n\n"
                "The turtle starts at (0, 0) facing East.\n"
                "Enter as `(x, y)` with integer values."
            ),
            "answer": answer,
            "answer_type": "text",
            "explanation": (
                "Turtle coordinate system: heading 0=East(+x), 90=North(+y), "
                "180=West(-x), 270=South(-y).\n\n"
                + "\n".join(f"- Step {t[0]}: {t[1]} -> heading {t[2]}, pos {t[3]}"
                           for t in trace[1:])
                + f"\n\nFinal position: **{answer}**"
            ),
            "trace_table": trace,
        }

    else:  # turtle_debugging
        # Pattern: 2019 Q5 (Random Walk Debugging), 2020 B-Q3 (Rainbow debugging)
        bug = random.choice(["wrong_range", "wrong_angle", "missing_pendown"])

        if bug == "wrong_range":
            sides = random.choice([4, 6])
            angle = 360 // sides
            code = f"""1  import turtle
2  t = turtle.Turtle()
3  for i in range({sides - 1}):
4      t.forward(80)
5      t.right({angle})"""
            answer = "3"
            explanation = (
                f"Line 3: `range({sides - 1})` only draws {sides - 1} sides, "
                f"but a shape with {angle}-degree turns needs {sides} sides to close.\n\n"
                f"**Fix:** `range({sides - 1})` -> `range({sides})`"
            )
        elif bug == "wrong_angle":
            sides = random.choice([3, 5, 6])
            wrong_angle = random.choice([90, 45, 60])
            correct_angle = 360 // sides
            code = f"""1  import turtle
2  t = turtle.Turtle()
3  for i in range({sides}):
4      t.forward(80)
5      t.right({wrong_angle})"""
            answer = "5"
            explanation = (
                f"Line 5: `right({wrong_angle})` is wrong. For a {sides}-sided polygon, "
                f"the exterior angle should be 360/{sides} = {correct_angle}.\n\n"
                f"**Fix:** `t.right({wrong_angle})` -> `t.right({correct_angle})`"
            )
        else:
            code = f"""1  import turtle
2  t = turtle.Turtle()
3  t.penup()
4  t.goto(100, 100)
5  for i in range(4):
6      t.forward(50)
7      t.right(90)"""
            answer = "5"
            explanation = (
                "Line 3 lifts the pen up with `penup()`, but it is never put back down.\n"
                "The turtle moves to (100, 100) but then draws nothing because pen is still up.\n\n"
                "**Fix:** Add `t.pendown()` before line 5 (or between line 4 and 5)."
            )

        return {
            "topic": "Turtle Graphics",
            "_style": "turtle_debugging",
            "marks": random.choice([7, 8, 10]),
            "difficulty": "High",
            "code": code,
            "question_text": (
                "This turtle code has a bug. **Which line needs to be fixed?** "
                "Enter the line number."
            ),
            "answer": answer,
            "answer_type": "text",
            "explanation": explanation,
            "trace_table": [
                ["Line", "Issue", "Fix"],
                [answer,
                 "Wrong range" if bug == "wrong_range" else
                 "Wrong angle" if bug == "wrong_angle" else "Missing pendown()",
                 f"range({sides})" if bug == "wrong_range" else
                 f"right({correct_angle})" if bug == "wrong_angle" else "Add t.pendown()"],
            ],
        }


def gen_loops_general():
    """General loops — accumulation, cannonball, reverse engineering (pattern: 2022 Q5/Q12, 2024 Q6)"""
    style = random.choice(["cannonball", "reverse_engineer", "filter_count", "nested_accumulate"])

    if style == "cannonball":
        # Pattern: 2022 Q12 (Cannon Ball Summation Pattern, 9 marks, High)
        layers = random.randint(3, 6)
        code = f"""total = 0
for i in range(1, {layers + 1}):
    layer = i * i
    total = total + layer
print(total)"""
        total = sum(i * i for i in range(1, layers + 1))
        trace = [["i", "i * i (layer)", "total"]]
        t = 0
        for i in range(1, layers + 1):
            t += i * i
            trace.append([str(i), str(i * i), str(t)])

        answer = str(total)
        explanation = (
            f"Cannonball stacking: layer i has i*i balls.\n\n"
            + "\n".join(f"- Layer {i}: {i}*{i} = {i*i}" for i in range(1, layers + 1))
            + f"\n\nTotal: **{total}**"
        )

    elif style == "reverse_engineer":
        # Pattern: 2022 Q5 (Reverse Engineering Arithmetic, Loop Sum, 8 marks, High)
        target = random.randint(50, 200)
        step = random.randint(3, 8)
        # Find how many iterations to reach target
        total = 0
        count = 0
        i = step
        while total < target:
            total += i
            count += 1
            i += step

        code = f"""total = 0
i = {step}
count = 0
while total < {target}:
    total = total + i
    i = i + {step}
    count = count + 1
print(count)
print(total)"""
        answer = f"{count}\n{total}"

        trace = [["iteration", "i", "total"]]
        t = 0
        iv = step
        for c in range(count):
            t += iv
            trace.append([str(c + 1), str(iv), str(t)])
            iv += step

        explanation = (
            f"i increases by {step} each iteration: {step}, {step*2}, {step*3}, ...\n"
            f"total accumulates until >= {target}.\n\n"
            f"After {count} iterations: total = **{total}**"
        )

    elif style == "filter_count":
        # Pattern: 2024 Q6 (Lists, Loops, count() Method, 8 marks, High)
        words = random.sample(["cat", "dog", "car", "cup", "cow", "cap", "can", "cod"], 6)
        target_char = random.choice(["c", "a", "o"])

        code = f"""words = {words}
count = 0
for word in words:
    for ch in word:
        if ch == "{target_char}":
            count = count + 1
print(count)"""
        count = sum(w.count(target_char) for w in words)
        answer = str(count)

        trace = [["word", f'# of "{target_char}"', "running count"]]
        c = 0
        for w in words:
            wc = w.count(target_char)
            c += wc
            trace.append([w, str(wc), str(c)])

        explanation = (
            f'Counting "{target_char}" in each word:\n\n'
            + "\n".join(f'- "{w}": {w.count(target_char)}' for w in words)
            + f"\n\nTotal: **{count}**"
        )

    else:  # nested_accumulate — sum with conditional
        n = random.randint(6, 10)
        mod = random.randint(2, 3)
        code = f"""total = 0
for i in range(1, {n + 1}):
    if i % {mod} == 0:
        total = total + i * 2
    else:
        total = total + i
print(total)"""

        total = 0
        trace = [["i", f"i%{mod}==0?", "add", "total"]]
        for i in range(1, n + 1):
            if i % mod == 0:
                add = i * 2
            else:
                add = i
            total += add
            trace.append([str(i), str(i % mod == 0), str(add), str(total)])

        answer = str(total)
        explanation = (
            f"For multiples of {mod}: add i*2. Otherwise add i.\n\n"
            f"Total: **{total}**"
        )

    return {
        "topic": "Loops",
        "marks": random.choice([8, 9, 10]),
        "difficulty": random.choice(["Medium", "High"]),
        "code": code,
        "question_text": "What does the program print? Enter the **exact output**.",
        "answer": answer,
        "answer_type": "text",
        "explanation": explanation,
        "trace_table": trace,
    }


def gen_2d_lists():
    """2D List navigation/search (pattern: 2019 Q9, 2018 Q9, 2022 Q9)"""
    style = random.choice(["navigation", "arithmetic_index", "search", "row_col_sum"])

    if style == "navigation":
        # Pattern: 2019 Q9 (2D List Navigation s/w/n/e, 12 marks, High)
        grid = [
            random.sample(["A", "B", "C", "D", "E", "F", "G", "H", "I",
                           "J", "K", "L", "M", "N", "O", "P"], 4)
            for _ in range(4)
        ]
        start_r = random.randint(1, 2)
        start_c = random.randint(1, 2)

        # Generate valid path
        dirs = []
        r, c = start_r, start_c
        for _ in range(random.randint(4, 6)):
            valid = []
            if r > 0: valid.append("n")
            if r < 3: valid.append("s")
            if c > 0: valid.append("w")
            if c < 3: valid.append("e")
            d = random.choice(valid)
            dirs.append(d)
            if d == "n": r -= 1
            elif d == "s": r += 1
            elif d == "w": c -= 1
            elif d == "e": c += 1

        path = "".join(dirs)

        grid_str = "[\n"
        for row in grid:
            grid_str += f"    {row},\n"
        grid_str += "]"

        code = f"""grid = {grid_str}
row = {start_r}
col = {start_c}
path = "{path}"
for d in path:
    if d == "n":
        row = row - 1
    elif d == "s":
        row = row + 1
    elif d == "w":
        col = col - 1
    elif d == "e":
        col = col + 1
print(grid[row][col])"""

        answer = grid[r][c]
        trace = [["Step", "Direction", "row", "col", "grid[row][col]"]]
        tr, tc = start_r, start_c
        trace.append(["Start", "-", str(tr), str(tc), grid[tr][tc]])
        for i, d in enumerate(path):
            if d == "n": tr -= 1
            elif d == "s": tr += 1
            elif d == "w": tc -= 1
            elif d == "e": tc += 1
            trace.append([str(i+1), d, str(tr), str(tc), grid[tr][tc]])

        explanation = (
            f"Start at row={start_r}, col={start_c} ('{grid[start_r][start_c]}')\n"
            f"Path: \"{path}\"\n\n"
            + "\n".join(f"- '{d}': row={trace[i+2][2]}, col={trace[i+2][3]} -> '{trace[i+2][4]}'"
                       for i, d in enumerate(path))
            + f"\n\nFinal: **{answer}**"
        )

    elif style == "arithmetic_index":
        # Pattern: 2022 Q9 (2D List Indexing Arithmetic, 7 marks)
        rows = random.randint(3, 4)
        cols = random.randint(3, 4)
        grid = [[random.randint(1, 20) for _ in range(cols)] for _ in range(rows)]

        # Complex indexing expressions
        r1 = random.randint(0, rows - 1)
        c1 = random.randint(0, cols - 1)
        val1 = grid[r1][c1]
        r2 = val1 % rows
        c2 = val1 % cols

        grid_str = "[\n"
        for row in grid:
            grid_str += f"    {row},\n"
        grid_str += "]"

        code = f"""grid = {grid_str}
a = grid[{r1}][{c1}]
b = grid[a % {rows}][a % {cols}]
print(a)
print(b)
print(a + b)"""
        answer = f"{val1}\n{grid[r2][c2]}\n{val1 + grid[r2][c2]}"

        trace = [
            ["Expression", "Value"],
            [f"grid[{r1}][{c1}]", str(val1)],
            [f"a % {rows}", str(r2)],
            [f"a % {cols}", str(c2)],
            [f"grid[{r2}][{c2}]", str(grid[r2][c2])],
            [f"a + b", str(val1 + grid[r2][c2])],
        ]
        explanation = (
            f"`a = grid[{r1}][{c1}] = {val1}`\n"
            f"`a % {rows} = {r2}`, `a % {cols} = {c2}`\n"
            f"`b = grid[{r2}][{c2}] = {grid[r2][c2]}`\n"
            f"`a + b = {val1} + {grid[r2][c2]} = **{val1 + grid[r2][c2]}**`"
        )

    elif style == "search":
        # Grid search with counting (2022 Q3 pattern)
        rows, cols = 4, 4
        chars = random.sample(["O", "X", "D", ".", "#"], 2)
        target = chars[0]
        grid = [[random.choice(chars) for _ in range(cols)] for _ in range(rows)]
        count = sum(row.count(target) for row in grid)

        grid_str = "[\n"
        for row in grid:
            grid_str += f"    {row},\n"
        grid_str += "]"

        code = f"""grid = {grid_str}
count = 0
for row in grid:
    for cell in row:
        if cell == "{target}":
            count = count + 1
print(count)"""

        trace = [["Row", f'# of "{target}"', "Running count"]]
        c = 0
        for i, row in enumerate(grid):
            rc = row.count(target)
            c += rc
            trace.append([str(i), str(rc), str(c)])

        explanation = (
            f'Counting "{target}" in each row:\n\n'
            + "\n".join(f"- Row {i}: {row.count(target)}" for i, row in enumerate(grid))
            + f"\n\nTotal: **{count}**"
        )
        answer = str(count)

    else:  # row_col_sum
        rows, cols = 3, 4
        grid = [[random.randint(1, 15) for _ in range(cols)] for _ in range(rows)]
        target_row = random.randint(0, rows - 1)

        grid_str = "[\n"
        for row in grid:
            grid_str += f"    {row},\n"
        grid_str += "]"

        code = f"""grid = {grid_str}
total = 0
for j in range({cols}):
    total = total + grid[{target_row}][j]
print(total)"""

        total = sum(grid[target_row])
        answer = str(total)

        trace = [["j", f"grid[{target_row}][j]", "total"]]
        t = 0
        for j in range(cols):
            t += grid[target_row][j]
            trace.append([str(j), str(grid[target_row][j]), str(t)])

        explanation = (
            f"Summing row {target_row}: {grid[target_row]}\n"
            f"Total: {' + '.join(str(v) for v in grid[target_row])} = **{total}**"
        )

    return {
        "topic": "2D Lists",
        "marks": random.choice([7, 8, 10, 12]),
        "difficulty": "High",
        "code": code,
        "question_text": "What does the program print? Enter the **exact output**.",
        "answer": answer,
        "answer_type": "text",
        "explanation": explanation,
        "trace_table": trace,
    }


def gen_dictionary():
    """Dictionary operations (pattern: 2019 Q10, 2022 Final Q8)"""
    style = random.choice(["items_loop", "lookup", "build"])

    if style == "items_loop":
        students = random.sample(["Alice", "Bob", "Carol", "Dave", "Eve", "Frank"], 4)
        scores = {s: random.randint(50, 100) for s in students}
        threshold = random.randint(60, 80)

        dict_str = "{\n"
        for s, sc in scores.items():
            dict_str += f'    "{s}": {sc},\n'
        dict_str += "}"

        code = f"""scores = {dict_str}
for name, score in scores.items():
    if score >= {threshold}:
        print(name)"""

        passed = [s for s, sc in scores.items() if sc >= threshold]
        answer = "\n".join(passed)

        return {
            "topic": "Dictionary",
            "marks": random.choice([8, 10]),
            "difficulty": "High",
            "code": code,
            "question_text": (
                f"What does the program print? Enter the **exact output** (names, one per line)."
            ),
            "answer": answer,
            "answer_type": "text",
            "explanation": (
                f"Checking each student against threshold {threshold}:\n\n"
                + "\n".join(f"- {s}: {sc} {'>=  PASS' if sc >= threshold else '<  FAIL'}"
                           for s, sc in scores.items())
                + f"\n\nPrints:\n```\n{answer}\n```"
            ),
            "trace_table": [
                ["Name", "Score", f">= {threshold}?", "Printed?"],
            ] + [[s, str(sc), str(sc >= threshold), "Yes" if sc >= threshold else "No"]
                 for s, sc in scores.items()],
        }

    elif style == "lookup":
        items = random.sample(["apple", "banana", "cherry", "date", "elderberry"], 4)
        prices = {item: round(random.uniform(1.0, 9.9), 1) for item in items}
        lookup_key = random.choice(items)

        code = f"""prices = {prices}
print(prices["{lookup_key}"])"""
        answer = str(prices[lookup_key])

        return {
            "topic": "Dictionary",
            "marks": random.choice([6, 7]),
            "difficulty": "Medium",
            "code": code,
            "question_text": "What does the program print? Enter the **exact output**.",
            "answer": answer,
            "answer_type": "text",
            "explanation": f'`prices["{lookup_key}"]` = **{prices[lookup_key]}**',
            "trace_table": [
                ["Key", "Value"],
            ] + [[k, str(v)] for k, v in prices.items()],
        }

    else:  # build
        keys = random.sample(["a", "b", "c", "d", "e"], 3)
        code = f"""d = {{}}
for i, letter in enumerate({keys}):
    d[letter] = (i + 1) * 10
print(d)"""
        result = {}
        for i, letter in enumerate(keys):
            result[letter] = (i + 1) * 10
        answer = str(result)

        return {
            "topic": "Dictionary",
            "marks": random.choice([8, 10]),
            "difficulty": "High",
            "code": code,
            "question_text": "What does the program print? Enter the **exact output**.",
            "answer": answer,
            "answer_type": "text",
            "explanation": (
                "Building dictionary with enumerate:\n\n"
                + "\n".join(f"- i={i}, letter='{l}': d['{l}'] = {(i+1)*10}"
                           for i, l in enumerate(keys))
                + f"\n\nResult: **{result}**"
            ),
            "trace_table": [
                ["i", "letter", "value", "dict so far"],
            ] + [[str(i), l, str((i+1)*10),
                  str({k: (j+1)*10 for j, k in enumerate(keys[:i+1])})]
                 for i, l in enumerate(keys)],
        }


def gen_tuples():
    """Tuple operations (pattern: 2024 Demo Q5, 2022 Final Q8)"""
    items = random.sample(["red", "green", "blue", "yellow", "purple", "orange"], 4)
    t = tuple(items)
    idx1 = random.randint(0, len(t) - 1)
    idx2 = random.randint(-len(t), -1)

    code = f"""colors = {t}
print(colors[{idx1}])
print(colors[{idx2}])
print(len(colors))"""

    answer = f"{t[idx1]}\n{t[idx2]}\n{len(t)}"

    return {
        "topic": "Tuples",
        "marks": random.choice([6, 7, 8]),
        "difficulty": "Medium",
        "code": code,
        "question_text": "What does the program print? Enter the **exact output** (three lines).",
        "answer": answer,
        "answer_type": "text",
        "explanation": (
            f"`colors = {t}`\n\n"
            f"`colors[{idx1}]` = **{t[idx1]}**\n"
            f"`colors[{idx2}]` = **{t[idx2]}** (negative index: position {len(t) + idx2})\n"
            f"`len(colors)` = **{len(t)}**"
        ),
        "trace_table": [
            ["Index", "Positive equiv.", "Value"],
            [str(idx1), str(idx1), t[idx1]],
            [str(idx2), str(len(t) + idx2), t[idx2]],
            ["len()", "", str(len(t))],
        ],
    }


def gen_string_ops():
    """String iteration/count/concatenation (pattern: 2023 Q6, 2021 Q3, 2020 Q6)"""
    style = random.choice(["count_char", "build_string", "iteration_print"])

    if style == "count_char":
        word = random.choice(["mississippi", "abracadabra", "programming", "assessment", "coconut", "racecar"])
        target = random.choice(list(set(word)))
        code = f"""word = "{word}"
count = 0
for ch in word:
    if ch == "{target}":
        count = count + 1
print(count)"""
        answer = str(word.count(target))

        return {
            "topic": "String Operations",
            "marks": random.choice([8, 10]),
            "difficulty": "Medium",
            "code": code,
            "question_text": "What does the program print? **Enter one integer.**",
            "answer": answer,
            "answer_type": "text",
            "explanation": (
                f'Counting "{target}" in "{word}":\n'
                f'"{word}".count("{target}") = **{word.count(target)}**'
            ),
            "trace_table": [
                ["Position", "Character", f'== "{target}"?', "Count"],
            ] + [[str(i), c, str(c == target),
                  str(sum(1 for x in word[:i+1] if x == target))]
                 for i, c in enumerate(word)],
        }

    elif style == "build_string":
        word = random.choice(["PYTHON", "HELLO", "WORLD", "COAST", "MAGIC"])
        step = random.choice([2, 3])
        code = f"""word = "{word}"
result = ""
for i in range(0, len(word), {step}):
    result = result + word[i]
print(result)"""
        answer = word[::step]

        return {
            "topic": "String Operations",
            "marks": random.choice([8, 10]),
            "difficulty": "High",
            "code": code,
            "question_text": "What does the program print? Enter the **exact output**.",
            "answer": answer,
            "answer_type": "text",
            "explanation": (
                f'`word = "{word}"` (length {len(word)})\n'
                f"Taking every {step}th character: indices {list(range(0, len(word), step))}\n"
                f'Result: **"{answer}"**'
            ),
            "trace_table": [
                ["i", "word[i]", "result so far"],
            ] + [[str(i), word[i], word[:i+1:step] if step == 1 else "".join(word[j] for j in range(0, i+1, step))]
                 for i in range(0, len(word), step)],
        }

    else:  # iteration_print
        word = random.choice(["CAT", "FISH", "BIRD", "HKUST"])
        code = f"""word = "{word}"
for i in range(len(word)):
    print(word[:i+1], end=" ")"""
        parts = [word[:i+1] for i in range(len(word))]
        answer = " ".join(parts)

        return {
            "topic": "String Operations",
            "marks": random.choice([8, 10]),
            "difficulty": "Medium",
            "code": code,
            "question_text": "What does the program print? Enter the **exact output** (all on one line).",
            "answer": answer,
            "answer_type": "text",
            "explanation": (
                f'Printing progressively longer prefixes of "{word}":\n\n'
                + "\n".join(f"- i={i}: word[:{ i+1}] = \"{word[:i+1]}\"" for i in range(len(word)))
                + f'\n\nOutput: **{answer}**'
            ),
            "trace_table": [
                ["i", "word[:i+1]", "output so far"],
            ] + [[str(i), word[:i+1], " ".join(parts[:i+1])] for i in range(len(word))],
        }


# ═══════════════════════════════════════════
# REFERENCE MAP — links each topic to real exam questions
# ═══════════════════════════════════════════

REFERENCE_MAP = {
    "Arithmetic": [
        "2024 Midterm Q1 (Quadrillion Division)",
        "2023 Midterm Q1 (Division Accuracy)",
        "2021 Midterm Q1 (Squaring ID)",
    ],
    "Random Module": [
        "2024 Demo Q3 (Random Arithmetic Optimization)",
        "2021 Practice Q2 (Max Possible Value)",
        "2021 Midterm Q4 (randint Probability)",
    ],
    "Lists": [
        "2022 Final Q1 (sum() Function)",
        "2024 Midterm Q4 (Indexing, Value Modification)",
        "2023 Midterm Q5 (Append, While Loop)",
        "2018 Midterm Q4 (List sort/reverse/remove Methods)",
        "2019 Midterm Q4 (List reverse/insert)",
    ],
    "String Slicing": [
        "2023 Midterm Q6 (Complex Slicing)",
        "2020 Midterm B-Q4 (Advanced String Slicing)",
        "2019 Midterm Q8 (Negative String Slicing)",
        "2018 Midterm Q8 (Complex Negative Index Slicing)",
    ],
    "Conditionals": [
        "2024 Demo Q1 (Simple Logic, Variable Comparison)",
        "2024 Midterm Q3 (Nested Conditionals)",
        "2019 Midterm Q1 (If-Else Flow Prediction)",
    ],
    "Modulo Operator": [
        "2022 Midterm Q4 (Modulo Logic, List Cycling)",
        "2024 Demo Q2 (Turtle Modulo Arithmetic)",
        "2023 Midterm Q4 (Turtle Modulo Nested Loops)",
    ],
    "Functions": [
        "2022 Final Q6 (def/return, Step-by-Step Computation)",
        "2022 Midterm Q11 (Nested Function Counting)",
        "2018 Midterm Q2 (Function Variable Persistence)",
    ],
    "Nested Loops": [
        "2023 Midterm Q8 (Multiple Nested While Loops)",
        "2019 Midterm Q2 (Nested Loops Hello Counting)",
        "2022 Midterm Q3 (Grid Searching)",
    ],
    "While Loop": [
        "2023 Midterm Q5 (Lists, Append, While Loop)",
        "2020 Midterm A-Q1 (List Modification, While Loop)",
        "2022 Final Q3 (While Loop, Polygon Angles)",
    ],
    "Boolean Logic": [
        "2023 Midterm Q3 (Variable Assignment, Logical Not)",
        "2023 Midterm Q2 (Precision Comparison)",
        "2022 Midterm Q7 (Boolean Logic Complex Operators)",
    ],
    "Math Module": [
        "2024 Midterm Q5 (Geometry Formula, Shaded Area)",
    ],
    "range() Function": [
        "2022 Midterm Q2 (Range Step Counting)",
        "2022 Final Q2 (range() Reverse Order)",
    ],
    "Pattern/Grid": [
        "2022 Final Q7 (Pattern Printing, Digit Generation)",
        "2022 Midterm Q3 (Grid Searching O vs D)",
    ],
    "Debugging": [
        "2022 Midterm Q8 (Conditional Logic Debugging, Passcode Validation)",
        "2023 Midterm Q7 (Random Choice, Logic Debugging)",
        "2020 Midterm A-Q5 (Random randint Suitability Debugging)",
    ],
    "Indentation": [
        "2024 Midterm Q8 (Indentation Units, Code Structure)",
    ],
    "String Operations": [
        "2023 Midterm Q6 (Strings, count())",
        "2021 Practice Q3 (String Iteration, print(end=''))",
        "2022 Midterm Q13 (String to Variable Mapping)",
    ],
    "Loops": [
        "2022 Midterm Q5 (Reverse Engineering Arithmetic, Loop Sum)",
        "2024 Midterm Q6 (Lists, Loops, count())",
        "2022 Midterm Q12 (Cannon Ball Summation)",
    ],
    "2D Lists": [
        "2022 Midterm Q9 (2D List Indexing Arithmetic)",
        "2019 Midterm Q9 (2D List Navigation Search)",
        "2018 Midterm Q9 (2D List Navigation/Exit Search)",
    ],
    "Dictionary": [
        "2019 Midterm Q10 (Dictionary .items() Student Percentage)",
        "2022 Final Q8 (Dictionary, Tuple Indexing)",
    ],
    "Tuples": [
        "2024 Demo Q5 (List/Tuple Syntax, Color Selection)",
        "2022 Final Q8 (Tuple Indexing, Turtle Objects)",
    ],
    "Turtle Graphics": {
        "shape_counting": [
            "2019 Midterm Q3 (Square/Rectangle Counting)",
            "2018 Midterm Q1 (Nested Loops Square Count)",
            "2022 Final Q4 (Circle Pattern)",
        ],
        "forward_counting": [
            "2021 Midterm Q12 (Turtle Loop Iteration Counting)",
        ],
        "visual_description": [
            "2021 Midterm Q3 (Visual Pathing)",
            "2021 Midterm Q6 (Nested Loop Visual Selection)",
            "2021 Midterm Q13 (Gradient Visual Program Selection)",
            "2020 Midterm A-Q2 (Geometry Visual Analysis)",
        ],
        "color_list_trace": [
            "2021 Practice Q5 (Turtle Color List Analysis)",
            "2020 Midterm A-Q4 (Color Str Concatenation)",
            "2020 Midterm B-Q3 (Rainbow Color List Debugging)",
            "2018 Midterm Q6 (bgcolor and Gradient Loop Filling)",
        ],
        "modulo_turtle": [
            "2024 Demo Q2 (Turtle Modulo Arithmetic Loops)",
            "2023 Midterm Q4 (Turtle Modulo Nested Loops)",
            "2021 Practice Q4 (Turtle Magic Number Modulo)",
        ],
        "angle_geometry": [
            "2024 Midterm Q2 (Turtle Geometry Angles)",
            "2022 Final Q3 (Turtle While Loop Polygon Angles)",
        ],
        "position_trace": [
            "2020 Midterm B-Q1 (Nested While Loop Trace, Final Position)",
        ],
        "turtle_debugging": [
            "2019 Midterm Q5 (Turtle Random Walk Debugging)",
            "2020 Midterm B-Q3 (Rainbow Color List Debugging)",
        ],
    },
}

# ═══════════════════════════════════════════
# MASTER GENERATOR
# ═══════════════════════════════════════════

def gen_lists_combined():
    """Wrapper that randomly selects between list question styles."""
    return random.choice([gen_list_sum, gen_list_operations])()


GENERATORS = {
    "Turtle Graphics": gen_turtle_graphics,
    "Arithmetic": gen_arithmetic,
    "Random Module": gen_random_max_min,
    "Lists": gen_lists_combined,
    "String Slicing": gen_string_slicing,
    "Conditionals": gen_conditionals,
    "Modulo Operator": gen_modulo_cycling,
    "Functions": gen_function_trace,
    "Nested Loops": gen_nested_loop_count,
    "While Loop": gen_while_loop_list,
    "Boolean Logic": gen_boolean_logic,
    "Math Module": gen_math_module,
    "range() Function": gen_range_function,
    "Pattern/Grid": gen_pattern_printing,
    "Debugging": gen_debugging,
    "Indentation": gen_indentation,
    "String Operations": gen_string_ops,
    "Loops": gen_loops_general,
    "2D Lists": gen_2d_lists,
    "Dictionary": gen_dictionary,
    "Tuples": gen_tuples,
}


def generate_question(topic=None, predictions=None):
    """
    Generate a single practice question.
    If topic is None, select based on prediction probabilities.
    """
    if topic and topic in GENERATORS:
        gen_func = GENERATORS[topic]
    elif predictions:
        # Weighted random selection based on probabilities
        topics = []
        weights = []
        for t, info in predictions.items():
            if t in GENERATORS:
                topics.append(t)
                weights.append(info["probability"])
        if not topics:
            topics = list(GENERATORS.keys())
            weights = [1.0] * len(topics)
        topic = random.choices(topics, weights=weights, k=1)[0]
        gen_func = GENERATORS[topic]
    else:
        topic = random.choice(list(GENERATORS.keys()))
        gen_func = GENERATORS[topic]

    question = gen_func()

    # Validate syntax if code doesn't have line numbers or SEE_QUESTION
    code_to_check = question.get("code", "")
    if code_to_check and "SEE_QUESTION" not in code_to_check and not any(
        line.strip().startswith(tuple("0123456789")) for line in code_to_check.split("\n")[:2]
    ):
        if not validate_syntax(code_to_check):
            # Retry once
            question = gen_func()

    # ── Inject reference to real exam questions ──
    q_topic = question["topic"]
    ref_data = REFERENCE_MAP.get(q_topic)
    if isinstance(ref_data, dict):
        # Turtle Graphics — use _style hint for fine-grained matching
        style_key = question.pop("_style", None)
        if style_key and style_key in ref_data:
            question["reference"] = ref_data[style_key]
        else:
            # Flatten all turtle references
            all_refs = []
            for refs in ref_data.values():
                all_refs.extend(refs)
            question["reference"] = random.sample(all_refs, min(3, len(all_refs)))
    elif isinstance(ref_data, list):
        question["reference"] = ref_data
    else:
        question["reference"] = []

    return question


def generate_full_exam(predictions, num_questions=8):
    """Generate a full practice exam with diverse topics."""
    if predictions:
        sorted_topics = sorted(
            ((t, info["probability"]) for t, info in predictions.items() if t in GENERATORS),
            key=lambda x: x[1],
            reverse=True,
        )
    else:
        sorted_topics = [(t, 1.0) for t in GENERATORS.keys()]

    questions = []
    used_topics = set()

    for topic, prob in sorted_topics:
        if len(questions) >= num_questions:
            break
        if topic not in used_topics:
            q = generate_question(topic=topic)
            q["question_no"] = f"Q{len(questions) + 1}"
            questions.append(q)
            used_topics.add(topic)

    return questions
