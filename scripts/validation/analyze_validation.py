#!/usr/bin/env python3
"""
Calibration Parameter Analysis Tool

Analyzes ranked simulation results to identify optimal parameter ranges
for glacier model calibration.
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

def analyze_parameter_performance(df, param_col, param_name):
    """
    Calculate average rank and statistics for each parameter value.
    Lower average rank = better performance.
    """
    # Create rank column (1 = best)
    df['Rank'] = range(1, len(df) + 1)
    
    # Group by parameter value and calculate statistics
    stats = df.groupby(param_col).agg({
        'Rank': ['mean', 'std', 'min', 'max', 'count']
    }).round(2)
    
    stats.columns = ['Avg_Rank', 'Std_Rank', 'Best_Rank', 'Worst_Rank', 'Count']
    stats = stats.sort_values('Avg_Rank')
    
    print(f"\n{'='*60}")
    print(f"{param_name} Performance Analysis")
    print(f"{'='*60}")
    print(stats.to_string())
    print(f"\nBest value: {stats.index[0]} (Avg Rank: {stats.iloc[0]['Avg_Rank']})")
    
    return stats

def create_visualizations(df, output_dir):
    """Create comprehensive visualization plots."""
    
    # Set style
    sns.set_style("whitegrid")
    plt.rcParams['figure.figsize'] = (15, 10)
    
    # Create rank column
    df['Rank'] = range(1, len(df) + 1)
    
    # Define parameters
    params = {
        'LGM Precipitation Adjust': 'Precipitation Adjustment',
        'Sliding Factor': 'Sliding Coefficient',
        'SMB Melt Factor': 'Melt Factor'
    }
    
    # Create figure with subplots
    fig, axes = plt.subplots(3, 3, figsize=(18, 14))
    fig.suptitle('Calibration Parameter Analysis', fontsize=16, fontweight='bold')
    
    for idx, (col, name) in enumerate(params.items()):
        
        # 1. Box plot showing rank distribution
        ax1 = axes[idx, 0]
        df_plot = df.copy()
        df_plot[col] = df_plot[col].astype(str)
        df_plot = df_plot.sort_values(col)
        sns.boxplot(data=df_plot, x=col, y='Rank', hue=col, ax=ax1, palette='Set2', legend=False)
        ax1.set_xlabel(name, fontweight='bold')
        ax1.set_ylabel('Rank (1=best)', fontweight='bold')
        ax1.set_title(f'{name} - Rank Distribution', fontweight='bold')
        ax1.invert_yaxis()  # Better ranks at top
        ax1.grid(True, alpha=0.3)
        
        # 2. Average rank bar plot
        ax2 = axes[idx, 1]
        avg_ranks = df.groupby(col)['Rank'].mean().sort_values()
        colors = plt.cm.RdYlGn_r(np.linspace(0.3, 0.7, len(avg_ranks)))
        bars = ax2.barh(avg_ranks.index.astype(str), avg_ranks.values, color=colors)
        ax2.set_xlabel('Average Rank', fontweight='bold')
        ax2.set_ylabel(name, fontweight='bold')
        ax2.set_title(f'{name} - Average Performance', fontweight='bold')
        ax2.invert_xaxis()  # Better ranks on right
        ax2.grid(True, alpha=0.3, axis='x')
        
        # Add value labels
        for bar in bars:
            width = bar.get_width()
            ax2.text(width, bar.get_y() + bar.get_height()/2, 
                    f'{width:.1f}', ha='left', va='center', fontweight='bold')
        
        # 3. Scatter plot showing rank vs parameter value
        ax3 = axes[idx, 2]
        ax3.scatter(df[col], df['Rank'], alpha=0.6, s=100, c=df['Rank'], 
                   cmap='RdYlGn', edgecolors='black', linewidth=0.5)
        ax3.set_xlabel(name, fontweight='bold')
        ax3.set_ylabel('Rank (1=best)', fontweight='bold')
        ax3.set_title(f'{name} - Rank vs Value', fontweight='bold')
        ax3.invert_yaxis()
        ax3.grid(True, alpha=0.3)
        
        # Add trend line
        z = np.polyfit(df[col], df['Rank'], 1)
        p = np.poly1d(z)
        x_trend = np.linspace(df[col].min(), df[col].max(), 100)
        ax3.plot(x_trend, p(x_trend), "r--", alpha=0.8, linewidth=2, label='Trend')
        ax3.legend()
    
    plt.tight_layout()
    
    # Save figure
    output_path = output_dir / 'parameter_analysis.png'
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"\n✓ Visualization saved to: {output_path}")
    
    plt.show()

def create_interaction_heatmap(df, output_dir):
    """Create heatmaps showing parameter interactions."""
    
    df['Rank'] = range(1, len(df) + 1)
    
    fig, axes = plt.subplots(1, 3, figsize=(20, 5))
    fig.suptitle('Parameter Interaction Analysis (Average Rank)', fontsize=14, fontweight='bold')
    
    # Define interactions with full names for display
    interactions = [
        ('LGM Precipitation Adjust', 'Sliding Factor', 'Precipitation Adjustment', 'Sliding Coefficient'),
        ('LGM Precipitation Adjust', 'SMB Melt Factor', 'Precipitation Adjustment', 'Melt Factor'),
        ('Sliding Factor', 'SMB Melt Factor', 'Sliding Coefficient', 'Melt Factor')
    ]
    
    for idx, (param1_col, param2_col, param1_name, param2_name) in enumerate(interactions):
        # Create pivot table with average rank
        pivot = df.pivot_table(values='Rank', index=param1_col, columns=param2_col, aggfunc='mean')
        
        # Create heatmap
        sns.heatmap(pivot, annot=True, fmt='.1f', cmap='RdYlGn_r', 
                   ax=axes[idx], cbar_kws={'label': 'Avg Rank'},
                   linewidths=1, linecolor='black')
        axes[idx].set_title(f'{param1_name} vs {param2_name}', 
                           fontweight='bold')
        axes[idx].set_xlabel(param2_name, fontweight='bold')
        axes[idx].set_ylabel(param1_name, fontweight='bold')
    
    plt.tight_layout()
    
    output_path = output_dir / 'parameter_interactions.png'
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"✓ Interaction heatmap saved to: {output_path}")
    
    plt.show()

def provide_recommendations(df):
    """Provide recommendations for next calibration run."""
    
    df['Rank'] = range(1, len(df) + 1)
    
    print(f"\n{'='*60}")
    print("RECOMMENDATIONS FOR NEXT CALIBRATION RUN")
    print(f"{'='*60}")
    
    params = {
        'LGM Precipitation Adjust': 'Precipitation Adjustment',
        'Sliding Factor': 'Sliding Coefficient',
        'SMB Melt Factor': 'Melt Factor'
    }
    
    for col, name in params.items():
        avg_ranks = df.groupby(col)['Rank'].mean().sort_values()
        best_value = avg_ranks.index[0]
        worst_value = avg_ranks.index[-1]
        
        values = sorted(df[col].unique())
        
        print(f"\n{name}:")
        print(f"  Current range: {values}")
        print(f"  Best performing: {best_value} (Avg rank: {avg_ranks.iloc[0]:.2f})")
        print(f"  Worst performing: {worst_value} (Avg rank: {avg_ranks.iloc[-1]:.2f})")
        
        # Determine if there's a clear trend
        rank_diff = avg_ranks.iloc[-1] - avg_ranks.iloc[0]
        
        if rank_diff > 5:  # Strong signal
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
    top3 = df.head(3)
    for idx, row in top3.iterrows():
        print(f"\nRank {row['Rank']:.0f}: Simulation {row['Simulation']}")
        print(f"  Precipitation: {row['LGM Precipitation Adjust']}")
        print(f"  Sliding: {row['Sliding Factor']}")
        print(f"  Melt Factor: {row['SMB Melt Factor']}")
        if 'Critical Success Index LGM (%)' in df.columns:
            print(f"  CSI LGM: {row['Critical Success Index LGM (%)']}%")

def main():
    """Main analysis workflow."""
    
    # Check if file path provided
    if len(sys.argv) < 2:
        print("Usage: python analyze_calibration.py <path_to_csv_file>")
        print("\nExample:")
        print("  python analyze_calibration.py northern_andes_ecuadorian_cordilleras_calibration_parameters_ranked.csv")
        sys.exit(1)
    
    filepath = Path(sys.argv[1])
    output_dir = filepath.parent
    
    print("="*60)
    print("CALIBRATION PARAMETER ANALYSIS")
    print("="*60)
    print(f"Input file: {filepath}")
    print(f"Output directory: {output_dir}")
    
    # Load data
    df = load_data(filepath)
    print(f"\n✓ Loaded {len(df)} simulations")
    
    # Analyze each parameter
    analyze_parameter_performance(df, 'LGM Precipitation Adjust', 'Precipitation Adjustment')
    analyze_parameter_performance(df, 'Sliding Factor', 'Sliding Factor')
    analyze_parameter_performance(df, 'SMB Melt Factor', 'SMB Melt Factor')
    
    # Create visualizations
    print(f"\n{'='*60}")
    print("GENERATING VISUALIZATIONS...")
    print(f"{'='*60}")
    create_visualizations(df, output_dir)
    create_interaction_heatmap(df, output_dir)
    
    # Provide recommendations
    provide_recommendations(df)
    
    print(f"\n{'='*60}")
    print("ANALYSIS COMPLETE!")
    print(f"{'='*60}")

if __name__ == "__main__":
    main()
