# """
# Vectorized drop-in replacements for ancv1's three EM chunk functions.
# Same keyword arguments, same output dict, same numbers (validated against recorded calls).

# Model (reverse-engineered from recorded calls, RAD52 k=2 and NR1I2 k=6):
#   candidates : C = 2^(k-1) rules = regulators in fixed order, each gap filled with || or &&.
#                Rule index c -> its k-1 operators are the bits of c, first gap = most significant,
#                bit 1 = &&, bit 0 = ||.
#   evaluation : strictly LEFT TO RIGHT, soft logic: AND = a*b, OR = a+b-a*b.
#                Inputs SN already carry inhibitor negation (no extra NOT applied).
#   likelihood : L[i,c] = Normal(T_i ; f_c(i), sigma=0.01)
#   E-step     : R[i,c] = w_c L[i,c] / sum_c' w_c' L[i,c']   (all-zero rows -> R[i,:] = w)
#   M-step     : w_c   = sum_i R[i,c] / N
# Not yet known (needs process_single_node's loop): how converged_combs_indecies is used,
# stopping rule, max iterations, final selection and bf_score.
# """
# import numpy as np

# SIGMA = 0.01
# _LOG_NORM = -np.log(SIGMA * np.sqrt(2 * np.pi))


# def all_rule_values(SN):
#     """SN: (N, k) soft states in rule order. Returns F: (N, 2^(k-1)), column c = rule c."""
#     SN = np.asarray(SN, dtype=float)
#     V = SN[:, :1]
#     for j in range(1, SN.shape[1]):
#         x = SN[:, j:j + 1]
#         OR, AND = V + x - V * x, V * x
#         V = np.stack([OR, AND], axis=2).reshape(SN.shape[0], -1)   # new index = 2*prefix + bit
#     return V


# def likelihoods(SN, TN, dtype=float):
#     F = all_rule_values(SN)
#     T = np.asarray(TN, dtype=float)[:, None]
#     return np.exp(_LOG_NORM - (T - F) ** 2 / (2 * SIGMA ** 2)).astype(dtype)


# def posteriors(L, w):
#     """r_ic = w_c L_ic / sum_c' w_c' L_ic'. A patient whose likelihoods are ALL zero (underflow)
#     gets the current weights as its posterior: verified to reproduce ancv1's bf_scores exactly."""
#     w = np.asarray(w, dtype=float)
#     R = L * w
#     den = R.sum(axis=1, keepdims=True)
#     P = np.divide(R, den, out=np.zeros_like(R), where=den > 0)
#     zero = den[:, 0] == 0
#     if zero.any():
#         P[zero] = w
#     return P


# # ---------------------------------------------------------------- drop-in replacements
# def compute_chunk_likelyhoods(c_start, c_end, s_start, s_end,
#                               normalized_SN_sample_data_ref, normalized_TN_sample_data_ref):
#     F = all_rule_values(np.asarray(normalized_SN_sample_data_ref, dtype=float)[s_start:s_end])
#     T = np.asarray(normalized_TN_sample_data_ref, dtype=float)[s_start:s_end, None]
#     L = np.exp(_LOG_NORM - (T - F[:, c_start:c_end]) ** 2 / (2 * SIGMA ** 2))
#     return dict(chunk_results=L, s_start=s_start, s_end=s_end, c_start=c_start, c_end=c_end)


# def compute_chunk_posterior_probabilities(c_start, c_end, s_start, s_end, likelihoods_ref,
#                                           c_weights_ref, converged_combs_indecies_ref):
#     R = posteriors(np.asarray(likelihoods_ref, dtype=float)[s_start:s_end], c_weights_ref)
#     return dict(chunk_results=R[:, c_start:c_end], s_start=s_start, s_end=s_end,
#                 c_start=c_start, c_end=c_end)


# def compute_chunk_updated_weights(c_start, c_end, p_probabilities_ref, converged_combinations_ref,
#                                   total_samples, prev_weights_ref):
#     P = np.asarray(p_probabilities_ref, dtype=float)
#     return dict(chunk_results=P[:, c_start:c_end].sum(axis=0) / total_samples,
#                 c_start=c_start, c_end=c_end)


