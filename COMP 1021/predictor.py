"""
COMP1021 Exam Question Predictor
Based on 7 years (2018-2024) of past exam data.
Analyzes topic frequency, difficulty trends, and predicts likely topics for upcoming exams.
"""

import json
import os
import re
from collections import Counter, defaultdict

# ── Topic Normalization Map ──
# Maps raw topic strings from exam.json to standardized categories
TOPIC_MAP = {
    # Turtle Graphics
    "Turtle": "Turtle Graphics",
    "Turtle Graphics Visualization": "Turtle Graphics",
    "Turtle Visual Pathing": "Turtle Graphics",
    "Turtle Nested Loop Visual Selection": "Turtle Graphics",
    "Turtle Nested Loops Square Count": "Turtle Graphics",
    "Turtle Square/Rectangle Counting": "Turtle Graphics",
    "Turtle Pattern Visual Output": "Turtle Graphics",
    "Turtle bgcolor and Gradient Loop Filling": "Turtle Graphics",
    "Turtle digit Function Drawing Trace": "Turtle Graphics",
    "Turtle Color Str Concatenation": "Turtle Graphics",
    "Turtle Performance Optimization": "Turtle Graphics",
    "Turtle Geometry Visual Analysis": "Turtle Graphics",
    "Turtle Random Walk Debugging": "Turtle Graphics",
    "Turtle Dot Gradient Loop Filling": "Turtle Graphics",
    "Turtle Circle digit Drawing Visualization": "Turtle Graphics",
    "Complex Piano Keyboard Loop Construction": "Turtle Graphics",
    "Turtle Color List Analysis": "Turtle Graphics",
    "Turtle Magic Number Modulo": "Turtle Graphics",
    "Turtle Loop Iteration Counting": "Turtle Graphics",
    "Turtle Gradient Visual Program Selection": "Turtle Graphics",
    "Turtle Rainbow Color List Debugging": "Turtle Graphics",
    "Infinite Loop Geometry Prediction": "Turtle Graphics",
    "Turtle Objects": "Turtle Graphics",
    "Digit Recognition": "Turtle Graphics",
    "Geometry": "Turtle Graphics",
    "Angles": "Turtle Graphics",
    "Polygon Angles": "Turtle Graphics",
    "Circle Pattern": "Turtle Graphics",
    "Pie Chart Logic": "Turtle Graphics",

    # Arithmetic & Operators
    "Arithmetic": "Arithmetic",
    "Quadrillion Division": "Arithmetic",
    "Division Accuracy": "Arithmetic",
    "Squaring ID": "Arithmetic",
    "Arithmetic Optimization": "Arithmetic",
    "Exponentiation": "Arithmetic",
    "Formula implementation": "Arithmetic",
    "Reverse Engineering Arithmetic": "Arithmetic",
    "Cat Age Formula": "Arithmetic",
    "Step-by-Step Computation": "Arithmetic",
    "Cannon Ball Summation Pattern": "Arithmetic",
    "Shaded Area": "Arithmetic",

    # Control Flow
    "If/Elif/Else": "Conditionals",
    "Nested Conditionals": "Conditionals",
    "Logic Flow": "Conditionals",
    "Simple Logic": "Conditionals",
    "If-Else Flow Prediction": "Conditionals",
    "Conditional Flow": "Conditionals",
    "Variable Comparison": "Conditionals",
    "Variable Values": "Conditionals",

    # Loops
    "Loops": "Loops",
    "While Loop": "While Loop",
    "Nested Loops": "Nested Loops",
    "Nested While Loops": "Nested Loops",
    "Multiple Nested While Loops": "Nested Loops",
    "Nested Loops Hello Counting": "Nested Loops",
    "Nested While Loop Trace": "Nested Loops",
    "Circle Counting": "Nested Loops",
    "Iteration Counting": "Nested Loops",
    "Loop Sum": "Loops",
    "Loop Selection": "Loops",
    "Voting Logic": "While Loop",

    # Lists
    "Lists": "Lists",
    "Indexing": "Lists",
    "Value Modification": "Lists",
    "Append": "Lists",
    "List .index() Method": "Lists",
    "List Indexing": "Lists",
    "List Modification": "Lists",
    "List sort/reverse/remove Methods": "Lists",
    "List reverse/insert": "Lists",
    "List Cycling": "Lists",
    "2D List Indexing Arithmetic": "2D Lists",
    "2D List Navigation Search (s/w/n/e)": "2D Lists",
    "2D List Navigation/Exit Search Logic": "2D Lists",
    "sum() Function": "Lists",
    "sum() / len() Average Calculation": "Lists",
    "Tuple List Filtering/Counting": "Lists",
    "List count() Implementation": "Lists",

    # Strings
    "Strings": "String Operations",
    "Complex Slicing": "String Slicing",
    "String Output": "String Operations",
    "String Slicing": "String Slicing",
    "Negative String Slicing Patterns": "String Slicing",
    "Complex Negative Index Slicing (eat melon)": "String Slicing",
    "Advanced String Slicing (python is cool)": "String Slicing",
    "Date Format Conversion": "String Slicing",
    "String Iteration": "String Operations",
    "String to Variable Mapping": "String Operations",
    "String Word Generation": "String Operations",

    # Functions
    "Functions": "Functions",
    "def/return": "Functions",
    "Function Variable Persistence": "Functions",
    "Function Trace Counting (really)": "Functions",
    "Nested Function Counting": "Functions",
    "Digit Generation": "Functions",

    # Boolean
    "Boolean Logic": "Boolean Logic",
    "Boolean Logic Complex Operators": "Boolean Logic",
    "Logical Not": "Boolean Logic",
    "Variable Assignment": "Boolean Logic",
    "Precision Comparison": "Boolean Logic",

    # Random
    "Random": "Random Module",
    "Random Choice": "Random Module",
    "Random randint Probability": "Random Module",
    "Random randint Suitability Debugging": "Random Module",
    "Random Cough/Sneeze Output Debugging": "Random Module",
    "Max Possible Value": "Random Module",

    # Modulo
    "Modulo": "Modulo Operator",
    "Modulo Arithmetic": "Modulo Operator",
    "Modulo Logic": "Modulo Operator",

    # range()
    "Range Step Counting": "range() Function",
    "range() Reverse Order": "range() Function",
    "range() selection": "range() Function",

    # Pattern / Grid
    "Grid Searching (O vs D)": "Pattern/Grid",
    "Pattern Printing": "Pattern/Grid",

    # Debugging
    "Logic Debugging": "Debugging",
    "Conditional Logic Debugging": "Debugging",
    "Crash Detection": "Debugging",
    "Program Termination Analysis": "Debugging",
    "Passcode Validation": "Debugging",

    # Others
    "Comments": "Comments/Print",
    "print(end='')": "Comments/Print",
    "Code Structure": "Indentation",
    "Indentation Units": "Indentation",
    "Math Module": "Math Module",
    "Geometry Formula": "Math Module",
    "count() Method": "String Operations",
    "count()": "String Operations",
    "Input Conversion": "Input/Type Conversion",
    "int()": "Input/Type Conversion",
    "Dictionary": "Dictionary",
    "Dictionary .items() Student Percentage": "Dictionary",
    "Tuple Indexing": "Tuples",
    "List/Tuple Syntax": "Tuples",
    "Color Selection": "Turtle Graphics",
    "Event Handling": "Event Handling",
    "Final Position": "Turtle Graphics",
    "Break/Continue Trace Counting": "Break/Continue",
    "Girlfriends count": "Functions",
}


