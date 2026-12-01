"""Animated walkthrough of one shot of the amplified sampler.

The animation follows the reduced circuit of one planning problem gate group by gate group.
Every frame shows three things:
  top     the circuit, with the gates that have just run highlighted
  left    the corridor, with the part of every plan that the position register holds
  right   the amplitude of every plan (the probability in the last frame)

All numbers come from an exact statevector simulation of the circuit that the hardware study
uses (`lean_circuit` in run_study.py). They are ideal values, without device noise.

Use (from the repository root)
  python hardware/make_walkthrough.py                    # N3M1, writes figures/circuit_walkthrough.gif
  python hardware/make_walkthrough.py --problem N2M1     # another problem of the scan
  python hardware/make_walkthrough.py --frames           # also writes one picture per step

Problems with a horizon of up to 4 moves give readable pictures. Horizon 5 works but is dense.
"""
import argparse
import io
import os
import sys

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt                                    # noqa: E402
from matplotlib.patches import Circle, FancyBboxPatch, Rectangle   # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT)

from PIL import Image                                              # noqa: E402
from qiskit import QuantumCircuit, QuantumRegister                 # noqa: E402
from qiskit.quantum_info import Statevector                        # noqa: E402

import run_study as study                                          # noqa: E402

GREEN, GREY, INK = "#198038", "#8d8d8d", "#161616"
RED, BLUE, VIOLET = "#fa4d56", "#002d9c", "#8a3ffc"
STAGE_TINT = {"Start": "#f4f4f4", "Hadamard": "#fff1f1", "Rollout": "#edf5ff", "Mark": "#f6f2ff",
              "Uncompute": "#e5f6ff", "Reflect": "#fff8e1", "Measure": "#f4f4f4"}
REGISTER_NAME = {"z": "moves", "y": "position", "f": "flags"}
REGISTER_COLOR = {"z": "#0f62fe", "y": "#007d79", "f": "#a2191f"}