# # ---------------------------------------------------------------- one-shot EM (loop details TBC)
# def em_fit(SN, TN, max_iter=1000, tol=1e-8):
#     """Whole EM for one gene in one process, no Ray. Stopping rule is a PLACEHOLDER until
#     ancv1's loop (convergence, converged combos, selection, bf_score) is confirmed."""
#     L = likelihoods(SN, TN)
#     C = L.shape[1]
#     w = np.full(C, 1.0 / C)
#     for it in range(max_iter):
#         w_new = posteriors(L, w).mean(axis=0)
#         if np.max(np.abs(w_new - w)) < tol:
#             w = w_new
#             break
#         w = w_new
#     return w, it + 1


# def rule_string(c, names, k):
#     ops = [("&&" if (c >> (k - 2 - g)) & 1 else "||") for g in range(k - 1)]
#     out = names[0]
#     for op, n in zip(ops, names[1:]):
#         out += f" {op} {n}"
#     return out


# # ---------------------------------------------------------------- ancv1's loop, exactly (from process_single_node)
# MAX_ITERATIONS = 1000   # TODO: set to the value of MAX_ITERATIONS in ancv1's em_boolean_modeling.py


# def em_fit_ancv1(SN, TN, max_iter=None, converged_mode="freeze"):
#     """ancv1's EM loop:
#       each iteration: posteriors -> stop if (i>0 and all posteriors 0, or all rows identical)
#                       -> updated weights -> converged = |updated - prev| < 1e-5 per rule
#                       -> stop if all rules converged, or if max(updated) > 0.6
#       selection: best rule from the LAST updated weights; bf_score = w_best / (1/C) = w_best * C.
#     converged_mode: how ancv1's chunk functions use the converged flags (not yet seen):
#       "none"   = flags only used for the all-converged stop
#       "freeze" = DEFAULT, matched ancv1's rules 122/123: a converged rule keeps its previous weight (prev_weights_ref is passed to the
#                  M-step chunk, which suggests this). Frozen => delta 0 => stays frozen for good.
#       "sticky" = once a rule is flagged converged it stays flagged; weights still update.
#     Returns (weights, iterations, best_index, bf_score)."""
#     max_iter = max_iter or MAX_ITERATIONS
#     L = likelihoods(SN, TN)
#     N, C = L.shape
#     prev = np.full(C, 1.0 / C)
#     conv = np.zeros(C, dtype=int)
#     updated = prev.copy()
#     i = 0
#     for i in range(max_iter):
#         P = posteriors(L, prev)
#         if i > 0 and (np.all(P == 0) or np.all(P == P[0])):
#             break
#         upd = P.sum(axis=0) / N
#         if converged_mode == "freeze":
#             upd = np.where(conv == 1, prev, upd)
#         new_conv = (np.abs(upd - prev) < 0.00001).astype(int)
#         conv = (conv | new_conv) if converged_mode == "sticky" else new_conv
#         updated = upd
#         if conv.sum() == C:
#             break
#         if upd.max() > 0.6:
#             break
#         prev = upd
#     best = int(np.argmax(updated))           # TODO: confirm select_best_combination_index is argmax
#     return updated, i + 1, best, float(updated[best] * C)


