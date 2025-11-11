#!/usr/bin/env python3
"""
Multi-Directory Calibration Parameter Analysis Tool - LGM Only

Analyzes simulation results from multiple calibration runs using Critical Success Index scores 
to identify optimal parameter ranges for glacier model calibration (Last Glacial Maximum only).
Only plots parameter combinations that differ between the provided directories.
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

def load_directory_data(directory_path):
    """Load data from a single directory."""
    lgm_file, params_file = find_csv_files(directory_path)
    
    df_lgm_results = load_data(lgm_file)
    df_params = load_data(params_file)
    
    # Merge results with parameters
    df = pd.merge(df_lgm_results, df_params, on='Simulation', how='inner')
    
    # Add source directory information
    df['Source_Directory'] = str(directory_path)
    
    return df

def get_varying_parameters(combined_df):
    """Identify parameters that vary between directories."""
    # Define all possible parameters
    all_params = {
        'LGM Precipitation Adjust': 'Precipitation Adjustment',
        'Sliding Factor': 'Sliding Coefficient',
        'SMB Melt Factor': 'Melt Factor',
        'PAF': 'PAF'
    }
    
    varying_params = {}
    
    for col, name in all_params.items():
        if col not in combined_df.columns:
            continue
            
        # Check if parameter has variation across all data
        if len(combined_df[col].unique()) < 2:
            continue
        
        # Check if parameter values differ between directories
        unique_combinations_per_dir = {}
        for directory in combined_df['Source_Directory'].unique():
            dir_data = combined_df[combined_df['Source_Directory'] == directory]
            unique_combinations_per_dir[directory] = set(dir_data[col].unique())
        
        # If all directories have exactly the same values, skip this parameter
        all_values = set()
        for values in unique_combinations_per_dir.values():
            all_values.update(values)
        
        # Check if there's actual variation between directories
        has_variation = False
        dir_values = list(unique_combinations_per_dir.values())
        for i in range(len(dir_values)):
            for j in range(i+1, len(dir_values)):
                if dir_values[i] != dir_values[j]:
                    has_variation = True
                    break
            if has_variation:
                break
        
        if has_variation:
            varying_params[col] = name
    
    return varying_params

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
    print(f"{param_name} Performance Analysis (LGM - Multi-Directory)")
    print(f"{'='*60}")
    print(stats.to_string())
    print(f"\nBest value: {stats.index[0]} (Avg Score: {stats.iloc[0]['Avg_Score']:.4f})")
    
    return stats

def create_visualizations(df, output_dir, score_col, varying_params):
    """Create comprehensive visualization plots for multi-directory LGM analysis."""
    
    # Set style
    sns.set_style("whitegrid")
    plt.rcParams['figure.figsize'] = (15, 10)
    
    if not varying_params:
        print("No parameters have sufficient variation for analysis.")
        return
    
    print(f"\nAnalyzing {len(varying_params)} parameters with variation between directories:")
    for col, name in varying_params.items():
        unique_count = len(df[col].unique())
        dir_counts = []
        for directory in df['Source_Directory'].unique():
            dir_data = df[df['Source_Directory'] == directory]
            dir_counts.append(f"{Path(directory).name}: {len(dir_data[col].unique())}")
        print(f"  {name}: {unique_count} total unique values ({', '.join(dir_counts)})")
    
    # Create 2 columns: box plot and scatter plot
    n_params = len(varying_params)
    fig, axes = plt.subplots(n_params, 2, figsize=(16, max(10, n_params * 4)))
    fig.suptitle('Multi-Directory Calibration Parameter Analysis - LGM Only', fontsize=16, fontweight='bold')
    
    # Handle case where there's only one parameter
    if n_params == 1:
        axes = axes.reshape(1, -1)
    
    for idx, (col, name) in enumerate(varying_params.items()):
        
        # 1. Box plot
        ax1 = axes[idx, 0]
        df_plot = df.copy()
        df_plot[col] = df_plot[col].astype(str)
        df_plot = df_plot.sort_values(col)
        sns.boxplot(data=df_plot, x=col, y=score_col, hue=col, ax=ax1, palette='Set2', legend=False)
        ax1.set_xlabel(name, fontweight='bold')
        ax1.set_ylabel('Critical Success Index', fontweight='bold')
        ax1.set_title(f'{name} Score Distribution (All Directories)', fontweight='bold')
        ax1.grid(True, alpha=0.3)
        
        # 2. Scatter plot with directory colors
        ax2 = axes[idx, 1]
        directories = df['Source_Directory'].unique()
        colors = plt.cm.Set1(np.linspace(0, 1, len(directories)))
        
        for i, directory in enumerate(directories):
            dir_data = df[df['Source_Directory'] == directory]
            ax2.scatter(dir_data[col], dir_data[score_col], alpha=0.7, s=100, 
                       color=colors[i], label=Path(directory).name, 
                       edgecolors='black', linewidth=0.5)
        
        ax2.set_xlabel(name, fontweight='bold')
        ax2.set_ylabel('Critical Success Index', fontweight='bold')
        ax2.set_title(f'{name} Score vs Value (By Directory)', fontweight='bold')
        ax2.grid(True, alpha=0.3)
        ax2.legend(title='Directory', bbox_to_anchor=(1.05, 1), loc='upper left')
        
        # Add trend lines
        x_trend = np.linspace(df[col].min(), df[col].max(), 100)
        
        # Linear trend
        z_linear = np.polyfit(df[col], df[score_col], 1)
        p_linear = np.poly1d(z_linear)
        ax2.plot(x_trend, p_linear(x_trend), "r--", alpha=0.8, linewidth=2, label='Linear Trend')
        
        # Polynomial trend (degree 2 or 3 depending on data points)
        n_points = len(df[col].unique())
        poly_degree = min(2 if n_points >= 3 else 1, 3 if n_points >= 4 else 2)
        
        if poly_degree > 1 and n_points >= poly_degree + 1:
            try:
                z_poly = np.polyfit(df[col], df[score_col], poly_degree)
                p_poly = np.poly1d(z_poly)
                ax2.plot(x_trend, p_poly(x_trend), "b-", alpha=0.7, linewidth=2, 
                        label=f'Polynomial (degree {poly_degree})')
            except np.linalg.LinAlgError:
                # Fallback to linear if polynomial fitting fails
                pass
    
    plt.tight_layout()
    
    # Save figure
    output_path = output_dir / 'multi_directory_parameter_analysis_lgm.png'
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"\n✓ Visualization saved to: {output_path}")
    
    plt.show()

def create_interaction_heatmap(df, output_dir, score_col, varying_params):
    """Create heatmaps showing parameter interactions for multi-directory LGM analysis."""
    
    if len(varying_params) < 2:
        print("Not enough varying parameters for interaction analysis.")
        return
    
    valid_params = list(varying_params.items())
    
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
    fig.suptitle('Multi-Directory Parameter Interaction Analysis - LGM', fontsize=14, fontweight='bold')
    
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
    
    output_path = output_dir / 'multi_directory_parameter_interactions_lgm.png'
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"✓ Interaction heatmap saved to: {output_path}")
    
    plt.show()

def provide_recommendations(df, score_col, varying_params):
    """Provide recommendations for next calibration run based on multi-directory LGM results."""
    
    print(f"\n{'='*60}")
    print("RECOMMENDATIONS FOR NEXT CALIBRATION RUN (MULTI-DIRECTORY LGM)")
    print(f"{'='*60}")
    
    for col, name in varying_params.items():
        print(f"\n{'='*40} {name} {'='*40}")
        
        avg_scores = df.groupby(col)[score_col].mean().sort_values(ascending=False)
        best_value = avg_scores.index[0]
        worst_value = avg_scores.index[-1]
        values = sorted(df[col].unique())
        
        print(f"\nMulti-Directory Results:")
        print(f"  Combined range: {values}")
        print(f"  Best performing: {best_value} (Avg score: {avg_scores.iloc[0]:.4f})")
        print(f"  Worst performing: {worst_value} (Avg score: {avg_scores.iloc[-1]:.4f})")
        
        # Show performance by directory
        print(f"\nPerformance by directory:")
        for directory in df['Source_Directory'].unique():
            dir_data = df[df['Source_Directory'] == directory]
            if len(dir_data[col].unique()) > 1:
                dir_avg_scores = dir_data.groupby(col)[score_col].mean().sort_values(ascending=False)
                dir_best = dir_avg_scores.index[0]
                print(f"  {Path(directory).name}: Best = {dir_best} (Score: {dir_avg_scores.iloc[0]:.4f})")
        
        score_diff = avg_scores.iloc[0] - avg_scores.iloc[-1]
        
        print(f"\nRecommendations:")
        if score_diff > 0.05:
            print(f"  → STRONG SIGNAL: {best_value} performs significantly better")
            print(f"  → RECOMMENDATION: NARROW range around {best_value}")
        else:
            print(f"  → WEAK SIGNAL: Small performance difference ({score_diff:.4f})")
            print(f"  → RECOMMENDATION: Keep BROAD range to explore further")
    
    # Top 5 simulations across all directories
    print(f"\n{'='*60}")
    print("TOP 5 SIMULATIONS - MULTI-DIRECTORY LGM")
    print(f"{'='*60}")
    top5 = df.nlargest(5, score_col)
    for idx, (_, row) in enumerate(top5.iterrows(), 1):
        print(f"\nRank {idx}: Simulation {row['Simulation']} ({Path(row['Source_Directory']).name})")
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
    
    # Check if directory paths provided
    if len(sys.argv) < 2:
        print("Usage: python analyze_score_lgm_multi.py <directory_path1> [directory_path2] [directory_path3] ...")
        print("\nExample:")
        print("  python analyze_score_lgm_multi.py semien_mountains_precal_2_rankings/ semien_mountains_precal_3_rankings/")
        print("\nEach directory should contain:")
        print("  - *lgm_detail*ranking*.csv")
        print("  - *calibration_parameter*ranked*.csv")
        sys.exit(1)
    
    directory_paths = [Path(arg) for arg in sys.argv[1:]]
    
    print("="*60)
    print("MULTI-DIRECTORY CALIBRATION PARAMETER ANALYSIS (LGM ONLY)")
    print("="*60)
    print(f"Directories: {[str(p) for p in directory_paths]}")
    
    # Load data from all directories
    combined_df = pd.DataFrame()
    
    for directory_path in directory_paths:
        print(f"\nProcessing directory: {directory_path}")
        df = load_directory_data(directory_path)
        print(f"  ✓ Loaded {len(df)} simulations")
        combined_df = pd.concat([combined_df, df], ignore_index=True)
    
    print(f"\n✓ Combined data: {len(combined_df)} total simulations")
    
    if len(combined_df) == 0:
        print("Error: No simulation data found.")
        sys.exit(1)
    
    # Determine score column name
    score_col = None
    possible_score_cols = ['Critical Success Index (%)', 'Critical Success Index', 'CSI']
    
    for col in possible_score_cols:
        if col in combined_df.columns:
            score_col = col
            break
    
    if score_col is None:
        for col in combined_df.columns:
            if 'Critical Success Index' in col:
                score_col = col
                break
    
    if score_col is None:
        print("Error: Could not find Critical Success Index column.")
        print("Available columns:", list(combined_df.columns))
        sys.exit(1)
    
    print(f"\nUsing score column: {score_col}")
    
    # Get parameters that vary between directories
    varying_params = get_varying_parameters(combined_df)
    
    if not varying_params:
        print("\nNo parameters show variation between the provided directories.")
        print("All parameter combinations are identical across directories.")
        sys.exit(1)
    
    print(f"\nFound {len(varying_params)} parameters with variation between directories:")
    for col, name in varying_params.items():
        unique_count = len(combined_df[col].unique())
        print(f"  {name}: {unique_count} unique values across all directories")
    
    # Analyze each varying parameter
    for col, name in varying_params.items():
        analyze_parameter_performance(combined_df, col, name, score_col)
    
    # Use first directory for output
    output_dir = directory_paths[0].parent if len(directory_paths) > 1 else directory_paths[0]
    print(f"\nOutput directory: {output_dir}")
    
    # Create visualizations
    print(f"\n{'='*60}")
    print("GENERATING VISUALIZATIONS...")
    print(f"{'='*60}")
    create_visualizations(combined_df, output_dir, score_col, varying_params)
    create_interaction_heatmap(combined_df, output_dir, score_col, varying_params)
    
    # Provide recommendations
    provide_recommendations(combined_df, score_col, varying_params)
    
    print(f"\n{'='*60}")
    print("MULTI-DIRECTORY ANALYSIS COMPLETE!")
    print(f"{'='*60}")

if __name__ == "__main__":
    main()
