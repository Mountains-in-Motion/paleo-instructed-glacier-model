#!/usr/bin/env python3
"""
Calibration Parameter Analysis Tool - LGM Only

Analyzes simulation results using Critical Success Index scores to identify 
optimal parameter ranges for glacier model calibration (Last Glacial Maximum only).
"""

import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns
from pathlib import Path
import sys
import glob
import os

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
    print(f"{param_name} Performance Analysis (LGM)")
    print(f"{'='*60}")
    print(stats.to_string())
    print(f"\nBest value: {stats.index[0]} (Avg Score: {stats.iloc[0]['Avg_Score']:.4f})")
    
    return stats

def create_visualizations(df, output_dir, score_col):
    """Create comprehensive visualization plots for LGM analysis."""
    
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
    
    # Create 2 columns: box plot and scatter plot
    fig, axes = plt.subplots(n_params, 2, figsize=(16, max(10, n_params * 4)))
    fig.suptitle('Calibration Parameter Analysis - LGM Only', fontsize=16, fontweight='bold')
    
    # Handle case where there's only one parameter
    if n_params == 1:
        axes = axes.reshape(1, -1)
    
    for idx, (col, name) in enumerate(params.items()):
        
        # 1. Box plot
        ax1 = axes[idx, 0]
        df_plot = df.copy()
        df_plot[col] = df_plot[col].astype(str)
        df_plot = df_plot.sort_values(col)
        sns.boxplot(data=df_plot, x=col, y=score_col, hue=col, ax=ax1, palette='Set2', legend=False)
        ax1.set_xlabel(name, fontweight='bold')
        ax1.set_ylabel('Critical Success Index', fontweight='bold')
        ax1.set_title(f'{name} Score Distribution', fontweight='bold')
        ax1.grid(True, alpha=0.3)
        
        # 2. Scatter plot
        ax2 = axes[idx, 1]
        ax2.scatter(df[col], df[score_col], alpha=0.6, s=100, c=df[score_col], 
                   cmap='RdYlGn', edgecolors='black', linewidth=0.5)
        ax2.set_xlabel(name, fontweight='bold')
        ax2.set_ylabel('Critical Success Index', fontweight='bold')
        ax2.set_title(f'{name} Score vs Value', fontweight='bold')
        ax2.grid(True, alpha=0.3)
        
        # Add trend line
        z = np.polyfit(df[col], df[score_col], 1)
        p = np.poly1d(z)
        x_trend = np.linspace(df[col].min(), df[col].max(), 100)
        ax2.plot(x_trend, p(x_trend), "r--", alpha=0.8, linewidth=2, label='Trend')
        ax2.legend()
    
    plt.tight_layout()
    
    # Save figure
    output_path = output_dir / 'parameter_analysis_scores_lgm.png'
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"\n✓ Visualization saved to: {output_path}")
    
    plt.show()

def create_interaction_heatmap(df, output_dir, score_col):
    """Create heatmaps showing parameter interactions for LGM."""
    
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
    
    fig, axes = plt.subplots(rows, cols, figsize=(5 * cols, 5 * rows))
    fig.suptitle('Parameter Interaction Analysis - LGM', fontsize=14, fontweight='bold')
    
    # Flatten axes for easier indexing
    if n_interactions == 1:
        axes = [axes]
    elif rows == 1:
        axes = [axes] if n_interactions == 1 else list(axes)
    else:
        axes = axes.flatten()
    
    for idx, (param1_col, param2_col, param1_name, param2_name) in enumerate(interactions):
        pivot = df.pivot_table(values=score_col, index=param1_col, columns=param2_col, aggfunc='mean')
        ax = axes[idx]
        sns.heatmap(pivot, annot=True, fmt='.3f', cmap='RdYlGn', 
                   ax=ax, cbar_kws={'label': 'Avg CSI Score'},
                   linewidths=1, linecolor='black')
        ax.set_title(f'{param1_name} vs {param2_name}', fontweight='bold')
        ax.set_xlabel(param2_name, fontweight='bold')
        ax.set_ylabel(param1_name, fontweight='bold')
    
    # Hide any unused subplots
    for idx in range(n_interactions, len(axes)):
        axes[idx].set_visible(False)
    
    plt.tight_layout()
    
    output_path = output_dir / 'parameter_interactions_scores_lgm.png'
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"✓ Interaction heatmap saved to: {output_path}")
    
    plt.show()

