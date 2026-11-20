# Reproducing the RSA-2048 resource estimate of Gidney and Ekerå (2021)

*Siya Mehta, PlexTech, UC Berkeley.*
*Numbers in this page are rendered from the claim record; the record's numbers come from the executed notebook in `reproductions/qsharp-modexp-qre-2026-11/`.*

## The claim

[Gidney and Ekerå (2021)]({{ links[label=Publication (DOI)].url }}) estimate what it would take to break
RSA-{{ assumptions_as_reported.modulus_bits.value }}, the most widely used RSA key size, with Shor-type
algorithms on an error-corrected quantum computer. Read literally, the paper claims:

> {{ headline }}

Two layers of numbers sit behind that sentence.

**Logical counts.** Almost all of the work is one modular exponentiation. The paper makes it cheap by
combining several techniques: Ekerå and Håstad's variant of Shor's algorithm, which needs fewer
multiplications; windowed arithmetic, which turns many controlled additions into a few table lookups
followed by additions; the coset representation of modular integers, which lets cheap non-modular adders
do modular arithmetic approximately; and oblivious carry runways, which split each register into pieces
that are added in parallel. The paper reports about {{ reported.figures.toffoli_count.value | sci }}
Toffoli gates per run (Table 1). For the number of logical qubits it gives only an expression,
$3n + 0.002\,n \lg n$, and no value at this size, so this record does not compare logical qubits.

**Physical resources.** The paper assumes a planar grid of qubits with nearest-neighbour connectivity, a
physical gate error rate of {{ assumptions_as_reported.physical_error_rate.value | sci }}, a surface-code
cycle of {{ assumptions_as_reported.surface_code_cycle_time.value | sci }} s, and a reaction time of
{{ assumptions_as_reported.reaction_time.value | sci }} s for the control system to decode a measurement and
act on it. It lays the computation out with Gidney–Fowler CCZ factories feeding ripple-carry additions
that are limited by that reaction time, uses distance-{{ assumptions_as_reported.code_distance.value }}
surface-code patches, and accepts a retry risk of {{ assumptions_as_reported.retry_risk.value | g }} per run
(Table 3). Including repeated runs, it arrives at about {{ reported.figures.physical_qubits.value | million }}
physical qubits and about {{ reported.figures.runtime_seconds.value | hours }} (title).

## What QAC did

