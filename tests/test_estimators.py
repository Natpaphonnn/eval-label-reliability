"""Simulation check of the exact estimators in scripts/analyze.py against known p (no API)."""
import pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))
import analyze as A

rng = np.random.default_rng(0)
k = 30
p = np.concatenate([np.zeros(150), rng.beta(0.6, 0.6, 100), np.ones(50) * 0.97])  # U-shaped mix
for name, m in [("SINGLE", 1), ("MAJ", 5), ("ANY", 5), ("MAJ", 15), ("THR0.8", 10)]:
    q = A.q_of_p(p, name, m)
    true_F, true_C = np.mean(2 * q * (1 - q)), np.mean(np.maximum(q, 1 - q))
    Fh, up, cf = [], [], []
    for rep in range(40):
        x = rng.binomial(k, p)
        Fh.append(np.mean([A.flip_hat(int(v), k, name, m) for v in x]))
        qq = np.array([A.q_hat(int(v), k, name, m) for v in x])
        up.append(np.mean(np.maximum(qq, 1 - qq)))
        cf.append(np.mean([A.crossfit_acc(int(v), k, name, m) for v in x]))
    print(f"{name}_{m:<2} F true {true_F:.4f} est {np.mean(Fh):.4f}±{np.std(Fh)/np.sqrt(40):.4f} | "
          f"C true {true_C:.4f} crossfit {np.mean(cf):.4f} plugin {np.mean(up):.4f} | "
          f"bracket ok: {np.mean(cf) <= true_C + 1e-3 and np.mean(up) >= true_C - 1e-3}")
x = rng.binomial(k, p)
a, b = A.fit_betabinom(x.astype(float), np.full(len(x), k, float))
print("betabinom fit", round(a, 3), round(b, 3), "kstar90/95", A.kstar_model(a, b, .9), A.kstar_model(a, b, .95))
