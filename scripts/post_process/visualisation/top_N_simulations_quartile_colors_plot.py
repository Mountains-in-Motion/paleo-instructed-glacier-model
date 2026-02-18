#!/usr/bin/env python3
"""
This script creates a plot of the top N simulations from a single location/ensemble. It plots Volume and Extent seperately.
It takes two paths as input, and some configuration to decide time frame and optional validation plot points. The paths are for the simulation ensemble result files and the corresponding validation csv file. The script used the first (top ranked) simulation to plot a dotted best-fit line.
"""

import os
import glob
import re
import pandas as pd
import seaborn as sns
from pathlib import Path
import matplotlib.pyplot as plt

# CONFIG = {
#     'validation_data_path': '../../validation/south_central_andes_500m_v3_full_calibration_1_calibration_rankings/south_central_andes_500m_v3_full_calibration_1_calibration_parameters_ranked.csv',
#     'simulation_ensemble_path': '~/external/saga_results/south_central_andes_500m_v3_full_calibration_ensemble/',
#     'location_name': 'South Central Andes',
#     'output_filename': 'south_central_andes_top_extent_and_volume_quartile_colors.png',
#     'figure_size': (15, 10),
#     'dpi': 300,
#     'font_size': 12, 
#     'top_N': 20, # number of top ranked sims to include (should match the heatmap figure)
#     'start_year': -120_000,
#     'end_year': 2_000,
#     'validation': {
#         'lgm_year': -27200,  # LGM time (adjustable)
#         'pd_year': 2000,     # Present day time
#         'lgm_area': 4045.85,    # Validation LGM area in km²
#         'pd_area': 329.55 ,     # Validation PD area in km²
#         'pd_volume': 47.29,   # Validation PD volume in km³
#         'marker_style': {
#             'marker': '+',
#             'size': 200,
#             'color': 'grey',
#             'linewidth': 2
#         },
#         'annotation_offsets': {
#             'lgm_area': {'x': 8, 'y': -45, 'ha': 'left'},  # Horizontal and vertical offset in points
#             'pd_area': {'x': -10, 'y': -12, 'ha': 'right'},
#             'pd_volume': {'x': -10, 'y': -20, 'ha': 'right'}
#         }
#     },
CONFIG = {
    'validation_data_path': '../../validation/mount_kenya_and_kilimanjaro_500m_with_original_paf_calibration_rankings/mount_kenya_and_kilimanjaro_500m_with_original_paf_calibration_parameters_ranked.csv',
    'simulation_ensemble_path': '~/external/saga_results/mount_kenya_and_kilimanjaro_500m_full_calibration_ensemble/',
    'location_name': 'Mount Kenya and Kilimanjaro',
    'output_filename': 'kenya_kilimanjaro_top_extent_and_volume_lgm_pd.png',
    'figure_size': (15, 10),
    'dpi': 300,
    'font_size': 12, 
    'top_N': 20, # number of top ranked sims to include (should match the heatmap figure)
    'start_year': -35_000,
    'end_year': 2_000,
    'validation': {
        'lgm_year': -22400,  # LGM time (adjustable)
        'pd_year': 2000,     # Present day time
        'lgm_area': 419.75,    # Validation LGM area in km²
        'pd_area': 129.25,     # Validation PD area in km²
        'pd_volume': 8.86,   # Validation PD volume in km³
        'marker_style': {
            'marker': '+',
            'size': 200,
            'color': 'black',
            'linewidth': 2
        },
        'annotation_offsets': {
            'lgm_area': {'x': -10, 'y': 0, 'ha': 'right'},  # Horizontal and vertical offset in points
            'pd_area': {'x': 0, 'y': 30, 'ha': 'right'},
            'pd_volume': {'x': -10, 'y': -40, 'ha': 'right'}
        }
    },



# CONFIG = {
#     'validation_data_path': '../../validation/caucasus_500m_full_test_expanded_2_calibration_rankings/caucasus_500m_full_test_expanded_2_calibration_parameters_ranked.csv',
#     'simulation_ensemble_path': '~/external/saga_results/caucasus_500_full_calibration/caucasus_500m_full_calibration_ensemble/caucasus_500m_full_calibration_ensemble/',
#     'location_name': 'The Greater Caucasus',
#     'output_filename': 'caucasus_top_extent_and_volume_quartile_colors.png',
#     'figure_size': (15, 10),
#     'dpi': 300,
#     'font_size': 12, 
#     'top_N': 20, # number of top ranked sims to include (should match the heatmap figure)
#     'start_year': -35_000,
#     'end_year': 2000,
#     'validation': {
#         'lgm_year': -27200,  # LGM time (adjustable)
#         'pd_year': 2000,     # Present day time
#         'lgm_area': 11190.6607,    # Validation LGM area in km²
#         'pd_area': 1255.6721,     # Validation PD area in km²
#         'pd_volume': 50.728,   # Validation PD volume in km³
#         'marker_style': {
#             'marker': '+',
#             'size': 200,
#             'color': 'black',
#             'linewidth': 2
#         },
#         'annotation_offsets': {
#             'lgm_area': {'x': 8, 'y': -30, 'ha': 'left'},  # Horizontal and vertical offset in points
#             'pd_area': {'x': -10, 'y': -12, 'ha': 'right'},
#             'pd_volume': {'x': -10, 'y': -20, 'ha': 'right'}
#         }
#     },
# CONFIG = {
#     'validation_data_path': '../../validation/alps_500m_full_added_sims_calibration_rankings/alps_500m_full_added_sims_calibration_parameters_ranked.csv',
#     'simulation_ensemble_path': '~/external/saga_results/alps_500m_full_calibration_ensemble/',
#     'location_name': 'The European Alps',
#     'output_filename': 'alps_top_extent_and_volume_quartile_colors.png',
#     'figure_size': (15, 10),
#     'dpi': 300,
#     'font_size': 12, 
#     'top_N': 20, # number of top ranked sims to include (should match the heatmap figure)
#     'start_year': -35_000,
#     'end_year': 2000,
#     'validation': {
#         'lgm_year': -26500,  # LGM time (adjustable)
#         'lgm_area': 129790.51,    # Validation LGM area in km²
#         'pd_year': 2000,     # Present day time
#         'pd_area': 2088.2,     # Validation PD area in km²
#         'pd_volume': 102.96,   # Validation PD volume in km³
#         'marker_style': {
#             'marker': '+',
#             'size': 200,
#             'color': 'black',
#             'linewidth': 2
#         },
#         'annotation_offsets': {
#             'lgm_area': {'x': 8, 'y': 12, 'ha': 'left'},  # Horizontal and vertical offset in points
#             'pd_area': {'x': -10, 'y': -25, 'ha': 'right'},
#             'pd_volume': {'x': -10, 'y': -25, 'ha': 'right'}
#         }
    # },
    'quartile_colors': {
        'extent': {
            # 'inner_range': '#4D9CFF',    # Q1 to Q3 (inner quartile range)
            # 'outer_range': '#BFE9FF',    # Min-Q1 and Q3-Max (outer ranges)
            'inner_range': '#00a8c1',    # Q1 to Q3 (inner quartile range)
            'outer_range': '#7cd9d8',    # Min-Q1 and Q3-Max (outer ranges)
            'median_line': '#000000'     # median line
        },
        'volume': {
            'inner_range': '#93003a',    # Min-Q1 and Q3-Max (outer ranges)
            'outer_range': '#f4777f',    # Q1 to Q3 (inner quartile range) 
            'median_line': '#000000'     # median line
        }
    },
    'transparency': {
        'extent': {
            'inner_range': 0.8,    # Q1 to Q3 (less transparent)
            'outer_range': 0.5     # Min-Q1 and Q3-Max (more transparent)
        },
        'volume': {
            'inner_range': 0.8,    # Q1 to Q3 (less transparent)  
            'outer_range': 0.5     # Min-Q1 and Q3-Max (more transparent)
        }
    },
    'best_fit_line': {
        'enabled': True,  # Set to True to include best-fit simulation line
        'plots': 'both',  # Options: 'extent', 'volume', 'both'
        'line_style': {
            'color': 'black',
            'linewidth': 2,
            'linestyle': 'dotted',
            'alpha': 0.8,
            'zorder': 5
        },
        'label': 'Best-fit simulation'
    },
    'climate_parameters': {
        'enabled': True,  # Set to True to include climate parameters as overlay lines
        'filename': 'climate_output.csv',  # Name of the climate file
        'lines_to_show': {
            'Domain_Avg_Prec_kg_m_month': {
                'plot': 'volume', 
                'color': 'grey',
                'linewidth': 1, 
                'linestyle': '-', 
                'alpha': 1,
                'label': ' Regional mean precipitation (kg/m²/month)'
            },
            # 'Glacial_Index':{
            #     'plot': 'volume',
            #     'color': 'grey',
            #     'linewidth': 1, 
            #     'linestyle': '-', 
            #     'alpha': 1,
            #     'label': 'Glacial index (G)'
           # },
            # 'original_dt': {
            #     'plot': 'extent', 
            #     'color': 'grey', 
            #     'linewidth': 1, 
            #     'linestyle': '-', 
            #     'alpha': 0,
            #     'label': 'Original Epica Δ$_T$ (°C)'
            # }, 
            'Delta_Temp_C': {
                'plot': 'extent', 
                'color': 'grey',
                'linewidth': 1, 
                'linestyle': '-', 
                'alpha': 1,
                'label': 'Regional Δ$_T$ (°C)'
            }
        },
        'simulation_to_use': 'first'  # Use 'first' to use the top-ranked simulation, or specify a simulation number
    }
}


