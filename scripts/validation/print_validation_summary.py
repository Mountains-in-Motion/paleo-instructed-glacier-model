#!/usr/bin/env python3
"""
Script to extract CSI scores and confusion matrix metrics from calibration ranking CSV files.

Usage: python extract_metrics.py <input_directory>
Example: python extract_metrics.py pyrenees_500m_expanded_2_calibration_rankings/
"""

import sys
import os
import pandas as pd
import glob
from pathlib import Path


def find_csv_files(input_dir):
    """Find the relevant CSV files in the input directory."""
    pattern1 = os.path.join(input_dir, "*summary_rankings.csv")
    pattern2 = os.path.join(input_dir, "*complete_validation.csv")
    pattern3 = os.path.join(input_dir, "*lgm_detail_rankings.csv")
    pattern4 = os.path.join(input_dir, "*pd_detail_rankings.csv")

    summary_files = glob.glob(pattern1)
    complete_files = glob.glob(pattern2)
    lgm_detail_files = glob.glob(pattern3)
    pd_detail_files = glob.glob(pattern4)
    
    return summary_files, complete_files, lgm_detail_files, pd_detail_files

def extract_csi_scores(summary_file):
    """Extract CSI scores from summary rankings file."""
    try:
        df = pd.read_csv(summary_file)
        
        # Extract CSI columns
        csi_data = df[['Simulation', 'Critical Success Index LGM (%)', 'Critical Success Index Present Day (%)']]
        return csi_data
    except Exception as e:
        print(f"Error reading CSI data from {summary_file}: {e}")
        return None


def extract_confusion_matrix_data(complete_file):
    """Extract confusion matrix metrics from complete validation file."""
    try:
        df = pd.read_csv(complete_file)
        
        # Extract confusion matrix columns
        confusion_data = df[[
            'Simulation',
            'LGM Confusion Matrix (%) Score',
            'Present Day Confusion Matrix (%) Score',
            'LGM Overestimation (km^2)',
            'LGM Underestimation (km^2)', 
            'LGM Correct Presence (km^2)',
            'LGM Correct Absence (km^2)',
            'Present Day Overestimation (km^2)',
            'Present Day Underestimation (km^2)',
            'Present Day Correct Presence (km^2)',
            'Present Day Correct Absence (km^2)'
        ]]
        return confusion_data
    except Exception as e:
        print(f"Error reading confusion matrix data from {complete_file}: {e}")
        return None


def extract_lgm_percentage_data(lgm_detail_file):
    """Extract LGM percentage metrics from LGM detail rankings file."""
    try:
        df = pd.read_csv(lgm_detail_file)
        
        # Extract LGM percentage columns
        lgm_percentage_data = df[[
            'Simulation',
            'LGM Overestimation (%)',
            'LGM Underestimation (%)',
            'LGM Corect Presence (%)',  # Note: typo in original column name
            'LGM Correct Absence(%)'   # Note: no space before parenthesis
        ]]
        return lgm_percentage_data
    except Exception as e:
        print(f"Error reading LGM percentage data from {lgm_detail_file}: {e}")
        return None


def extract_pd_percentage_data(pd_detail_file):
    """Extract Present Day percentage metrics from PD detail rankings file."""
    try:
        df = pd.read_csv(pd_detail_file)
        
        # Extract PD percentage columns
        pd_percentage_data = df[[
            'Simulation',
            'PD Overestimation (%)',
            'PD Underestimation (%)',
            'PD Corect Presence (%)',  # Note: typo in original column name
            'PD Correct Absence(%)'   # Note: no space before parenthesis
        ]]
        return pd_percentage_data
    except Exception as e:
        print(f"Error reading PD percentage data from {pd_detail_file}: {e}")
        return None


def format_number(value):
    """Format number to 2 decimal places."""
    try:
        return f"{float(value):.2f}"
    except (ValueError, TypeError):
        return str(value)


