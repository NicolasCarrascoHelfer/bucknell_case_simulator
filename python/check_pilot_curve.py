"""Independent check of the pilot-size curve (EVSI vs n): exact Beta-Binomial sum vs brute-force simulation."""
import numpy as np
from scipy import stats, optimize

succ, fail_r, B_other, pS, TAU, KAPPA = 1.2 * 0.38 + 0.20 * 2.0, 1.2 * 0.38 + 2.770, 2.693, 0.60, 0.95, 40
E0 = pS * succ + (1 - pS) * fail_r
m = optimize.brentq(lambda m: (1 - stats.beta.cdf(TAU, m * KAPPA, (1 - m) * KAPPA)) - pS, 0.5, 0.9999)
a, b = m * KAPPA, (1 - m) * KAPPA
print(f"E0 = {E0:.4f} $M, prior Beta({a:.2f}, {b:.2f})")

def exact(n):
    k = np.arange(n + 1)                      # k = rooms that work
    pk = stats.betabinom.pmf(k, n, a, b)
    post = 1 - stats.beta.cdf(TAU, a + k, b + n - k)
    go = post * succ + (1 - post) * fail_r <= B_other
    ev = np.sum(pk * np.where(go, post * succ + (1 - post) * fail_r, B_other))
    max_fail = n - k[go].min() if go.any() else None   # most failed rooms that still lead to "install"
    return (E0 - ev) * 1e6, max_fail

ns = np.arange(1, 401)
ev = np.array([exact(n)[0] for n in ns]); mf = [exact(n)[1] for n in ns]
cost = 25_000 + 400 * ns; net = ev - cost
print(f"exact: EVSI(70) = {ev[69]:,.0f}, net(70) = {net[69]:,.0f}, n* = {ns[net.argmax()]}, net* = {net.max():,.0f}")
drops = np.sum(np.diff(ev) < 0)
print(f"EVSI decreases from n to n+1 in {drops} of 399 steps; largest drop ${-np.diff(ev).min():,.0f}")
print("rule 'install if failed rooms <= k':", {int(n): mf[n - 1] for n in [10, 20, 30, 40, 50, 60, 70, 80, 90, 100, 150, 200, 300, 400]})

rng = np.random.default_rng(7); N = 4_000_000
th = rng.beta(a, b, N); works = th >= TAU
print("\nn     exact EVSI   simulated EVSI (±2 s.e.)")
for n in [10, 40, 70, 103, 200, 400]:
    k = rng.binomial(n, th)
    post = 1 - stats.beta.cdf(TAU, a + k, b + n - k)
    go = post * succ + (1 - post) * fail_r <= B_other
    real = np.where(go, np.where(works, succ, fail_r), B_other)
    sim = (E0 - real.mean()) * 1e6; se = real.std() / np.sqrt(N) * 1e6
    print(f"{n:<5} {exact(n)[0]:>11,.0f}   {sim:>11,.0f} (±{2*se:,.0f})")
