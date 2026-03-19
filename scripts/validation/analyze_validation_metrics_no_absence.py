#!/usr/bin/env python3
"""
Script to analyze validation CSV files and calculate percentage metrics.
Processes all *_complete_validation.csv files in subdirectories and generates
a markdown table with calculated percentages.

This version excludes Correct Absence from the total area calculation.
"""

import pandas as pd
import os
import glob
from pathlib import Path

def calculate_percentages(row):
    """Calculate percentage metrics from km² columns for both LGM and Present Day, excluding correct absence from total."""
    # LGM columns
    lgm_overest_km2 = row['LGM Overestimation (km^2)']
    lgm_underest_km2 = row['LGM Underestimation (km^2)']
    lgm_correct_pres_km2 = row['LGM Correct Presence (km^2)']
    lgm_correct_abs_km2 = row['LGM Correct Absence (km^2)']
    
    # Present Day columns
    pd_overest_km2 = row['Present Day Overestimation (km^2)']
    pd_underest_km2 = row['Present Day Underestimation (km^2)']
    pd_correct_pres_km2 = row['Present Day Correct Presence (km^2)']
    pd_correct_abs_km2 = row['Present Day Correct Absence (km^2)']
    
    # Calculate total areas excluding correct absence
    lgm_total_km2 = lgm_overest_km2 + lgm_underest_km2 + lgm_correct_pres_km2
    pd_total_km2 = pd_overest_km2 + pd_underest_km2 + pd_correct_pres_km2
    
    # Calculate LGM percentages
    lgm_overest_pct = (lgm_overest_km2 / lgm_total_km2) * 100 if lgm_total_km2 > 0 else 0
    lgm_underest_pct = (lgm_underest_km2 / lgm_total_km2) * 100 if lgm_total_km2 > 0 else 0
    lgm_correct_pres_pct = (lgm_correct_pres_km2 / lgm_total_km2) * 100 if lgm_total_km2 > 0 else 0
    lgm_correct_abs_pct = (lgm_correct_abs_km2 / lgm_total_km2) * 100 if lgm_total_km2 > 0 else 0
    
    # Calculate Present Day percentages
    pd_overest_pct = (pd_overest_km2 / pd_total_km2) * 100 if pd_total_km2 > 0 else 0
    pd_underest_pct = (pd_underest_km2 / pd_total_km2) * 100 if pd_total_km2 > 0 else 0
    pd_correct_pres_pct = (pd_correct_pres_km2 / pd_total_km2) * 100 if pd_total_km2 > 0 else 0
    pd_correct_abs_pct = (pd_correct_abs_km2 / pd_total_km2) * 100 if pd_total_km2 > 0 else 0
    
    return {
        'lgm_overestimation_pct': lgm_overest_pct,
        'lgm_underestimation_pct': lgm_underest_pct,
        'lgm_correct_presence_pct': lgm_correct_pres_pct,
        'lgm_correct_absence_pct': lgm_correct_abs_pct,
        'pd_overestimation_pct': pd_overest_pct,
        'pd_underestimation_pct': pd_underest_pct,
        'pd_correct_presence_pct': pd_correct_pres_pct,
        'pd_correct_absence_pct': pd_correct_abs_pct
    }

def process_validation_file(file_path):
    """Process a single validation CSV file and return metrics for the top entry."""
    try:
        df = pd.read_csv(file_path)
        
        # Get the first row (top entry)
        top_row = df.iloc[0]
        
        # Calculate percentages
        percentages = calculate_percentages(top_row)
        
        # Extract location name from file path
        location_name = Path(file_path).parent.name
        
        return {
            'location': location_name,
            'simulation': top_row['Simulation'],
            **percentages
        }
    except Exception as e:
        print(f"Error processing {file_path}: {e}")
        return None

def main():
    """Main function to process all validation files and generate markdown table."""
    # Find all validation CSV files
    validation_files = glob.glob("./**/*_complete_validation.csv", recursive=True)
    
    if not validation_files:
        print("No validation CSV files found!")
        return
    
    results = []
    
    # Process each file
    for file_path in validation_files:
        result = process_validation_file(file_path)
        if result:
            results.append(result)
    
    if not results:
        print("No valid results to display!")
        return
    
    # Generate markdown table
    print("# Validation Metrics Analysis (Excluding Correct Absence from Total)\n")
    print("Analysis of top-performing simulation from each location's validation results.\n")
    print("**Note**: Percentages calculated excluding Correct Absence from total area.\n")
    
    # Table header
    print("| Location | Simulation | LGM Overestimation (%) | LGM Underestimation (%) | LGM Correct Presence (%) | LGM Correct Absence (%) | PD Overestimation (%) | PD Underestimation (%) | PD Correct Presence (%) | PD Correct Absence (%) |")
    print("|----------|------------|----------------------|------------------------|--------------------------|-------------------------|----------------------|------------------------|-------------------------|-------------------------|")
    
    # Table rows
    for result in sorted(results, key=lambda x: x['location']):
        print(f"| {result['location']} | {result['simulation']} | "
              f"{result['lgm_overestimation_pct']:.2f} | {result['lgm_underestimation_pct']:.2f} | "
              f"{result['lgm_correct_presence_pct']:.2f} | {result['lgm_correct_absence_pct']:.2f} | "
              f"{result['pd_overestimation_pct']:.2f} | {result['pd_underestimation_pct']:.2f} | "
              f"{result['pd_correct_presence_pct']:.2f} | {result['pd_correct_absence_pct']:.2f} |")
    
    print(f"\n*Analysis completed for {len(results)} locations.*")
    print("*Percentages based on total area = Overestimation + Underestimation + Correct Presence (excluding Correct Absence)*")

if __name__ == "__main__":
    main()