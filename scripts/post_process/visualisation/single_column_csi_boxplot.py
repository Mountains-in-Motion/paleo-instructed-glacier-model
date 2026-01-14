#!/usr/bin/env python3
"""
Script to create a single column box plot of LGM and PD Critical Success Index (CSI) scores 
with regions as columns and hue differentiation between LGM (darker) and PD (lighter).
For regions with overlapping data, uses grouped box plots side-by-side.
"""

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np
import os
from typing import Dict, List, Set

CONFIG = {
    'data_paths': {
        '../../validation/northern_andes_santa_marta_calibration_rankings': 'Santa Marta',
        '../../validation/east_and_merida_500m_full_calibration_rankings': 'Eastern Cordillera & Merida',
        '../../validation/northern_andes_wc_cordillera_calibration_rankings/': 'Western & Central Cordilleras',
        '../../validation/northern_andes_ecuadorian_cordilleras_new_validation_method_calibration_rankings': 'Ecuadorian Cordillera',
        '../../validation/semien_mountains_500m_full_calibration_rankings': 'Semien Mountains',
        '../../validation/mount_elgon_500m_full_calibration_rankings': 'Mount Elgon',
        '../../validation/mount_kenya_and_kilimanjaro_500m_newpaf_expanded_calibration_rankings': 'Mt. Kenya & Kilimanjaro',
        '../../validation/albertine_rift_ruwenzori_500m_full_calibration_rankings': 'Albertine Rift Ruwenzori',
        '../../validation/caucasus_500m_full_test_expanded_2_calibration_rankings': 'Caucasus',
        '../../validation/pyrenees_500m_expanded_2_calibration_rankings': 'Pyrenees',
        '../../validation/alps_500m_full_calibration_rankings': 'Alps'
    },
    'figure_size': (16, 8),
    'output_filename': 'single_column_csi_boxplot.png',
    'dpi': 300,
    'lgm_color': '#1f4e79',  # Dark blue for LGM
    'pd_color': '#7fb3d3'   # Light blue for PD
}

def load_combined_csi_data(data_paths: Dict[str, str]) -> pd.DataFrame:
    """
    Load and combine LGM and PD CSI scores from multiple directories into a single DataFrame.
    
    Args:
        data_paths: Dictionary mapping directory paths to location names
    
    Returns:
        pandas.DataFrame with CSI scores, location labels, and period labels
    """
    combined_data = []
    
    for path, location_name in data_paths.items():
        lgm_files = [f for f in os.listdir(path) if f.endswith('_lgm_detail_rankings.csv')]
        pd_files = [f for f in os.listdir(path) if f.endswith('_pd_detail_rankings.csv')]
        
        # Load LGM data
        if lgm_files:
            if len(lgm_files) > 1:
                print(f"Warning: Multiple LGM files found in {path}, using {lgm_files[0]}")
            
            lgm_csv_path = os.path.join(path, lgm_files[0])
            try:
                df = pd.read_csv(lgm_csv_path)
                csi_column = 'LGM Critical Success Index (%) Score'
                
                if csi_column in df.columns:
                    lgm_data = pd.DataFrame({
                        'CSI_Score': df[csi_column],
                        'Location': location_name,
                        'Period': 'LGM'
                    })
                    combined_data.append(lgm_data)
                    print(f"Loaded {len(df)} LGM CSI scores from {location_name}")
                else:
                    print(f"Warning: Column '{csi_column}' not found in {lgm_csv_path}")
                
            except Exception as e:
                print(f"Error loading LGM data from {lgm_csv_path}: {e}")
        else:
            print(f"Warning: No LGM file found in {path}")
        
        # Load PD data  
        if pd_files:
            if len(pd_files) > 1:
                print(f"Warning: Multiple PD files found in {path}, using {pd_files[0]}")
            
            pd_csv_path = os.path.join(path, pd_files[0])
            try:
                df = pd.read_csv(pd_csv_path)
                csi_column = 'PD Critical Success Index (%) Score'
                
                if csi_column in df.columns:
                    pd_data = pd.DataFrame({
                        'CSI_Score': df[csi_column],
                        'Location': location_name,
                        'Period': 'PD'
                    })
                    combined_data.append(pd_data)
                    print(f"Loaded {len(df)} PD CSI scores from {location_name}")
                else:
                    print(f"Warning: Column '{csi_column}' not found in {pd_csv_path}")
                
            except Exception as e:
                print(f"Error loading PD data from {pd_csv_path}: {e}")
        else:
            print(f"Warning: No PD file found in {path}")
    
    if not combined_data:
        raise ValueError("No valid data could be loaded from the specified paths")
    
    return pd.concat(combined_data, ignore_index=True)

