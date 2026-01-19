#!/usr/bin/env python3
"""
This script creates a plot of the top N simulations from a single location/ensemble. It plots Volume and Extent seperately.
Enhanced version with customizable quartile-based coloring.
"""

import os
import glob
import re
import pandas as pd
import seaborn as sns
from pathlib import Path
import matplotlib.pyplot as plt
# from typing import Dict, List, Tuple

CONFIG = {
    'validation_data_path': '../../validation/caucasus_500m_full_test_expanded_2_calibration_rankings/caucasus_500m_full_test_expanded_2_calibration_parameters_ranked.csv',
    'simulation_ensemble_path': '~/external/saga_results/caucasus_500_full_calibration/caucasus_500m_full_calibration_ensemble/caucasus_500m_full_calibration_ensemble/',
    'location_name': 'The Greater Caucasus',
    'output_filename': 'caucasus_top_extent_and_volume_quartile_colors.png',
    'figure_size': (10, 10),
    'dpi': 300,
    'font_size': 12, 
    'top_N': 20, # number of top ranked sims to include (should match the heatmap figure)
    'start_year': -40_000,
    'end_year': 2000,
    'validation': {
        'lgm_year': -27200,  # LGM time (adjustable)
        'pd_year': 2000,     # Present day time
        'lgm_area': 11190.6607,    # Validation LGM area in km²
        'pd_area': 1255.6721,     # Validation PD area in km²
        'pd_volume': 50.728,   # Validation PD volume in km³
        'marker_style': {
            'marker': 'x',
            'size': 100,
            'color': 'black',
            'linewidth': 3
        }
    },
    'quartile_colors': {
        'extent': {
            'q0_q1': '#BFE9FF',    # 0% (best) to 25% (Q1) - dark blue
            'q1_median': '#4D9CFF',  # 25% to 50% (median) - light blue
            'median_q3': '#0062EE',  # 50% to 75% (Q3) - orange
            'q3_q4': '#002673',      # 75% to 100% (worst) - light orange
            'median_line': '#000000' # median line - green
        },
        'volume': {
            'q0_q1': '#d62728',      # 0% (best) to 25% (Q1) - dark red
            'q1_median': '#ff9896',  # 25% to 50% (median) - light red
            'median_q3': '#9467bd',  # 50% to 75% (Q3) - purple
            'q3_q4': '#c5b0d5',      # 75% to 100% (worst) - light purple
            'median_line': '#2ca02c' # median line - green
        }
    },
    'transparency': {
        'extent': {
            'q0_q1': 1,      # 0% to 25% (Q1) (leas likeley)
            'q1_median': 1,  # 25% to 50% (median)
            'median_q3': 1,  # 50% to 75% (Q3)
            'q3_q4': 1      # 75% to 100% (most likely)
        },
        'volume': {
            'q0_q1': 0.8,      # 0% (best) to 25% (Q1)
            'q1_median': 0.6,  # 25% to 50% (median)
            'median_q3': 0.4,  # 50% to 75% (Q3)
            'q3_q4': 0.4       # 75% to 100% (worst)
        }
    }
}


def get_top_N_simulation_numbers_list(validation_path, N):
    validation_data = pd.read_csv(validation_path)
    simulation_number_column = validation_data["Simulation"].tolist()
    top_N_simulation_numbers = simulation_number_column[0:N]
    return top_N_simulation_numbers

def resort_data_per_time_step(csv_files, column_name):
    # Read all files and stack them as columns
    files = csv_files

    # Read the first file to get the time column
    first_df = pd.read_csv(files[0])
    time_values = first_df['time'].values

    # Create a dataframe where each column is a file's data
    combined = pd.concat(
        [pd.read_csv(file)[column_name].reset_index(drop=True) for file in files],
        axis=1,
        keys=[str(f).split('/')[-1] for f in files]  # Optional: use filenames as column headers
    )
    
    # Add the time column as index or return both
    combined.index = time_values
    return combined, time_values

