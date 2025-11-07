#!/usr/bin/env python3
"""
Calibration Parameter Analysis Tool - Score Based

Analyzes simulation results using Critical Success Index scores to identify 
optimal parameter ranges for glacier model calibration.
"""

import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns
from pathlib import Path
import sys

def load_data(filepath):
    """Load the calibration results CSV file."""
    try:
        df = pd.read_csv(filepath)
        return df
    except FileNotFoundError:
        print(f"Error: File not found: {filepath}")
        sys.exit(1)
    except Exception as e:
        print(f"Error loading file: {e}")
        sys.exit(1)

def analyze_parameter_performance(df, param_col, param_name, score_col):
    """
    Calculate average score and statistics for each parameter value.
    Higher average score = better performance.
    """
    # Group by parameter value and calculate statistics
    stats = df.groupby(param_col).agg({
        score_col: ['mean', 'std', 'min', 'max', 'count']
    }).round(4)
    
    stats.columns = ['Avg_Score', 'Std_Score', 'Min_Score', 'Max_Score', 'Count']
    stats = stats.sort_values('Avg_Score', ascending=False)  # Higher scores are better
    
    print(f"\n{'='*60}")
    print(f"{param_name} Performance Analysis")
    print(f"{'='*60}")
    print(stats.to_string())
    print(f"\nBest value: {stats.index[0]} (Avg Score: {stats.iloc[0]['Avg_Score']:.4f})")
    
    return stats

def create_visualizations(df, output_dir, score_col):
    """Create comprehensive visualization plots."""
    
    # Set style
    sns.set_style("whitegrid")
    plt.rcParams['figure.figsize'] = (15, 10)
    
    # Define all possible parameters
    all_params = {
        'LGM Precipitation Adjust': 'Precipitation Adjustment',
        'Sliding Factor': 'Sliding Coefficient',
        'SMB Melt Factor': 'Melt Factor',
        'PAF': 'PAF'
    }
    
    # Filter parameters that have at least 2 unique values
    params = {}
    for col, name in all_params.items():
        if col in df.columns and len(df[col].unique()) >= 2:
            params[col] = name
    
    print(f"\nAnalyzing {len(params)} parameters with sufficient variation:")
    for col, name in params.items():
        unique_count = len(df[col].unique())
        print(f"  {name}: {unique_count} unique values")
    
    # Create figure with subplots based on number of parameters
    n_params = len(params)
    if n_params == 0:
        print("No parameters have sufficient variation for analysis.")
        return
    
    fig, axes = plt.subplots(n_params, 3, figsize=(18, max(14, n_params * 4)))
    fig.suptitle('Calibration Parameter Analysis (Critical Success Index)', fontsize=16, fontweight='bold')
    
    # Handle case where there's only one parameter
    if n_params == 1:
        axes = axes.reshape(1, -1)
    
    for idx, (col, name) in enumerate(params.items()):
        
        # 1. Box plot showing score distribution
        ax1 = axes[idx, 0]
        df_plot = df.copy()
        df_plot[col] = df_plot[col].astype(str)
        df_plot = df_plot.sort_values(col)
        sns.boxplot(data=df_plot, x=col, y=score_col, hue=col, ax=ax1, palette='Set2', legend=False)
        ax1.set_xlabel(name, fontweight='bold')
        ax1.set_ylabel('Critical Success Index', fontweight='bold')
        ax1.set_title(f'{name} - Score Distribution', fontweight='bold')
        ax1.grid(True, alpha=0.3)
        
        # 2. Average score bar plot
        ax2 = axes[idx, 1]
        avg_scores = df.groupby(col)[score_col].mean().sort_values(ascending=False)
        colors = plt.cm.RdYlGn(np.linspace(0.3, 0.7, len(avg_scores)))
        bars = ax2.barh(avg_scores.index.astype(str), avg_scores.values, color=colors)
        ax2.set_xlabel('Average Critical Success Index', fontweight='bold')
        ax2.set_ylabel(name, fontweight='bold')
        ax2.set_title(f'{name} - Average Performance', fontweight='bold')
        ax2.grid(True, alpha=0.3, axis='x')
        
        # Add value labels
        for bar in bars:
            width = bar.get_width()
            ax2.text(width, bar.get_y() + bar.get_height()/2, 
                    f'{width:.3f}', ha='left', va='center', fontweight='bold')
        
        # 3. Scatter plot showing score vs parameter value
        ax3 = axes[idx, 2]
        ax3.scatter(df[col], df[score_col], alpha=0.6, s=100, c=df[score_col], 
                   cmap='RdYlGn', edgecolors='black', linewidth=0.5)
        ax3.set_xlabel(name, fontweight='bold')
        ax3.set_ylabel('Critical Success Index', fontweight='bold')
        ax3.set_title(f'{name} - Score vs Value', fontweight='bold')
        ax3.grid(True, alpha=0.3)
        
        # Add trend line
        z = np.polyfit(df[col], df[score_col], 1)
        p = np.poly1d(z)
        x_trend = np.linspace(df[col].min(), df[col].max(), 100)
        ax3.plot(x_trend, p(x_trend), "r--", alpha=0.8, linewidth=2, label='Trend')
        ax3.legend()
    
    plt.tight_layout()
    
    # Save figure
    output_path = output_dir / 'parameter_analysis_scores.png'
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"\n✓ Visualization saved to: {output_path}")
    
    plt.show()

