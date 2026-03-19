#!/usr/bin/env python3
"""
LGM and PD Extent and Volume Extractor

This script gathers LGM and Present-Day (PD) extent and volume data from all ensemble simulations.
It uses fuzzy matching to connect simulation ensembles with validation data,
and extracts the top-ranked simulation's LGM and PD extent and volume.

The script automatically finds all ensemble simulations (excluding pre-calibration),
matches them with validation data, and reports LGM extent/volume for the best simulation,
plus Present-Day (year 2000) extent and volume data.
"""

import os
import re
import pandas as pd
from pathlib import Path
from difflib import SequenceMatcher

# Hardcoded paths
SAGA_RESULTS_PATH = os.path.expanduser("~/external/saga_results/")
VALIDATION_PATH = "../validation/"

def similarity(a, b):
    """Calculate similarity between two strings"""
    return SequenceMatcher(None, a, b).ratio()

def extract_location_name(name):
    """Extract just the location name from ensemble/validation folder name"""
    # Remove common suffixes to get just the location name
    suffixes_to_remove = [
        "_ensemble", "_full_calibration", "_500m", "_rankings", 
        "_calibration", "_full", "_expanded", "_bounding", "_not_full",
        "_precal", "_pre_calibration", "_new_paf", "_with_original_paf",
        "_newpaf", "_masked", "_unmasked", "_test", "_1", "_2", "_3", "_4", "_5"
    ]
    
    cleaned_name = name
    for suffix in suffixes_to_remove:
        cleaned_name = cleaned_name.replace(suffix, "")
    
    # Remove any trailing numbers or underscores
    cleaned_name = cleaned_name.rstrip("_0123456789")
    
    return cleaned_name

def fuzzy_match_validation_folder(ensemble_name, validation_folders):
    """Find the best matching validation folder for an ensemble based on location name only"""
    
    # Known location aliases - maps ensemble location to validation location patterns
    LOCATION_ALIASES = {
        'santa_marta': ['northern_andes_santa_marta', 'santa_marta'],
        'ecuadorian_cordilleras': ['northern_andes_ecuadorian_cordilleras_new_validation_method', 'ecuadorian_cordilleras_500m_full_calibration_ensemble', 'ecuadorian_cordilleras_500m'],
        'west_central_cordilleras': ['northern_andes_wc_cordillera', 'northern_andes_ws'],
        'eastern_cord_and_merida': ['east_and_merida'],
        'albertine_rift_ruwenzori': ['ruwenzori'],
        'albertine_rift': ['ruwenzori'],
        'ruwenzori': ['albertine_rift', 'albertine_rift_ruwenzori'],
        'north_central_andes': ['north_central_andes_v2', 'north_central_andes_v2_full_ensemble_calibration'],
        'caucasus_500_full_calibration': ['caucasus_500m_full_calibration_ensemble'],
        
        # Add more aliases as needed
    }
    
    best_match = None
    best_score = 0
    
    # Extract location name from ensemble
    ensemble_location = extract_location_name(ensemble_name)
    
    # Filter out pre-calibration validation folders for full calibration ensembles
    if "full_calibration" in ensemble_name:
        filtered_folders = [f for f in validation_folders if not is_pre_calibration(f)]
    else:
        filtered_folders = validation_folders
    
    for val_folder in filtered_folders:
        val_location = extract_location_name(val_folder)
        score = similarity(ensemble_location, val_location)
        
        # Check if there's a known alias match
        if ensemble_location in LOCATION_ALIASES:
            for alias in LOCATION_ALIASES[ensemble_location]:
                alias_score = similarity(alias, val_location)
                if alias_score > score:
                    score = alias_score
        
        if score > best_score:
            best_score = score
            best_match = val_folder
    
    # Only return a match if the score is high enough to indicate same location
    if best_score < 0.8:
        return None, best_score
    
    return best_match, best_score

def is_pre_calibration(folder_name):
    """Check if folder is a pre-calibration ensemble"""
    pre_cal_patterns = [
        'pre_calibration', 'precal', 'pre_cal', 'precalibration'
    ]
    folder_lower = folder_name.lower()
    return any(pattern in folder_lower for pattern in pre_cal_patterns)

