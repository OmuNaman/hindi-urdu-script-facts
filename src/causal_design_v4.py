"""Outcome-free selection and prespecified inferential utilities."""
from collections import defaultdict
import random
import numpy as np


def select_facts(joined, relations, excluded_subjects, excluded_triples,
                 seed=20261002, n_facts=250, per_relation=25):
    """joined maps relation -> {(subject, object): {hi: row, en: row}}.

    Initial quotas are 25 per relation; a deterministic round-robin allocates
    shortages to the remaining relations. All options have distinct object IDs
    and distinct English labels. No model measurements enter this function.
    """
    rng = random.Random(seed)
    candidates, audit = {}, []
    for rel in relations:
        pool = joined[rel]
        keys = sorted(k for k in pool if k[0] not in excluded_subjects
                      and (rel, *k) not in excluded_triples)
        rng.shuffle(keys)
        usable = []
        # Distractors may use the full single-valued join; they are not targets.
        for key in keys:
            others = sorted(k for k in pool if k[0] != key[0] and k[1] != key[1])
            rng.shuffle(others)
            ids, labels = {key[1]}, {pool[key]['en']['obj_label']}
            distractors = []
            for other in others:
                label = pool[other]['en']['obj_label']
                if other[1] in ids or label in labels:
                    continue
                ids.add(other[1]); labels.add(label); distractors.append(other)
                if len(distractors) == 3:
                    break
            if len(distractors) == 3:
                choices = [key] + distractors
                rng.shuffle(choices)
                usable.append({'relation': rel, 'key': key, 'choices': choices,
                               'foil': distractors[0]})
        candidates[rel] = usable
        audit.append({'relation': rel, 'eligible_single_valued_join': len(pool),
                      'after_overlap_exclusions': len(keys), 'usable': len(usable)})
    taken = {rel: min(per_relation, len(candidates[rel])) for rel in relations}
    while sum(taken.values()) < n_facts:
        changed = False
        for rel in relations:
            if taken[rel] < len(candidates[rel]) and sum(taken.values()) < n_facts:
                taken[rel] += 1; changed = True
        if not changed:
            break
    selected = [r for rel in relations for r in candidates[rel][:taken[rel]]]
    for row in audit:
        row['selected'] = taken[row['relation']]
        row['initial_quota_shortfall'] = max(0, per_relation-row['usable'])
    return selected, audit


def window_layers(n_layers, low=.10, high=.35):
    if n_layers < 2:
        raise ValueError('Relative depth requires at least two layers')
    return np.flatnonzero((np.arange(n_layers)/(n_layers-1) >= low) &
                         (np.arange(n_layers)/(n_layers-1) <= high))


def bootstrap_mean(values, seed=20261003, resamples=2000):
    """Each input element is one fact's window-averaged paired contrast."""
    x = np.asarray(values, dtype=np.float64)
    if x.ndim != 1 or not np.isfinite(x).all():
        raise ValueError('Expected finite per-fact contrasts')
    if not len(x):
        return dict(n=0, mean=None, lower_one_sided=None, lo=None, hi=None, p=None)
    rng = np.random.default_rng(seed)
    draws = x[rng.integers(0, len(x), size=(resamples, len(x)))].mean(1)
    mean = x.mean()
    # Null-centered bootstrap distribution, finite-sample +1 correction.
    p = (1 + np.count_nonzero(draws-mean >= mean))/(resamples+1)
    return dict(n=len(x), mean=float(mean),
                lower_one_sided=float(np.quantile(draws, .05)),
                lo=float(np.quantile(draws, .025)), hi=float(np.quantile(draws, .975)),
                p=float(p))


def holm(pvalues):
    p = np.asarray(pvalues, dtype=np.float64)
    if not np.isfinite(p).all():
        raise ValueError('Holm requires finite p-values')
    order = np.argsort(p, kind='stable'); adjusted = np.empty_like(p)
    adjusted[order] = np.minimum(1, np.maximum.accumulate(
        p[order] * np.arange(len(p), 0, -1)))
    return adjusted


def overall_decision(roman, urdu, minimum=4):
    r, u = sum(roman) >= minimum, sum(urdu) >= minimum
    return 'confirmed' if r and u else ('partial' if r else 'not confirmed')
