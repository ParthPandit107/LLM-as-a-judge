# LLM-as-Judge Evaluation Pipeline

This is a simple pipeline to evaluate and compare two different model outputs (Model A vs Model B) using an LLM judge. It runs pairwise evaluation, checks for position bias, and validates the judge using adversarial cases.

## Features

- Explicit rubric scoring (Correctness, Faithfulness, Completeness, Instruction-following, Tone/Safety)
- Position bias mitigation (runs each pair in both A/B and B/A orders and checks the flip rate)
- Robust JSON fallback parser in case the LLM returns malformed output
- Token usage and cost tracking
- Local validation suite using adversarial cases (Verbose-but-Wrong)

## Setup

1. Make sure your `.env` file contains your Gemini API key:
```env
GEMINI_API_KEY=your_key_here
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

## How to Run

### 1. Run Judge Validation
To verify if the judge gets fooled by length or style bias, run:
```bash
python validate_judge.py
```
This runs the judge on an adversarial case (Verbose-but-Wrong answer vs Terse-but-Correct answer) and prints the raw judge prompt and response logs.

### 2. Run the Evaluation Pipeline
To run the evaluation on the full test suite and calculate the position bias flip rate, run:
```bash
python run_pipeline.py
```
This prints the comparison summary, flip rates, and criteria scores, and saves the report to `logs/report.json`.