def load_data(filepath):
    """Load exam data from JSON file."""
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)


def normalize_topic(raw_topic):
    """Normalize a raw topic string to a standard category."""
    return TOPIC_MAP.get(raw_topic, raw_topic)


def normalize_all_topics(question):
    """Return set of normalized topics for a question."""
    return list(set(normalize_topic(t) for t in question["topic"]))


def analyze_topic_frequency(data):
    """Count how many times each normalized topic appears across all years."""
    topic_count = Counter()
    for q in data:
        for t in q["topic"]:
            nt = normalize_topic(t)
            topic_count[nt] += 1
    return topic_count


def analyze_topic_by_year(data):
    """Build a year -> topic -> count mapping."""
    year_topic = defaultdict(lambda: Counter())
    for q in data:
        year = q["year"]
        for t in q["topic"]:
            nt = normalize_topic(t)
            year_topic[year][nt] += 1
    return dict(year_topic)


def analyze_marks_by_topic(data):
    """Average marks per normalized topic."""
    topic_marks = defaultdict(list)
    for q in data:
        for t in q["topic"]:
            nt = normalize_topic(t)
            topic_marks[nt].append(q["marks"])
    return {t: sum(m) / len(m) for t, m in topic_marks.items()}


def analyze_difficulty_by_year(data):
    """Average difficulty score per year (Low=1, Medium=2, High=3)."""
    diff_map = {"Low": 1, "Medium": 2, "High": 3, "Very High": 4}
    year_diff = defaultdict(list)
    for q in data:
        year = q["year"]
        d = diff_map.get(q["difficulty"], 2)
        year_diff[year].append(d)
    return {y: sum(v) / len(v) for y, v in sorted(year_diff.items())}