def get_top_N_simulation_numbers_list(validation_path, N):
    validation_data = pd.read_csv(validation_path)
    simulation_number_column = validation_data["Simulation"].tolist()
    top_N_simulation_numbers = simulation_number_column[0:N]
    return top_N_simulation_numbers

def get_best_fit_simulation_number(validation_path):
    """Get the best-fit simulation number from the top row of the validation CSV file."""
    validation_data = pd.read_csv(validation_path)
    best_fit_simulation = validation_data["Simulation"].iloc[0]
    return best_fit_simulation

def load_best_fit_simulation_data(best_fit_sim_number, simulation_ensemble_path):
    """Load extent and volume data for the best-fit simulation."""
    base_path = Path(simulation_ensemble_path).expanduser()
    
    # Find ALL glacier_extent_and_volume.csv files under base_path
    all_csvs = list(base_path.glob("**/glacier_extent_and_volume.csv"))
    
    # Look for the file containing the best-fit simulation number
    best_fit_csv = None
    for csv_file in all_csvs:
        if re.search(rf"_{best_fit_sim_number}\b", str(csv_file)):
            best_fit_csv = csv_file
            break
    
    if best_fit_csv is None:
        print(f"Warning: No CSV file found for best-fit simulation {best_fit_sim_number}")
        return None, None
    
    try:
        best_fit_data = pd.read_csv(best_fit_csv)
        print(f"Loaded best-fit simulation data from {best_fit_csv}")
        return best_fit_data['extent'], best_fit_data['volume']
    except Exception as e:
        print(f"Error loading best-fit simulation data: {e}")
        return None, None

