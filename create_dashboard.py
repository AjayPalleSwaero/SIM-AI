#!/usr/bin/env python3
"""
Create visual dashboard with charts comparing model scores vs human scores
for each evaluation metric.
"""

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path

# Set style
sns.set_style("whitegrid")
plt.rcParams['figure.figsize'] = (14, 8)

# Metrics to visualize
METRICS = ["novelty", "usefulness", "feasibility", "scalability", "sustainability"]

# Color scheme for different scorers
COLORS = {
    'Gemini': '#4285F4',      # Google Blue
    'GPT-4o-mini': '#10A37F', # OpenAI Green
    'GPT-5': '#FF6B6B',       # Red
    'Human': '#FFD700'        # Gold
}

def load_data():
    """Load comparison data and human scores."""
    # Load comparison Excel (has model scores)
    comparison_df = pd.read_excel('comparison.xlsx', header=1)

    # Load human scores CSV (has numeric human scores)
    human_df = pd.read_csv('data/human_scores.csv')

    return comparison_df, human_df

def range_to_numeric(range_str):
    """Convert range string like '1-2' or '9-10' to midpoint numeric value."""
    if pd.isna(range_str):
        return None

    try:
        # Try direct conversion first (in case it's already numeric)
        return float(range_str)
    except (ValueError, TypeError):
        pass

    # Handle range format like "1-2" or "9-10"
    if isinstance(range_str, str) and '-' in range_str:
        parts = range_str.split('-')
        if len(parts) == 2:
            try:
                low = float(parts[0])
                high = float(parts[1])
                return (low + high) / 2.0
            except ValueError:
                return None

    return None


def extract_metric_scores(comparison_df, human_df, metric):
    """Extract scores for a specific metric from all sources."""
    data = []

    # Map metrics to their column suffix
    metric_suffix_map = {
        'novelty': '',
        'usefulness': '.1',
        'feasibility': '.2',
        'scalability': '.3',
        'sustainability': '.4'
    }

    suffix = metric_suffix_map.get(metric.lower(), '')

    # Column names for this metric
    gemini_col = f'Gemini_score{suffix}'
    gpt4_mini_col = f'GPT-4o-mini_score{suffix}'
    gpt5_col = f'GPT-5_score{suffix}'

    # Get all CIDs
    cids = comparison_df['CID'].values

    for cid in cids:
        comp_row = comparison_df[comparison_df['CID'] == cid]
        if comp_row.empty:
            continue
        comp_row = comp_row.iloc[0]

        human_row = human_df[human_df['CID'] == cid]

        # Extract model scores
        gemini_score = comp_row.get(gemini_col) if gemini_col in comparison_df.columns else None
        gpt4_mini_score = comp_row.get(gpt4_mini_col) if gpt4_mini_col in comparison_df.columns else None
        gpt5_score = comp_row.get(gpt5_col) if gpt5_col in comparison_df.columns else None

        # Human score from CSV (convert range to numeric)
        human_score = None
        if not human_row.empty:
            human_col = f'Human_{metric.capitalize()}'
            if human_col in human_df.columns:
                human_score_raw = human_row.iloc[0][human_col]
                human_score = range_to_numeric(human_score_raw)

        # Add to data (only if score is valid)
        if pd.notna(gemini_score):
            data.append({'CID': cid, 'Score': float(gemini_score), 'Model': 'Gemini'})
        if pd.notna(gpt4_mini_score):
            data.append({'CID': cid, 'Score': float(gpt4_mini_score), 'Model': 'GPT-4o-mini'})
        if pd.notna(gpt5_score):
            data.append({'CID': cid, 'Score': float(gpt5_score), 'Model': 'GPT-5'})
        if human_score is not None:
            data.append({'CID': cid, 'Score': float(human_score), 'Model': 'Human'})

    return pd.DataFrame(data)

def create_metric_chart(metric_df, metric, ax):
    """Create a scatter plot for a specific metric."""
    # Plot each model with different colors
    for model in ['Gemini', 'GPT-4o-mini', 'GPT-5', 'Human']:
        model_data = metric_df[metric_df['Model'] == model]
        if not model_data.empty:
            ax.scatter(
                model_data['CID'],
                model_data['Score'],
                label=model,
                color=COLORS[model],
                s=100,  # marker size
                alpha=0.7,
                edgecolors='black',
                linewidth=0.5
            )

    ax.set_xlabel('Idea ID (CID)', fontsize=12, fontweight='bold')
    ax.set_ylabel('Score', fontsize=12, fontweight='bold')
    ax.set_title(f'{metric.capitalize()} Scores Comparison', fontsize=14, fontweight='bold')
    ax.legend(loc='best', framealpha=0.9)
    ax.grid(True, alpha=0.3)

    # Set y-axis limits
    ax.set_ylim(0, 11)

    # Rotate x-axis labels if needed
    ax.tick_params(axis='x', rotation=45)

def create_dashboard():
    """Create complete dashboard with all metrics."""
    print("Loading data...")
    comparison_df, human_df = load_data()

    print(f"Found {len(comparison_df)} ideas in comparison data")
    print(f"Found {len(human_df)} ideas in human scores")

    # Create figure with subplots (5 metrics)
    fig, axes = plt.subplots(3, 2, figsize=(18, 14))
    fig.suptitle('AI Model vs Human Evaluation Scores Dashboard',
                 fontsize=16, fontweight='bold', y=0.995)

    # Flatten axes for easier iteration
    axes_flat = axes.flatten()

    # Create chart for each metric
    for idx, metric in enumerate(METRICS):
        print(f"Processing {metric}...")
        metric_df = extract_metric_scores(comparison_df, human_df, metric)
        create_metric_chart(metric_df, metric, axes_flat[idx])

    # Hide the last subplot (we only have 5 metrics)
    axes_flat[5].axis('off')

    # Adjust layout
    plt.tight_layout()

    # Save the dashboard
    output_file = 'evaluation_dashboard.png'
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    print(f"\nDashboard saved as: {output_file}")

    # Also create individual charts
    print("\nCreating individual metric charts...")
    for metric in METRICS:
        fig_individual = plt.figure(figsize=(12, 6))
        ax = fig_individual.add_subplot(111)

        metric_df = extract_metric_scores(comparison_df, human_df, metric)
        create_metric_chart(metric_df, metric, ax)

        output_file = f'chart_{metric}.png'
        plt.savefig(output_file, dpi=300, bbox_inches='tight')
        print(f"  Saved: {output_file}")
        plt.close()

    # Show the main dashboard
    plt.show()

    print("\nDashboard creation complete!")

if __name__ == "__main__":
    create_dashboard()
