#!/usr/bin/env python3
"""
Script to create horizontal grouped box plots of LGM and PD Critical Success Index (CSI) scores from multiple calibration ranking directories.
Shows LGM and PD as subgroups for each mountain range in a single horizontal figure.
"""

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import os
from typing import Dict, List, Tuple

CONFIG = {
    'data_paths': {
        '../../validation/northern_andes_santa_marta_calibration_rankings': 'Sierra Nevada\nde Santa Marta',
        '../../validation/east_and_merida_500m_full_calibration_rankings': 'Eastern Cordillera &\nCordillera de Mérida',
        '../../validation/northern_andes_wc_cordillera_calibration_rankings/': 'Western & Central Cordilleras',
        '../../validation/northern_andes_ecuadorian_cordilleras_new_validation_method_calibration_rankings': 'Ecuadorian Cordilleras',
        '../../validation/semien_mountains_500m_full_calibration_rankings': 'Semien Mountains',
        '../../validation/bale_mountains_500m_full_calibration_rankings': 'Bale Mountains',
        '../../validation/ahmar_mountains_expanded_bounding_500m_full_calibration_rankings': 'Arsi Mountains',
        '../../validation/mount_elgon_500m_full_calibration_rankings': 'Mount Elgon',
        '../../validation/mount_kenya_and_kilimanjaro_500m_newpaf_expanded_calibration_rankings': 'Mount Kenya &\nMount Kilimanjaro',
        '../../validation/albertine_rift_ruwenzori_500m_full_calibration_rankings': 'Ruwenzori Mountain',
        '../../validation/caucasus_500m_full_test_expanded_2_calibration_rankings': 'Greater Caucasus',
        '../../validation/pyrenees_500m_expanded_2_calibration_rankings': 'Pyrenees',
        '../../validation/sierra_nevada_500m_calibration_rankings/': 'Sierra Nevada (USA)',
        '../../validation/alps_500m_full_calibration_rankings': 'European Alps',
        '../../validation/north_central_andes_v2_full_ensemble_calibration_rankings': 'North Central Andes',
        '../../validation/centre_central_andes_v3_full_ensemble_calibration_rankings': 'Centre Central Andes',
        '../../validation/south_central_andes_500m_v3_full_calibration_2_fix_calibration_rankings': 'South Central Andes'
    },
    'figure_size': (8, 10),
    'output_filename': 'lgm_pd_csi_scores_grouped_horizontal_boxplot.png',
    'dpi': 300,
    'location_font_size': 12,  # Font size for location names (y-axis labels)
    'colors': {
        'LGM': '#2E86AB',  # Blue
        'PD': '#A23B72'    # Magenta/Purple
    },
    'filter_pd_perfect_scores': True,
    'filter_pd_zero_scores': True,
    'add_visual_separation': True,
    'show_no_pd_glacier_annotation': True,  # Disable "No PD glacier" annotations
    'label_x_position': 68.0,  # X position for inside labels (adjustable)
    'legend_offset_x': 0.5,  # Manual x offset for legend box (adjustable)
    'legend_offset_y': 0.0,  # Manual y offset for legend box (adjustable)
    'no_pd_glacier_x_position': 0.0,  # X position for "No PD glacier" annotations on left side
    'ruwenzori_label_offset': -10.0,  # Additional left offset for Ruwenzori Mountain label (negative values move left)
    'legend_style': 'top-legend'  # Options: 'internal-legend' or 'top-legend'
}

