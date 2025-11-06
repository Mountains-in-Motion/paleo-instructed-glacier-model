#!/usr/bin/env python3
"""
Multi-Run Calibration Parameter Analysis Tool

Analyzes multiple calibration runs using performance metrics to identify 
optimal parameter ranges across different calibration tests.
"""

import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns
from pathlib import Path
import sys
import glob

def load_multi_run_data(base_paths):
    """
    Load and combine parameter and performance data from multiple calibration runs.
    
    Args:
        base_paths: List of paths to directories containing *_calibration_parameters_ranked.csv 
                   and *_lgm_detail_rankings.csv files, or direct paths to these files.
    """
    combined_data = []
    
    for path in base_paths:
        path = Path(path)
        
        # Handle both directory paths and direct file paths
        if path.is_dir():
            # Find parameter and performance files in directory
            param_files = list(path.glob("*_calibration_parameters_ranked.csv"))
            perf_files = list(path.glob("*_lgm_detail_rankings.csv"))
            
            if not param_files or not perf_files:
                print(f"Warning: Missing files in {path}")
                continue
                
            param_file = param_files[0]
            perf_file = perf_files[0]
        else:
            # Direct file path - try to find corresponding files
            if "calibration_parameters_ranked" in str(path):
                param_file = path
                perf_file = path.parent / str(path.name).replace("calibration_parameters_ranked", "lgm_detail_rankings")
            elif "lgm_detail_rankings" in str(path):
                perf_file = path
                param_file = path.parent / str(path.name).replace("lgm_detail_rankings", "calibration_parameters_ranked")
            else:
                print(f"Warning: Unrecognized file pattern: {path}")
                continue
        
        # Load both files
        try:
            params_df = pd.read_csv(param_file)
            perf_df = pd.read_csv(perf_file)
            
            # Merge on simulation ID
            merged_df = pd.merge(params_df, perf_df, on='Simulation', how='inner')
            
            # Add run identifier
            run_name = param_file.stem.replace("_calibration_parameters_ranked", "")
            merged_df['Run_Name'] = run_name
            merged_df['Run_ID'] = f"Run_{len(combined_data) + 1}"
            
            combined_data.append(merged_df)
            print(f"✓ Loaded {len(merged_df)} simulations from {run_name}")
            
        except Exception as e:
            print(f"Error loading files for {path}: {e}")
            continue
    
    if not combined_data:
        print("No valid data files found.")
        sys.exit(1)
    
    # Combine all dataframes
    result_df = pd.concat(combined_data, ignore_index=True)
    print(f"\n✓ Combined {len(result_df)} simulations from {len(combined_data)} runs")
    
    return result_df

def get_primary_metric(df):
    """Identify the primary performance metric to use."""
    # Prefer Critical Success Index (CSI) as primary metric
    csi_cols = [col for col in df.columns if 'Critical Success Index' in col and '%' in col]
    if csi_cols:
        return csi_cols[0]
    
    # Fallback to other metrics
    fallback_metrics = ['LGM Confusion Matrix (%) Score', 'LGM Critical Success Index (%) Score']
    for metric in fallback_metrics:
        if metric in df.columns:
            return metric
    
    print("Warning: No recognized performance metric found")
    return None

def analyze_parameter_performance_multi_run(df, param_col, param_name, metric_col):
    """
    Analyze parameter performance across multiple runs using actual performance metrics.
    Higher metric values = better performance.
    """
    print(f"\n{'='*70}")
    print(f"{param_name} Performance Analysis (Multi-Run)")
    print(f"{'='*70}")
    
    # Overall analysis across all runs
    overall_stats = df.groupby(param_col)[metric_col].agg([
        'mean', 'std', 'min', 'max', 'count'
    ]).round(3)
    overall_stats.columns = ['Mean_Score', 'Std_Score', 'Min_Score', 'Max_Score', 'Count']
    overall_stats = overall_stats.sort_values('Mean_Score', ascending=False)
    
    print(f"\nOVERALL RESULTS (All Runs Combined):")
    print(f"Metric: {metric_col}")
    print(overall_stats.to_string())
    print(f"\nBest value: {overall_stats.index[0]} (Mean: {overall_stats.iloc[0]['Mean_Score']:.3f})")
    
    # Per-run analysis
    print(f"\nPER-RUN BREAKDOWN:")
    run_results = {}
    for run_name in df['Run_Name'].unique():
        run_df = df[df['Run_Name'] == run_name]
        run_stats = run_df.groupby(param_col)[metric_col].agg(['mean', 'count']).round(3)
        run_stats.columns = ['Mean_Score', 'Count']
        # Filter out NaN values
        run_stats = run_stats.dropna()
        if len(run_stats) > 0:
            run_stats = run_stats.sort_values('Mean_Score', ascending=False)
            print(f"\n  {run_name}:")
            print(f"    Best: {run_stats.index[0]} (Score: {run_stats.iloc[0]['Mean_Score']:.3f})")
            run_results[run_name] = run_stats.index[0]
        else:
            print(f"\n  {run_name}: No valid data for this parameter")
    
    # Consistency analysis
    best_values = list(run_results.values())
    if len(set(best_values)) == 1:
        print(f"\n✓ CONSISTENT: All runs agree on best value: {best_values[0]}")
    else:
        print(f"\n⚠ INCONSISTENT: Different runs prefer different values:")
        for run, value in run_results.items():
            print(f"    {run}: {value}")
    
    return overall_stats, run_results

