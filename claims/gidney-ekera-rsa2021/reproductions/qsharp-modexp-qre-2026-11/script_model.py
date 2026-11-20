"""The cost model of Gidney and Ekerå's ancillary script, rebuilt as code.

The paper's headline (20 million qubits, Table 3's 31% retry risk, the title's 8 hours) is produced by
the ancillary file estimate_costs.py (arXiv:1905.09749v3, anc; Sec. 2.14, p. 13; Appendix A). The
text's own layout (Secs. 2.10-2.14, physical_layout.py) is a simplified hand calculation at level-1
distance 17; the script uses level-1 distance 15 and sizes the factories and the board from formulas.

This module re-implements those formulas. Each function names the script function and the lines
(of the file with SHA-256 f5a6464c...) it follows. Nothing here imports or calls the script; the
notebook runs the script separately, as a cross-check only. The model is applied to the circuit's
own counts: its Toffolis, its lookup additions and their address sizes, and its adders.
"""

from __future__ import annotations

import math

# --- Physical assumptions (parameters_to_attempt, l. 70-72; abstract; Table 2) ------------------
PHYSICAL_ERROR_RATE = 1e-3
CYCLE_TIME_S = 1e-6
REACTION_TIME_S = 10e-6

# --- Code distances (Table 3, n = 2048 row, p. 16) ---------------------------------------------
CODE_DISTANCE = 27
LEVEL1_DISTANCE = 15

POST_PROCESSING_FAILURE = 1e-2   # estimate_algorithm_cost, l. 287


def physical_qubits_per_patch(d: int) -> int:
    """physical_qubits_per_logical_qubit, l. 280-281: 2(d + 1)^2."""
    return 2 * (d + 1) ** 2


def topological_error_per_unit_cell(d: int, p: float = PHYSICAL_ERROR_RATE) -> float:
    """topological_error_per_unit_cell, l. 85-88: 0.1 (100 p)^((d + 1)/2) per d x d x 1 cell."""
    return 0.1 * (100 * p) ** ((d + 1) / 2)


def ccz_error_per_state(d1: int = LEVEL1_DISTANCE, d2: int = CODE_DISTANCE, p: float = PHYSICAL_ERROR_RATE) -> float:
    """compute_distillation_error, l. 105-148 (without the T-T option): the error of one CCZ state
    from the two-level factory of Gidney and Fowler, from injection through level 2."""
    l0_total = p + 100 * topological_error_per_unit_cell(d1 // 2, p)          # l. 124-130
    l1_total = 35 * l0_total ** 3 + 1100 * topological_error_per_unit_cell(d1, p)  # l. 133-138
    return 28 * l1_total ** 2 + 1000 * topological_error_per_unit_cell(d2, p)     # l. 141-146


def factory_dimensions(d1: int = LEVEL1_DISTANCE, d2: int = CODE_DISTANCE) -> tuple[int, int, float]:
    """logical_factory_dimensions, l. 197-224: width, height (logical patches) and depth (in units of
    d2 cycles) of one CCZ factory, level-1 T factories sized in level-2 patches."""
    t1_height = 4 * d1 / d2
    t1_width = 8 * d1 / d2
    t1_depth = 5.75 * d1 / d2
    ccz_depth, ccz_height, ccz_width = 5, 6, 3
    storage_width = 2 * d1 / d2
    t1_factories = math.ceil((8 / ccz_depth) / (1 / t1_depth))
    t1_column_height = t1_height * math.ceil(t1_factories / 2)
    width = math.ceil(t1_width * 2 + ccz_width + storage_width)
    height = math.ceil(max(ccz_height, t1_column_height))
    return width, height, max(ccz_depth, t1_depth)


def piece_board(register_len: int, d1: int = LEVEL1_DISTANCE, d2: int = CODE_DISTANCE) -> dict:
    """board_logical_dimensions, l. 227-262, for one runway piece whose registers hold
    `register_len` qubits: factory pairs to keep up with the reaction-limited adder, rows for two
    factory rows, CZ fixups, the adder, routing and three registers."""
    f_width, f_height, f_depth = factory_dimensions(d1, d2)
    ccz_time_s = f_depth * CYCLE_TIME_S * d2
    pairs = math.ceil(ccz_time_s / REACTION_TIME_S / 2)       # l. 240-241
    width = (f_width + 1) * pairs + 1                          # l. 242
    register_rows = math.ceil(register_len / (width - 2))      # l. 252
    height = (f_height * 2      # two rows of factories
              + 3 * 2           # CZ fixup boxes (Fig. 15)
              + 3               # adder (Fig. 23)
              + 6               # routing (Fig. 31)
              + register_rows * 3)                             # l. 253-259
    return {
        "width": width,
        "height": height,
        "factories": 2 * pairs,
        "factory_width": f_width,
        "factory_height": f_height,
        "distillation_patches": f_height * f_width * pairs * 2,  # l. 260
    }


def board(pieces: int, register_len: int, d1: int = LEVEL1_DISTANCE, d2: int = CODE_DISTANCE) -> dict:
    """estimate_algorithm_cost, l. 296-299 and 336-337: pieces side by side, 2(d + 1)^2 qubits per patch."""
    piece = piece_board(register_len, d1, d2)
    patches = piece["width"] * piece["height"] * pieces
    distillation = piece["distillation_patches"] * pieces
    per_patch = physical_qubits_per_patch(d2)
    return {
        **piece,
        "pieces": pieces,
        "board_width": piece["width"] * pieces,
        "logical_patches": patches,
        "factory_patches": distillation,
        "factories": piece["factories"] * pieces,
        "physical_qubits": patches * per_patch,
        "factory_qubits": distillation * per_patch,
        "compute_qubits": (patches - distillation) * per_patch,
    }


def lookup_addition_time_s(adder_toffolis_per_piece: int, lookup_toffolis: int, unlookup_toffolis: int,
                           d: int = CODE_DISTANCE) -> float:
    """estimate_algorithm_cost, l. 306-310: one reaction time per sequential Toffoli of a piece's
    adder (pieces in parallel), and d/2 cycles per Toffoli of the lookup and of its uncomputation
    (double-speed lookup)."""
    return (adder_toffolis_per_piece * REACTION_TIME_S
            + (lookup_toffolis + unlookup_toffolis) * d * CYCLE_TIME_S / 2)


def topological_error(non_factory_patches: int, cycles: float, d: int = CODE_DISTANCE) -> float:
    """total_topological_error, l. 91-102, over the non-distillation patches (l. 314-318)."""
    return non_factory_patches * cycles * topological_error_per_unit_cell(d)


def distillation_error(toffolis: int, d1: int = LEVEL1_DISTANCE, d2: int = CODE_DISTANCE) -> float:
    """compute_distillation_error, l. 148: the per-state error times the number of CCZ states."""
    return toffolis * ccz_error_per_state(d1, d2)


def approximation_error(lookup_additions: int, pieces: int, padding: int) -> float:
    """compute_deviation_properties, l. 174-175: deviation lookup additions x pieces / 2^c_pad, and a
    trace distance of 4 sqrt(deviation). (The text, Sec. 2.9 p. 10, states 2 sqrt(deviation).)"""
    return 4 * math.sqrt(lookup_additions * pieces / 2 ** padding)


def union(*ps: float) -> float:
    """probability_union, l. 185-194: combine assuming independence."""
    keep = 1.0
    for p in ps:
        if p >= 1:
            return 1.0
        keep *= 1 - p
    return 1 - keep