def load_combined_csi_data(data_paths: Dict[str, str]) -> tuple[pd.DataFrame, set, set]:
    """
    Load both LGM and PD CSI scores from multiple directories and combine into single DataFrame.
    
    Args:
        data_paths: Dictionary mapping directory paths to location names
    
    Returns:
        Tuple of (pandas.DataFrame with CSI scores, set of locations with 100% PD scores, set of locations with 0% PD scores)
    """
    combined_data = []
    locations_with_perfect_pd = set()
    locations_with_zero_pd = set()
    
    for path, location_name in data_paths.items():
        # Find the LGM and PD detail ranking files
        lgm_files = [f for f in os.listdir(path) if f.endswith('_lgm_detail_rankings.csv')]
        pd_files = [f for f in os.listdir(path) if f.endswith('_pd_detail_rankings.csv')]
        
        # Load LGM data
        if not lgm_files:
            print(f"Warning: No *_lgm_detail_rankings.csv file found in {path}")
        else:
            if len(lgm_files) > 1:
                print(f"Warning: Multiple *_lgm_detail_rankings.csv files found in {path}, using {lgm_files[0]}")
            
            lgm_csv_path = os.path.join(path, lgm_files[0])
            
            try:
                df = pd.read_csv(lgm_csv_path)
                
                csi_column = 'LGM Critical Success Index (%) Score'
                if csi_column not in df.columns:
                    print(f"Warning: Column '{csi_column}' not found in {lgm_csv_path}")
                    print(f"Available columns: {list(df.columns)}")
                else:
                    location_data = pd.DataFrame({
                        'CSI_Score': df[csi_column],
                        'Location': location_name,
                        'Time_Period': 'LGM'
                    })
                    combined_data.append(location_data)
                    print(f"Loaded {len(df)} LGM CSI scores from {location_name}")
                
            except Exception as e:
                print(f"Error loading LGM data from {lgm_csv_path}: {e}")
        
        # Load PD data
        if not pd_files:
            print(f"Warning: No *_pd_detail_rankings.csv file found in {path}")
        else:
            if len(pd_files) > 1:
                print(f"Warning: Multiple *_pd_detail_rankings.csv files found in {path}, using {pd_files[0]}")
            
            pd_csv_path = os.path.join(path, pd_files[0])
            
            try:
                df = pd.read_csv(pd_csv_path)
                
                csi_column = 'PD Critical Success Index (%) Score'
                if csi_column not in df.columns:
                    print(f"Warning: Column '{csi_column}' not found in {pd_csv_path}")
                    print(f"Available columns: {list(df.columns)}")
                else:
                    # Filter out perfect scores (100%) for PD data if configured
                    if CONFIG.get('filter_pd_perfect_scores', False):
                        perfect_score_count = len(df[df[csi_column] == 100.0])
                        if perfect_score_count > 0:
                            locations_with_perfect_pd.add(location_name)
                        df = df[df[csi_column] < 100.0]
                        print(f"Filtered out {perfect_score_count} perfect PD scores from {location_name}")
                    
                    # Filter out zero scores (0%) for PD data if configured
                    if CONFIG.get('filter_pd_zero_scores', False):
                        zero_score_count = len(df[df[csi_column] == 0.0])
                        if zero_score_count > 0:
                            locations_with_zero_pd.add(location_name)
                        df = df[df[csi_column] > 0.0]
                        print(f"Filtered out {zero_score_count} zero PD scores from {location_name}")
                    
                    if len(df) > 0:
                        location_data = pd.DataFrame({
                            'CSI_Score': df[csi_column],
                            'Location': location_name,
                            'Time_Period': 'PD'
                        })
                        combined_data.append(location_data)
                        print(f"Loaded {len(df)} PD CSI scores from {location_name}")
                    else:
                        print(f"No PD scores remaining after filtering from {location_name}")
                
            except Exception as e:
                print(f"Error loading PD data from {pd_csv_path}: {e}")
    
    if not combined_data:
        raise ValueError("No valid data could be loaded from the specified paths")
    
    return pd.concat(combined_data, ignore_index=True), locations_with_perfect_pd, locations_with_zero_pd