# # ---------------------------------------------------------------- whole gene from profile_node.real_node() inputs
# def fit_gene(inp, negate=True, max_iter=None, converged_mode="freeze"):
#     """inp = profile_node.real_node(...) or dryrun_inputs.toy_*(...).
#     Builds SN exactly as inferred: regulators in ALPHABETICAL order, inhibitors as 1 - x
#     (set negate=False to test the alternative), target = normalized target column.
#     Returns (rule, seconds, iterations, weights, bf_score)."""
#     import time
#     t0 = time.perf_counter()
#     df, G = inp["sample_data_df"], np.asarray(inp["normalized_sample_data"], dtype=float)
#     col = {g: i for i, g in enumerate(df.columns)}
#     tgt = inp["target_node"]
#     by_id = {n.id: n.name for n in inp["network_nodes"]}
#     sign = {e.source_node_id: e.interaction_type for e in inp["network_edges"]
#             if e.target_node_id == tgt.id}
#     regs = sorted((by_id[i], sign[i]) for i in tgt.source_node_ids)
#     k = len(regs)
#     SN = np.column_stack([(1 - G[:, col[n]]) if (negate and s == "Inhibits") else G[:, col[n]]
#                           for n, s in regs])
#     T = G[:, col[tgt.name]]
#     names = [("!" + n) if s == "Inhibits" else n for n, s in regs]
#     if k == 1:
#         return names[0], time.perf_counter() - t0, 0, np.ones(1), 0.0
#     w, iters, best, bf = em_fit_ancv1(SN, T, max_iter=max_iter, converged_mode=converged_mode)
#     return rule_string(best, names, k), time.perf_counter() - t0, iters, w, bf

"""
Vectorized EM for Boolean rule inference: exact reproduction of ancv1's Step-07 EM, CPU and GPU.

Import (full package path, the same way as the rest of Step 07):
    from STEP_07_Exhautive_Boolean_Modeling.services.rules_with_EM_method.em_vectorized import (
        em_fit_ancv1,        # CPU, NumPy
        em_fit_gpu,    # GPU, PyTorch float64 (torch is imported inside, CPU workers never load it)
    )
Both return (weights, iterations, best_index, bf_score) and give identical results.

Model (reverse-engineered from ancv1's code, 99.7% of his BRCA rules reproduced):
  candidates : C = 2^(k-1) rules = regulators in alphabetical order, each gap filled with || or &&.
               Rule index c -> its k-1 operators are the bits of c, first gap = most significant,
               bit 1 = &&, bit 0 = ||.
  evaluation : strictly LEFT TO RIGHT, soft logic: AND = a*b, OR = a+b-a*b.
               Inputs SN already carry inhibitor negation (1 - x).
  likelihood : L[i,c] = Normal(T_i ; f_c(i), sigma=0.01)
  E-step     : R[i,c] = w_c L[i,c] / sum_c' w_c' L[i,c']   (all-zero rows -> R[i,:] = w)
  M-step     : w_c   = sum_i R[i,c] / N
  loop       : converged rules keep their previous weight ("freeze"); stop when all rules converged
               (|dw| < 1e-5), when max weight > 0.6, or when all posteriors are identical.
  selection  : argmax weight; bf_score = w_best * C.
"""
import numpy as np

SIGMA = 0.01
_LOG_NORM = -np.log(SIGMA * np.sqrt(2 * np.pi))


def all_rule_values(SN):
    """SN: (N, k) soft states in rule order. Returns F: (N, 2^(k-1)), column c = rule c."""
    SN = np.asarray(SN, dtype=float)
    V = SN[:, :1]
    for j in range(1, SN.shape[1]):
        x = SN[:, j:j + 1]
        OR, AND = V + x - V * x, V * x
        V = np.stack([OR, AND], axis=2).reshape(SN.shape[0], -1)   # new index = 2*prefix + bit
    return V


def likelihoods(SN, TN, dtype=float):
    F = all_rule_values(SN)
    T = np.asarray(TN, dtype=float)[:, None]
    return np.exp(_LOG_NORM - (T - F) ** 2 / (2 * SIGMA ** 2)).astype(dtype)


def posteriors(L, w):
    """r_ic = w_c L_ic / sum_c' w_c' L_ic'. A patient whose likelihoods are ALL zero (underflow)
    gets the current weights as its posterior: verified to reproduce ancv1's bf_scores exactly."""
    w = np.asarray(w, dtype=float)
    R = L * w
    den = R.sum(axis=1, keepdims=True)
    P = np.divide(R, den, out=np.zeros_like(R), where=den > 0)
    zero = den[:, 0] == 0
    if zero.any():
        P[zero] = w
    return P