We built the modular exponentiation of the paper's Section 2 as a circuit in Q#, the programming language of
the [QDK](https://github.com/microsoft/qdk) (version {{ reproductions.0.results.tooling.packages.qdk }}), and
costed it ourselves rather than evaluating the paper's formulas. The
[executed notebook](https://github.com/QuantumApplicationsCenter/qac-claims/blob/main/claims/gidney-ekera-rsa2021/reproductions/qsharp-modexp-qre-2026-11/notebook.ipynb)
walks through every step.

**The circuit.** Each register is stored in runway pieces with coset padding at the top. Each windowed
multiplication is two multiply-adds and a swap. Each multiply-add looks up a precomputed multiple of a
constant, addressed by a window of exponent bits and a window of the other register's bits, adds it into
every piece of the target in parallel with Cuccaro's ripple-carry adder, and uncomputes the lookup by
measurement. The exponent is read out by the semi-classical Fourier transform, a few qubits at a time.

**Checking it.** On small instances the notebook checks the adders on random inputs, and the whole
exponentiation exactly against modular powers, with one, two and three runway pieces. It checks that
preparing the padding and runways in superposition fails exactly as often as an exhaustive classical count
predicts; with tiny paddings that is often, which is the approximation the paper bounds. And it runs order
finding end to end: the measured frequencies land on the peaks of the ideal distribution, so the arithmetic
keeps the phases that Shor's algorithm needs.

**Logical counts.** With Table 3's parameters ($n_e$ = {{ reproductions.0.results.inputs.factoring.parameters.n_e | n }}
exponent qubits, windows of {{ reproductions.0.results.inputs.factoring.parameters.c_exp }} and
{{ reproductions.0.results.inputs.factoring.parameters.c_mul }} bits, runways every
{{ reproductions.0.results.inputs.factoring.parameters.c_sep | n }} bits, padding of
{{ reproductions.0.results.inputs.factoring.parameters.c_pad }} bits), the circuit needs
{{ reproductions.0.figures.toffoli_count.value | sci }} Toffoli gates per run, a ratio of
{{ comparisons[aspect=toffoli_count].ratio | x }} to the paper's figure, and
{{ reproductions.0.figures.logical_qubits.value | n }} logical qubits at its peak. As a cross-check, the
notebook also downloads the authors' own cost script from arXiv and reruns it: its parameter search selects
exactly Table 3's configuration, and the circuit needs a fraction of a percent fewer Toffolis than the script counts. The
notebook accounts for that difference part by part: the circuit's lookup uncomputation is cheaper, its
adders are one Toffoli shorter per piece, it has slightly more lookup additions because it uses whole
windows, and it includes runway reductions and an initialization that the script leaves out.

The circuit's peak of {{ reproductions.0.figures.logical_qubits.value | n }} logical qubits is three
registers of $n + 2c_\text{pad}$ qubits, the exponent window, one runway carry and the lookup's temporary
qubits. It sits above the expression $3n + 0.002\,n \lg n$ mostly because of the padding and runways.

**Physical resources.** The headline figures come from the authors' script (Sec. 2.14 says so), so we
rebuilt its cost model as code, each formula tied to the script function it comes from, and applied it to
the circuit's own counts. Its layout sizes the CCZ factories at Table 3's level-1 distance of
{{ assumptions_as_reported.level1_code_distance.value }}, places enough of them beside each runway piece to
keep up with additions limited by the reaction time, and stacks the registers above them. Its timing charges
each lookup addition one reaction time per Toffoli of a piece's adder and half a code depth per Toffoli of
the lookup. Its retry risk combines failures from the surface code, the factories, the approximation and
post-processing. Fed the script's own inputs, the rebuilt model returns the script's outputs; fed the
circuit's counts, it gives {{ reproductions.0.figures.physical_qubits.value | million }} physical qubits
({{ reproductions.0.figures.physical_qubits.value | n }}),
{{ reproductions.0.results.physical.0.runtime_seconds_per_shot | hours }} per run, and
{{ reproductions.0.figures.runtime_seconds.value | hours }} expected including repeated runs, with a retry
risk close to Table 3's.

We also rebuilt the simpler layout the text works through by hand (Secs. 2.10–2.14), at a level-1 distance
of 17. It gives {{ reproductions.0.results.physical.1.physical_qubits | million }} physical qubits, the
paper's own hand estimate, which Sec. 2.14 prints as about 23 million. Finally, the QDK resource estimator,
given the same counts and left to choose, picks distance-{{ reproductions.0.results.physical.2.code.distance }}
patches, as Table 3 does.

## How to read the comparison

The Toffoli count compares the same construction at the same parameters, and it agrees closely
({{ comparisons[aspect=toffoli_count].ratio | x }}). The physical ratios
({{ comparisons[aspect=physical_qubits].ratio | x }} for physical qubits and
{{ comparisons[aspect=runtime_seconds].ratio | x }} for runtime) are mostly rounding: the script's
19.25 million qubits and 7.31 expected hours are printed as 20 million and 8 hours. They are not
independent confirmations of equal weight. The qubit count follows from the script's layout formulas and
the register sizes alone, so it would come out the same for any circuit with these registers; what the
circuit's counts decide is the time per run and the retry risk, which land within 1% of the script's.

The text's own layout lands above the headline for the reason the paper gives in Sec. 2.14: it is a
simplified hand calculation at a larger level-1 distance. Its retry risk is lower than Table 3's, not higher:
distillation error falls steeply with the level-1 distance, and at 17 it is much lower than the headline
model's at Table 3's 15, which outweighs the layout's higher topological error. (Sec. 2.12's figure at 17 is
itself about ten times what the script's formula gives at that distance; the record notes the disagreement.)

The estimator's figures show which assumptions carry the claim. It picks the same code distance, but its
runtime is far longer, {{ reproductions.0.results.physical.2.runtime_seconds | hours }}, because it executes
the Toffolis one after another and has no notion of the reaction-limited additions that run in parallel
runway pieces. Its qubit count, {{ reproductions.0.results.physical.2.physical_qubits | million }}, is close to
the headline only by coincidence: its layout roughly doubles the logical qubits for routing, and its
factories are a fraction of a percent of the total. The paper's
{{ reported.figures.runtime_seconds.value | hours }} is a property of its architecture, not just of the gate
count.

## What this does not show, and what comes next

- The qubit count is not an independent check of the layout: it uses the script's footprint formulas, which
  depend only on the register sizes.
- The CCZ factory is not rebuilt or simulated; its size and error per state come from the script's formulas,
  which follow the spreadsheet of Gidney and Fowler (2019), and the text's own distillation figure disagrees
  with them by about a factor of ten.
- The full-size circuit is counted, not simulated. The order-finding check uses a small modulus and a single
  runway piece, so the runways are checked only on computational basis states.
- No logical-qubit comparison is made, because the paper prints only an asymptotic expression.
- A natural next step is to build the CCZ factory of the paper's Refs. 36 and 37 and check its footprint and
  error per state against the script's formulas.

## Reproducing this result

The [notebook](https://github.com/QuantumApplicationsCenter/qac-claims/blob/main/claims/gidney-ekera-rsa2021/reproductions/qsharp-modexp-qre-2026-11/notebook.ipynb)
runs in about {{ reproductions.0.run.duration_seconds | n }} seconds on a laptop, in the environment pinned by
`requirements.lock.txt` (Python {{ reproductions.0.results.tooling.python }}). It downloads the authors'
script from arXiv, so it needs network access. From a checkout of this repository:

```bash
python3.10 -m venv .venv && source .venv/bin/activate
pip install -r claims/gidney-ekera-rsa2021/reproductions/qsharp-modexp-qre-2026-11/requirements.lock.txt
pip install -e ".[execute]"
qacclaims execute claims/gidney-ekera-rsa2021/reproductions/qsharp-modexp-qre-2026-11
```

The last command re-executes the notebook and reports any difference from the committed `results.json`.
