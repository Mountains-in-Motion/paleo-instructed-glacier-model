#!/usr/bin/env python3
"""
Script to create box plots of LGM Critical Success Index (CSI) scores from multiple calibration ranking directories.
"""

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import os
from typing import Dict, List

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
    'plot_title': 'LGM Critical Success Index (CSI) Scores by Location',
    'y_label': 'LGM Critical Success Index (%) Score',
    'figure_size': (8, 8),
    'output_filename': 'lgm_csi_scores_boxplot.png',
    'dpi': 300
}

def load_csi_data(data_paths: Dict[str, str]) -> pd.DataFrame:
    """
    Load CSI scores from multiple directories containing *_lgm_detail_rankings.csv files.
    
    Args:
        data_paths: Dictionary mapping directory paths to location names
    
    Returns:
        pandas.DataFrame: Combined data with CSI scores and location labels
    """
    all_data = []
    
    for path, location_name in data_paths.items():
        # Find the *_lgm_detail_rankings.csv file in the directory
        csv_files = [f for f in os.listdir(path) if f.endswith('_lgm_detail_rankings.csv')]
        
        if not csv_files:
            print(f"Warning: No *_lgm_detail_rankings.csv file found in {path}")
            continue
        
        if len(csv_files) > 1:
            print(f"Warning: Multiple *_lgm_detail_rankings.csv files found in {path}, using {csv_files[0]}")
        
        csv_path = os.path.join(path, csv_files[0])
        
        try:
            df = pd.read_csv(csv_path)
            
            # Check if the CSI score column exists
            csi_column = 'LGM Critical Success Index (%) Score'
            if csi_column not in df.columns:
                print(f"Warning: Column '{csi_column}' not found in {csv_path}")
                print(f"Available columns: {list(df.columns)}")
                continue
            
            # Extract CSI scores and add location label
            location_data = pd.DataFrame({
                'CSI_Score': df[csi_column],
                'Location': location_name
            })
            
            all_data.append(location_data)
            print(f"Loaded {len(df)} CSI scores from {location_name}")
            
        except Exception as e:
            print(f"Error loading data from {csv_path}: {e}")
            continue
    
    if not all_data:
        raise ValueError("No valid data could be loaded from the specified paths")
    
    return pd.concat(all_data, ignore_index=True)

def create_box_plot(data: pd.DataFrame, config: Dict) -> None:
    """
    Create and save the box plot.
    
    Args:
        data: DataFrame containing CSI scores and location labels
        config: Configuration dictionary with plot settings
    """
    plt.figure(figsize=config['figure_size'])
    
    # Create box plot
    box_plot = sns.boxplot(
        data=data,
        x='Location',
        y='CSI_Score',
        palette='Set2'
    )
    
    # Customize the plot
    plt.title(config['plot_title'], fontsize=16, fontweight='bold')
    plt.ylabel(config['y_label'], fontsize=12)
    plt.xlabel('Location', fontsize=12)
    
    # Rotate x-axis labels for better readability
    plt.xticks(rotation=45, ha='right')
    
    # Add grid for better readability
    plt.grid(True, alpha=0.3, axis='y')
    
    # Adjust layout to prevent label cutoff
    plt.tight_layout()
    
    # Save the plot
    plt.savefig(config['output_filename'], dpi=config['dpi'], bbox_inches='tight')
    print(f"Box plot saved as {config['output_filename']}")
    
    # Show the plot
    plt.show()

def main():
    """Main function to execute the box plot creation."""
    print("Loading CSI data from configured directories...")
    
    # Load data from all configured paths
    data = load_csi_data(CONFIG['data_paths'])
    
    print(f"\nLoaded data summary:")
    print(f"Total records: {len(data)}")
    print(f"Locations: {data['Location'].unique().tolist()}")
    print(f"CSI Score range: {data['CSI_Score'].min():.2f} - {data['CSI_Score'].max():.2f}")
    
    # Display summary statistics
    print("\nSummary statistics by location:")
    summary_stats = data.groupby('Location')['CSI_Score'].describe()
    print(summary_stats)
    
    # Create and save the box plot
    print("\nCreating box plot...")
    create_box_plot(data, CONFIG)

if __name__ == "__main__":
    main()