def create_multi_run_visualizations(df, output_dir, metric_col):
    """Create comprehensive visualization plots for multi-run analysis."""
    
    sns.set_style("whitegrid")
    plt.rcParams['figure.figsize'] = (20, 12)
    
    # Define parameters
    all_params = {
        'LGM Precipitation Adjust': 'Precipitation Adjustment',
        'Sliding Factor': 'Sliding Coefficient',
        'SMB Melt Factor': 'Melt Factor',
        'PAF': 'PAF'
    }
    
    # Filter parameters with sufficient variation
    params = {}
    for col, name in all_params.items():
        if col in df.columns and len(df[col].unique()) >= 2:
            params[col] = name
    
    print(f"\nCreating visualizations for {len(params)} parameters:")
    for col, name in params.items():
        print(f"  {name}: {len(df[col].unique())} unique values")
    
    if not params:
        print("No parameters with sufficient variation for visualization.")
        return
    
    # Create subplots
    n_params = len(params)
    fig, axes = plt.subplots(n_params, 4, figsize=(24, max(16, n_params * 4)))
    fig.suptitle(f'Multi-Run Calibration Analysis\nMetric: {metric_col}', fontsize=16, fontweight='bold')
    
    # Handle single parameter case
    if n_params == 1:
        axes = axes.reshape(1, -1)
    
    for idx, (col, name) in enumerate(params.items()):
        
        # 1. Box plot by parameter value (all runs)
        ax1 = axes[idx, 0]
        df_plot = df.copy()
        df_plot[col] = df_plot[col].astype(str)
        sns.boxplot(data=df_plot, x=col, y=metric_col, hue=col, ax=ax1, palette='Set2', legend=False)
        ax1.set_xlabel(name, fontweight='bold')
        ax1.set_ylabel(f'{metric_col}', fontweight='bold')
        ax1.set_title(f'{name} - Score Distribution (All Runs)', fontweight='bold')
        ax1.grid(True, alpha=0.3)
        
        # 2. Average performance by parameter (all runs)
        ax2 = axes[idx, 1]
        avg_scores = df.groupby(col)[metric_col].mean().sort_values(ascending=False)
        colors = plt.cm.RdYlGn(np.linspace(0.3, 0.9, len(avg_scores)))
        bars = ax2.barh(avg_scores.index.astype(str), avg_scores.values, color=colors)
        ax2.set_xlabel(f'Average {metric_col}', fontweight='bold')
        ax2.set_ylabel(name, fontweight='bold')
        ax2.set_title(f'{name} - Average Performance (All Runs)', fontweight='bold')
        ax2.grid(True, alpha=0.3, axis='x')
        
        # Add value labels
        for bar in bars:
            width = bar.get_width()
            ax2.text(width, bar.get_y() + bar.get_height()/2, 
                    f'{width:.2f}', ha='left', va='center', fontweight='bold')
        
        # 3. Per-run comparison
        ax3 = axes[idx, 2]
        run_param_means = df.groupby(['Run_Name', col])[metric_col].mean().unstack(col, fill_value=np.nan)
        # Only plot columns with actual data
        valid_cols = run_param_means.columns[~run_param_means.isna().all()]
        if len(valid_cols) > 0:
            run_param_means[valid_cols].plot(kind='bar', ax=ax3, colormap='Set3')
        ax3.set_xlabel('Calibration Run', fontweight='bold')
        ax3.set_ylabel(f'Average {metric_col}', fontweight='bold')
        ax3.set_title(f'{name} - Performance by Run', fontweight='bold')
        ax3.legend(title=name, bbox_to_anchor=(1.05, 1), loc='upper left')
        ax3.grid(True, alpha=0.3)
        plt.setp(ax3.xaxis.get_majorticklabels(), rotation=45, ha='right')
        
        # 4. Scatter plot with run colors
        ax4 = axes[idx, 3]
        runs = df['Run_Name'].unique()
        colors = plt.cm.tab10(np.linspace(0, 1, len(runs)))
        
        for i, run in enumerate(runs):
            run_data = df[df['Run_Name'] == run]
            ax4.scatter(run_data[col], run_data[metric_col], 
                       alpha=0.7, s=60, c=[colors[i]], label=run, edgecolors='black', linewidth=0.5)
        
        ax4.set_xlabel(name, fontweight='bold')
        ax4.set_ylabel(f'{metric_col}', fontweight='bold')
        ax4.set_title(f'{name} - Score vs Value (By Run)', fontweight='bold')
        ax4.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
        ax4.grid(True, alpha=0.3)
        
        # Add overall trend line (if possible)
        try:
            # Filter out NaN values for trend line
            valid_data = df[[col, metric_col]].dropna()
            if len(valid_data) > 1:
                z = np.polyfit(valid_data[col], valid_data[metric_col], 1)
                p = np.poly1d(z)
                x_trend = np.linspace(valid_data[col].min(), valid_data[col].max(), 100)
                ax4.plot(x_trend, p(x_trend), "r--", alpha=0.8, linewidth=2, label='Overall Trend')
        except (np.linalg.LinAlgError, ValueError):
            # Skip trend line if calculation fails
            pass
    
    plt.tight_layout()
    
    output_path = output_dir / 'multi_run_parameter_analysis.png'
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"\n✓ Multi-run visualization saved to: {output_path}")
    
    plt.show()