def calculate_topic_appearance_rate(data):
    """For each topic, calculate in how many distinct years it appeared."""
    all_years = sorted(set(q["year"] for q in data))
    topic_years = defaultdict(set)
    for q in data:
        for t in q["topic"]:
            nt = normalize_topic(t)
            topic_years[nt].add(q["year"])
    result = {}
    for topic, years in topic_years.items():
        result[topic] = {
            "years_appeared": sorted(years),
            "appearance_count": len(years),
            "total_years": len(all_years),
            "appearance_rate": len(years) / len(all_years),
        }
    return result


def predict_next_exam(data, target_year=2025):
    """
    Predict topics likely to appear in the next exam.
    Uses frequency analysis, recency weighting, and cyclical pattern detection.
    """
    all_years = sorted(set(q["year"] for q in data))
    appearance = calculate_topic_appearance_rate(data)
    year_topic = analyze_topic_by_year(data)
    avg_marks = analyze_marks_by_topic(data)

    predictions = {}

    for topic, info in appearance.items():
        # Base probability from historical appearance rate (scaled down)
        base_prob = info["appearance_rate"] * 0.6

        # Recency boost: appeared in recent years gets a boost
        recency_score = 0
        for y in info["years_appeared"]:
            weight = 1.0 / (target_year - y + 1)
            recency_score += weight
        recency_score = min(recency_score / 3, 0.15)

        # Streak detection: if appeared N consecutive recent years, likely continues
        streak = 0
        for y in reversed(all_years):
            if y in info["years_appeared"]:
                streak += 1
            else:
                break
        streak_bonus = min(streak * 0.03, 0.15)

        # Gap penalty: if topic hasn't appeared recently, penalty
        last_year = max(info["years_appeared"])
        gap = target_year - last_year
        gap_penalty = min(gap * 0.08, 0.3) if gap > 1 else 0

        # Cyclical pattern: if topic appears every N years
        cycle_bonus = 0
        if len(info["years_appeared"]) >= 2:
            gaps = []
            yrs = sorted(info["years_appeared"])
            for i in range(1, len(yrs)):
                gaps.append(yrs[i] - yrs[i - 1])
            if gaps:
                avg_gap = sum(gaps) / len(gaps)
                years_since_last = target_year - last_year
                if abs(years_since_last - avg_gap) <= 1:
                    cycle_bonus = 0.05

        # Combined probability
        prob = base_prob + recency_score + streak_bonus - gap_penalty + cycle_bonus
        prob = max(0.05, min(prob, 0.95))

        predictions[topic] = {
            "probability": round(prob, 3),
            "base_rate": round(base_prob, 3),
            "recency_boost": round(recency_score, 3),
            "streak_bonus": round(streak_bonus, 3),
            "gap_penalty": round(gap_penalty, 3),
            "cycle_bonus": round(cycle_bonus, 3),
            "avg_marks": round(avg_marks.get(topic, 0), 1),
            "years_appeared": info["years_appeared"],
            "last_appeared": last_year,
        }

    # Sort by probability
    predictions = dict(
        sorted(predictions.items(), key=lambda x: x[1]["probability"], reverse=True)
    )
    return predictions


