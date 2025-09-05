# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Paleo-Glacier is a scientific research project that uses the Instructed Glacier Model (IGM) to simulate paleoglacial behavior across different mountain ranges worldwide. It combines machine learning-based glacier modeling with paleoclimate data to reconstruct historical glacier dynamics from the Last Glacial Maximum (LGM, ~129,000 years ago) to present day (1950 CE).

## Core Technologies

- **Python 3.10**: Primary language (>3.11 not supported)
- **TensorFlow**: For IGM machine learning model execution
- **NetCDF4**: Climate and topographic data handling
- **Rasterio/GeoPandas**: Geospatial data processing
- **Anaconda**: Recommended environment management

## Development Commands

### Environment Setup
```bash
# Create conda environment
conda create --name pre_process python=3.10
conda activate pre_process

# Install dependencies
cd scripts/
pip install -r requirements.txt

# Install IGM (separate environment recommended)
git clone https://github.com/jouvetg/igm.git
cd igm
pip install -e .
```

### Data Processing Pipeline

1. **Download Climate Data (~18GB)**:
   ```bash
   cd scripts/download/
   python download_climate_data.py
   ```

2. **Clip Data for New Region**:
   ```bash
   cd scripts/pre_processing/
   python clip_glacial_index_method.py --crs "EPSG:6933" --bounds <bounds> --polygon <shapefile_path> --output_dir <region_name>
   ```

3. **Create Simulation Directory**:
   ```bash
   cd scripts/make_simulation_directory/
   ./make_new_simulation_directory.sh <simulation_name> ../../data/processed/<region_name>
   ```

4. **Run IGM Simulation**:
   ```bash
   cd igm_run/<simulation_name>/
   ./paleo_igm.sh
   ```

5. **Post-process Results**:
   ```bash
   cd scripts/post_process/
   python post_process_igm.py
   ```

## Architecture Overview

### Data Flow
- **Raw Data** (`data/raw/climate/`): CHELSA, GEBCO, EPICA, CMIP6 datasets
- **Processed Data** (`data/processed/`): Region-clipped, pre-processed files
- **Simulations** (`igm_run/`): Individual simulation directories with results

### Key Modules
- **`paleo_clim.py`**: Implements Glacial Index Method for paleoclimate reconstruction
- **`paleo_smb.py`**: Calculates surface mass balance using degree-day melt modeling
- **`clip_glacial_index_method.py`**: Main data preprocessing script

### Glacial Index Method
Core climate reconstruction formula:
```
X(x,y,t) = X_obs + (1-G)*ΔX
```
Where:
- `X_obs`: Present-day observations (CHELSA)
- `ΔX`: Modeled anomaly (CMIP6)
- `G`: Glacial index from ice core delta temperature

## File Structure

```
/
├── data/
│   ├── processed/           # Pre-processed, clipped data per location
│   └── raw/
│       ├── climate/         # Raw climate data downloads (~18GB)
│       └── location_boundaries/  # Shapefiles defining study regions
├── igm_run/                 # Individual simulation directories
├── scripts/
│   ├── download/            # Data acquisition automation
│   ├── make_simulation_directory/
│   │   ├── modules_custom/  # Custom IGM modules (paleo_clim.py, paleo_smb.py)
│   │   └── simulation_default_files/  # Template configs and scripts
│   ├── post_process/        # Result analysis and visualization
│   └── pre_processing/      # Data clipping and preparation
└── README.md
```

## Configuration Files

- **`params.json`**: IGM simulation parameters (time range: -129,050 to 1950 years)
- **`requirements.txt`**: 44 scientific Python dependencies
- **`paleo_igm.sh`**: Main simulation execution script with GPU monitoring

## Important Notes

- Use absolute paths for data processing scripts
- Each simulation requires ~18GB of source data plus processed regional data
- GPU recommended for IGM execution
- Results are automatically backed up and organized by simulation name
- Custom modules in `modules_custom/` extend IGM for paleoclimate applications