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

def analyze_parameter_performance(df, param_col, param_name, score_col, time_step):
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
    print(f"{param_name} Performance Analysis ({time_step.upper()})")
    print(f"{'='*60}")
    print(stats.to_string())
    print(f"\nBest value: {stats.index[0]} (Avg Score: {stats.iloc[0]['Avg_Score']:.4f})")
    
    return stats

def create_visualizations(df_lgm, df_pd, output_dir, score_col_lgm, score_col_pd):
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
    
    # Filter parameters that have at least 2 unique values (use LGM data for parameter detection)
    params = {}
    for col, name in all_params.items():
        if col in df_lgm.columns and len(df_lgm[col].unique()) >= 2:
            params[col] = name
    
    print(f"\nAnalyzing {len(params)} parameters with sufficient variation:")
    for col, name in params.items():
        unique_count = len(df_lgm[col].unique())
        print(f"  {name}: {unique_count} unique values")
    
    # Create figure with subplots based on number of parameters
    n_params = len(params)
    if n_params == 0:
        print("No parameters have sufficient variation for analysis.")
        return
    
    # Create side-by-side comparison: LGM on left, PD on right
    fig, axes = plt.subplots(n_params, 4, figsize=(24, max(14, n_params * 4)))
    fig.suptitle('Calibration Parameter Analysis - LGM vs PD Comparison', fontsize=16, fontweight='bold')
    
    # Handle case where there's only one parameter
    if n_params == 1:
        axes = axes.reshape(1, -1)
    
    for idx, (col, name) in enumerate(params.items()):
        
        # LGM Analysis (columns 0-1)
        # 1. LGM Box plot
        ax1 = axes[idx, 0]
        df_plot_lgm = df_lgm.copy()
        df_plot_lgm[col] = df_plot_lgm[col].astype(str)
        df_plot_lgm = df_plot_lgm.sort_values(col)
        sns.boxplot(data=df_plot_lgm, x=col, y=score_col_lgm, hue=col, ax=ax1, palette='Set2', legend=False)
        ax1.set_xlabel(name, fontweight='bold')
        ax1.set_ylabel('Critical Success Index', fontweight='bold')
        ax1.set_title(f'LGM - {name} Score Distribution', fontweight='bold')
        ax1.grid(True, alpha=0.3)
        
        # 2. LGM Scatter plot
        ax2 = axes[idx, 1]
        ax2.scatter(df_lgm[col], df_lgm[score_col_lgm], alpha=0.6, s=100, c=df_lgm[score_col_lgm], 
                   cmap='RdYlGn', edgecolors='black', linewidth=0.5)
        ax2.set_xlabel(name, fontweight='bold')
        ax2.set_ylabel('Critical Success Index', fontweight='bold')
        ax2.set_title(f'LGM - {name} Score vs Value', fontweight='bold')
        ax2.grid(True, alpha=0.3)
        
        # Add LGM trend line
        z_lgm = np.polyfit(df_lgm[col], df_lgm[score_col_lgm], 1)
        p_lgm = np.poly1d(z_lgm)
        x_trend_lgm = np.linspace(df_lgm[col].min(), df_lgm[col].max(), 100)
        ax2.plot(x_trend_lgm, p_lgm(x_trend_lgm), "r--", alpha=0.8, linewidth=2, label='Trend')
        ax2.legend()
        
        # PD Analysis (columns 2-3)
        # 3. PD Box plot
        ax3 = axes[idx, 2]
        df_plot_pd = df_pd.copy()
        df_plot_pd[col] = df_plot_pd[col].astype(str)
        df_plot_pd = df_plot_pd.sort_values(col)
        sns.boxplot(data=df_plot_pd, x=col, y=score_col_pd, hue=col, ax=ax3, palette='Set3', legend=False)
        ax3.set_xlabel(name, fontweight='bold')
        ax3.set_ylabel('Critical Success Index', fontweight='bold')
        ax3.set_title(f'PD - {name} Score Distribution', fontweight='bold')
        ax3.grid(True, alpha=0.3)
        
        # 4. PD Scatter plot
        ax4 = axes[idx, 3]
        ax4.scatter(df_pd[col], df_pd[score_col_pd], alpha=0.6, s=100, c=df_pd[score_col_pd], 
                   cmap='RdYlGn', edgecolors='black', linewidth=0.5)
        ax4.set_xlabel(name, fontweight='bold')
        ax4.set_ylabel('Critical Success Index', fontweight='bold')
        ax4.set_title(f'PD - {name} Score vs Value', fontweight='bold')
        ax4.grid(True, alpha=0.3)
        
        # Add PD trend line
        z_pd = np.polyfit(df_pd[col], df_pd[score_col_pd], 1)
        p_pd = np.poly1d(z_pd)
        x_trend_pd = np.linspace(df_pd[col].min(), df_pd[col].max(), 100)
        ax4.plot(x_trend_pd, p_pd(x_trend_pd), "r--", alpha=0.8, linewidth=2, label='Trend')
        ax4.legend()
    
    plt.tight_layout()
    
    # Save figure
    output_path = output_dir / 'parameter_analysis_scores_lgm_pd_comparison.png'
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"\n✓ Visualization saved to: {output_path}")
    
    plt.show()

