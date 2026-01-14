#!/usr/bin/env python3
"""
Script to create box plots of LGM and PD Critical Success Index (CSI) scores from multiple calibration ranking directories.
"""

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import os
from typing import Dict, List, Tuple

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
    'output_filename': 'lgm_pd_csi_scores_boxplot.png',
    'dpi': 300
}

def load_csi_data(data_paths: Dict[str, str]) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Load both LGM and PD CSI scores from multiple directories.
    
    Args:
        data_paths: Dictionary mapping directory paths to location names
    
    Returns:
        Tuple of pandas.DataFrames: (LGM data, PD data) with CSI scores and location labels
    """
    lgm_data = []
    pd_data = []
    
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
                        'Location': location_name
                    })
                    lgm_data.append(location_data)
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
                        'Location': location_name
                    })
                    pd_data.append(location_data)
                    print(f"Loaded {len(df)} PD CSI scores from {location_name}")
                
            except Exception as e:
                print(f"Error loading PD data from {pd_csv_path}: {e}")
    
    if not lgm_data:
        raise ValueError("No valid LGM data could be loaded from the specified paths")
    if not pd_data:
        raise ValueError("No valid PD data could be loaded from the specified paths")
    
    return pd.concat(lgm_data, ignore_index=True), pd.concat(pd_data, ignore_index=True)

def create_dual_box_plot(lgm_data: pd.DataFrame, pd_data: pd.DataFrame, config: Dict) -> None:
    """
    Create and save two side-by-side box plots for LGM and PD CSI scores.
    
    Args:
        lgm_data: DataFrame containing LGM CSI scores and location labels
        pd_data: DataFrame containing PD CSI scores and location labels  
        config: Configuration dictionary with plot settings
    """
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=config['figure_size'])
    
    # Create LGM box plot (left panel)
    sns.boxplot(
        data=lgm_data,
        x='Location',
        y='CSI_Score',
        palette='Set2',
        ax=ax1
    )
    
    # Customize LGM plot
    ax1.set_title('LGM Critical Success Index (CSI) Scores by Location', fontsize=14, fontweight='bold')
    ax1.set_ylabel('LGM Critical Success Index (%) Score', fontsize=12)
    ax1.set_xlabel('Location', fontsize=12)
    ax1.tick_params(axis='x', rotation=45, labelsize=10)
    ax1.grid(True, alpha=0.3, axis='y')
    
    # Create PD box plot (right panel)
    sns.boxplot(
        data=pd_data,
        x='Location',
        y='CSI_Score',
        palette='Set2',
        ax=ax2
    )
    
    # Customize PD plot
    ax2.set_title('PD Critical Success Index (CSI) Scores by Location', fontsize=14, fontweight='bold')
    ax2.set_ylabel('PD Critical Success Index (%) Score', fontsize=12)
    ax2.set_xlabel('Location', fontsize=12)
    ax2.tick_params(axis='x', rotation=45, labelsize=10)
    ax2.grid(True, alpha=0.3, axis='y')
    
    # Adjust layout to prevent label cutoff
    plt.tight_layout()
    
    # Save the plot
    plt.savefig(config['output_filename'], dpi=config['dpi'], bbox_inches='tight')
    print(f"Dual box plot saved as {config['output_filename']}")
    
    # Show the plot
    plt.show()

def main():
    """Main function to execute the dual box plot creation."""
    print("Loading LGM and PD CSI data from configured directories...")
    
    # Load data from all configured paths
    lgm_data, pd_data = load_csi_data(CONFIG['data_paths'])
    
    print(f"\nLoaded LGM data summary:")
    print(f"Total records: {len(lgm_data)}")
    print(f"Locations: {lgm_data['Location'].unique().tolist()}")
    print(f"CSI Score range: {lgm_data['CSI_Score'].min():.2f} - {lgm_data['CSI_Score'].max():.2f}")
    
    print(f"\nLoaded PD data summary:")
    print(f"Total records: {len(pd_data)}")
    print(f"Locations: {pd_data['Location'].unique().tolist()}")
    print(f"CSI Score range: {pd_data['CSI_Score'].min():.2f} - {pd_data['CSI_Score'].max():.2f}")
    
    # Display summary statistics
    print("\nLGM summary statistics by location:")
    lgm_summary_stats = lgm_data.groupby('Location')['CSI_Score'].describe()
    print(lgm_summary_stats)
    
    print("\nPD summary statistics by location:")
    pd_summary_stats = pd_data.groupby('Location')['CSI_Score'].describe()
    print(pd_summary_stats)
    
    # Create and save the dual box plot
    print("\nCreating dual box plot...")
    create_dual_box_plot(lgm_data, pd_data, CONFIG)

if __name__ == "__main__":
    main()