def check_overlap(lgm_range: tuple, pd_range: tuple, margin: float = 1.0) -> bool:
    """
    Check if LGM and PD score ranges overlap with a margin.
    
    Args:
        lgm_range: (min, max) tuple for LGM scores
        pd_range: (min, max) tuple for PD scores  
        margin: Safety margin to prevent visual overlap
    
    Returns:
        True if ranges overlap, False otherwise
    """
    return not (lgm_range[1] + margin < pd_range[0] or pd_range[1] + margin < lgm_range[0])

def create_horizontal_grouped_box_plot(data: pd.DataFrame, config: Dict, locations_with_perfect_pd: set = None, locations_with_zero_pd: set = None) -> None:
    """
    Create and save a horizontal grouped box plot with adaptive positioning.
    LGM and PD are shown in same row when ranges don't overlap, split when they do.
    
    Args:
        data: DataFrame containing CSI scores, location labels, and time periods
        config: Configuration dictionary with plot settings
    """
    fig, ax = plt.subplots(figsize=config['figure_size'])
    
    # Get unique locations and sort by median LGM score (descending)
    unique_locations = data['Location'].unique()
    lgm_medians = {}
    
    for location in unique_locations:
        lgm_data = data[(data['Location'] == location) & (data['Time_Period'] == 'LGM')]['CSI_Score']
        if len(lgm_data) > 0:
            lgm_medians[location] = lgm_data.median()
        else:
            # If no LGM data, assign a very low value to sort to bottom
            lgm_medians[location] = -1
    
    # Sort locations by median LGM score (descending - highest scores first)
    locations = sorted(unique_locations, key=lambda x: lgm_medians[x], reverse=True)
    
    # Calculate ranges for each location to determine positioning
    positioning_data = []
    
    for i, location in enumerate(locations):
        location_data = data[data['Location'] == location]
        lgm_data = location_data[location_data['Time_Period'] == 'LGM']['CSI_Score']
        pd_data = location_data[location_data['Time_Period'] == 'PD']['CSI_Score']
        
        # Use uniform spacing: each location gets exactly 1 unit of height
        y_position = i
        
        # Always reserve the same amount of vertical space for each location
        base_y = y_position
        
        if len(lgm_data) > 0 and len(pd_data) > 0:
            lgm_range = (lgm_data.min(), lgm_data.max())
            pd_range = (pd_data.min(), pd_data.max())
            
            # Check if ranges overlap
            if check_overlap(lgm_range, pd_range):
                # Overlapping: use fixed sub-row positions within the allocated space
                positioning_data.append({
                    'location': location,
                    'time_period': 'LGM',
                    'y_pos': base_y - 0.2,  # Fixed offset from center
                    'overlapping': True,
                    'box_width': 0.35
                })
                positioning_data.append({
                    'location': location,
                    'time_period': 'PD', 
                    'y_pos': base_y + 0.2,  # Fixed offset from center
                    'overlapping': True,
                    'box_width': 0.35
                })
            else:
                # Non-overlapping: both boxes at the exact center position
                positioning_data.append({
                    'location': location,
                    'time_period': 'LGM',
                    'y_pos': base_y,  # Exact center
                    'overlapping': False,
                    'box_width': 0.35  # Same width as overlapping to maintain consistency
                })
                positioning_data.append({
                    'location': location,
                    'time_period': 'PD',
                    'y_pos': base_y,  # Exact center (same position)
                    'overlapping': False,
                    'box_width': 0.35  # Same width as overlapping
                })
        else:
            # Only one time period available - always center it
            for period in ['LGM', 'PD']:
                period_data = location_data[location_data['Time_Period'] == period]['CSI_Score']
                if len(period_data) > 0:
                    positioning_data.append({
                        'location': location,
                        'time_period': period,
                        'y_pos': base_y,  # Exact center
                        'overlapping': False,
                        'box_width': 0.35  # Consistent width
                    })
    
    # Create modified data with custom y positions
    plot_data = []
    y_labels = []
    y_positions = []
    
    for pos_info in positioning_data:
        location = pos_info['location']
        period = pos_info['time_period']
        y_pos = pos_info['y_pos']
        
        # Get the actual score data
        mask = (data['Location'] == location) & (data['Time_Period'] == period)
        scores = data[mask]['CSI_Score'].values
        
        for score in scores:
            plot_data.append({
                'CSI_Score': score,
                'Location': location,
                'Time_Period': period,
                'Y_Position': y_pos
            })
    
    plot_df = pd.DataFrame(plot_data)
    
    # Create the plot manually with custom positioning
    for location in locations:
        location_positions = [p for p in positioning_data if p['location'] == location]
        
        for pos_info in location_positions:
            period = pos_info['time_period']
            y_pos = pos_info['y_pos']
            
            # Get scores for this location and period
            mask = (plot_df['Location'] == location) & (plot_df['Time_Period'] == period)
            scores = plot_df[mask]['CSI_Score'].values
            
            if len(scores) > 0:
                # Get box width from positioning data
                box_width = pos_info.get('box_width', 0.35)
                
                # Create box plot data with variable width based on overlap
                bp = ax.boxplot(scores, positions=[y_pos], vert=False, 
                              patch_artist=True, widths=box_width,
                              boxprops=dict(facecolor=config['colors'][period], alpha=0.7),
                              medianprops=dict(color='black', linewidth=1.5),
                              flierprops=dict(marker='o', markerfacecolor=config['colors'][period], 
                                            markersize=4, alpha=0.6))
    
    # Set up y-axis labels with uniform spacing
    label_positions = list(range(len(locations)))  # Simple: 0, 1, 2, 3, ...
    
    # Add background stripes with exactly uniform height
    for i in range(len(locations)):
        if i % 2 == 0:  # Even rows get light gray background
            # Each location gets exactly 1 unit of space: from i-0.5 to i+0.5
            ax.axhspan(i - 0.5, i + 0.5, alpha=0.1, color='gray', zorder=0)
    
    # Hide default y-axis labels and ticks
    ax.set_yticks([])
    ax.set_yticklabels([])
    
    # Add custom labels inside the plot area - right-aligned to end at right side
    x_max = ax.get_xlim()[1]
    x_label_pos = x_max * 0.98  # Position at 98% of the x-axis range
    for i, location in enumerate(locations):
        # Apply special offset for Ruwenzori Mountain if configured
        current_x_pos = x_label_pos
        if 'Ruwenzori' in location:
            current_x_pos += config.get('ruwenzori_label_offset', 0.0)
        
        ax.text(current_x_pos, i, location, 
               horizontalalignment='right', verticalalignment='center',
               fontsize=config['location_font_size'], 
               bbox=dict(boxstyle='round,pad=0.3', facecolor='white', alpha=0.8),
               zorder=10)
    
    
    # Customize plot
    # ax.set_title('Critical Success Index (CSI) Scores by Location and Time Period', fontsize=16, fontweight='bold', pad=20)
    ax.set_xlabel('Critical Success Index (%) Score', fontsize=12)
    # ax.set_ylabel('Location', fontsize=12)
    ax.tick_params(axis='y', labelsize=config['location_font_size'])
    ax.grid(True, alpha=0.2, axis='x', zorder=0)
    
    # Set y-axis limits with uniform spacing
    n_locations = len(locations)
    if n_locations > 0:
        ax.set_ylim(-0.5, n_locations - 0.5)
    
    # Add PD (100%) annotations for locations with perfect scores (if enabled)
    if config.get('show_no_pd_glacier_annotation', True) and locations_with_perfect_pd:
        no_pd_x_pos = config.get('no_pd_glacier_x_position', 2.0)  # Position on left side
        for location in locations_with_perfect_pd:
            if location in locations:
                location_idx = locations.index(location)
                y_pos = label_positions[location_idx]
                
                # Add annotation to the left side of the plot
                ax.text(no_pd_x_pos, y_pos, 'No PD glacier', 
                       horizontalalignment='left', verticalalignment='center',
                       fontsize=9, color=config['colors']['PD'], 
                       fontweight='bold', alpha=0.8,
                       bbox=dict(boxstyle='round,pad=0.2', facecolor='white', alpha=0.8))
    
    # Add PD (0%) annotations for locations with zero scores
    if locations_with_zero_pd:
        for location in locations_with_zero_pd:
            if location in locations:
                location_idx = locations.index(location)
                y_pos = label_positions[location_idx]
                
                # Position at 0% with slight padding to the left
                ax.text(0, y_pos, 'PD (0%)', 
                       horizontalalignment='left', verticalalignment='center',
                       fontsize=9, color=config['colors']['PD'], 
                       fontweight='bold', alpha=0.8,
                       bbox=dict(boxstyle='round,pad=0.2', facecolor='white', alpha=0.8))
    
    # Reduce vertical spacing - no longer need left margin for y-labels
    plt.subplots_adjust(left=0.05)
    
    # Create custom legend based on style configuration
    from matplotlib.patches import Patch
    legend_elements = [Patch(facecolor=config['colors']['LGM'], alpha=0.7, label='LGM'),
                      Patch(facecolor=config['colors']['PD'], alpha=0.7, label='PD')]
    
    legend_style = config.get('legend_style', 'internal-legend')
    
    if legend_style == 'top-legend':
        # Horizontal legend above the plot, left-aligned
        legend = ax.legend(handles=legend_elements, title='Time Period:', 
                          bbox_to_anchor=(0.0, 1.02), loc='lower left', 
                          ncol=2, fontsize=11, frameon=True, fancybox=True, shadow=True)
        legend.get_title().set_fontweight('bold')
        legend.get_frame().set_facecolor('white')
        legend.get_frame().set_alpha(0.9)
    else:
        # Internal legend with manual offset capability (default behavior)
        legend_x_offset = config.get('legend_offset_x', 0.0)
        legend_y_offset = config.get('legend_offset_y', 0.0)
        
        legend = ax.legend(handles=legend_elements, title='Time Period', 
                          bbox_to_anchor=(legend_x_offset, 1.0 + legend_y_offset), 
                          loc='upper left', fontsize=11, frameon=True, fancybox=True, shadow=True)
        legend.get_title().set_fontweight('bold')
        legend.get_frame().set_facecolor('white')
        legend.get_frame().set_alpha(0.9)
    
    
    # Adjust layout to prevent label cutoff
    plt.tight_layout()
    
    # Save the plot
    plt.savefig(config['output_filename'], dpi=config['dpi'], bbox_inches='tight')
    print(f"Horizontal grouped box plot saved as {config['output_filename']}")
    
    # Show the plot
    plt.show()

def main():
    """Main function to execute the horizontal grouped box plot creation."""
    print("Loading LGM and PD CSI data from configured directories...")
    
    # Load data from all configured paths
    combined_data, locations_with_perfect_pd, locations_with_zero_pd = load_combined_csi_data(CONFIG['data_paths'])
    
    print(f"\nLoaded combined data summary:")
    print(f"Total records: {len(combined_data)}")
    print(f"Locations: {sorted(combined_data['Location'].unique().tolist())}")
    print(f"Time periods: {combined_data['Time_Period'].unique().tolist()}")
    print(f"CSI Score range: {combined_data['CSI_Score'].min():.2f} - {combined_data['CSI_Score'].max():.2f}")
    
    # Display summary statistics by location and time period
    print("\nSummary statistics by location and time period:")
    summary_stats = combined_data.groupby(['Location', 'Time_Period'])['CSI_Score'].describe()
    print(summary_stats)
    
    # Create and save the horizontal grouped box plot
    print("\nCreating horizontal grouped box plot...")
    create_horizontal_grouped_box_plot(combined_data, CONFIG, locations_with_perfect_pd, locations_with_zero_pd)

if __name__ == "__main__":
    main()
