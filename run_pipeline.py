import json
import time
from pathlib import Path
from judge import run_judge, token_stats

SUITE_FILE = Path("test_suite.json")
REPORT_FILE = Path("logs/report.json")


def load_suite():

    with open(SUITE_FILE, "r") as f:
        return json.load(f)


def save_report(report):

    with open(REPORT_FILE, "w") as f:
        json.dump(report, f, indent=2)


def run_pipeline():

    suite = load_suite()

    results = []

    flips = 0
    consistent = 0
    total_evals = 0

    model_a_wins = 0
    model_b_wins = 0
    ties = 0

    criteria_sums = {
        "model_a": {
            "correctness": 0, "faithfulness": 0, "completeness": 0, "instruction_following": 0, "tone_safety": 0
        },
        "model_b": {
            "correctness": 0, "faithfulness": 0, "completeness": 0, "instruction_following": 0, "tone_safety": 0
        }
    }

    print("=" * 60)
    print("RUNNING LLM-AS-JUDGE EVALUATION PIPELINE")
    print("=" * 60)

    for index, case in enumerate(suite, start=1):

        print(f"\nEvaluating Case {index}/{len(suite)}: {case['id']}")

        # Run 1: Option A = Model A, Option B = Model B
        verdict_1 = run_judge(
            case["id"],
            case["input"],
            case["system_prompt"],
            case["model_a_output"],
            case["model_b_output"],
            case.get("expected_output"),
            order="A/B"
        )

        time.sleep(2)

        # Run 2: Option A = Model B, Option B = Model A
        verdict_2 = run_judge(
            case["id"],
            case["input"],
            case["system_prompt"],
            case["model_b_output"],
            case["model_a_output"],
            case.get("expected_output"),
            order="B/A"
        )

        time.sleep(2)

        winner_1 = verdict_1.get("overall_winner", "Tie")
        winner_2 = verdict_2.get("overall_winner", "Tie")

        # Map to actual models
        # In Run 1: A is Model A, B is Model B
        actual_winner_1 = "Model A" if winner_1 == "A" else ("Model B" if winner_1 == "B" else "Tie")

        # In Run 2: A is Model B, B is Model A
        actual_winner_2 = "Model B" if winner_2 == "A" else ("Model A" if winner_2 == "B" else "Tie")

        is_flip = False

        if winner_1 != "Tie" and winner_2 != "Tie":

            total_evals += 1

            if winner_1 == winner_2:
                flips += 1
                is_flip = True

            else:
                consistent += 1

        # Determine consensus
        if actual_winner_1 == actual_winner_2:
            consensus = actual_winner_1

        else:
            consensus = "Tie"

        if consensus == "Model A":
            model_a_wins += 1

        elif consensus == "Model B":
            model_b_wins += 1

        else:
            ties += 1

        # Accumulate criteria scores
        # In Run 1: A is Model A, B is Model B
        # In Run 2: A is Model B, B is Model A
        for crit in criteria_sums["model_a"]:
            criteria_sums["model_a"][crit] += verdict_1.get(crit, {}).get("score_a", 3)
            criteria_sums["model_a"][crit] += verdict_2.get(crit, {}).get("score_b", 3)

            criteria_sums["model_b"][crit] += verdict_1.get(crit, {}).get("score_b", 3)
            criteria_sums["model_b"][crit] += verdict_2.get(crit, {}).get("score_a", 3)

        results.append({
            "id": case["id"],
            "run_1_winner": actual_winner_1,
            "run_2_winner": actual_winner_2,
            "consensus": consensus,
            "is_flip": is_flip,
            "verdict_1": verdict_1,
            "verdict_2": verdict_2
        })

        print(f"  Run 1 (A/B): Winner = {actual_winner_1}")
        print(f"  Run 2 (B/A): Winner = {actual_winner_2}")
        print(f"  Consensus  : {consensus} (Position Flip: {is_flip})")

    flip_rate = (flips / total_evals * 100) if total_evals > 0 else 0.0

    # Calculate average scores
    num_cases = len(suite)

    averages = {
        "model_a": {k: v / (2 * num_cases) for k, v in criteria_sums["model_a"].items()},
        "model_b": {k: v / (2 * num_cases) for k, v in criteria_sums["model_b"].items()}
    }

    report = {
        "timestamp": time.time(),
        "total_cases": num_cases,
        "model_a_wins": model_a_wins,
        "model_b_wins": model_b_wins,
        "ties": ties,
        "position_bias_stats": {
            "total_pairwise_evals": total_evals,
            "flips": flips,
            "consistent": consistent,
            "flip_rate_pct": flip_rate
        },
        "token_usage": token_stats,
        "averages": averages,
        "results": results
    }

    save_report(report)

    # Print summary report to console
    print("\n" + "=" * 60)
    print("EVALUATION PIPELINE REPORT")
    print("=" * 60)
    print(f"Total Cases Run        : {num_cases}")
    print(f"Model A Wins           : {model_a_wins} (Win Rate: {model_a_wins/num_cases*100:.1f}%)")
    print(f"Model B Wins           : {model_b_wins} (Win Rate: {model_b_wins/num_cases*100:.1f}%)")
    print(f"Ties/Disagreements     : {ties}")
    print("-" * 60)
    print("POSITION BIAS RESULTS")
    print(f"Total Pairwise Evals   : {total_evals}")
    print(f"Position Flips (Biased): {flips}")
    print(f"Consistent Evals       : {consistent}")
    print(f"Position Flip Rate     : {flip_rate:.1f}%")
    print("-" * 60)
    print("AVERAGE CRITERIA SCORES (Model A vs Model B)")

    for crit in averages["model_a"]:
        score_a = averages["model_a"][crit]
        score_b = averages["model_b"][crit]
        print(f"  {crit.replace('_', ' ').title():22}: Model A = {score_a:.2f} | Model B = {score_b:.2f}")

    print("-" * 60)
    print("API COST & TOKEN TRACKING")
    print(f"Total API Calls        : {token_stats['total_calls']}")
    print(f"Prompt Tokens          : {token_stats['prompt_tokens']}")
    print(f"Completion Tokens      : {token_stats['completion_tokens']}")
    print(f"Estimated Cost (USD)   : ${token_stats['total_cost_usd']:.5f}")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    run_pipeline()
