#!/usr/bin/env python3
"""
Create interactive HTML dashboard with charts comparing model scores vs human scores
for each evaluation metric. Can be viewed in any web browser.
"""

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from pathlib import Path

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


def create_interactive_dashboard():
    """Create interactive HTML dashboard with all metrics."""
    print("Loading data...")
    comparison_df, human_df = load_data()

    print(f"Found {len(comparison_df)} ideas in comparison data")
    print(f"Found {len(human_df)} ideas in human scores")

    # Create subplots
    fig = make_subplots(
        rows=3, cols=2,
        subplot_titles=[f'{m.capitalize()} Scores Comparison' for m in METRICS] + [''],
        vertical_spacing=0.12,
        horizontal_spacing=0.1
    )

    # Position mapping
    positions = [
        (1, 1),  # novelty
        (1, 2),  # usefulness
        (2, 1),  # feasibility
        (2, 2),  # scalability
        (3, 1),  # sustainability
    ]

    # Create chart for each metric
    for idx, metric in enumerate(METRICS):
        print(f"Processing {metric}...")
        metric_df = extract_metric_scores(comparison_df, human_df, metric)

        row, col = positions[idx]

        # Plot each model with different colors
        for model in ['Gemini', 'GPT-4o-mini', 'GPT-5', 'Human']:
            model_data = metric_df[metric_df['Model'] == model]
            if not model_data.empty:
                # Only show legend for first subplot
                show_legend = (idx == 0)

                fig.add_trace(
                    go.Scatter(
                        x=model_data['CID'],
                        y=model_data['Score'],
                        mode='markers',
                        name=model,
                        marker=dict(
                            size=10,
                            color=COLORS[model],
                            line=dict(width=1, color='rgba(0,0,0,0.3)')
                        ),
                        legendgroup=model,
                        showlegend=show_legend,
                        hovertemplate=f'<b>{model}</b><br>CID: %{{x}}<br>Score: %{{y:.2f}}<extra></extra>'
                    ),
                    row=row, col=col
                )

        # Update axes for this subplot
        fig.update_xaxes(title_text="Idea ID (CID)", row=row, col=col, showgrid=True, gridcolor='lightgray')
        fig.update_yaxes(title_text="Score", row=row, col=col, range=[0, 11], showgrid=True, gridcolor='lightgray')

    # Update overall layout
    fig.update_layout(
        title={
            'text': 'AI Model vs Human Evaluation Scores - Interactive Dashboard',
            'x': 0.5,
            'xanchor': 'center',
            'font': {'size': 20, 'color': '#2c3e50', 'family': 'Arial Black'}
        },
        height=1200,
        width=1600,
        showlegend=True,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="center",
            x=0.5,
            font=dict(size=12),
            bgcolor='rgba(255,255,255,0.8)',
            bordercolor='gray',
            borderwidth=1
        ),
        plot_bgcolor='white',
        paper_bgcolor='#f8f9fa',
        hovermode='closest'
    )

    # Save as HTML
    output_file = 'dashboard.html'
    fig.write_html(output_file)
    print(f"\nInteractive dashboard saved as: {output_file}")
    print(f"Open it in your browser to interact with the data!")

    # Also create individual metric HTML files
    print("\nCreating individual metric dashboards...")
    for metric in METRICS:
        metric_df = extract_metric_scores(comparison_df, human_df, metric)

        fig_individual = go.Figure()

        for model in ['Gemini', 'GPT-4o-mini', 'GPT-5', 'Human']:
            model_data = metric_df[metric_df['Model'] == model]
            if not model_data.empty:
                fig_individual.add_trace(
                    go.Scatter(
                        x=model_data['CID'],
                        y=model_data['Score'],
                        mode='markers',
                        name=model,
                        marker=dict(
                            size=12,
                            color=COLORS[model],
                            line=dict(width=1, color='rgba(0,0,0,0.3)')
                        ),
                        hovertemplate=f'<b>{model}</b><br>CID: %{{x}}<br>Score: %{{y:.2f}}<extra></extra>'
                    )
                )

        fig_individual.update_layout(
            title={
                'text': f'{metric.capitalize()} Scores Comparison',
                'x': 0.5,
                'xanchor': 'center',
                'font': {'size': 18, 'color': '#2c3e50'}
            },
            xaxis_title="Idea ID (CID)",
            yaxis_title="Score",
            height=600,
            width=1200,
            showlegend=True,
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="center",
                x=0.5,
                font=dict(size=12)
            ),
            plot_bgcolor='white',
            paper_bgcolor='#f8f9fa',
            hovermode='closest',
            yaxis=dict(range=[0, 11], showgrid=True, gridcolor='lightgray'),
            xaxis=dict(showgrid=True, gridcolor='lightgray')
        )

        output_file = f'dashboard_{metric}.html'
        fig_individual.write_html(output_file)
        print(f"  Saved: {output_file}")

    print("\nDashboard creation complete!")
    print("\nTo view the dashboard:")
    print("1. Open 'dashboard.html' in your web browser")
    print("2. You can hover over points to see details")
    print("3. Use the legend to toggle models on/off")
    print("4. Click and drag to zoom, double-click to reset")


if __name__ == "__main__":
    create_interactive_dashboard()