def print_results(csi_data, confusion_data, lgm_percentage_data, pd_percentage_data):
    """Print the formatted results to terminal."""
    if csi_data is None or confusion_data is None:
        print("Error: Could not load data")
        return
    
    # Merge data on simulation
    merged = pd.merge(csi_data, confusion_data, on='Simulation', how='inner')
    
    # Merge percentage data if available
    if lgm_percentage_data is not None:
        merged = pd.merge(merged, lgm_percentage_data, on='Simulation', how='left')
    if pd_percentage_data is not None:
        merged = pd.merge(merged, pd_percentage_data, on='Simulation', how='left')
    
    if merged.empty:
        print("Error: No data to display")
        return
    
    print("=" * 120)
    print("GLACIAL VALIDATION METRICS SUMMARY")
    print("=" * 120)
    print()
    
    # Print only the top-ranked simulation (first row)
    top_row = merged.iloc[0]
    sim = top_row['Simulation']
    print(f"TOP RANKED SIMULATION: {sim}")
    print("-" * 50)
    
    # CSI Scores
    print("CSI Scores:")
    print(f"  LGM:         {format_number(top_row['Critical Success Index LGM (%)'])}%")
    print(f"  Present Day: {format_number(top_row['Critical Success Index Present Day (%)'])}%")
    print()
    
    # Confusion Matrix Scores
    print("Confusion Matrix Scores:")
    print(f"  LGM:         {format_number(top_row['LGM Confusion Matrix (%) Score'])}%")
    print(f"  Present Day: {format_number(top_row['Present Day Confusion Matrix (%) Score'])}%")
    print()
    
    # LGM Detailed Metrics
    print("LGM Metrics:")
    lgm_over_km = format_number(top_row['LGM Overestimation (km^2)'])
    lgm_under_km = format_number(top_row['LGM Underestimation (km^2)'])
    lgm_pres_km = format_number(top_row['LGM Correct Presence (km^2)'])
    lgm_abs_km = format_number(top_row['LGM Correct Absence (km^2)'])
    
    # Add percentage if available
    if 'LGM Overestimation (%)' in top_row.index and not pd.isna(top_row['LGM Overestimation (%)']):
        lgm_over_pct = format_number(top_row['LGM Overestimation (%)'])
        lgm_under_pct = format_number(top_row['LGM Underestimation (%)'])
        lgm_pres_pct = format_number(top_row['LGM Corect Presence (%)'])  # Note: typo in column name
        lgm_abs_pct = format_number(top_row['LGM Correct Absence(%)'])
        
        print(f"  Overestimation:    {lgm_over_km} km² ({lgm_over_pct}%)")
        print(f"  Underestimation:   {lgm_under_km} km² ({lgm_under_pct}%)")
        print(f"  Correct Presence:  {lgm_pres_km} km² ({lgm_pres_pct}%)")
        print(f"  Correct Absence:   {lgm_abs_km} km² ({lgm_abs_pct}%)")
    else:
        print(f"  Overestimation:    {lgm_over_km} km²")
        print(f"  Underestimation:   {lgm_under_km} km²")
        print(f"  Correct Presence:  {lgm_pres_km} km²")
        print(f"  Correct Absence:   {lgm_abs_km} km²")
    print()
    
    # Present Day Detailed Metrics  
    print("Present Day Metrics:")
    pd_over_km = format_number(top_row['Present Day Overestimation (km^2)'])
    pd_under_km = format_number(top_row['Present Day Underestimation (km^2)'])
    pd_pres_km = format_number(top_row['Present Day Correct Presence (km^2)'])
    pd_abs_km = format_number(top_row['Present Day Correct Absence (km^2)'])
    
    # Add percentage if available
    if 'PD Overestimation (%)' in top_row.index and not pd.isna(top_row['PD Overestimation (%)']):
        pd_over_pct = format_number(top_row['PD Overestimation (%)'])
        pd_under_pct = format_number(top_row['PD Underestimation (%)'])
        pd_pres_pct = format_number(top_row['PD Corect Presence (%)'])  # Note: typo in column name
        pd_abs_pct = format_number(top_row['PD Correct Absence(%)'])
        
        print(f"  Overestimation:    {pd_over_km} km² ({pd_over_pct}%)")
        print(f"  Underestimation:   {pd_under_km} km² ({pd_under_pct}%)")
        print(f"  Correct Presence:  {pd_pres_km} km² ({pd_pres_pct}%)")
        print(f"  Correct Absence:   {pd_abs_km} km² ({pd_abs_pct}%)")
    else:
        print(f"  Overestimation:    {pd_over_km} km²")
        print(f"  Underestimation:   {pd_under_km} km²")
        print(f"  Correct Presence:  {pd_pres_km} km²")
        print(f"  Correct Absence:   {pd_abs_km} km²")
    print()
    
    # Calculate and display mean scores for top 20 simulations
    print("=" * 120)
    print("TOP 20 SIMULATIONS - MEAN SCORES")
    print("=" * 120)
    print()
    
    # Get top 20 rows (or all if less than 20)
    top_20 = merged.head(20)
    n_sims = len(top_20)
    
    print(f"Computed from top {n_sims} simulation(s)")
    print("-" * 40)
    
    # Mean CSI Scores
    mean_csi_lgm = top_20['Critical Success Index LGM (%)'].mean()
    mean_csi_pd = top_20['Critical Success Index Present Day (%)'].mean()
    
    print("Mean CSI Scores:")
    print(f"  LGM:         {format_number(mean_csi_lgm)}%")
    print(f"  Present Day: {format_number(mean_csi_pd)}%")
    print()
    
    # Mean Confusion Matrix Scores
    mean_cm_lgm = top_20['LGM Confusion Matrix (%) Score'].mean()
    mean_cm_pd = top_20['Present Day Confusion Matrix (%) Score'].mean()
    
    print("Mean Confusion Matrix Scores:")
    print(f"  LGM:         {format_number(mean_cm_lgm)}%")
    print(f"  Present Day: {format_number(mean_cm_pd)}%")
    print()
    print("=" * 120)


