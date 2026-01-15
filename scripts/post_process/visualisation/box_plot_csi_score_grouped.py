#!/usr/bin/env python3
"""
Script to create grouped box plots of LGM and PD Critical Success Index (CSI) scores from multiple calibration ranking directories.
Shows LGM and PD as subgroups for each mountain range in a single figure.
"""

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import os
from typing import Dict, List, Tuple

CONFIG = {
    'data_paths': {
        '../../validation/northern_andes_santa_marta_calibration_rankings': 'Sierra Nevada de Santa Marta',
        '../../validation/east_and_merida_500m_full_calibration_rankings': 'Eastern Cordillera & Merida',
        '../../validation/northern_andes_wc_cordillera_calibration_rankings/': 'Western & Central Cordilleras',
        '../../validation/northern_andes_ecuadorian_cordilleras_new_validation_method_calibration_rankings': 'Ecuadorian Cordillera',
        '../../validation/semien_mountains_500m_full_calibration_rankings': 'Semien Mountains',
        '../../validation/mount_elgon_500m_full_calibration_rankings': 'Mount Elgon',
        '../../validation/mount_kenya_and_kilimanjaro_500m_newpaf_expanded_calibration_rankings': 'Mount Kenya & Kilimanjaro',
        '../../validation/albertine_rift_ruwenzori_500m_full_calibration_rankings': 'Ruwenzori Mountains',
        '../../validation/caucasus_500m_full_test_expanded_2_calibration_rankings': 'The Greater Caucasus',
        '../../validation/pyrenees_500m_expanded_2_calibration_rankings': 'The Pyrenees',
        '../../validation/alps_500m_full_calibration_rankings': 'European Alps'
    },
    'figure_size': (14, 8),
    'output_filename': 'lgm_pd_csi_scores_grouped_boxplot.png',
    'dpi': 300,
    'colors': {
        'LGM': '#2E86AB',  # Blue
        'PD': '#A23B72'    # Magenta/Purple
    }
}

def load_combined_csi_data(data_paths: Dict[str, str]) -> pd.DataFrame:
    """
    Load both LGM and PD CSI scores from multiple directories and combine into single DataFrame.
    
    Args:
        data_paths: Dictionary mapping directory paths to location names
    
    Returns:
        pandas.DataFrame with CSI scores, location labels, and time period (LGM/PD)
    """
    combined_data = []
    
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
                    location_data = pd.DataFrame({
                        'CSI_Score': df[csi_column],
                        'Location': location_name,
                        'Time_Period': 'PD'
                    })
                    combined_data.append(location_data)
                    print(f"Loaded {len(df)} PD CSI scores from {location_name}")
                
            except Exception as e:
                print(f"Error loading PD data from {pd_csv_path}: {e}")
    
    if not combined_data:
        raise ValueError("No valid data could be loaded from the specified paths")
    
    return pd.concat(combined_data, ignore_index=True)

def create_grouped_box_plot(data: pd.DataFrame, config: Dict) -> None:
    """
    Create and save a grouped box plot for LGM and PD CSI scores by location.
    
    Args:
        data: DataFrame containing CSI scores, location labels, and time periods
        config: Configuration dictionary with plot settings
    """
    fig, ax = plt.subplots(figsize=config['figure_size'])
    
    # Create grouped box plot with custom colors
    sns.boxplot(
        data=data,
        x='Location',
        y='CSI_Score',
        hue='Time_Period',
        palette=config['colors'],
        ax=ax
    )
    
    # Customize plot
    ax.set_title('Critical Success Index (CSI) Scores by Location and Validation Time Step', 
                fontsize=16, fontweight='bold', pad=20)
    ax.set_ylabel('Critical Success Index (%) Score', fontsize=12)
    ax.set_xlabel('Location', fontsize=12)
    ax.tick_params(axis='x', rotation=45, labelsize=10)
    ax.grid(True, alpha=0.3, axis='y')
    
    # Customize legend
    legend = ax.legend(title='Time Period', loc='upper right', fontsize=11)
    legend.get_title().set_fontweight('bold')
    
    # Adjust layout to prevent label cutoff
    plt.tight_layout()
    
    # Save the plot
    plt.savefig(config['output_filename'], dpi=config['dpi'], bbox_inches='tight')
    print(f"Grouped box plot saved as {config['output_filename']}")
    
    # Show the plot
    plt.show()

def main():
    """Main function to execute the grouped box plot creation."""
    print("Loading LGM and PD CSI data from configured directories...")
    
    # Load data from all configured paths
    combined_data = load_combined_csi_data(CONFIG['data_paths'])
    
    print(f"\nLoaded combined data summary:")
    print(f"Total records: {len(combined_data)}")
    print(f"Locations: {sorted(combined_data['Location'].unique().tolist())}")
    print(f"Time periods: {combined_data['Time_Period'].unique().tolist()}")
    print(f"CSI Score range: {combined_data['CSI_Score'].min():.2f} - {combined_data['CSI_Score'].max():.2f}")
    
    # Display summary statistics by location and time period
    print("\nSummary statistics by location and time period:")
    summary_stats = combined_data.groupby(['Location', 'Time_Period'])['CSI_Score'].describe()
    print(summary_stats)
    
    # Create and save the grouped box plot
    print("\nCreating grouped box plot...")
    create_grouped_box_plot(combined_data, CONFIG)

if __name__ == "__main__":
    main()