def create_run_comparison_summary(df, output_dir, metric_col):
    """Create a summary comparison across all runs."""
    
    # Create summary statistics by run
    run_summary = df.groupby('Run_Name')[metric_col].agg([
        'count', 'mean', 'std', 'min', 'max'
    ]).round(3)
    run_summary.columns = ['Simulations', 'Mean_Score', 'Std_Score', 'Min_Score', 'Max_Score']
    run_summary = run_summary.sort_values('Mean_Score', ascending=False)
    
    print(f"\n{'='*70}")
    print("RUN COMPARISON SUMMARY")
    print(f"{'='*70}")
    print(f"Metric: {metric_col}")
    print(run_summary.to_string())
    
    # Find best parameter combinations per run
    print(f"\n{'='*70}")
    print("BEST SIMULATION PER RUN")
    print(f"{'='*70}")
    
    param_cols = ['LGM Precipitation Adjust', 'Sliding Factor', 'SMB Melt Factor', 'PAF']
    available_params = [col for col in param_cols if col in df.columns]
    
    for run_name in df['Run_Name'].unique():
        run_df = df[df['Run_Name'] == run_name]
        best_sim = run_df.loc[run_df[metric_col].idxmax()]
        
        print(f"\n{run_name}:")
        print(f"  Simulation: {best_sim['Simulation']}")
        print(f"  Score: {best_sim[metric_col]:.3f}")
        for param in available_params:
            if param in best_sim:
                print(f"  {param}: {best_sim[param]}")
    
    return run_summary

