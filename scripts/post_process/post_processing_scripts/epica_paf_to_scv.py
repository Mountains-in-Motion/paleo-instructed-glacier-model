#!/usr/bin/env python3
"""
NetCDF to CSV converter with PAF (Polar Adjustment Factor) support.
Extracts delta_T variable from NetCDF file and creates CSV with original and PAF-adjusted values.
sjurbarndon@proton.me
"""

import argparse
import sys
import pandas as pd
import xarray as xr
from pathlib import Path

def convert_netcdf_to_csv(input_file, output_file, paf_factor):
    """
    Convert NetCDF file to CSV with PAF adjustment.
    
    Args:
        input_file (str): Path to input NetCDF file
        output_file (str): Path to output CSV file
        paf_factor (float): PAF adjustment factor
    """
    try:
        # Open the NetCDF file
        print(f"Opening NetCDF file: {input_file}")
        ds = xr.open_dataset(input_file, decode_times=False)
        
        # Check if delta_T variable exists
        if 'delta_T' not in ds.variables:
            print("Error: 'delta_T' variable not found in the NetCDF file")
            print(f"Available variables: {list(ds.variables.keys())}")
            return False
        
        # Extract delta_T values
        delta_t = ds['delta_T'].values
        
        # Create PAF-adjusted values
        delta_t_paf = delta_t * paf_factor
        
        # Create DataFrame
        df = pd.DataFrame({
            'delta_T': delta_t,
            f'delta_T_PAF_{paf_factor}': delta_t_paf
        })
        
        # Save to CSV
        print(f"Saving CSV file: {output_file}")
        df.to_csv(output_file, index=False)
        
        print(f"Successfully converted {len(delta_t)} data points")
        print(f"PAF factor applied: {paf_factor}")
        print(f"Output saved to: {output_file}")
        
        # Close the dataset
        ds.close()
        
        return True
        
    except FileNotFoundError:
        print(f"Error: File '{input_file}' not found")
        return False
    except Exception as e:
        print(f"Error processing file: {str(e)}")
        return False

def main():
    parser = argparse.ArgumentParser(
        description='Convert NetCDF delta_T variable to CSV with PAF adjustment',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
            Examples:
              %(prog)s dT_epica.nc output.csv --paf 0.5
              %(prog)s data.nc result.csv --paf 1.0
              %(prog)s input.nc output.csv -p 0.1
        """
    )
    
    parser.add_argument('input_file', 
                        help='Input NetCDF file (.nc)')
    parser.add_argument('output_file', 
                        help='Output CSV file (.csv)')
    parser.add_argument('--paf', '-p', 
                        type=float, 
                        required=True,
                        help='PAF (Polar Adjustment Factor) - use the same as for the actual simulation')
    
    args = parser.parse_args()
    
    # Validate input file exists
    if not Path(args.input_file).exists():
        print(f"Error: Input file '{args.input_file}' does not exist")
        sys.exit(1)
    
    # Validate PAF factor
    if args.paf < 0:
        print("Warning: Negative PAF factor will invert the temperature values")
    
    # Convert the file
    success = convert_netcdf_to_csv(args.input_file, args.output_file, args.paf)
    
    if not success:
        sys.exit(1)
    
    print("Conversion completed successfully!")

if __name__ == "__main__":
    main()