def check_overlapping_regions(data: pd.DataFrame) -> List[str]:
    """
    Identify regions that have both LGM and PD data (overlapping regions).
    
    Args:
        data: DataFrame with combined CSI data
    
    Returns:
        List of location names that have overlapping data
    """
    location_periods = data.groupby('Location')['Period'].nunique()
    overlapping_regions = location_periods[location_periods > 1].index.tolist()
    
    print(f"\nRegions with overlapping data (both LGM and PD): {overlapping_regions}")
    return overlapping_regions

def create_single_column_box_plot(data: pd.DataFrame, overlapping_regions: List[str], config: Dict) -> None:
    """
    Create and save a single column box plot with regions as columns and period-based hue.
    
    Args:
        data: DataFrame containing combined CSI data
        overlapping_regions: List of regions with both LGM and PD data
        config: Configuration dictionary with plot settings
    """
    fig, ax = plt.subplots(figsize=config['figure_size'])
    
    # Custom color palette for LGM (darker) and PD (lighter)
    colors = {'LGM': config['lgm_color'], 'PD': config['pd_color']}
    
    # Get all unique locations for proper ordering
    all_locations = sorted(data['Location'].unique())
    
    # Use seaborn with dodge parameter to handle grouping automatically
    sns.boxplot(
        data=data,
        x='Location',
        y='CSI_Score',
        hue='Period',
        palette=colors,
        ax=ax,
        order=all_locations,
        dodge=True  # This creates grouped boxes for overlapping regions
    )
    
    # Customize the plot
    ax.set_title('Critical Success Index (CSI) Scores by Region', fontsize=16, fontweight='bold', pad=20)
    ax.set_ylabel('Critical Success Index (%) Score', fontsize=12)
    ax.set_xlabel('Region', fontsize=12)
    ax.tick_params(axis='x', rotation=45, labelsize=10)
    ax.grid(True, alpha=0.3, axis='y')
    
    # Customize legend
    handles, labels = ax.get_legend_handles_labels()
    ax.legend(handles, labels, title='Period', title_fontsize=12, fontsize=11, loc='upper right')
    
    # Adjust layout
    plt.tight_layout()
    
    # Save the plot
    plt.savefig(config['output_filename'], dpi=config['dpi'], bbox_inches='tight')
    print(f"Single column box plot saved as {config['output_filename']}")
    
    # Show the plot
    plt.show()

def print_data_summary(data: pd.DataFrame, overlapping_regions: List[str]) -> None:
    """
    Print summary statistics and information about the data.
    
    Args:
        data: DataFrame with combined CSI data
        overlapping_regions: List of regions with overlapping data
    """
    print(f"\nData summary:")
    print(f"Total records: {len(data)}")
    print(f"Unique locations: {len(data['Location'].unique())}")
    print(f"Periods: {data['Period'].unique().tolist()}")
    print(f"CSI Score range: {data['CSI_Score'].min():.2f} - {data['CSI_Score'].max():.2f}")
    
    print(f"\nRegions with overlapping data (both LGM and PD): {len(overlapping_regions)}")
    for region in overlapping_regions:
        lgm_count = len(data[(data['Location'] == region) & (data['Period'] == 'LGM')])
        pd_count = len(data[(data['Location'] == region) & (data['Period'] == 'PD')])
        print(f"  - {region}: LGM={lgm_count}, PD={pd_count}")
    
    non_overlapping = data[~data['Location'].isin(overlapping_regions)]['Location'].unique()
    print(f"\nRegions with single period data: {len(non_overlapping)}")
    for region in non_overlapping:
        period = data[data['Location'] == region]['Period'].iloc[0]
        count = len(data[data['Location'] == region])
        print(f"  - {region}: {period}={count}")
    
    print("\nSummary statistics by location and period:")
    summary_stats = data.groupby(['Location', 'Period'])['CSI_Score'].describe()
    print(summary_stats)

def main():
    """Main function to execute the single column box plot creation."""
    print("Loading combined LGM and PD CSI data from configured directories...")
    
    # Load and combine data from all configured paths
    combined_data = load_combined_csi_data(CONFIG['data_paths'])
    
    # Check for overlapping regions
    overlapping_regions = check_overlapping_regions(combined_data)
    
    # Print data summary
    print_data_summary(combined_data, overlapping_regions)
    
    # Create and save the single column box plot
    print("\nCreating single column box plot...")
    create_single_column_box_plot(combined_data, overlapping_regions, CONFIG)

if __name__ == "__main__":
    main()