def create_interaction_heatmap(df_lgm, df_pd, output_dir, score_col_lgm, score_col_pd):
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
        if col in df_lgm.columns and len(df_lgm[col].unique()) >= 2:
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
    cols = min(2, n_interactions)  # 2 columns for LGM and PD side by side
    rows = n_interactions  # One row per interaction
    
    fig, axes = plt.subplots(rows, 2, figsize=(14, max(10, rows * 5)))
    fig.suptitle('Parameter Interaction Analysis - LGM vs PD Comparison', fontsize=14, fontweight='bold')
    
    # Handle case where there's only one interaction
    if n_interactions == 1:
        axes = axes.reshape(1, -1)
    
    for idx, (param1_col, param2_col, param1_name, param2_name) in enumerate(interactions):
        # LGM heatmap
        pivot_lgm = df_lgm.pivot_table(values=score_col_lgm, index=param1_col, columns=param2_col, aggfunc='mean')
        ax_lgm = axes[idx, 0] if n_interactions > 1 else axes[0]
        sns.heatmap(pivot_lgm, annot=True, fmt='.3f', cmap='RdYlGn', 
                   ax=ax_lgm, cbar_kws={'label': 'Avg CSI Score'},
                   linewidths=1, linecolor='black')
        ax_lgm.set_title(f'LGM - {param1_name} vs {param2_name}', fontweight='bold')
        ax_lgm.set_xlabel(param2_name, fontweight='bold')
        ax_lgm.set_ylabel(param1_name, fontweight='bold')
        
        # PD heatmap
        pivot_pd = df_pd.pivot_table(values=score_col_pd, index=param1_col, columns=param2_col, aggfunc='mean')
        ax_pd = axes[idx, 1] if n_interactions > 1 else axes[1]
        sns.heatmap(pivot_pd, annot=True, fmt='.3f', cmap='RdYlGn', 
                   ax=ax_pd, cbar_kws={'label': 'Avg CSI Score'},
                   linewidths=1, linecolor='black')
        ax_pd.set_title(f'PD - {param1_name} vs {param2_name}', fontweight='bold')
        ax_pd.set_xlabel(param2_name, fontweight='bold')
        ax_pd.set_ylabel(param1_name, fontweight='bold')
    
    plt.tight_layout()
    
    output_path = output_dir / 'parameter_interactions_scores_lgm_pd_comparison.png'
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"✓ Interaction heatmap saved to: {output_path}")
    
    plt.show()

