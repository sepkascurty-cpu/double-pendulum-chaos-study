#!/usr/bin/env python3
"""
Double pendulum: a tiny physics system that is fully deterministic,
yet practically unpredictable.

Plain-words idea
----------------
Hang one pendulum from the end of another. The rules never change and
there is no randomness anywhere in this file. Still, two pendulums
released from almost identical angles end up swinging completely
differently within seconds. That gap between "deterministic" and
"predictable" is what chaos means, and this script measures it.

What it measures
----------------
1. Sensitivity: release two pendulums whose starting angles differ by
   a tiny amount (down to 1e-9 rad) and record when their second bobs
   are first more than 0.1 m apart ("divergence time").
2. Integrator honesty: compare explicit Euler against RK4 on total
   mechanical energy. A good integrator should keep energy nearly
   constant; a bad one invents or destroys energy and quietly changes
   the physics you think you are simulating.

Run:  python3 double_pendulum.py
No third-party dependencies.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

G = 9.81  # gravity, m/s^2


@dataclass
class Pendulum:
    """Two point masses on massless rigid rods."""

    m1: float = 1.0  # kg
    m2: float = 1.0  # kg
    l1: float = 1.0  # m
    l2: float = 1.0  # m

    def derivatives(self, state: tuple[float, float, float, float]):
        """Equations of motion. State = (theta1, omega1, theta2, omega2).

        Angles are measured from straight down; omega is angular velocity.
        These are the standard Lagrangian equations for the double pendulum.
        """
        t1, w1, t2, w2 = state
        m1, m2, l1, l2 = self.m1, self.m2, self.l1, self.l2
        d = t1 - t2
        den = 2 * m1 + m2 - m2 * math.cos(2 * d)

        a1 = (
            -G * (2 * m1 + m2) * math.sin(t1)
            - m2 * G * math.sin(t1 - 2 * t2)
            - 2 * math.sin(d) * m2 * (w2 * w2 * l2 + w1 * w1 * l1 * math.cos(d))
        ) / (l1 * den)
        a2 = (
            2
            * math.sin(d)
            * (
                w1 * w1 * l1 * (m1 + m2)
                + G * (m1 + m2) * math.cos(t1)
                + w2 * w2 * l2 * m2 * math.cos(d)
            )
        ) / (l2 * den)
        return (w1, a1, w2, a2)

    def bob2_position(self, state) -> tuple[float, float]:
        t1, _, t2, _ = state
        x = self.l1 * math.sin(t1) + self.l2 * math.sin(t2)
        y = -self.l1 * math.cos(t1) - self.l2 * math.cos(t2)
        return x, y

    def energy(self, state) -> float:
        """Total mechanical energy (kinetic + potential), joules."""
        t1, w1, t2, w2 = state
        m1, m2, l1, l2 = self.m1, self.m2, self.l1, self.l2
        ke = (
            0.5 * m1 * (l1 * w1) ** 2
            + 0.5
            * m2
            * (
                (l1 * w1) ** 2
                + (l2 * w2) ** 2
                + 2 * l1 * l2 * w1 * w2 * math.cos(t1 - t2)
            )
        )
        pe = -(m1 + m2) * G * l1 * math.cos(t1) - m2 * G * l2 * math.cos(t2)
        return ke + pe


def step_euler(p: Pendulum, state, dt: float):
    """Explicit Euler: cheap, first-order, and energy-dishonest."""
    d = p.derivatives(state)
    return tuple(s + dt * ds for s, ds in zip(state, d))


def step_rk4(p: Pendulum, state, dt: float):
    """Classic Runge-Kutta 4: four slope samples per step, fourth-order."""
    k1 = p.derivatives(state)
    s2 = tuple(s + 0.5 * dt * k for s, k in zip(state, k1))
    k2 = p.derivatives(s2)
    s3 = tuple(s + 0.5 * dt * k for s, k in zip(state, k2))
    k3 = p.derivatives(s3)
    s4 = tuple(s + dt * k for s, k in zip(state, k3))
    k4 = p.derivatives(s4)
    return tuple(
        s + dt * (a + 2 * b + 2 * c + e) / 6
        for s, a, b, c, e in zip(state, k1, k2, k3, k4)
    )


def divergence_time(delta: float, dt: float = 0.001, t_max: float = 60.0,
                    threshold_m: float = 0.1) -> float | None:
    """Seconds until two near-identical pendulums are `threshold_m` apart.

    Both start at theta1 = 120 degrees, theta2 = 120 degrees, at rest.
    The second pendulum's theta1 is offset by `delta` radians.
    """
    p = Pendulum()
    base = math.radians(120.0)
    a = (base, 0.0, base, 0.0)
    b = (base + delta, 0.0, base, 0.0)
    t = 0.0
    while t < t_max:
        a = step_rk4(p, a, dt)
        b = step_rk4(p, b, dt)
        t += dt
        xa, ya = p.bob2_position(a)
        xb, yb = p.bob2_position(b)
        if math.hypot(xa - xb, ya - yb) > threshold_m:
            return t
    return None


def energy_drift(stepper, dt: float, seconds: float = 30.0) -> float:
    """Relative energy change |E_end - E_start| / |E_start| after `seconds`."""
    p = Pendulum()
    base = math.radians(120.0)
    state = (base, 0.0, base, 0.0)
    e0 = p.energy(state)
    for _ in range(int(seconds / dt)):
        state = stepper(p, state, dt)
    return abs(p.energy(state) - e0) / abs(e0)


def main() -> None:
    print("=== Sensitivity: how long until a tiny head-start difference shows? ===")
    print("Start: theta1 = theta2 = 120 deg, at rest. Divergence = bobs > 0.1 m apart.")
    print(f"{'initial offset (rad)':>22} {'divergence time (s)':>20}")
    for delta in (1e-3, 1e-6, 1e-9, 1e-12):
        t = divergence_time(delta)
        shown = f"{t:.2f}" if t is not None else ">60"
        print(f"{delta:>22.0e} {shown:>20}")

    print()
    print("=== Integrator honesty: relative energy drift after 30 s ===")
    print(f"{'method':>10} {'dt (s)':>8} {'energy drift':>16}")
    for name, stepper in (("Euler", step_euler), ("RK4", step_rk4)):
        for dt in (0.01, 0.001):
            drift = energy_drift(stepper, dt)
            print(f"{name:>10} {dt:>8} {drift:>16.3e}")


if __name__ == "__main__":
    main()