def provide_multi_run_recommendations(df, metric_col):
    """Provide recommendations based on multi-run analysis."""
    
    print(f"\n{'='*70}")
    print("MULTI-RUN RECOMMENDATIONS")
    print(f"{'='*70}")
    
    param_cols = ['LGM Precipitation Adjust', 'Sliding Factor', 'SMB Melt Factor', 'PAF']
    param_names = ['Precipitation Adjustment', 'Sliding Coefficient', 'Melt Factor', 'PAF']
    
    for param_col, param_name in zip(param_cols, param_names):
        if param_col not in df.columns:
            continue
            
        if len(df[param_col].unique()) < 2:
            continue
        
        print(f"\n{param_name}:")
        
        # Overall best value
        overall_best = df.groupby(param_col)[metric_col].mean().sort_values(ascending=False)
        best_value = overall_best.index[0]
        best_score = overall_best.iloc[0]
        
        print(f"  Overall best value: {best_value} (Score: {best_score:.3f})")
        
        # Consistency across runs
        run_best_values = []
        for run_name in df['Run_Name'].unique():
            run_df = df[df['Run_Name'] == run_name]
            if len(run_df[param_col].unique()) >= 2:
                run_best = run_df.groupby(param_col)[metric_col].mean().sort_values(ascending=False).index[0]
                run_best_values.append(run_best)
        
        if len(set(run_best_values)) == 1:
            print(f"  ✓ CONSISTENT across all runs")
            print(f"  → STRONG RECOMMENDATION: Use {best_value}")
        else:
            print(f"  ⚠ INCONSISTENT across runs:")
            for i, run_name in enumerate(df['Run_Name'].unique()):
                if i < len(run_best_values):
                    print(f"    {run_name}: {run_best_values[i]}")
            print(f"  → MODERATE RECOMMENDATION: Use {best_value} (overall best)")
    
    # Global recommendations
    print(f"\n{'='*70}")
    print("GLOBAL RECOMMENDATIONS")
    print(f"{'='*70}")
    
    # Find the overall best simulation
    best_sim = df.loc[df[metric_col].idxmax()]
    print(f"\nBest performing simulation overall:")
    print(f"  Run: {best_sim['Run_Name']}")
    print(f"  Simulation: {best_sim['Simulation']}")
    print(f"  Score: {best_sim[metric_col]:.3f}")
    
    for param_col in param_cols:
        if param_col in best_sim:
            print(f"  {param_col}: {best_sim[param_col]}")

def main():
    """Main analysis workflow for multi-run calibration analysis."""
    
    if len(sys.argv) < 2:
        print("Usage: python analyze_multi_run_validation.py <path1> [path2] [path3] ...")
        print("\nPaths can be:")
        print("  - Directories containing *_calibration_parameters_ranked.csv and *_lgm_detail_rankings.csv")
        print("  - Direct paths to *_calibration_parameters_ranked.csv or *_lgm_detail_rankings.csv files")
        print("\nExample:")
        print("  python analyze_multi_run_validation.py run1/ run2/ run3/")
        print("  python analyze_multi_run_validation.py run1/params.csv run2/params.csv")
        sys.exit(1)
    
    input_paths = [Path(arg) for arg in sys.argv[1:]]
    output_dir = Path.cwd()
    
    print("="*70)
    print("MULTI-RUN CALIBRATION PARAMETER ANALYSIS")
    print("="*70)
    print(f"Input paths: {[str(p) for p in input_paths]}")
    print(f"Output directory: {output_dir}")
    
    # Load data
    df = load_multi_run_data(input_paths)
    
    # Identify primary performance metric
    metric_col = get_primary_metric(df)
    if not metric_col:
        sys.exit(1)
    
    print(f"\nUsing performance metric: {metric_col}")
    
    # Analyze each parameter
    param_cols = ['LGM Precipitation Adjust', 'Sliding Factor', 'SMB Melt Factor', 'PAF']
    param_names = ['Precipitation Adjustment', 'Sliding Coefficient', 'Melt Factor', 'PAF']
    
    valid_params = [(col, name) for col, name in zip(param_cols, param_names) 
                   if col in df.columns and len(df[col].unique()) >= 2]
    
    if not valid_params:
        print("No parameters with sufficient variation found.")
        sys.exit(1)
    
    print(f"\nAnalyzing {len(valid_params)} parameters:")
    for col, name in valid_params:
        print(f"  {name}: {len(df[col].unique())} unique values")
    
    # Parameter analysis
    for col, name in valid_params:
        analyze_parameter_performance_multi_run(df, col, name, metric_col)
    
    # Create visualizations
    print(f"\n{'='*70}")
    print("GENERATING VISUALIZATIONS...")
    print(f"{'='*70}")
    create_multi_run_visualizations(df, output_dir, metric_col)
    
    # Run comparison
    create_run_comparison_summary(df, output_dir, metric_col)
    
    # Recommendations
    provide_multi_run_recommendations(df, metric_col)
    
    print(f"\n{'='*70}")
    print("MULTI-RUN ANALYSIS COMPLETE!")
    print(f"{'='*70}")

if __name__ == "__main__":
    main()