def provide_recommendations(df_lgm, df_pd, score_col_lgm, score_col_pd):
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
        if col in df_lgm.columns and len(df_lgm[col].unique()) >= 2:
            params[col] = name
    
    for col, name in params.items():
        print(f"\n{'='*40} {name} {'='*40}")
        
        # LGM Analysis
        avg_scores_lgm = df_lgm.groupby(col)[score_col_lgm].mean().sort_values(ascending=False)
        best_value_lgm = avg_scores_lgm.index[0]
        worst_value_lgm = avg_scores_lgm.index[-1]
        values_lgm = sorted(df_lgm[col].unique())
        
        print(f"\nLGM Results:")
        print(f"  Current range: {values_lgm}")
        print(f"  Best performing: {best_value_lgm} (Avg score: {avg_scores_lgm.iloc[0]:.4f})")
        print(f"  Worst performing: {worst_value_lgm} (Avg score: {avg_scores_lgm.iloc[-1]:.4f})")
        
        # PD Analysis
        avg_scores_pd = df_pd.groupby(col)[score_col_pd].mean().sort_values(ascending=False)
        best_value_pd = avg_scores_pd.index[0]
        worst_value_pd = avg_scores_pd.index[-1]
        values_pd = sorted(df_pd[col].unique())
        
        print(f"\nPD Results:")
        print(f"  Current range: {values_pd}")
        print(f"  Best performing: {best_value_pd} (Avg score: {avg_scores_pd.iloc[0]:.4f})")
        print(f"  Worst performing: {worst_value_pd} (Avg score: {avg_scores_pd.iloc[-1]:.4f})")
        
        # Combined recommendations
        score_diff_lgm = avg_scores_lgm.iloc[0] - avg_scores_lgm.iloc[-1]
        score_diff_pd = avg_scores_pd.iloc[0] - avg_scores_pd.iloc[-1]
        
        print(f"\nCombined Recommendations:")
        if best_value_lgm == best_value_pd:
            print(f"  → STRONG SIGNAL: {best_value_lgm} performs best for both LGM and PD")
            if score_diff_lgm > 0.05 or score_diff_pd > 0.05:
                print(f"  → RECOMMENDATION: NARROW range around {best_value_lgm}")
        else:
            print(f"  → MIXED SIGNAL: LGM favors {best_value_lgm}, PD favors {best_value_pd}")
            print(f"  → RECOMMENDATION: Keep BROAD range to capture both optima")
    
    # Top 3 simulations for each time period
    print(f"\n{'='*60}")
    print("TOP 3 SIMULATIONS - LGM")
    print(f"{'='*60}")
    top3_lgm = df_lgm.nlargest(3, score_col_lgm)
    for idx, (_, row) in enumerate(top3_lgm.iterrows(), 1):
        print(f"\nRank {idx}: Simulation {row['Simulation']}")
        if 'LGM Precipitation Adjust' in row:
            print(f"  Precipitation: {row['LGM Precipitation Adjust']}")
        if 'Sliding Factor' in row:
            print(f"  Sliding: {row['Sliding Factor']}")
        if 'SMB Melt Factor' in row:
            print(f"  Melt Factor: {row['SMB Melt Factor']}")
        if 'PAF' in row:
            print(f"  PAF: {row['PAF']}")
        print(f"  Critical Success Index: {row[score_col_lgm]:.4f}")
    
    print(f"\n{'='*60}")
    print("TOP 3 SIMULATIONS - PD")
    print(f"{'='*60}")
    top3_pd = df_pd.nlargest(3, score_col_pd)
    for idx, (_, row) in enumerate(top3_pd.iterrows(), 1):
        print(f"\nRank {idx}: Simulation {row['Simulation']}")
        if 'LGM Precipitation Adjust' in row:
            print(f"  Precipitation: {row['LGM Precipitation Adjust']}")
        if 'Sliding Factor' in row:
            print(f"  Sliding: {row['Sliding Factor']}")
        if 'SMB Melt Factor' in row:
            print(f"  Melt Factor: {row['SMB Melt Factor']}")
        if 'PAF' in row:
            print(f"  PAF: {row['PAF']}")
        print(f"  Critical Success Index: {row[score_col_pd]:.4f}")

def find_csv_files(directory_path):
    """Find LGM details, PD details, and calibration parameter files in the directory."""
    directory = Path(directory_path)
    
    if not directory.exists():
        print(f"Error: Directory {directory_path} does not exist.")
        sys.exit(1)
    
    # Look for files matching the patterns
    lgm_file = None
    pd_file = None
    params_file = None
    
    # Find files with pattern matching
    csv_files = list(directory.glob("*.csv"))
    
    for file in csv_files:
        filename = file.name.lower()
        if 'lgm_detail' in filename and 'ranking' in filename:
            lgm_file = file
        elif 'pd_detail' in filename and 'ranking' in filename:
            pd_file = file
        elif 'calibration_parameter' in filename and 'ranked' in filename:
            params_file = file
    
    # Validate that we found all required files
    missing_files = []
    if lgm_file is None:
        missing_files.append("LGM details file (*lgm_detail*ranking*.csv)")
    if pd_file is None:
        missing_files.append("PD details file (*pd_detail*ranking*.csv)")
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
    
    return lgm_file, pd_file, params_file