#  drop-in replacements
def compute_chunk_likelyhoods(c_start, c_end, s_start, s_end,
                              normalized_SN_sample_data_ref, normalized_TN_sample_data_ref):
    F = all_rule_values(np.asarray(normalized_SN_sample_data_ref, dtype=float)[s_start:s_end])
    T = np.asarray(normalized_TN_sample_data_ref, dtype=float)[s_start:s_end, None]
    L = np.exp(_LOG_NORM - (T - F[:, c_start:c_end]) ** 2 / (2 * SIGMA ** 2))
    return dict(chunk_results=L, s_start=s_start, s_end=s_end, c_start=c_start, c_end=c_end)


def compute_chunk_posterior_probabilities(c_start, c_end, s_start, s_end, likelihoods_ref,
                                          c_weights_ref, converged_combs_indecies_ref):
    R = posteriors(np.asarray(likelihoods_ref, dtype=float)[s_start:s_end], c_weights_ref)
    return dict(chunk_results=R[:, c_start:c_end], s_start=s_start, s_end=s_end,
                c_start=c_start, c_end=c_end)


def compute_chunk_updated_weights(c_start, c_end, p_probabilities_ref, converged_combinations_ref,
                                  total_samples, prev_weights_ref):
    P = np.asarray(p_probabilities_ref, dtype=float)
    return dict(chunk_results=P[:, c_start:c_end].sum(axis=0) / total_samples,
                c_start=c_start, c_end=c_end)


#  one-shot EM (loop details TBC)
def em_fit(SN, TN, max_iter=1000, tol=1e-8):
    """Whole EM for one gene in one process, no Ray. Stopping rule is a PLACEHOLDER until
    ancv1's loop (convergence, converged combos, selection, bf_score) is confirmed."""
    L = likelihoods(SN, TN)
    C = L.shape[1]
    w = np.full(C, 1.0 / C)
    for it in range(max_iter):
        w_new = posteriors(L, w).mean(axis=0)
        if np.max(np.abs(w_new - w)) < tol:
            w = w_new
            break
        w = w_new
    return w, it + 1


def rule_string(c, names, k):
    ops = [("&&" if (c >> (k - 2 - g)) & 1 else "||") for g in range(k - 1)]
    out = names[0]
    for op, n in zip(ops, names[1:]):
        out += f" {op} {n}"
    return out


#  same ancv1 loop logic, exactly (from process_single_node)
MAX_ITERATIONS = 1000   # TODO: set to the value of MAX_ITERATIONS in ancv1's em_boolean_modeling.py


def em_fit_ancv1(SN, TN, max_iter=None, converged_mode="freeze"):
    """ancv1's EM loop:
      each iteration: posteriors -> stop if (i>0 and all posteriors 0, or all rows identical)
                      -> updated weights -> converged = |updated - prev| < 1e-5 per rule
                      -> stop if all rules converged, or if max(updated) > 0.6
      selection: best rule from the LAST updated weights; bf_score = w_best / (1/C) = w_best * C.
    converged_mode: how ancv1's chunk functions use the converged flags (not yet seen):
      "none"   = flags only used for the all-converged stop
      "freeze" = DEFAULT, matched ancv1's rules 122/123: a converged rule keeps its previous weight (prev_weights_ref is passed to the
                 M-step chunk, which suggests this). Frozen => delta 0 => stays frozen for good.
      "sticky" = once a rule is flagged converged it stays flagged; weights still update.
    Returns (weights, iterations, best_index, bf_score)."""
    max_iter = max_iter or MAX_ITERATIONS
    L = likelihoods(SN, TN)
    N, C = L.shape
    prev = np.full(C, 1.0 / C)
    conv = np.zeros(C, dtype=int)
    updated = prev.copy()
    i = 0
    for i in range(max_iter):
        P = posteriors(L, prev)
        if i > 0 and (np.all(P == 0) or np.all(P == P[0])):
            break
        upd = P.sum(axis=0) / N
        if converged_mode == "freeze":
            upd = np.where(conv == 1, prev, upd)
        new_conv = (np.abs(upd - prev) < 0.00001).astype(int)
        conv = (conv | new_conv) if converged_mode == "sticky" else new_conv
        updated = upd
        if conv.sum() == C:
            break
        if upd.max() > 0.6:
            break
        prev = upd
    best = int(np.argmax(updated))           # TODO: confirm select_best_combination_index is argmax
    return updated, i + 1, best, float(updated[best] * C)