def provide_recommendations(df, score_col):
    """Provide recommendations for next calibration run based on LGM results."""
    
    print(f"\n{'='*60}")
    print("RECOMMENDATIONS FOR NEXT CALIBRATION RUN (LGM)")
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
        print(f"\n{'='*40} {name} {'='*40}")
        
        avg_scores = df.groupby(col)[score_col].mean().sort_values(ascending=False)
        best_value = avg_scores.index[0]
        worst_value = avg_scores.index[-1]
        values = sorted(df[col].unique())
        
        print(f"\nLGM Results:")
        print(f"  Current range: {values}")
        print(f"  Best performing: {best_value} (Avg score: {avg_scores.iloc[0]:.4f})")
        print(f"  Worst performing: {worst_value} (Avg score: {avg_scores.iloc[-1]:.4f})")
        
        score_diff = avg_scores.iloc[0] - avg_scores.iloc[-1]
        
        print(f"\nRecommendations:")
        if score_diff > 0.05:
            print(f"  → STRONG SIGNAL: {best_value} performs significantly better")
            print(f"  → RECOMMENDATION: NARROW range around {best_value}")
        else:
            print(f"  → WEAK SIGNAL: Small performance difference ({score_diff:.4f})")
            print(f"  → RECOMMENDATION: Keep BROAD range to explore further")
    
    # Top 5 simulations
    print(f"\n{'='*60}")
    print("TOP 5 SIMULATIONS - LGM")
    print(f"{'='*60}")
    top5 = df.nlargest(5, score_col)
    for idx, (_, row) in enumerate(top5.iterrows(), 1):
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

def find_csv_files(directory_path):
    """Find LGM details and calibration parameter files in the directory."""
    directory = Path(directory_path)
    
    if not directory.exists():
        print(f"Error: Directory {directory_path} does not exist.")
        sys.exit(1)
    
    # Look for files matching the patterns
    lgm_file = None
    params_file = None
    
    # Find files with pattern matching
    csv_files = list(directory.glob("*.csv"))
    
    for file in csv_files:
        filename = file.name.lower()
        if 'lgm_detail' in filename and 'ranking' in filename:
            lgm_file = file
        elif 'calibration_parameter' in filename and 'ranked' in filename:
            params_file = file
    
    # Validate that we found all required files
    missing_files = []
    if lgm_file is None:
        missing_files.append("LGM details file (*lgm_detail*ranking*.csv)")
    if params_file is None:
        missing_files.append("Calibration parameters file (*calibration_parameter*ranked*.csv)")
    
    if missing_files:
        print(f"Error: Could not find required files in {directory_path}:")
        for missing in missing_files:
            print(f"  - {missing}")
        print(f"\nAvailable CSV files:")
        for file in csv_files:
            print(f"  - {file.name}")
        sys.exit(1)
    
    return lgm_file, params_file

def main():
    """Main analysis workflow."""
    
    # Check if directory path provided
    if len(sys.argv) < 2:
        print("Usage: python analyze_score_lgm.py <directory_path>")
        print("\nExample:")
        print("  python analyze_score_lgm.py northern_andes_santa_marta_calibration_rankings/")
        print("\nThe directory should contain:")
        print("  - *lgm_detail*ranking*.csv")
        print("  - *calibration_parameter*ranked*.csv")
        sys.exit(1)
    
    directory_path = Path(sys.argv[1])
    
    print("="*60)
    print("CALIBRATION PARAMETER ANALYSIS (LGM ONLY)")
    print("="*60)
    print(f"Directory: {directory_path}")
    
    # Find required CSV files automatically
    lgm_file, params_file = find_csv_files(directory_path)
    
    print(f"\nFound files:")
    print(f"  LGM details: {lgm_file.name}")
    print(f"  Parameters: {params_file.name}")
    
    # Load data files
    df_lgm_results = load_data(lgm_file)
    df_params = load_data(params_file)
    
    print(f"\n✓ Loaded {len(df_lgm_results)} LGM simulation results")
    print(f"✓ Loaded {len(df_params)} parameter sets")
    
    # Merge results with parameters
    df = pd.merge(df_lgm_results, df_params, on='Simulation', how='inner')
    
    print(f"✓ Merged data: {len(df)} simulations")
    
    if len(df) == 0:
        print("Error: No matching simulations found between results and parameters files.")
        print("Make sure all files have a 'Simulation' column with matching values.")
        sys.exit(1)
    
    output_dir = directory_path
    print(f"Output directory: {output_dir}")
    
    # Determine score column name
    score_col = None
    
    # Find score column
    possible_score_cols = ['Critical Success Index (%)', 'Critical Success Index', 'CSI']
    
    for col in possible_score_cols:
        if col in df.columns:
            score_col = col
            break
    
    if score_col is None:
        for col in df.columns:
            if 'Critical Success Index' in col:
                score_col = col
                break
    
    if score_col is None:
        print("Error: Could not find Critical Success Index column.")
        print("Available columns:", list(df.columns))
        sys.exit(1)
    
    print(f"\nUsing score column: {score_col}")
    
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
        print(f"  {name}: {unique_count} values")
    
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