def extract_simulation_number(folder_name):
    """Extract simulation number from folder name"""
    match = re.search(r'_(\d+)$', folder_name)
    return int(match.group(1)) if match else None

def get_top_simulation(validation_folder):
    """Get the top-ranked simulation number from validation folder"""
    rankings_files = [
        "summary_rankings.csv",
        "*_summary_rankings.csv"
    ]
    
    validation_path = Path(VALIDATION_PATH) / validation_folder
    
    # Find the rankings file
    rankings_file = None
    for pattern in rankings_files:
        if '*' in pattern:
            matching_files = list(validation_path.glob(pattern))
            if matching_files:
                rankings_file = matching_files[0]
                break
        else:
            candidate = validation_path / pattern
            if candidate.exists():
                rankings_file = candidate
                break
    
    if not rankings_file:
        return None
    
    # Read the rankings and get top simulation
    try:
        df = pd.read_csv(rankings_file)
        if 'Simulation' in df.columns and len(df) > 0:
            return df['Simulation'].iloc[0]
    except Exception as e:
        print(f"Error reading rankings file {rankings_file}: {e}")
    
    return None

def get_top_lgm_year(validation_folder):
    """Get LGM year for the top simulation (best fit) from validation folder"""
    lgm_files = [
        "lgm_year.csv",
        "*_lgm_year.csv"
    ]
    
    validation_path = Path(VALIDATION_PATH) / validation_folder
    
    # Find the LGM year file
    lgm_file = None
    for pattern in lgm_files:
        if '*' in pattern:
            matching_files = list(validation_path.glob(pattern))
            if matching_files:
                lgm_file = matching_files[0]
                break
        else:
            candidate = validation_path / pattern
            if candidate.exists():
                lgm_file = candidate
                break
    
    if not lgm_file:
        return None
    
    # Read the LGM year file and get the year for top simulation
    try:
        df = pd.read_csv(lgm_file, header=None, names=['simulation', 'lgm_year', 'volume'])
        if len(df) > 0:
            return df['lgm_year'].iloc[0]  # Top simulation LGM year
    except Exception as e:
        print(f"Error reading LGM year file {lgm_file}: {e}")
    
    return None

def get_median_lgm_year(validation_folder):
    """Get median (most common) LGM year from entire lgm_year column"""
    lgm_files = [
        "lgm_year.csv",
        "*_lgm_year.csv"
    ]
    
    validation_path = Path(VALIDATION_PATH) / validation_folder
    
    # Find the LGM year file
    lgm_file = None
    for pattern in lgm_files:
        if '*' in pattern:
            matching_files = list(validation_path.glob(pattern))
            if matching_files:
                lgm_file = matching_files[0]
                break
        else:
            candidate = validation_path / pattern
            if candidate.exists():
                lgm_file = candidate
                break
    
    if not lgm_file:
        return None
    
    # Read the LGM year file and get the median year from entire column
    try:
        df = pd.read_csv(lgm_file, header=None, names=['simulation', 'lgm_year', 'volume'])
        if len(df) > 0:
            return df['lgm_year'].median()  # Median (most common) LGM year
    except Exception as e:
        print(f"Error reading LGM year file {lgm_file}: {e}")
    
    return None

def get_lgm_data_from_simulation(ensemble_path, simulation_number, lgm_year):
    """Extract LGM extent and volume from simulation results"""
    simulation_folders = [f for f in os.listdir(ensemble_path) 
                         if os.path.isdir(os.path.join(ensemble_path, f)) 
                         and extract_simulation_number(f) == simulation_number]
    
    if not simulation_folders:
        return None, None
    
    simulation_folder = simulation_folders[0]
    
    # Find the glacier_extent_and_volume.csv file
    results_pattern = os.path.join(ensemble_path, simulation_folder, "results", "*", "glacier_extent_and_volume.csv")
    from glob import glob
    csv_files = glob(results_pattern)
    
    if not csv_files:
        return None, None
    
    csv_file = csv_files[0]
    
    try:
        df = pd.read_csv(csv_file)
        # Find the row with the matching LGM year
        lgm_row = df[df['time'] == lgm_year]
        if not lgm_row.empty:
            extent = lgm_row['extent'].iloc[0]
            volume = lgm_row['volume'].iloc[0]
            return extent, volume
    except Exception as e:
        print(f"Error reading {csv_file}: {e}")
    
    return None, None