def calculate_stats(combined_df, time_values, start_year, end_year):
    """Calculate min, max, median, Q1, Q3 statistics for each time step."""
    stats_data = []
    
    print(f"Configured year range: {start_year} to {end_year}")
    print(f"Available data years: {time_values.min()} to {time_values.max()}")
    
    # Filter to only the requested year range
    for i, year in enumerate(time_values):
        if start_year <= year <= end_year:
            row_values = combined_df.iloc[i].values
            stats = {
                'year': year,
                'min': row_values.min(),
                'max': row_values.max(),
                'median': pd.Series(row_values).median(),
                'Q1': pd.Series(row_values).quantile(0.25),
                'Q3': pd.Series(row_values).quantile(0.75),
                'mean': row_values.mean(),
                'std': row_values.std()
            }
            stats_data.append(stats)
    
    df = pd.DataFrame(stats_data)
    print(f"Filtered data contains {len(df)} time steps")
    return df

def create_ensemble_plots(extent_stats, volume_stats):
    """Create seaborn lineplot with median lines and shaded confidence intervals using quartile colors."""
    
    # Filter data to the specified year range
    year_mask = (extent_stats['year'] >= CONFIG['start_year']) & (extent_stats['year'] <= CONFIG['end_year'])
    extent_filtered = extent_stats[year_mask]
    volume_filtered = volume_stats[year_mask]
    
    # Set up the plot style
    sns.set_style("whitegrid")
    plt.rcParams['font.size'] = CONFIG['font_size']
    
    # Create subplots
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=CONFIG['figure_size'], sharex=True)
    
    # Plot extent with quartile colors
    extent_colors = CONFIG['quartile_colors']['extent']
    extent_alpha = CONFIG['transparency']['extent']
    
    # Fill quartile ranges (from outer to inner)
    ax1.fill_between(extent_filtered['year'], extent_filtered['min'], extent_filtered['max'], 
                     alpha=extent_alpha['q3_q4'], color=extent_colors['q3_q4'], 
                     edgecolor='none', label='75%-100% range (Q3-Max)')
    ax1.fill_between(extent_filtered['year'], extent_filtered['Q1'], extent_filtered['Q3'], 
                     alpha=extent_alpha['median_q3'], color=extent_colors['median_q3'], 
                     edgecolor='none', label='50%-75% range (Median-Q3)')
    ax1.fill_between(extent_filtered['year'], extent_filtered['Q1'], extent_filtered['median'], 
                     alpha=extent_alpha['q1_median'], color=extent_colors['q1_median'], 
                     edgecolor='none', label='25%-50% range (Q1-Median)')
    ax1.fill_between(extent_filtered['year'], extent_filtered['min'], extent_filtered['Q1'], 
                     alpha=extent_alpha['q0_q1'], color=extent_colors['q0_q1'], 
                     edgecolor='none', label='0%-25% range (Min-Q1)')
    
    # Plot median line
    ax1.plot(extent_filtered['year'], extent_filtered['median'], 
             color=extent_colors['median_line'], linewidth=2, label='Median')
    
    ax1.set_ylabel('Extent (km²)')
    ax1.set_title(f'{CONFIG["location_name"]} - Top {CONFIG["top_N"]} Simulations: Glacier Extent (Quartile Colors)')
    ax1.legend()
    ax1.grid(True, alpha=0.3)
    
    # Plot volume with quartile colors
    volume_colors = CONFIG['quartile_colors']['volume']
    volume_alpha = CONFIG['transparency']['volume']
    
    # Fill quartile ranges (from outer to inner)
    ax2.fill_between(volume_filtered['year'], volume_filtered['min'], volume_filtered['max'], 
                     alpha=volume_alpha['q3_q4'], color=volume_colors['q3_q4'], 
                     edgecolor='none', label='75%-100% range (Q3-Max)')
    ax2.fill_between(volume_filtered['year'], volume_filtered['Q1'], volume_filtered['Q3'], 
                     alpha=volume_alpha['median_q3'], color=volume_colors['median_q3'], 
                     edgecolor='none', label='50%-75% range (Median-Q3)')
    ax2.fill_between(volume_filtered['year'], volume_filtered['Q1'], volume_filtered['median'], 
                     alpha=volume_alpha['q1_median'], color=volume_colors['q1_median'], 
                     edgecolor='none', label='25%-50% range (Q1-Median)')
    ax2.fill_between(volume_filtered['year'], volume_filtered['min'], volume_filtered['Q1'], 
                     alpha=volume_alpha['q0_q1'], color=volume_colors['q0_q1'], 
                     edgecolor='none', label='0%-25% range (Min-Q1)')
    
    # Plot median line
    ax2.plot(volume_filtered['year'], volume_filtered['median'], 
             color=volume_colors['median_line'], linewidth=2, label='Median')
    
    ax2.set_xlabel('Year (BP)')
    ax2.set_ylabel('Volume (km³)')
    ax2.set_title(f'{CONFIG["location_name"]} - Top {CONFIG["top_N"]} Simulations: Glacier Volume (Quartile Colors)')
    ax2.legend()
    ax2.grid(True, alpha=0.3)
    
    # Add validation markers if data is provided and within time range
    validation = CONFIG['validation']
    marker_style = validation['marker_style']
    
    # Add LGM area validation marker
    if (validation['lgm_area'] is not None and 
        CONFIG['start_year'] <= validation['lgm_year'] <= CONFIG['end_year']):
        ax1.scatter(validation['lgm_year'], validation['lgm_area'], 
                   marker=marker_style['marker'], s=marker_style['size'], 
                   c=marker_style['color'], linewidths=marker_style['linewidth'],
                   label='Validation LGM Area', zorder=10)
    
    # Add PD area validation marker
    if (validation['pd_area'] is not None and 
        CONFIG['start_year'] <= validation['pd_year'] <= CONFIG['end_year']):
        ax1.scatter(validation['pd_year'], validation['pd_area'], 
                   marker=marker_style['marker'], s=marker_style['size'], 
                   c=marker_style['color'], linewidths=marker_style['linewidth'],
                   label='Validation PD Area', zorder=10)
    
    # Add PD volume validation marker
    if (validation['pd_volume'] is not None and 
        CONFIG['start_year'] <= validation['pd_year'] <= CONFIG['end_year']):
        ax2.scatter(validation['pd_year'], validation['pd_volume'], 
                   marker=marker_style['marker'], s=marker_style['size'], 
                   c=marker_style['color'], linewidths=marker_style['linewidth'],
                   label='Validation PD Volume', zorder=10)
    
    # Update legends if validation markers were added
    if (validation['lgm_area'] is not None and CONFIG['start_year'] <= validation['lgm_year'] <= CONFIG['end_year']) or \
       (validation['pd_area'] is not None and CONFIG['start_year'] <= validation['pd_year'] <= CONFIG['end_year']):
        ax1.legend()
    
    if (validation['pd_volume'] is not None and CONFIG['start_year'] <= validation['pd_year'] <= CONFIG['end_year']):
        ax2.legend()
    
    # Set x-axis limits to the configured range
    ax2.set_xlim(CONFIG['start_year'], CONFIG['end_year'])
    
    # Adjust layout and save
    plt.tight_layout()
    plt.savefig(CONFIG['output_filename'], dpi=CONFIG['dpi'], bbox_inches='tight')
    plt.show()
    
    print(f"Plot saved as {CONFIG['output_filename']}")

