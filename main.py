import os

from algorithms import (
    generate_random_scenario,
    generate_all_scenarios,
    generate_randmised_testset,
    generate_static_greedy_testset
)
from fitness import SpecificationLoader, ScenarioFitness
from helpers import (
    print_header,
    print_tree,
    print_scenario,
    get_scenario_ids,
    parse_ndm_file,
    is_scenario_valid,
    print_scenario_summary
)
from mcan_upper_bound import SarkarColbournBounds
from ndm_visaliser import parse_ndm_content, draw_tree
from similarity import compare_testsets

if __name__ == '__main__':
    filename = 'tests/case_study'

    # --- Tree Parsing and Basic Scenario Exploration ---
    with open(filename + '.ndm', 'r') as f:
        ndm_content = f.read()
        root = parse_ndm_file(ndm_content)

    print_header('Tree Structure')
    print_tree(root)

    print_header('Random Scenario')
    random_scenario = generate_random_scenario(root)
    print_scenario(random_scenario)
    print(f'\nScenario IDs: {get_scenario_ids(random_scenario)}')

    print_header('Validation Check')
    is_valid, msg = is_scenario_valid(random_scenario, root)
    print(f'Is valid scenario? {is_valid} -> {msg}')

    # --- Exhaustive Generation (Optional) ---
    print_header('Exhaustive Generation')
    all_scenarios = generate_all_scenarios(root)
    print(f'Total possible scenarios: {len(all_scenarios)}')

    # --- Constrained Covering Arrays (CCA) Generation ---
    print_header('Randomised Generation')
    randomised_testset = generate_randmised_testset(root, n=2, num_attempts=100, verbose=False)
    print_scenario_summary(randomised_testset, print_first_n=5)
    print(f'... and {len(randomised_testset) - 5} more.')

    # --- Static Greedy Generation ---
    print_header('Static Greedy Scenario Generation')
    greedy_testset = generate_static_greedy_testset(root, n=2)
    print_scenario_summary(greedy_testset, print_first_n=5)
    print(f'... and {len(greedy_testset) - 5} more.')

    # --- Similarity Comparison ---
    print_header('Comparing Randomised vs. Static Greedy Testsets')
    compare_testsets(randomised_testset, greedy_testset)

    # --- Fitness Evaluation and Cost Ranking ---
    print_header('Scenarios Ranked by Cost (Fitness)')
    yaml_file = filename + '.yaml'
    if os.path.exists(yaml_file):
        loader = SpecificationLoader(yaml_file)
        loader.bind(root)

        ranked = sorted(greedy_testset, key=lambda s: ScenarioFitness(s).aggregate('cost_eur') or 0)

        for rank, scenario in enumerate(ranked, 1):
            fitness = ScenarioFitness(scenario)
            labels = fitness.aggregate('label') or []
            total_cost = fitness.aggregate('cost_eur') or 0
            total_co2 = fitness.aggregate('co2_kg') or 0
            total_days = fitness.aggregate('duration_days') or 0

            print(f'{rank:2}. {total_cost:>7,.0f} eur ; {total_co2:>7,.0f} kg CO2 ; {total_days:3} days work')
            if labels:
                print(f"{' ' * 4}{' | '.join(labels)}")
    else:
        print(f"Skipping fitness evaluation: '{yaml_file}' not found.")

    # --- Mathematical Upper Bounds ---
    print_header('Theoretical Upper Bounds (Sarkar-Colbourn)')
    try:
        # Example parameters for t-way (t), columns (k), and values per column (v)
        calculator = SarkarColbournBounds(t=2, k=20, v=5)
        slj = calculator.classic_slj_bound()
        lll = calculator.exact_lll_bound()
        ts_bound, ts_n1, ts_n2 = calculator.two_stage_alteration_bound()

        print(f'Baseline SLJ Bound: {slj}')
        print(f'Exact LLL Bound:    {lll}')
        print(f'Two-Stage Bound:    {ts_bound} (Split: {ts_n1} random + {ts_n2} patches)')
    except Exception as e:
        print(f'Could not calculate bounds: {e}')

    # --- Tree Visualisation ---
    print_header('Tree Visualisation')
    lines = ndm_content.strip().split('\n')
    vis_root, vis_nodes = parse_ndm_content(lines)

    pdf_filename = filename.split('/')[-1] + '.pdf'
    draw_tree(vis_root, vis_nodes, pdf_filename)
    print(f"Visualisation saved to 'tests/{pdf_filename}'.")