def create_interaction_heatmap(df, output_dir, score_col):
    """Create heatmaps showing parameter interactions."""
    
    # Define all possible parameters
    all_params = {
        'LGM Precipitation Adjust': 'Precipitation Adjustment',
        'Sliding Factor': 'Sliding Coefficient',
        'SMB Melt Factor': 'Melt Factor',
        'PAF': 'PAF'
    }
    
    # Filter parameters that have at least 2 unique values
    valid_params = []
    for col, name in all_params.items():
        if col in df.columns and len(df[col].unique()) >= 2:
            valid_params.append((col, name))
    
    if len(valid_params) < 2:
        print("Not enough parameters with sufficient variation for interaction analysis.")
        return
    
    # Generate all possible pairwise interactions
    interactions = []
    for i in range(len(valid_params)):
        for j in range(i + 1, len(valid_params)):
            param1_col, param1_name = valid_params[i]
            param2_col, param2_name = valid_params[j]
            interactions.append((param1_col, param2_col, param1_name, param2_name))
    
    n_interactions = len(interactions)
    cols = min(3, n_interactions)
    rows = (n_interactions + cols - 1) // cols
    
    fig, axes = plt.subplots(rows, cols, figsize=(7 * cols, 5 * rows))
    fig.suptitle('Parameter Interaction Analysis (Average Critical Success Index)', fontsize=14, fontweight='bold')
    
    # Handle case where there's only one interaction
    if n_interactions == 1:
        axes = [axes]
    
    for idx, (param1_col, param2_col, param1_name, param2_name) in enumerate(interactions):
        # Create pivot table with average score
        pivot = df.pivot_table(values=score_col, index=param1_col, columns=param2_col, aggfunc='mean')
        
        # Get the correct axis
        if n_interactions == 1:
            ax = axes[0]
        elif rows == 1:
            ax = axes[idx]
        else:
            row, col = divmod(idx, cols)
            ax = axes[row, col]
        
        # Create heatmap
        sns.heatmap(pivot, annot=True, fmt='.3f', cmap='RdYlGn', 
                   ax=ax, cbar_kws={'label': 'Avg CSI Score'},
                   linewidths=1, linecolor='black')
        ax.set_title(f'{param1_name} vs {param2_name}', 
                    fontweight='bold')
        ax.set_xlabel(param2_name, fontweight='bold')
        ax.set_ylabel(param1_name, fontweight='bold')
    
    # Hide unused subplots
    if n_interactions < rows * cols:
        for idx in range(n_interactions, rows * cols):
            if rows == 1:
                axes[idx].set_visible(False)
            else:
                row, col = divmod(idx, cols)
                axes[row, col].set_visible(False)
    
    plt.tight_layout()
    
    output_path = output_dir / 'parameter_interactions_scores.png'
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"✓ Interaction heatmap saved to: {output_path}")
    
    plt.show()

def provide_recommendations(df, score_col):
    """Provide recommendations for next calibration run."""
    
    print(f"\n{'='*60}")
    print("RECOMMENDATIONS FOR NEXT CALIBRATION RUN")
    print(f"{'='*60}")
    
    # Define all possible parameters
    all_params = {
        'LGM Precipitation Adjust': 'Precipitation Adjustment',
        'Sliding Factor': 'Sliding Coefficient',
        'SMB Melt Factor': 'Melt Factor',
        'PAF': 'PAF'
    }
    
    # Filter parameters that have at least 2 unique values
    params = {}
    for col, name in all_params.items():
        if col in df.columns and len(df[col].unique()) >= 2:
            params[col] = name
    
    for col, name in params.items():
        avg_scores = df.groupby(col)[score_col].mean().sort_values(ascending=False)  # Higher is better
        best_value = avg_scores.index[0]
        worst_value = avg_scores.index[-1]
        
        values = sorted(df[col].unique())
        
        print(f"\n{name}:")
        print(f"  Current range: {values}")
        print(f"  Best performing: {best_value} (Avg score: {avg_scores.iloc[0]:.4f})")
        print(f"  Worst performing: {worst_value} (Avg score: {avg_scores.iloc[-1]:.4f})")
        
        # Determine if there's a clear trend
        score_diff = avg_scores.iloc[0] - avg_scores.iloc[-1]
        
        if score_diff > 0.05:  # Strong signal (5% difference in CSI)
            if best_value == min(values):
                print(f"  → RECOMMENDATION: Test LOWER values (e.g., extend range downward)")
            elif best_value == max(values):
                print(f"  → RECOMMENDATION: Test HIGHER values (e.g., extend range upward)")
            else:
                print(f"  → RECOMMENDATION: NARROW range around {best_value}")
        else:  # Weak signal
            print(f"  → RECOMMENDATION: Keep BROAD range (no clear optimum yet)")
    
    # Top 3 simulations
    print(f"\n{'='*60}")
    print("TOP 3 SIMULATIONS")
    print(f"{'='*60}")
    top3 = df.nlargest(3, score_col)  # Highest scores are best
    for idx, (_, row) in enumerate(top3.iterrows(), 1):
        print(f"\nRank {idx}: Simulation {row['Simulation']}")
        if 'LGM Precipitation Adjust' in row:
            print(f"  Precipitation: {row['LGM Precipitation Adjust']}")
        if 'Sliding Factor' in row:
            print(f"  Sliding: {row['Sliding Factor']}")
        if 'SMB Melt Factor' in row:
            print(f"  Melt Factor: {row['SMB Melt Factor']}")
        if 'PAF' in row:
            print(f"  PAF: {row['PAF']}")
        print(f"  Critical Success Index: {row[score_col]:.4f}")