def main():
    """Main analysis workflow."""
    
    # Check if directory path provided
    if len(sys.argv) < 2:
        print("Usage: python analyze_score.py <directory_path>")
        print("\nExample:")
        print("  python analyze_score.py northern_andes_santa_marta_calibration_rankings/")
        print("\nThe directory should contain:")
        print("  - *lgm_detail*ranking*.csv")
        print("  - *pd_detail*ranking*.csv")
        print("  - *calibration_parameter*ranked*.csv")
        sys.exit(1)
    
    directory_path = Path(sys.argv[1])
    
    print("="*60)
    print("CALIBRATION PARAMETER ANALYSIS (LGM vs PD COMPARISON)")
    print("="*60)
    print(f"Directory: {directory_path}")
    
    # Find required CSV files automatically
    lgm_file, pd_file, params_file = find_csv_files(directory_path)
    
    print(f"\nFound files:")
    print(f"  LGM details: {lgm_file.name}")
    print(f"  PD details: {pd_file.name}")
    print(f"  Parameters: {params_file.name}")
    
    # Load data files
    df_lgm_results = load_data(lgm_file)
    df_pd_results = load_data(pd_file)
    df_params = load_data(params_file)
    
    print(f"\n✓ Loaded {len(df_lgm_results)} LGM simulation results")
    print(f"✓ Loaded {len(df_pd_results)} PD simulation results")
    print(f"✓ Loaded {len(df_params)} parameter sets")
    
    # Merge results with parameters
    df_lgm = pd.merge(df_lgm_results, df_params, on='Simulation', how='inner')
    df_pd = pd.merge(df_pd_results, df_params, on='Simulation', how='inner')
    
    print(f"✓ Merged LGM data: {len(df_lgm)} simulations")
    print(f"✓ Merged PD data: {len(df_pd)} simulations")
    
    if len(df_lgm) == 0 or len(df_pd) == 0:
        print("Error: No matching simulations found between results and parameters files.")
        print("Make sure all files have a 'Simulation' column with matching values.")
        sys.exit(1)
    
    output_dir = directory_path
    print(f"Output directory: {output_dir}")
    
    # Determine score column names
    score_col_lgm = None
    score_col_pd = None
    
    # Find score columns for both datasets
    possible_score_cols = ['Critical Success Index (%)', 'Critical Success Index', 'CSI']
    
    for col in possible_score_cols:
        if col in df_lgm.columns:
            score_col_lgm = col
            break
    
    if score_col_lgm is None:
        for col in df_lgm.columns:
            if 'Critical Success Index' in col:
                score_col_lgm = col
                break
    
    for col in possible_score_cols:
        if col in df_pd.columns:
            score_col_pd = col
            break
    
    if score_col_pd is None:
        for col in df_pd.columns:
            if 'Critical Success Index' in col:
                score_col_pd = col
                break
    
    if score_col_lgm is None:
        print("Error: Could not find Critical Success Index column in LGM data.")
        print("Available LGM columns:", list(df_lgm.columns))
        sys.exit(1)
    
    if score_col_pd is None:
        print("Error: Could not find Critical Success Index column in PD data.")
        print("Available PD columns:", list(df_pd.columns))
        sys.exit(1)
    
    print(f"\nUsing LGM score column: {score_col_lgm}")
    print(f"Using PD score column: {score_col_pd}")
    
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
        if col in df_lgm.columns and len(df_lgm[col].unique()) >= 2:
            valid_params[col] = name
    
    if not valid_params:
        print("\nNo parameters have sufficient variation for analysis.")
        sys.exit(1)
    
    print(f"\nFound {len(valid_params)} parameters with sufficient variation:")
    for col, name in valid_params.items():
        unique_count_lgm = len(df_lgm[col].unique())
        unique_count_pd = len(df_pd[col].unique())
        print(f"  {name}: {unique_count_lgm} LGM values, {unique_count_pd} PD values")
    
    # Analyze each valid parameter for both time periods
    for col, name in valid_params.items():
        analyze_parameter_performance(df_lgm, col, name, score_col_lgm, 'LGM')
        analyze_parameter_performance(df_pd, col, name, score_col_pd, 'PD')
    
    # Create visualizations
    print(f"\n{'='*60}")
    print("GENERATING VISUALIZATIONS...")
    print(f"{'='*60}")
    create_visualizations(df_lgm, df_pd, output_dir, score_col_lgm, score_col_pd)
    create_interaction_heatmap(df_lgm, df_pd, output_dir, score_col_lgm, score_col_pd)
    
    # Provide recommendations
    provide_recommendations(df_lgm, df_pd, score_col_lgm, score_col_pd)
    
    print(f"\n{'='*60}")
    print("ANALYSIS COMPLETE!")
    print(f"{'='*60}")

if __name__ == "__main__":
    main()