def generate_predicted_exam_structure(predictions, total_marks=50, num_questions=8):
    """Generate a predicted exam structure based on prediction probabilities."""
    # Select top topics by probability
    top_topics = list(predictions.items())[:num_questions + 5]

    exam = []
    used_marks = 0
    diff_order = ["Low", "Low", "Medium", "Medium", "Medium", "High", "High", "High"]

    for i in range(min(num_questions, len(top_topics))):
        topic_name, info = top_topics[i]
        avg_m = info["avg_marks"]
        marks = max(4, min(10, round(avg_m)))
        difficulty = diff_order[i] if i < len(diff_order) else "Medium"

        exam.append({
            "question_no": f"Q{i + 1}",
            "predicted_topic": topic_name,
            "probability": info["probability"],
            "estimated_marks": marks,
            "estimated_difficulty": difficulty,
            "last_appeared": info["last_appeared"],
        })
        used_marks += marks

    return exam


def print_analysis_report(data):
    """Print a comprehensive analysis report."""
    import sys
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

    print("=" * 70)
    print("  COMP1021 Exam Question Analysis Report (2018-2024)")
    print("=" * 70)

    # 1. Topic Frequency
    print("\n[1] Topic Frequency")
    print("-" * 50)
    freq = analyze_topic_frequency(data)
    for topic, count in freq.most_common(20):
        bar = "#" * count
        print(f"  {topic:<30} {count:>3}  {bar}")

    # 2. Year-by-year appearance rate
    print(f"\n[2] Topic Appearance Rate")
    print("-" * 50)
    appearance = calculate_topic_appearance_rate(data)
    sorted_app = sorted(appearance.items(), key=lambda x: x[1]["appearance_rate"], reverse=True)
    for topic, info in sorted_app[:15]:
        rate = info["appearance_rate"]
        bar = "*" * info["appearance_count"] + "." * (info["total_years"] - info["appearance_count"])
        print(f"  {topic:<30} {rate:.0%}  ({info['appearance_count']}/{info['total_years']}yr)  {bar}")

    # 3. Difficulty trend
    print(f"\n[3] Difficulty Trend by Year")
    print("-" * 50)
    diff_trend = analyze_difficulty_by_year(data)
    for year, avg_diff in diff_trend.items():
        bar = "X" * round(avg_diff) + "-" * (4 - round(avg_diff))
        print(f"  {year}:  {avg_diff:.2f}  [{bar}]")

    # 4. Predictions
    print(f"\n[4] 2025 Exam Predictions")
    print("-" * 50)
    predictions = predict_next_exam(data, target_year=2025)
    for i, (topic, info) in enumerate(list(predictions.items())[:15]):
        prob = info["probability"]
        bar = "|" * int(prob * 20) + "." * (20 - int(prob * 20))
        tag = "[!!]" if prob >= 0.8 else "[! ]" if prob >= 0.5 else "[  ]"
        print(f"  {tag} {topic:<30} {prob:.0%}  {bar}  (avg {info['avg_marks']:.0f}pt, last {info['last_appeared']})")

    # 5. Predicted exam structure
    print(f"\n[5] Predicted Exam Structure")
    print("-" * 50)
    exam = generate_predicted_exam_structure(predictions)
    total = 0
    for q in exam:
        total += q["estimated_marks"]
        print(f"  {q['question_no']}  ({q['estimated_marks']}pt)  {q['estimated_difficulty']:<7}  "
              f"{q['predicted_topic']}  [{q['probability']:.0%}]")
    print(f"  {'Total':<5} ({total}pt)")

    print("\n" + "=" * 70)
    return predictions


if __name__ == "__main__":
    script_dir = os.path.dirname(os.path.abspath(__file__))
    data_path = os.path.join(script_dir, "exam.json")
    data = load_data(data_path)
    predictions = print_analysis_report(data)