def main():
    """Main analysis workflow."""
    
    # Check if file paths provided
    if len(sys.argv) < 2:
        print("Usage: python analyze_score.py <results_csv_file> [parameters_csv_file]")
        print("\nExamples:")
        print("  python analyze_score.py results.csv parameters.csv")
        print("  python analyze_score.py northern_andes_ws_pre_cal4_lgm_detail_rankings.csv")
        sys.exit(1)
    
    results_file = Path(sys.argv[1])
    output_dir = results_file.parent
    
    print("="*60)
    print("CALIBRATION PARAMETER ANALYSIS (SCORE-BASED)")
    print("="*60)
    print(f"Results file: {results_file}")
    
    # Load results data
    df_results = load_data(results_file)
    print(f"\n✓ Loaded {len(df_results)} simulation results")
    
    # Check if parameters file is provided
    if len(sys.argv) >= 3:
        params_file = Path(sys.argv[2])
        print(f"Parameters file: {params_file}")
        df_params = load_data(params_file)
        print(f"✓ Loaded {len(df_params)} parameter sets")
        
        # Merge the dataframes on Simulation column
        df = pd.merge(df_results, df_params, on='Simulation', how='inner')
        print(f"✓ Merged data: {len(df)} simulations with both results and parameters")
        
        if len(df) == 0:
            print("Error: No matching simulations found between results and parameters files.")
            print("Make sure both files have a 'Simulation' column with matching values.")
            sys.exit(1)
    else:
        # Use only results file (original behavior)
        df = df_results
        print("No parameters file provided - analyzing results file only")
    
    print(f"Output directory: {output_dir}")
    
    # Determine score column name
    score_col = None
    
    # First try exact matches
    possible_score_cols = ['Critical Success Index (%)', 'Critical Success Index', 'CSI']
    for col in possible_score_cols:
        if col in df.columns:
            score_col = col
            break
    
    # If no exact match, look for columns containing "Critical Success Index" and "Score"
    if score_col is None:
        for col in df.columns:
            if 'Critical Success Index' in col and 'Score' in col:
                score_col = col
                break
    
    # If still no match, look for any column containing "Critical Success Index"
    if score_col is None:
        for col in df.columns:
            if 'Critical Success Index' in col:
                score_col = col
                break
    
    if score_col is None:
        print("Error: Could not find Critical Success Index column in the data.")
        print("Available columns:", list(df.columns))
        sys.exit(1)
    
    print(f"Using score column: {score_col}")
    
    # Define all possible parameters
    all_params = {
        'LGM Precipitation Adjust': 'Precipitation Adjustment',
        'Sliding Factor': 'Sliding Coefficient', 
        'SMB Melt Factor': 'Melt Factor',
        'PAF': 'PAF'
    }
    
    # Filter parameters that have at least 2 unique values
    valid_params = {}
    for col, name in all_params.items():
        if col in df.columns and len(df[col].unique()) >= 2:
            valid_params[col] = name
    
    if not valid_params:
        print("\nNo parameters have sufficient variation for analysis.")
        sys.exit(1)
    
    print(f"\nFound {len(valid_params)} parameters with sufficient variation:")
    for col, name in valid_params.items():
        unique_count = len(df[col].unique())
        print(f"  {name}: {unique_count} unique values")
    
    # Analyze each valid parameter
    for col, name in valid_params.items():
        analyze_parameter_performance(df, col, name, score_col)
    
    # Create visualizations
    print(f"\n{'='*60}")
    print("GENERATING VISUALIZATIONS...")
    print(f"{'='*60}")
    create_visualizations(df, output_dir, score_col)
    create_interaction_heatmap(df, output_dir, score_col)
    
    # Provide recommendations
    provide_recommendations(df, score_col)
    
    print(f"\n{'='*60}")
    print("ANALYSIS COMPLETE!")
    print(f"{'='*60}")

if __name__ == "__main__":
    main()