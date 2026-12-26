# Double Pendulum Chaos Study

![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![Domain](https://img.shields.io/badge/Domain-Physics%20%2B%20Computation-purple)
![Dependencies](https://img.shields.io/badge/Dependencies-none-green)
![Method](https://img.shields.io/badge/Method-RK4%20simulation-orange)

> **TL;DR** — A double pendulum (one pendulum hanging from another) follows
> exact, unchanging physics rules with zero randomness. Yet two pendulums
> released from angles differing by one *trillionth* of a radian swing
> completely differently after about **19 seconds**. Making your starting
> measurement 1,000× more precise buys you only **~4.6 extra seconds** of
> predictability. That is chaos: deterministic, but not predictable. And if
> you simulate it with the naive Euler method, your simulation quietly
> invents **420% extra energy** — you end up studying your integrator's
> mistakes instead of physics.

![Architecture](architecture.svg)

---

## 1. The question

Everyday intuition says: *simple rules + precise measurement = accurate
prediction*. A single pendulum obeys that intuition — measure its angle
well, and you can say where it will be in a minute.

So the research question of this mini-study is:

> **How much prediction time does extra measurement precision actually buy
> in a chaotic system — and how easily can a sloppy simulation fake the
> answer?**

Two experiments answer it:

1. **Sensitivity experiment** — release pairs of identical pendulums whose
   starting angles differ by 10⁻³, 10⁻⁶, 10⁻⁹, and 10⁻¹² radians, and
   measure when they visibly diverge.
2. **Integrator experiment** — simulate the same pendulum with two
   numerical methods (explicit Euler vs. Runge–Kutta 4) and check whether
   total mechanical energy stays constant, as real physics demands.

## 2. Background, in plain words

**The system.** Take a rod with a weight at the end — a pendulum. Now hang
a second rod-plus-weight from the first weight. That is the whole machine:
two angles describe everything about it. There is no motor, no friction in
our model, and no dice anywhere.

**Why it goes wild.** A single pendulum has one rhythm. A double pendulum
has two coupled rhythms that constantly trade energy: sometimes the lower
bob whips around in full loops, sometimes it stalls and falls back. Which
one happens next depends sensitively on the exact state — so tiny
differences don't stay tiny, they *multiply*.

**The key vocabulary:**

- **Deterministic** — same starting state, same future, every time. The
  double pendulum is fully deterministic.
- **Chaotic** — deterministic, *and* small starting differences grow
  exponentially fast. Deterministic ≠ predictable.
- **Lyapunov exponent (λ)** — the growth rate of those differences. If two
  states start δ apart, after t seconds they are roughly δ·e^(λt) apart.
  λ > 0 is the fingerprint of chaos.
- **Integrator** — the numerical recipe a computer uses to step the physics
  forward in small time slices (dt). The recipe itself can add or remove
  energy that physics never put there.

Analogy: predicting a chaotic system is like balancing a pencil on its
tip while someone measures the tilt. A better ruler helps — but only
logarithmically, because the tilt itself grows exponentially. Each extra
digit of precision buys a *fixed* amount of time, never a multiple.

## 3. How it works

### 3.1 Equations of motion

State is four numbers: angles θ₁, θ₂ (from straight down) and angular
velocities ω₁, ω₂. The standard Lagrangian equations give the angular
accelerations; the code implements them directly (`Pendulum.derivatives`
in [`double_pendulum.py`](double_pendulum.py)). Parameters: both masses
1 kg, both rods 1 m, g = 9.81 m/s², no friction.

### 3.2 Stepping time forward

| Method | Idea, in plain words | Cost per step | Accuracy order |
|---|---|---|---|
| Explicit Euler | "Keep going the way you're heading" for one whole dt | 1 slope evaluation | 1st order |
| Runge–Kutta 4 (RK4) | Sample the slope 4 times inside the step and average cleverly | 4 slope evaluations | 4th order |

### 3.3 Experiment setup

- **Sensitivity:** both pendulums start at θ₁ = θ₂ = 120°, at rest; the
  twin's θ₁ is offset by δ. Integrated with RK4 at dt = 0.001 s.
  *Divergence time* = first moment the second bobs are more than 0.1 m
  apart (clearly visible to the eye).
- **Integrator honesty:** one pendulum, same start, 30 simulated seconds.
  Metric: relative energy drift |E_end − E_start| / |E_start|. Real
  physics (no friction) conserves energy exactly, so any drift is the
  integrator's fault.

## 4. Findings

### 4.1 Precision buys seconds, not multiples

Measured divergence times (RK4, dt = 0.001 s):

| Initial angle offset δ | Divergence time | Extra time vs. previous row |
|---|---|---|
| 10⁻³ rad (≈0.06°) | **5.58 s** | — |
| 10⁻⁶ rad | **10.13 s** | +4.55 s |
| 10⁻⁹ rad | **14.28 s** | +4.15 s |
| 10⁻¹² rad | **19.33 s** | +5.05 s |

Read the pattern, not just the numbers: each **1,000× improvement** in
starting precision buys only **≈4.6 seconds** more predictability. That
constant-addition pattern is exactly what exponential error growth
predicts. From the average spacing, the largest Lyapunov exponent is

> λ ≈ ln(1000) / 4.58 s ≈ **1.5 s⁻¹**

meaning starting differences grow by a factor of e (≈2.72) roughly every
0.66 seconds. To predict this tabletop pendulum for one full minute, you
would need the starting angle to about e^(−1.5·60) ≈ 10⁻³⁹ radians —
far below anything measurable. The limit is not your instruments; it is
the mathematics.

### 4.2 A sloppy integrator invents energy

Relative energy drift after 30 s of simulated swinging:

| Method | dt | Energy drift | Verdict |
|---|---|---|---|
| Euler | 0.01 s | **4.20 (420%)** | Physics destroyed |
| Euler | 0.001 s | **0.38 (38%)** | Still fictional |
| RK4 | 0.01 s | 3.0×10⁻⁴ (0.03%) | Trustworthy |
| RK4 | 0.001 s | 3.3×10⁻⁹ | Essentially exact |

Euler at a seemingly fine dt = 0.01 s ends the run with **more than five
times** the energy it started with — the pendulum in that simulation is
being secretly pushed by arithmetic. Even shrinking dt tenfold leaves 38%
invented energy. RK4 at the *coarser* dt is already ~14,000× more honest
than Euler at the finer one, for only 4× the arithmetic per step.

### 4.3 Putting the two findings together

Chaos makes long-term prediction impossible *in principle*; a bad
integrator makes even short-term simulation wrong *in practice*. The
order of operations matters: first pick an integrator that respects
conservation laws (check energy drift), then accept the prediction
horizon that λ imposes — and report distributions or short-horizon
forecasts instead of pretending to a single exact future. This is the
same reasoning behind ensemble weather forecasting: many slightly
different starting states, because one exact-looking run would be a lie
after the divergence time.

## 5. Run it yourself

```bash
python3 double_pendulum.py
```

```text
=== Sensitivity: how long until a tiny head-start difference shows? ===
Start: theta1 = theta2 = 120 deg, at rest. Divergence = bobs > 0.1 m apart.
  initial offset (rad)  divergence time (s)
                 1e-03                 5.58
                 1e-06                10.13
                 1e-09                14.28
                 1e-12                19.33

=== Integrator honesty: relative energy drift after 30 s ===
     method   dt (s)     energy drift
     Euler     0.01        4.195e+00
     Euler     0.001        3.815e-01
       RK4     0.01        2.993e-04
       RK4     0.001        3.307e-09
```

Things to try: start at θ = 30° (gentle swinging — divergence takes far
longer; chaos needs energy), make the lower mass 5 kg, or add a third
pendulum and watch λ grow.

## 6. Best practices distilled

- **Always audit a simulation with a conserved quantity.** Energy drift
  is a free lie detector; if it moves, nothing else in the output can be
  trusted.
- **Budget precision logarithmically.** In a chaotic system, ask "how
  many seconds per extra digit?" (here ≈1.5 s per factor of 10), not
  "how precise must I be to be safe forever?" — the second question has
  no affordable answer.
- **Prefer a higher-order method over a smaller dt.** RK4 at dt = 0.01
  beat Euler at dt = 0.001 by four orders of magnitude in energy honesty.
- **Report horizons, not destinies.** Past the divergence time, present
  ensembles/statistics, exactly as weather models do.

## 7. Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| Pendulum gains energy / loops forever faster and faster | Euler (or too-large dt) injecting energy | Switch to RK4; verify with the energy-drift check |
| Two runs with "identical" inputs diverge | Floating-point rounding amplified by λ ≈ 1.5 s⁻¹ — expected chaos, not a bug | Compare only within the divergence horizon; use ensembles beyond it |
| Divergence time barely changes when δ shrinks | Start angle too gentle (near-linear regime) or threshold too large | Use a high-energy start (e.g. 120°) and a 0.1 m threshold |
| Results differ across machines after ~20 s | Different rounding order in math libraries, amplified exponentially | Treat post-horizon trajectories as samples, not ground truth |

## 8. Limitations

- **Idealized physics:** massless rigid rods, point masses, no friction
  or air resistance. Real pendulums lose energy and eventually stop
  being chaotic; the measured λ belongs to this idealized system.
- **One starting configuration:** λ was estimated from divergence spacing
  at θ = 120°, not from a full Benettin-style renormalized computation;
  treat 1.5 s⁻¹ as a solid estimate, not a precision constant.
- **Single threshold:** divergence defined at 0.1 m bob separation;
  other thresholds shift times by a constant, not the logarithmic law.
- **No visualization:** output is numeric by design; plotting trajectories
  (e.g. with matplotlib) is a natural extension.

## 9. References

- Strogatz, S. H. — *Nonlinear Dynamics and Chaos* (Westview, 2015):
  Lyapunov exponents and sensitive dependence, accessibly explained.
- Lorenz, E. N. — "Deterministic Nonperiodic Flow", *Journal of the
  Atmospheric Sciences* 20 (1963): the paper that named the butterfly
  effect.
- Hairer, E., Nørsett, S. P., Wanner, G. — *Solving Ordinary Differential
  Equations I* (Springer, 1993): why RK4 and friends behave as they do.
- Myint-U, T. & Debnath, L. — *Linear Partial Differential Equations for
  Scientists and Engineers*: Lagrangian mechanics background for the
  equations of motion.
