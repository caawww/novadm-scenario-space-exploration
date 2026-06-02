# NovaDM Scenario Space Exploration

This repository contains a Python framework developed for exploring, generating, and optimising scenario spaces within NovaDM workflows.
The system utilises Action Trees parsed from domain-specific `.ndm` files to construct valid configurations, using software engineering testing methodologies to guarantee $n$-wise coverage while strictly respecting structural dependencies and mutual exclusivity constraints.

## Features

* **Action Tree Parsing:** Reconstructs complex `AND` / `XOR` tree topologies directly from `.ndm` files, tracking hierarchical depths and execution rules.
* **Scenario Generation Algorithms:**
    * **Randomised Generation:** Generates valid $n$-wise (e.g., pairwise) test using an optimisation loop to satisfy combinations.
    * **Static Greedy Generation:** A deterministic approach to achieving systematic $n$-wise coverage with automated branch padding.
    * **Exhaustive & Random Sampling:** Complete exhaustive brute-force scenario space enumeration alongside lightweight uniform random paths.
* **Fitness & Specification Evaluation:** Seamlessly links parameter attributes from `.yaml` metrics to calculate aggregated scenario outcomes (e.g., total financial cost in EUR, carbon footprint in kg CO$_2$, and labour duration in days).
* **Testset Similarity & Metrics:** Evaluates differences and coverage patterns between generated test sets using exact Jaccard similarity, structural Chamfer distance, and feature selection bias matching.
* **PDF Visualisation:** Automatically exports diagrams of the parsed structural tree.

## File Structure

* `main.py`: The primary file, runs the pipeline sequentially from file parsing, scenario generation, and dataset similarity matching to fitness ranking and chart visualisation.
* `tests/generate_spec.py`: Utilities for reading an `.ndm` tree layout and outputting a balanced `.yaml` attribute file template with zero/placeholder entries for every leaf node target.
* `algorithms.py`: Contains combinatorial testing generation algorithms, branch resolution logic, and automated tree-padding scripts.
* `fitness.py`: Implements parsing for property mappings and custom aggregation strategies (`sum`, `max`, `min`, `mean`, `collect`).
* `helpers.py`: System utilities handling custom text parsing, structural validity evaluations (completeness check and conflict detection), and console printing formatters.
* `mcan_upper_bound.py`: Math package calculating deterministic and probabilistic covering array size bounds.
* `model.py`: Core object-oriented data structures representing the NovaDM system components (`Action`, `Scenario`, `Alternative`, `NodeType`, `Aspect`).
* `ndm_visaliser.py`: Matplotlib rendering script that handles node coordinates, connection vectors, and customised typography.
* `similarity.py`: Metric formulas for profiling test set alignment, structural dispersion, and target profile biases.

## Quickstart

Execute the primary pipeline script:
```bash
python main.py
```

---

Dynamically generate a specification skeleton `.yaml` attribute file template from your domain tree model before running evaluation metrics.
It populates standard placeholders (`cost_eur`, `duration_days`, `co2_kg`, `label`) for every available leaf alternative option.
```bash
python tests/generate_spec.py tests/FullExtract.ndm
```

---

## Thesis

The complete text of the master's thesis associated with this framework is available **[here](thesis.pdf)**
 
If you use this framework or reference the methodology in your academic work, please cite it as:
```bibtex
@mastersthesis{zelenak2026exploring,
  author       = {Matej Zelenák},
  title        = {Exploring Renovation Design Spaces: Domain-Specific Methods and Combinatorial Optimisation within NovaDM Workflows},
  institution  = {Department of Electrical and Computer Engineering, Aarhus University},
  year         = {2026},
  month        = {June},
  type         = {Master's thesis}
}