def load_climate_time_series(simulation_numbers, csv_files):
    """Load climate parameter time series for plotting as overlay lines."""
    # Determine which simulation to use
    if CONFIG['climate_parameters']['simulation_to_use'] == 'first':
        sim_num = simulation_numbers[0]
    else:
        sim_num = CONFIG['climate_parameters']['simulation_to_use']
    
    # Find the CSV file that corresponds to this simulation number
    target_csv = None
    for csv_file in csv_files:
        if f"_{sim_num}" in str(csv_file):
            target_csv = csv_file
            break
    
    if target_csv is None:
        print(f"Warning: Could not find CSV file for simulation {sim_num}")
        return None
        
    # Get the climate file path - the CSV and climate file are in the same directory
    csv_path = Path(target_csv)
    climate_file = csv_path.parent / CONFIG['climate_parameters']['filename']
    
    try:
        climate_data = pd.read_csv(climate_file)
        print(f"Loaded climate data from {climate_file} for simulation {sim_num}")
        return climate_data
    except FileNotFoundError:
        print(f"Warning: Climate file not found: {climate_file}")
        return None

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

def create_ensemble_plots(extent_stats, volume_stats, climate_data=None, best_fit_data=None):
    """Create seaborn lineplot with median lines and shaded confidence intervals using quartile colors.
    
    Args:
        extent_stats: DataFrame with extent statistics
        volume_stats: DataFrame with volume statistics  
        climate_data: DataFrame with climate time series data (optional)
        best_fit_data: Tuple of (best_fit_extent, best_fit_volume, time_values) (optional)
    """
    
    # Filter data to the specified year range
    year_mask = (extent_stats['year'] >= CONFIG['start_year']) & (extent_stats['year'] <= CONFIG['end_year'])
    extent_filtered = extent_stats[year_mask]
    volume_filtered = volume_stats[year_mask]
    
    # Set up the plot style
    sns.set_style("whitegrid")
    plt.rcParams['font.size'] = CONFIG['font_size']
    
    # Create subplots
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=CONFIG['figure_size'], sharex=True)
    
    # Plot extent with simplified quartile colors
    extent_colors = CONFIG['quartile_colors']['extent']
    extent_alpha = CONFIG['transparency']['extent']
    
    # Fill outer ranges (min-Q1 and Q3-max) - more transparent
    ax1.fill_between(extent_filtered['year'], extent_filtered['min'], extent_filtered['Q1'], 
                     alpha=extent_alpha['outer_range'], color=extent_colors['outer_range'], 
                     edgecolor='none', label='Range (Min-Max)')
    ax1.fill_between(extent_filtered['year'], extent_filtered['Q3'], extent_filtered['max'], 
                     alpha=extent_alpha['outer_range'], color=extent_colors['outer_range'], 
                     edgecolor='none')
    
    # Fill inner range (Q1-Q3) - less transparent  
    ax1.fill_between(extent_filtered['year'], extent_filtered['Q1'], extent_filtered['Q3'], 
                     alpha=extent_alpha['inner_range'], color=extent_colors['inner_range'], 
                     edgecolor='none', label='Interquartile range')
    
    # Plot median line
    ax1.plot(extent_filtered['year'], extent_filtered['median'], 
             color=extent_colors['median_line'], linewidth=2, label='Median ice extent')
    
    # Add best-fit simulation line for extent if enabled
    if (CONFIG['best_fit_line']['enabled'] and best_fit_data is not None and 
        CONFIG['best_fit_line']['plots'] in ['extent', 'both']):
        best_fit_extent, best_fit_volume, best_fit_time = best_fit_data
        
        # Filter best-fit data to the specified year range
        time_mask = (best_fit_time >= CONFIG['start_year']) & (best_fit_time <= CONFIG['end_year'])
        best_fit_time_filtered = best_fit_time[time_mask]
        best_fit_extent_filtered = best_fit_extent[time_mask]
        
        line_style = CONFIG['best_fit_line']['line_style']
        ax1.plot(best_fit_time_filtered, best_fit_extent_filtered,
                color=line_style['color'], linewidth=line_style['linewidth'],
                linestyle=line_style['linestyle'], alpha=line_style['alpha'],
                zorder=line_style['zorder'], label=CONFIG['best_fit_line']['label'])
    
    ax1.set_ylabel('Extent (km²)')
    # ax1.set_title(f'{CONFIG["location_name"]} - Top {CONFIG["top_N"]} Simulations: Glacier Extent (Quartile Colors)')
    ax1.legend(loc='upper left')
    ax1.grid(True, alpha=0.3)
    
    # Add panel label
    ax1.text(0.98, 0.95, 'a', transform=ax1.transAxes, fontsize=17, fontweight='bold',
             verticalalignment='top', horizontalalignment='right')
    
    # Plot volume with simplified quartile colors
    volume_colors = CONFIG['quartile_colors']['volume']
    volume_alpha = CONFIG['transparency']['volume']
    
    # Fill outer ranges (min-Q1 and Q3-max) - more transparent
    ax2.fill_between(volume_filtered['year'], volume_filtered['min'], volume_filtered['Q1'], 
                     alpha=volume_alpha['outer_range'], color=volume_colors['outer_range'], 
                     edgecolor='none', label='Range (Min-Max)')
    ax2.fill_between(volume_filtered['year'], volume_filtered['Q3'], volume_filtered['max'], 
                     alpha=volume_alpha['outer_range'], color=volume_colors['outer_range'], 
                     edgecolor='none')
    
    # Fill inner range (Q1-Q3) - less transparent
    ax2.fill_between(volume_filtered['year'], volume_filtered['Q1'], volume_filtered['Q3'], 
                     alpha=volume_alpha['inner_range'], color=volume_colors['inner_range'], 
                     edgecolor='none', label='Interquartile range')
    
    # Plot median line
    ax2.plot(volume_filtered['year'], volume_filtered['median'], 
             color=volume_colors['median_line'], linewidth=2, label='Median ice volume')
    
    # Add best-fit simulation line for volume if enabled
    if (CONFIG['best_fit_line']['enabled'] and best_fit_data is not None and 
        CONFIG['best_fit_line']['plots'] in ['volume', 'both']):
        best_fit_extent, best_fit_volume, best_fit_time = best_fit_data
        
        # Filter best-fit data to the specified year range
        time_mask = (best_fit_time >= CONFIG['start_year']) & (best_fit_time <= CONFIG['end_year'])
        best_fit_time_filtered = best_fit_time[time_mask]
        best_fit_volume_filtered = best_fit_volume[time_mask]
        
        line_style = CONFIG['best_fit_line']['line_style']
        ax2.plot(best_fit_time_filtered, best_fit_volume_filtered,
                color=line_style['color'], linewidth=line_style['linewidth'],
                linestyle=line_style['linestyle'], alpha=line_style['alpha'],
                zorder=line_style['zorder'], label=CONFIG['best_fit_line']['label'])
    
    ax2.set_xlabel('Year')
    ax2.set_ylabel('Volume (km³)')
    # ax2.set_title(f'{CONFIG["location_name"]} - Top {CONFIG["top_N"]} Simulations: Glacier Volume (Quartile Colors)')
    ax2.legend(loc='upper left')
    ax2.grid(True, alpha=0.3)
    
    # Add panel label
    ax2.text(0.98, 0.95, 'b', transform=ax2.transAxes, fontsize=17, fontweight='bold',
             verticalalignment='top', horizontalalignment='right')
    
    # Add climate parameter lines if enabled
    if CONFIG['climate_parameters']['enabled'] and climate_data is not None:
        # Debug: print available columns
        print(f"Available climate columns: {list(climate_data.columns)}")
        
        # Filter climate data to the specified year range
        time_column = 'Time' if 'Time' in climate_data.columns else 'time'
        climate_time_mask = (climate_data[time_column] >= CONFIG['start_year']) & (climate_data[time_column] <= CONFIG['end_year'])
        climate_filtered = climate_data[climate_time_mask]
        
        # Create twin axes for climate parameters
        extent_twin_axes = {}
        volume_twin_axes = {}
        
        # Plot each configured climate parameter line
        for param_name, line_config in CONFIG['climate_parameters']['lines_to_show'].items():
            if param_name not in climate_data.columns:
                print(f"Warning: Column '{param_name}' not found in climate data")
                continue
                
            # Get the raw climate parameter values (no scaling)
            climate_values = climate_filtered[param_name]
            
            # Determine which plot(s) to add the line to
            target_axes = []
            if line_config['plot'] == 'extent':
                # Create or get twin axis for extent plot
                if param_name not in extent_twin_axes:
                    extent_twin_axes[param_name] = ax1.twinx()
                target_axes = [(extent_twin_axes[param_name], 'right')]
                
            elif line_config['plot'] == 'volume':
                # Create or get twin axis for volume plot
                if param_name not in volume_twin_axes:
                    volume_twin_axes[param_name] = ax2.twinx()
                target_axes = [(volume_twin_axes[param_name], 'right')]
                
            elif line_config['plot'] == 'both':
                # Create twin axes for both plots
                if param_name not in extent_twin_axes:
                    extent_twin_axes[param_name] = ax1.twinx()
                if param_name not in volume_twin_axes:
                    volume_twin_axes[param_name] = ax2.twinx()
                target_axes = [(extent_twin_axes[param_name], 'right'), (volume_twin_axes[param_name], 'right')]
            
            # Get the display label (use custom label if provided, otherwise use column name)
            display_label = line_config.get('label', param_name)
            
            # Add the line to the specified plot(s)
            for twin_ax, spine_side in target_axes:
                twin_ax.plot(climate_filtered[time_column], climate_values,
                           color=line_config['color'],
                           linewidth=line_config['linewidth'],
                           linestyle=line_config['linestyle'],
                           alpha=line_config['alpha'],
                           label=display_label)
                
                # Set the y-axis label and color for the twin axis
                twin_ax.set_ylabel(display_label, color=line_config['color'])
                twin_ax.tick_params(axis='y', labelcolor=line_config['color'])
                
                # Disable grid on twin axis to avoid overlapping grids
                twin_ax.grid(False)
                
                # Position multiple twin axes if needed
                if len(extent_twin_axes) > 1 and twin_ax in extent_twin_axes.values():
                    twin_ax.spines[spine_side].set_position(('outward', 60 * (list(extent_twin_axes.values()).index(twin_ax))))
                if len(volume_twin_axes) > 1 and twin_ax in volume_twin_axes.values():
                    twin_ax.spines[spine_side].set_position(('outward', 60 * (list(volume_twin_axes.values()).index(twin_ax))))
                    
                print(f"Added {param_name} line to plot with {len(climate_values)} data points")
    
    # Add validation markers if data is provided and within time range
    validation = CONFIG['validation']
    marker_style = validation['marker_style']
    
    # Add vertical dashed line at LGM year
    if CONFIG['start_year'] <= validation['lgm_year'] <= CONFIG['end_year']:
        ax1.axvline(x=validation['lgm_year'], color='black', linestyle='--', alpha=1, linewidth=1)
        ax2.axvline(x=validation['lgm_year'], color='black', linestyle='--', alpha=1, linewidth=1)
    
    # Add LGM area validation marker with annotation
    if (validation['lgm_area'] is not None and 
        CONFIG['start_year'] <= validation['lgm_year'] <= CONFIG['end_year']):
        ax1.scatter(validation['lgm_year'], validation['lgm_area'], 
                   marker=marker_style['marker'], s=marker_style['size'], 
                   c=marker_style['color'], linewidths=marker_style['linewidth'],
                   zorder=10)
        lgm_area_text = f"Validation LGM\n{validation['lgm_area']} $\\mathbf{{km^2}}$"
        lgm_offset = validation['annotation_offsets']['lgm_area']
        ax1.annotate(lgm_area_text, 
                    xy=(validation['lgm_year'], validation['lgm_area']),
                    xytext=(lgm_offset['x'], lgm_offset['y']), textcoords='offset points',
                    fontsize=10, fontweight='bold', ha=lgm_offset['ha'])
    
    # Add PD area validation marker with annotation
    if (validation['pd_area'] is not None and 
        CONFIG['start_year'] <= validation['pd_year'] <= CONFIG['end_year']):
        ax1.scatter(validation['pd_year'], validation['pd_area'], 
                   marker=marker_style['marker'], s=marker_style['size'], 
                   c=marker_style['color'], linewidths=marker_style['linewidth'],
                   zorder=10)
        pd_area_text = f"Validation PD\n{validation['pd_area']} $\\mathbf{{km^2}}$"
        pd_area_offset = validation['annotation_offsets']['pd_area']
        ax1.annotate(pd_area_text, 
                    xy=(validation['pd_year'], validation['pd_area']),
                    xytext=(pd_area_offset['x'], pd_area_offset['y']), textcoords='offset points',
                    fontsize=10, fontweight='bold', ha=pd_area_offset['ha'])
    
    # Add PD volume validation marker with annotation
    if (validation['pd_volume'] is not None and 
        CONFIG['start_year'] <= validation['pd_year'] <= CONFIG['end_year']):
        ax2.scatter(validation['pd_year'], validation['pd_volume'], 
                   marker=marker_style['marker'], s=marker_style['size'], 
                   c=marker_style['color'], linewidths=marker_style['linewidth'],
                   zorder=10)
        pd_volume_text = f"Validation PD\n{validation['pd_volume']} $\\mathbf{{km^3}}$"
        pd_volume_offset = validation['annotation_offsets']['pd_volume']
        ax2.annotate(pd_volume_text, 
                    xy=(validation['pd_year'], validation['pd_volume']),
                    xytext=(pd_volume_offset['x'], pd_volume_offset['y']), textcoords='offset points',
                    fontsize=10, fontweight='bold', ha=pd_volume_offset['ha'])
    
    
    # Set x-axis limits to the configured range with padding
    x_range = CONFIG['end_year'] - CONFIG['start_year']
    x_padding = x_range * 0.02  # 2% padding on each side
    ax2.set_xlim(CONFIG['start_year'] - x_padding, CONFIG['end_year'] + x_padding)
    
    # Add y-axis padding to ensure markers are fully visible
    # Include validation markers in y-axis range calculation
    extent_y_values = [extent_filtered['min'].min(), extent_filtered['max'].max()]
    if (validation['lgm_area'] is not None and 
        CONFIG['start_year'] <= validation['lgm_year'] <= CONFIG['end_year']):
        extent_y_values.append(validation['lgm_area'])
    if (validation['pd_area'] is not None and 
        CONFIG['start_year'] <= validation['pd_year'] <= CONFIG['end_year']):
        extent_y_values.append(validation['pd_area'])
    
    extent_y_min, extent_y_max = min(extent_y_values), max(extent_y_values)
    extent_y_range = extent_y_max - extent_y_min
    extent_y_padding = extent_y_range * 0.1  # 10% padding on each side
    ax1.set_ylim(extent_y_min - extent_y_padding, extent_y_max + extent_y_padding)
    
    volume_y_values = [volume_filtered['min'].min(), volume_filtered['max'].max()]
    if (validation['pd_volume'] is not None and 
        CONFIG['start_year'] <= validation['pd_year'] <= CONFIG['end_year']):
        volume_y_values.append(validation['pd_volume'])
    
    volume_y_min, volume_y_max = min(volume_y_values), max(volume_y_values)
    volume_y_range = volume_y_max - volume_y_min
    volume_y_padding = volume_y_range * 0.1  # 10% padding on each side
    ax2.set_ylim(volume_y_min - volume_y_padding, volume_y_max + volume_y_padding)
    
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
    
    # Load climate time series if enabled
    climate_data = None
    if CONFIG['climate_parameters']['enabled']:
        climate_data = load_climate_time_series(simulation_numbers, csv_files)
    
    # Load best-fit simulation data if enabled
    best_fit_data = None
    if CONFIG['best_fit_line']['enabled']:
        best_fit_sim_number = get_best_fit_simulation_number(CONFIG['validation_data_path'])
        best_fit_extent, best_fit_volume = load_best_fit_simulation_data(best_fit_sim_number, CONFIG['simulation_ensemble_path'])
        if best_fit_extent is not None and best_fit_volume is not None:
            best_fit_data = (best_fit_extent, best_fit_volume, time_values)
    
    # Create plots
    create_ensemble_plots(extent_stats, volume_stats, climate_data, best_fit_data)

if __name__ == "__main__":
    main()