def get_pd_data_from_simulation(ensemble_path, simulation_number):
    """Extract Present-Day (PD) extent and volume from simulation results (year 2000)"""
    simulation_folders = [f for f in os.listdir(ensemble_path) 
                         if os.path.isdir(os.path.join(ensemble_path, f)) 
                         and extract_simulation_number(f) == simulation_number]
    
    if not simulation_folders:
        return None, None
    
    simulation_folder = simulation_folders[0]
    
    # Find the glacier_extent_and_volume.csv file
    results_pattern = os.path.join(ensemble_path, simulation_folder, "results", "*", "glacier_extent_and_volume.csv")
    from glob import glob
    csv_files = glob(results_pattern)
    
    if not csv_files:
        return None, None
    
    csv_file = csv_files[0]
    
    try:
        df = pd.read_csv(csv_file)
        # Find the row with time = 2000 (Present-Day)
        pd_row = df[df['time'] == 2000]
        if not pd_row.empty:
            extent = pd_row['extent'].iloc[0]
            volume = pd_row['volume'].iloc[0]
            return extent, volume
    except Exception as e:
        print(f"Error reading {csv_file}: {e}")
    
    return None, None

def get_validation_data(validation_folder, top_simulation):
    """Extract validation data from complete_validation.csv for the top simulation"""
    validation_files = [
        "complete_validation.csv",
        "*_complete_validation.csv"
    ]
    
    validation_path = Path(VALIDATION_PATH) / validation_folder
    
    # Find the complete validation file
    validation_file = None
    for pattern in validation_files:
        if '*' in pattern:
            matching_files = list(validation_path.glob(pattern))
            if matching_files:
                validation_file = matching_files[0]
                break
        else:
            candidate = validation_path / pattern
            if candidate.exists():
                validation_file = candidate
                break
    
    if not validation_file:
        return None, None, None
    
    try:
        df = pd.read_csv(validation_file)
        # Find row for the top simulation
        sim_row = df[df['Simulation'] == top_simulation]
        if not sim_row.empty:
            lgm_val_extent = sim_row['Validation area LGM'].iloc[0]
            pd_val_extent = sim_row['Validation Area Present Dkay'].iloc[0]  # Note: typo in original header
            pd_val_volume = sim_row['Validation Volume (km^3)'].iloc[0]
            return lgm_val_extent, pd_val_extent, pd_val_volume
    except Exception as e:
        print(f"Error reading validation file {validation_file}: {e}")
    
    return None, None, None