# ----------------------------------------------------------------------------------------
# the circuit, cut into the steps of the animation
# ----------------------------------------------------------------------------------------
class Walkthrough:
    def __init__(self, name):
        entry = {row[0]: row for row in study.SCAN}[name]
        _, N, x0, obstacles, _, _ = entry
        self.name, self.N, self.x0 = name, N, x0
        self.problem = problem = study.scan_problem(N, obstacles, x0)
        self.sets = sets = study.flag_sets(problem)
        self.m = m = sum(1 for s in sets if s)
        self.z = z = QuantumRegister(N, "z")
        self.y = y = QuantumRegister(2, "y")
        self.f = f = QuantumRegister(max(m, 1), "f")
        self.n_qubits = N + 2 + len(f)
        self.wires = [("z", t) for t in range(N)] + [("y", b) for b in range(2)] + [("f", j) for j in range(len(f))]
        self.D, self.M = problem.n_codewords, problem.n_feasible
        self.p = self.M / self.D

        # plans in display order: the first move is the leading character
        self.order = sorted(range(self.D), key=lambda zi: [(zi >> t) & 1 for t in range(N)])
        self.paths, self.hit = {}, {}
        for zi in range(self.D):
            pos, path, hit = x0, [x0], None
            for t in range(N):
                pos += 1 if (zi >> t) & 1 else -1
                path.append(pos)
                if pos not in problem.safe[t]:
                    hit = t + 1
                    break
            self.paths[zi], self.hit[zi] = path, hit
        feasible = np.array([self.hit[zi] is None for zi in range(self.D)])
        if not np.array_equal(feasible, np.asarray(problem.feasible_mask, dtype=bool)):
            raise RuntimeError("plan indexing differs from the planning problem")
        self.feasible = feasible

        self.steps = []          # dict(stage, heading, lines, circuit, reach, basis, mean)
        self._build()

    def blank(self):
        return QuantumCircuit(self.z, self.y, self.f)

    def _flag_text(self, t):
        """Blocked positions that a plan can be at after move t + 1."""
        problem, safe_now = self.problem, {self.x0}
        for s in range(t):
            safe_now = {x + d for x in safe_now for d in (-1, 1) if (x + d) in problem.safe[s]}
        bad = sorted({x + d for x in safe_now for d in (-1, 1)} - set(problem.safe[t]))
        words = [f"{v} (wall)" if v in (0, 7) else str(v) for v in bad]
        return ("position " if len(words) == 1 else "positions ") + ", ".join(words)

    def _build(self):
        N, D, M, x0, z, y, f, m = self.N, self.D, self.M, self.x0, self.z, self.y, self.f, self.m
        a = 1 / np.sqrt(D)
        mean = (D - 2 * M) / D * a
        add = lambda **kw: self.steps.append(kw)

        qc = self.blank()
        for b in range(2):
            if ((x0 // 2) >> b) & 1:
                qc.x(y[b])
        add(stage="Start", heading="Start: load the start position", circuit=qc, reach=0,
            lines=[rf"The position register stores $y=\lfloor x/2\rfloor$. The start position $x_0={x0}$ gives $y={x0 // 2}$.",
                   "All move qubits are 0 and all flags are 0."])
        qc = self.blank()
        qc.h(z)
        add(stage="Hadamard", heading="Hadamard gates: all plans at once", circuit=qc, reach=0,
            lines=[rf"Qubit $z_t$ holds one move, 1 for $+1$ and 0 for $-1$. Hadamard gates create all $2^{N}={D}$ plans together.",
                   rf"Every plan has amplitude $1/\sqrt{{{D}}}={a:.3f}$, so probability $1/{D}$."])

        pieces = study.lean_rollout_steps(self.problem, z, y, f, self.sets)
        flag_of, j = {}, 0
        for t in range(N):
            if self.sets[t]:
                flag_of[t], j = j, j + 1
        for t in range(N):
            if t in flag_of:
                heading = rf"Rollout, move {t + 1} of {N}: update the position, set flag $f_{flag_of[t]}$"
                second = rf"Flag $f_{flag_of[t]}$ becomes 1 for every plan that is now at a blocked place: {self._flag_text(t)}."
            else:
                heading = rf"Rollout, move {t + 1} of {N}: update the position"
                second = "No plan can be at a blocked position after this move, so this step needs no flag."
            add(stage="Rollout", heading=heading, circuit=pieces[t], reach=t + 1,
                lines=[rf"Gates controlled by $z_{t}$ change $y$. Afterwards $y$ holds the position after move {t + 1}, for every plan at once.",
                       second])
        qc = self.blank()
        study._flip_if_all_zero(qc, f[:m] if m else f[:1])
        add(stage="Mark", heading="Mark: flip the sign of the feasible plans", circuit=qc, reach=N, mean=mean,
            lines=[r"A controlled-Z on the flags multiplies the amplitude by $-1$ when every flag is 0.",
                   rf"Plans with all flags 0: {M} of {D}. The dashed line is the average amplitude $\bar a={mean:.3f}$."])
        for t in reversed(range(N)):
            first = f"The gates of move {t + 1} run in reverse order."
            if t in flag_of:
                first += rf" Flag $f_{flag_of[t]}$ returns to 0."
            second = ("The position register is back at its start value and all flags are 0. The minus sign stays on the move qubits."
                      if t == 0 else "The minus sign from the mark step is not touched.")
            add(stage="Uncompute", heading=f"Uncompute: undo move {t + 1}", circuit=pieces[t].inverse(), reach=t, mean=mean,
                lines=[first, second])
        qc = self.blank()
        qc.h(z)
        add(stage="Reflect", heading="Reflect, part 1 of 3: Hadamard gates", circuit=qc, reach=0, basis="hadamard",
            lines=[r"Reflection about the average is built from Hadamard gates, a sign flip of $z=0\ldots0$, and Hadamard gates.",
                   "For this step and the next, the bars show amplitudes in the Hadamard basis and not plans."])
        qc = self.blank()
        study._flip_if_all_zero(qc, z, clean=list(f))
        add(stage="Reflect", heading=r"Reflect, part 2 of 3: flip the sign of $z=0\ldots0$", circuit=qc, reach=0, basis="hadamard",
            lines=["X gates and a multi-controlled Z flip the sign of the all-zero state only.",
                   "The flags are 0 again, so the circuit can use them as work qubits here."])
        qc = self.blank()
        qc.h(z)
        feas, other = 2 * mean + a, 2 * mean - a
        second = rf"Feasible plans: $2({mean:.3f})-({-a:.3f})={feas:.3f}$."
        if M < D:
            second += rf" Other plans: $2({mean:.3f})-{a:.3f}={other:.3f}$."
        add(stage="Reflect", heading="Reflect, part 3 of 3: Hadamard gates", circuit=qc, reach=0, mean=mean, final=True,
            lines=[r"Each amplitude $a$ has become $2\bar a-a$. An overall sign is dropped, because it has no effect.", second])
        q = float(np.sin(3 * np.arcsin(np.sqrt(self.p))) ** 2)
        add(stage="Measure", heading="Measure the move qubits: one plan comes out", circuit=None, reach=N, final=True, measure=True,
            lines=[rf"A feasible plan comes out with probability $q_1=\sin^2(3\theta)={q:.3f}$, where $\sin^2\theta=p={M}/{D}$.",
                   rf"A random plan is feasible with probability ${self.p:.3f}$. A classical computer then checks the measured plan."])
        self.q = q

        # states after every step, and the gate layout
        total = self.blank()
        for step in self.steps:
            if step["circuit"] is not None:
                total.compose(step["circuit"], inplace=True)
            step["amp"], step["work"] = self._read(total)
            if step.get("final") and step["amp"][self.feasible].sum() < 0:
                step["amp"] = -step["amp"]
        probs = self.steps[-1]["amp"] ** 2
        if not np.allclose(probs, study.ideal_distribution(self.problem, 1)[0], atol=1e-9):
            raise RuntimeError("the simulated distribution differs from the ideal distribution")
        reference = study.lean_circuit(self.problem, 1)
        gates = lambda c: [(i.operation.name, tuple(c.find_bit(b).index for b in i.qubits))
                           for i in c.data if i.operation.name != "barrier"]
        if gates(total) != gates(reference):
            raise RuntimeError("the animated circuit differs from the circuit of the study")
        self._layout()

    def _read(self, qc):
        """Amplitude of every value of z, and the value of the work registers that goes with it."""
        sv = Statevector.from_instruction(qc).data
        N, amp, work = self.N, [], []
        for zi in range(self.D):
            column = sv[zi::self.D]                    # all values of (y, f) for this z
            best = int(np.argmax(np.abs(column)))
            if np.abs(column).sum() - abs(column[best]) > 1e-9 or abs(column[best].imag) > 1e-9:
                raise RuntimeError("the work registers are not in a single real basis state")
            amp.append(column[best].real)
            work.append(best if abs(column[best]) > 1e-9 else None)     # None: this value of z is absent
        return np.array(amp), work

    def _layout(self):
        """Column of every gate. Gates of one step are packed to the left inside their block."""
        nq, free, self.gates, self.blocks = self.n_qubits, None, [], []
        cursor = 0.0
        for index, step in enumerate(self.steps):
            qc = step["circuit"]
            if qc is None:
                ops = [("measure", (q,)) for q in range(self.N)]
            else:
                ops = [(i.operation.name, tuple(qc.find_bit(b).index for b in i.qubits)) for i in qc.data]
            free = [cursor] * nq
            for name, qubits in ops:
                lo, hi = min(qubits), max(qubits)
                col = max(free[lo:hi + 1])
                self.gates.append((index, name, qubits, col))
                for q in range(lo, hi + 1):
                    free[q] = col + 1
            end = max(max(free), cursor + 1)
            self.blocks.append((cursor, end))
            cursor = end + 0.7
        self.n_columns = cursor - 0.7


# ----------------------------------------------------------------------------------------
# drawing
# ----------------------------------------------------------------------------------------
def draw_circuit(ax, w, active):
    nq = w.n_qubits
    ypos = lambda q: nq - 1 - q
    W = w.n_columns
    ax.set_xlim(-0.075 * W, W + 0.4)
    ax.set_ylim(-0.75, nq + 0.75)
    ax.axis("off")
    # stage bands and names
    stages = {}
    for index, step in enumerate(w.steps):
        stages.setdefault(step["stage"], []).append(index)
    for stage, members in stages.items():
        x0, x1 = w.blocks[members[0]][0], w.blocks[members[-1]][1]
        ax.add_patch(Rectangle((x0 - 0.3, -0.55), x1 - x0 + 0.6, nq + 0.1, fc=STAGE_TINT[stage], ec="none", zorder=0))
        on = active in members
        label = stage if x1 - x0 >= 3 else {"Start": "Init", "Hadamard": "H", "Measure": "M"}.get(stage, stage)
        ax.text((x0 + x1) / 2, nq + 0.05, label, ha="center", va="bottom", fontsize=9.5,
                weight="bold" if on else "normal", color=INK if on else "#6f6f6f")
    x0, x1 = w.blocks[active]
    ax.add_patch(FancyBboxPatch((x0 - 0.22, -0.47), x1 - x0 + 0.44, nq - 0.06, boxstyle="round,pad=0.02,rounding_size=0.25",
                                fc="#ffe066", ec="#f1c21b", lw=1.6, alpha=0.75, zorder=0.5))
    # wires and register names
    for q, (reg, i) in enumerate(w.wires):
        ax.plot([-0.008 * W, W + 0.2], [ypos(q)] * 2, color="#a8a8a8", lw=0.9, zorder=1)
        ax.text(-0.014 * W, ypos(q), rf"${reg}_{i}$", ha="right", va="center", fontsize=11, color=REGISTER_COLOR[reg])
    for reg in "zyf":
        rows = [ypos(q) for q, (r, _) in enumerate(w.wires) if r == reg]
        ax.plot([-0.045 * W] * 2, [min(rows) - 0.3, max(rows) + 0.3], color=REGISTER_COLOR[reg], lw=2.5, solid_capstyle="round")
        ax.text(-0.051 * W, (min(rows) + max(rows)) / 2, REGISTER_NAME[reg], rotation=90, ha="right", va="center",
                fontsize=9, color=REGISTER_COLOR[reg])
    # gates
    face = {"h": RED, "x": BLUE, "z": VIOLET, "measure": "#525252"}
    for index, name, qubits, col in w.gates:
        alpha = 1.0 if index == active else (0.55 if index < active else 0.16)
        cx = col + 0.5
        if name in face:
            edge = INK if index == active else face[name]
            ax.add_patch(Rectangle((cx - 0.36, ypos(qubits[0]) - 0.34), 0.72, 0.68, fc=face[name], ec=edge,
                                   lw=1.6 if index == active else 0.6, alpha=alpha, zorder=3))
            ax.text(cx, ypos(qubits[0]) - 0.02, "M" if name == "measure" else name.upper(), ha="center", va="center",
                    fontsize=8.5, color="white", weight="bold", alpha=alpha, zorder=4)
        else:
            rows = [ypos(q) for q in qubits]
            target = ypos(qubits[-1])
            ax.plot([cx, cx], [min(rows), max(rows)], color=BLUE, lw=1.5, alpha=alpha, zorder=2)
            for q in qubits[:-1]:
                ax.add_patch(Circle((cx, ypos(q)), 0.13, fc=BLUE, ec=BLUE, alpha=alpha, zorder=4))
            ax.add_patch(Circle((cx, target), 0.28, fc=BLUE, ec=BLUE, alpha=alpha, zorder=3))
            ax.plot([cx - 0.17, cx + 0.17], [target, target], color="white", lw=1.6, alpha=alpha, zorder=5)
            ax.plot([cx, cx], [target - 0.17, target + 0.17], color="white", lw=1.6, alpha=alpha, zorder=5)


def draw_corridor(ax, w, step, prob):
    N, problem = w.N, w.problem
    ax.set_xlim(-0.5, N + 0.5)
    ax.set_ylim(-0.5, 7.5)
    ax.set_xticks(range(N + 1))
    ax.set_yticks(range(8))
    ax.tick_params(labelsize=8.5, length=0)
    ax.set_xlabel("planning step", fontsize=9)
    ax.set_ylabel("position $x$", fontsize=9)
    for spine in ax.spines.values():
        spine.set_visible(False)
    for t in range(N + 1):
        for x in (0, 7):
            ax.add_patch(Rectangle((t - 0.5, x - 0.5), 1, 1, fc="#393939", ec="white", lw=0.5))
        for x in range(1, 7):
            blocked = t > 0 and x not in problem.safe[t - 1]
            ax.add_patch(Rectangle((t - 0.5, x - 0.5), 1, 1, fc="#ffb3b8" if blocked else "#f4f4f4",
                                   ec="white", lw=0.8, hatch="////" if blocked else None))
    ax.text(-0.42, 7, "wall", color="white", fontsize=8, ha="left", va="center")
    ax.text(-0.42, 0, "wall", color="white", fontsize=8, ha="left", va="center")
    reach, measure = step["reach"], step.get("measure")
    for zi in sorted(range(w.D), key=lambda v: w.feasible[v]):          # feasible plans on top
        path = [min(max(v, 0), 7) for v in w.paths[zi]]
        color = GREEN if w.feasible[zi] else "#525252"
        ax.plot(range(len(path)), path, color=color, lw=0.8, ls=":", alpha=0.55, zorder=2)
        shown = path[:reach + 1]
        if measure:
            width = 0.6 + 9 * prob[zi]
            ax.plot(range(len(shown)), shown, color=color, lw=width, alpha=0.9 if w.feasible[zi] else 0.45,
                    solid_capstyle="round", zorder=3 + w.feasible[zi])
        elif len(shown) > 1:
            ax.plot(range(len(shown)), shown, color=color, lw=2.6 if w.feasible[zi] else 1.8, alpha=0.9,
                    solid_capstyle="round", zorder=3 + w.feasible[zi])
        if w.hit[zi] is not None and reach >= w.hit[zi] and not measure:
            wall = path[w.hit[zi]] in (0, 7)
            ax.plot(w.hit[zi], path[w.hit[zi]], marker="x", color="#ff8389" if wall else "#a2191f", ms=8, mew=2.2, zorder=6)
    ax.plot(0, w.x0, marker="o", color=INK, ms=7, zorder=7)
    if measure:
        title = "Measured plan (line width = probability)"
    elif reach == 0:
        title = "Position register: start position only"
    else:
        title = f"Position register: positions up to step {reach}"
    ax.set_title(title, fontsize=9.5, pad=6)


def draw_bars(ax, w, step, amp, show_work=True):
    D, N = w.D, w.N
    values = amp[w.order]
    hadamard = step.get("basis") == "hadamard"
    measure = step.get("measure")
    if hadamard:
        colors = [VIOLET] * D
        labels = ["".join(str((zi >> t) & 1) for t in range(N)) for zi in w.order]
    else:
        colors = [GREEN if w.feasible[zi] else GREY for zi in w.order]
        labels = [(" " if D <= 8 else "").join("+" if (zi >> t) & 1 else "−" for t in range(N)) for zi in w.order]
    dense = D > 16
    if measure:
        values = values ** 2
        ax.set_ylim(0, 1.08)
        ax.set_ylabel("probability", fontsize=9.5)
    else:
        ax.set_ylim(-1.05, 1.12)
        ax.axhline(0, color=INK, lw=0.8)
        ax.set_ylabel("amplitude", fontsize=9.5)
    ax.bar(range(D), values, color=colors, width=0.78, zorder=3)
    if not dense:
        for i, v in enumerate(values):
            text = f"{v:.3f}" if measure else f"{v:+.3f}"
            ax.text(i, v + (0.03 if v >= 0 else -0.03), text, ha="center", va="bottom" if v >= 0 else "top",
                    fontsize=8.5 if D <= 8 else 6.5, zorder=4,
                    bbox=dict(fc="white", ec="none", pad=0.8, alpha=0.85))
    if step.get("mean") is not None and not measure:
        ax.axhline(step["mean"], color="#da1e28", lw=1.2, ls="--", zorder=2)
        ax.text(D - 0.45, step["mean"] + 0.03, r"$\bar a$", color="#da1e28", fontsize=11, ha="right", va="bottom")
    ax.set_xlim(-0.6, D - 0.4)
    ax.set_xticks(range(D))
    ax.set_xticklabels(labels, fontsize=10 if D <= 8 else (7.5 if D <= 16 else 5), rotation=0 if D <= 8 else 90,
                       family="monospace")
    ax.tick_params(axis="y", labelsize=8.5)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    if hadamard:
        ax.set_title("Amplitudes in the Hadamard basis", fontsize=9.5, pad=6, color=VIOLET)
    elif measure:
        ax.set_title("Probability of measuring each plan  (green = feasible)", fontsize=9.5, pad=6)
    else:
        ax.set_title("Amplitude of each plan  (green = feasible)", fontsize=9.5, pad=6)
    if show_work and D <= 16 and not measure:
        drop = -30 if D <= 8 else -52
        for i, zi in enumerate(w.order):
            work = step["work"][zi]
            if work is None:
                continue
            flags = "".join(str((work >> (2 + j)) & 1) for j in range(len(w.f)))
            ax.annotate(f"y={work & 3}\nf={flags}", xy=(i, 0), xycoords=("data", "axes fraction"), xytext=(0, drop),
                        textcoords="offset points", ha="center", va="top", fontsize=8 if D <= 8 else 6,
                        family="monospace", color="#393939")


def render(w, index, amp):
    step = w.steps[index]
    fig = plt.figure(figsize=(11.6, 9.0), dpi=100, facecolor="white")
    draw_circuit(fig.add_axes([0.015, 0.615, 0.975, 0.335]), w, index)
    fig.text(0.5, 0.972, f"One shot of the amplified sampler, problem {w.name} "
             rf"($N={w.N}$ moves, {w.M} of {w.D} plans feasible)", ha="center", va="center", fontsize=11.5, color="#525252")
    fig.text(0.5, 0.578, step["heading"], ha="center", va="center", fontsize=14.5, weight="bold", color=INK)
    fig.text(0.5, 0.547, f"step {index + 1} of {len(w.steps)}", ha="center", va="center", fontsize=9, color="#6f6f6f")
    draw_corridor(fig.add_axes([0.055, 0.215, 0.25, 0.285]), w, step, amp ** 2)
    draw_bars(fig.add_axes([0.385, 0.255, 0.595, 0.245]), w, step, amp)
    fig.add_artist(FancyBboxPatch((0.03, 0.022), 0.94, 0.105, boxstyle="round,pad=0.004,rounding_size=0.012",
                                  transform=fig.transFigure, fc="#f4f4f4", ec="#e0e0e0", lw=1))
    fig.text(0.5, 0.097, step["lines"][0], ha="center", va="center", fontsize=11.5, color=INK)
    fig.text(0.5, 0.054, step["lines"][1], ha="center", va="center", fontsize=11.5, color=INK)
    buffer = io.BytesIO()
    fig.savefig(buffer, format="png")
    plt.close(fig)
    buffer.seek(0)
    return Image.open(buffer).convert("RGB")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--problem", default="N3M1", choices=[row[0] for row in study.SCAN])
    ap.add_argument("--out", help="file name of the animation, default figures/circuit_walkthrough.gif")
    ap.add_argument("--frames", action="store_true", help="also write one picture per step")
    ap.add_argument("--hold", type=float, default=4.5, help="seconds that every step is shown")
    ap.add_argument("--tween", type=int, default=5, help="transition frames between two steps")
    args = ap.parse_args()
    default = "circuit_walkthrough.gif" if args.problem == "N3M1" else f"circuit_walkthrough_{args.problem}.gif"
    out = os.path.abspath(args.out or os.path.join(ROOT, "figures", default))

    w = Walkthrough(args.problem)
    images, durations, previous = [], [], None
    for index, step in enumerate(w.steps):
        amp = step["amp"]
        same_basis = previous is not None and not step.get("basis") and not w.steps[index - 1].get("basis")
        if same_basis and args.tween and not np.allclose(amp, previous):
            for i in range(1, args.tween):
                s = i / args.tween
                s = s * s * (3 - 2 * s)                              # ease in and out
                images.append(render(w, index, (1 - s) * previous + s * amp))
                durations.append(60)
        key = render(w, index, amp)
        images.append(key)
        durations.append(int(1000 * args.hold * (1.5 if index == len(w.steps) - 1 else 1.0)))
        if args.frames:
            folder = os.path.join(os.path.dirname(out), "walkthrough" if args.problem == "N3M1" else f"walkthrough_{args.problem}")
            os.makedirs(folder, exist_ok=True)
            small = key.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
            small.save(os.path.join(folder, f"step_{index + 1:02d}.png"), optimize=True)
        previous = amp
    palette = [im.quantize(colors=160, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for im in images]
    palette[0].save(out, save_all=True, append_images=palette[1:], duration=durations, loop=0, optimize=True)
    print(f"{len(w.steps)} steps, {len(images)} frames, {os.path.getsize(out) / 1e6:.1f} MB")
    print("written", os.path.relpath(out, ROOT))


if __name__ == "__main__":
    main()