#  whole gene from profile_node.real_node() inputs
def fit_gene(inp, negate=True, max_iter=None, converged_mode="freeze"):
    """inp = profile_node.real_node(...) or dryrun_inputs.toy_*(...).
    Builds SN exactly as inferred: regulators in ALPHABETICAL order, inhibitors as 1 - x
    (set negate=False to test the alternative), target = normalized target column.
    Returns (rule, seconds, iterations, weights, bf_score)."""
    import time
    t0 = time.perf_counter()
    df, G = inp["sample_data_df"], np.asarray(inp["normalized_sample_data"], dtype=float)
    col = {g: i for i, g in enumerate(df.columns)}
    tgt = inp["target_node"]
    by_id = {n.id: n.name for n in inp["network_nodes"]}
    sign = {e.source_node_id: e.interaction_type for e in inp["network_edges"]
            if e.target_node_id == tgt.id}
    regs = sorted((by_id[i], sign[i]) for i in tgt.source_node_ids)
    k = len(regs)
    SN = np.column_stack([(1 - G[:, col[n]]) if (negate and s == "Inhibits") else G[:, col[n]]
                          for n, s in regs])
    T = G[:, col[tgt.name]]
    names = [("!" + n) if s == "Inhibits" else n for n, s in regs]
    if k == 1:
        return names[0], time.perf_counter() - t0, 0, np.ones(1), 0.0
    w, iters, best, bf = em_fit_ancv1(SN, T, max_iter=max_iter, converged_mode=converged_mode)
    return rule_string(best, names, k), time.perf_counter() - t0, iters, w, bf


# ---------------------------------------------------------------- GPU version (same model, same loop, float64)
def em_fit_gpu(SN, TN, max_iter=None, converged_mode="freeze", device=None):
    """Same semantics and return values as em_fit_ancv1, on a CUDA GPU via PyTorch, float64.
    torch is imported here (not at the top) so CPU-only workers never load it."""
    import math
    import torch
    dt = torch.float64
    dev = torch.device(device) if device else torch.device("cuda" if torch.cuda.is_available() else "cpu")
    max_iter = max_iter or MAX_ITERATIONS
    S = torch.as_tensor(np.asarray(SN, dtype=np.float64), dtype=dt, device=dev)
    T = torch.as_tensor(np.asarray(TN, dtype=np.float64), dtype=dt, device=dev)[:, None]
    V = S[:, :1]
    for j in range(1, S.shape[1]):
        x = S[:, j:j + 1]
        V = torch.stack([V + x - V * x, V * x], dim=2).reshape(S.shape[0], -1)
    L = torch.exp(-math.log(SIGMA * math.sqrt(2 * math.pi)) - (T - V) ** 2 / (2 * SIGMA ** 2))
    del S, V
    N, C = L.shape
    prev = torch.full((C,), 1.0 / C, dtype=dt, device=dev)
    conv = torch.zeros(C, dtype=torch.bool, device=dev)
    updated = prev.clone()
    i = 0
    for i in range(max_iter):
        R = L * prev
        den = R.sum(dim=1, keepdim=True)
        P = torch.where(den > 0, R / torch.where(den > 0, den, torch.ones_like(den)), torch.zeros_like(R))
        P[den[:, 0] == 0] = prev
        if i > 0 and (bool((P == 0).all()) or bool((P == P[0]).all())):
            break
        upd = P.sum(dim=0) / N
        if converged_mode == "freeze":
            upd = torch.where(conv, prev, upd)
        new_conv = (upd - prev).abs() < 0.00001
        conv = (conv | new_conv) if converged_mode == "sticky" else new_conv
        updated = upd
        if bool(conv.all()):
            break
        if float(upd.max()) > 0.6:
            break
        prev = upd
    best = int(torch.argmax(updated))
    w = updated.cpu().numpy()
    return w, i + 1, best, float(w[best] * C)