def main():
    print("# LGM and PD Extent and Volume Extractor")
    print()
    
    # Get all ensemble folders (excluding pre-calibration)
    saga_path = Path(SAGA_RESULTS_PATH)
    if not saga_path.exists():
        print(f"Error: {SAGA_RESULTS_PATH} does not exist")
        return
    
    ensemble_folders = [f for f in os.listdir(saga_path) 
                       if os.path.isdir(saga_path / f) and not is_pre_calibration(f)]
    
    # Get all validation folders
    validation_path = Path(VALIDATION_PATH)
    if not validation_path.exists():
        print(f"Error: {VALIDATION_PATH} does not exist")
        return
    
    validation_folders = [f for f in os.listdir(validation_path) 
                         if os.path.isdir(validation_path / f) and f.endswith('_rankings')]
    
    print(f"Found {len(ensemble_folders)} ensemble folders")
    print(f"Found {len(validation_folders)} validation folders")
    print()
    
    results = []
    
    for ensemble_folder in sorted(ensemble_folders):
        print(f"\nProcessing: {ensemble_folder}")
        print(f"   {'─' * 60}")
        
        # Find matching validation folder
        validation_match, match_score = fuzzy_match_validation_folder(ensemble_folder, validation_folders)
        
        if not validation_match:
            print(f"   No suitable validation match found")
            if match_score > 0:
                print(f"      Best available match had score: {match_score:.2f} (too low)")
            continue
        
        print(f"   Validation match: {validation_match}")
        print(f"   Match score: {match_score:.2f}")
        
        # Get top simulation number
        top_sim = get_top_simulation(validation_match)
        if not top_sim:
            print(f"   Could not get top simulation from validation data")
            continue
        
        print(f"   Top simulation: #{top_sim}")
        
        # Get top simulation LGM year
        top_lgm_year = get_top_lgm_year(validation_match)
        if not top_lgm_year:
            print(f"   Could not get top LGM year from validation data")
            continue
        
        # Get median LGM year
        median_lgm_year = get_median_lgm_year(validation_match)
        if not median_lgm_year:
            print(f"   Could not get median LGM year from validation data")
            continue
        
        print(f"   Top LGM year: {top_lgm_year}")
        print(f"   Median LGM year: {median_lgm_year}")
        
        # Get LGM extent and volume
        ensemble_path = saga_path / ensemble_folder
        lgm_extent, lgm_volume = get_lgm_data_from_simulation(ensemble_path, top_sim, top_lgm_year)
        
        if lgm_extent is None or lgm_volume is None:
            print(f"   Could not extract LGM data from simulation #{top_sim}")
            continue
        
        # Get PD extent and volume
        pd_extent, pd_volume = get_pd_data_from_simulation(ensemble_path, top_sim)
        
        if pd_extent is None or pd_volume is None:
            print(f"   Could not extract PD data from simulation #{top_sim}")
            continue
        
        # Get validation data
        lgm_val_extent, pd_val_extent, pd_val_volume = get_validation_data(validation_match, top_sim)
        
        if lgm_val_extent is None or pd_val_extent is None or pd_val_volume is None:
            print(f"   Could not extract validation data from simulation #{top_sim}")
            continue
        
        print(f"   LGM Extent: {lgm_extent:>10,.2f} km²")
        print(f"   LGM Volume: {lgm_volume:>10,.2f} km³")
        print(f"    PD Extent: {pd_extent:>10,.2f} km²")
        print(f"    PD Volume: {pd_volume:>10,.2f} km³")
        print(f"   LGM Val Extent: {lgm_val_extent:>6,.2f} km²")
        print(f"    PD Val Extent: {pd_val_extent:>6,.2f} km²")
        print(f"    PD Val Volume: {pd_val_volume:>6,.2f} km³")
        print(f"   SUCCESS")
        
        results.append({
            'ensemble': ensemble_folder,
            'validation_folder': validation_match,
            'match_score': match_score,
            'top_simulation': top_sim,
            'top_lgm_year': top_lgm_year,
            'median_lgm_year': median_lgm_year,
            'lgm_extent_km2': lgm_extent,
            'lgm_volume_km3': lgm_volume,
            'pd_extent_km2': pd_extent,
            'pd_volume_km3': pd_volume,
            'lgm_val_extent_km2': lgm_val_extent,
            'pd_val_extent_km2': pd_val_extent,
            'pd_val_volume_km3': pd_val_volume
        })
    
    # Print markdown-friendly summary table
    print("\n## Summary Results\n")
    
    if results:
        print("| Ensemble Name | Sim | Top LGM Year | LGM Year | LGM Extent (km²) | LGM Volume (km³) | PD Extent (km²) | PD Volume (km³) | LGM Val Extent (km²) | PD Val Extent (km²) | PD Val Volume (km³) |")
        print("|---------------|-----|--------------|----------|------------------|------------------|-----------------|-----------------|----------------------|---------------------|---------------------|")
        
        for result in results:
            ensemble_name = result['ensemble']
            print(f"| {ensemble_name} | {result['top_simulation']} | {result['top_lgm_year']:,} | {result['median_lgm_year']:,} | "
                  f"{result['lgm_extent_km2']:,.2f} | {result['lgm_volume_km3']:,.2f} | "
                  f"{result['pd_extent_km2']:,.2f} | {result['pd_volume_km3']:,.2f} | "
                  f"{result['lgm_val_extent_km2']:,.2f} | {result['pd_val_extent_km2']:,.2f} | "
                  f"{result['pd_val_volume_km3']:,.2f} |")
    else:
        print("No results to display")
    
    print(f"\n### Processing Summary")
    print(f"- **Successfully processed:** {len(results)} ensembles out of {len(ensemble_folders)} total")
    if len(results) < len(ensemble_folders):
        failed = len(ensemble_folders) - len(results)
        print(f"- **Failed processing:** {failed} ensembles")
    print(f"\n---")

if __name__ == "__main__":
    main()