def main():
    """Main function to gather the data and plot."""

    # get the top N simulation numbers:
    simulation_numbers = get_top_N_simulation_numbers_list(validation_path=CONFIG['validation_data_path'], N=CONFIG['top_N'])

    # get the csv files from each simulation (based on the number list):
    base_path = Path(CONFIG['simulation_ensemble_path']).expanduser()
    csv_files = []
    # Find ALL glacier_extent_and_volume.csv files under base_path
    all_csvs = list(base_path.glob("**/glacier_extent_and_volume.csv"))
    
    for num in simulation_numbers:
        # Look for files containing the simulation number, regardless of naming pattern
        matches = [f for f in all_csvs if re.search(rf"_{num}\b", str(f))]
        if matches:
            csv_files.append(matches[0])
        else:
            print(f"Warning: No CSV file found for simulation {num}")

    if not csv_files:
        raise ValueError("No CSV files found for any of the top simulation numbers")
    

    #Restructured data:
    combined_extent, time_values = resort_data_per_time_step(csv_files, "extent")
    combined_volume, _ = resort_data_per_time_step(csv_files, "volume")
    
    # Calculate statistics for extent and volume
    extent_stats = calculate_stats(combined_extent, time_values, CONFIG['start_year'], CONFIG['end_year'])
    volume_stats = calculate_stats(combined_volume, time_values, CONFIG['start_year'], CONFIG['end_year'])
    
    # Create plots
    create_ensemble_plots(extent_stats, volume_stats)

if __name__ == "__main__":
    main()