def main():
    if len(sys.argv) != 2:
        print("Usage: python extract_metrics.py <input_directory>")
        print("Example: python extract_metrics.py pyrenees_500m_expanded_2_calibration_rankings/")
        sys.exit(1)
    
    input_dir = sys.argv[1]
    
    if not os.path.isdir(input_dir):
        print(f"Error: Directory '{input_dir}' does not exist")
        sys.exit(1)
    
    # Find CSV files
    summary_files, complete_files, lgm_detail_files, pd_detail_files = find_csv_files(input_dir)
    
    if not summary_files:
        print(f"Error: No summary rankings CSV files found in {input_dir}")
        sys.exit(1)
        
    if not complete_files:
        print(f"Error: No complete validation CSV files found in {input_dir}")
        sys.exit(1)
    
    # Use the first file found (assuming one per directory)
    summary_file = summary_files[0]
    complete_file = complete_files[0]
    
    print(f"Reading CSI data from: {os.path.basename(summary_file)}")
    print(f"Reading confusion matrix data from: {os.path.basename(complete_file)}")
    
    # Extract data
    csi_data = extract_csi_scores(summary_file)
    confusion_data = extract_confusion_matrix_data(complete_file)
    
    # Extract percentage data if available
    lgm_percentage_data = None
    pd_percentage_data = None
    
    if lgm_detail_files:
        lgm_detail_file = lgm_detail_files[0]
        print(f"Reading LGM percentage data from: {os.path.basename(lgm_detail_file)}")
        lgm_percentage_data = extract_lgm_percentage_data(lgm_detail_file)
    
    if pd_detail_files:
        pd_detail_file = pd_detail_files[0]
        print(f"Reading PD percentage data from: {os.path.basename(pd_detail_file)}")
        pd_percentage_data = extract_pd_percentage_data(pd_detail_file)
    
    print()
    
    # Print results
    print_results(csi_data, confusion_data, lgm_percentage_data, pd_percentage_data)


if __name__ == "__main__":
    main()
