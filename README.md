# IGM Paleo Glacier Model
This repo support the following manuscript:
Sjur Barndon, Augusto Lima, David M. Chandler, Abe T. Wiersma, Tancrède P.M. Leger, Raúl Pérez Prats, Eline S. Rentier, and Suzette G.A. Flantua (2026)
Mountain glacier evolution since the last interglacial. Under consideration at ESSD Discussion


## 1. Overview
This repository contains the resources necessary for running the "Paleo IGM" glacier model (PIGM). The [Instructed Glacier Model (IGM)](https://github.com/jouvetg/igm) is a machine learning glacier model that run fast on GPU's. Here we use a set of custom modules to download and use paleo-climate data with the IGM model. Required knowledge, hardware, dependencies and installation steps are described in detail below. An example step-by-step guide of how to use these modules to simulate a mountain region at paleo time scales are also included. 

### 1.1 Directory overview
```
/
├── data/
│   ├── benchmark/                              # previously published numerical simulations for benchmarking our validation workflow
│   ├── processed/                              # pre-processed and clipped input data per location
│   ├── raw/      
│   │   ├── climate/                            # raw climate data download folder  
│   │   └── location_boundaries/                # shape file boundary for each location 
│   └── validation/                             # validation-data: ESRI shapefiles of mountain glacier extent
├── igm_run/                                    # simulation ensemble and output directory
├── scripts/
│   ├── download/                               # scripts for downloading and converting paleo-climate data
│   ├── make_simulation_directory/
│   │   ├── simulation_default_files/           
│   │   │   ├── modules_custom/                 # custom modules for IGM, see 7. Custom Modules
│   │   │   └── paleo_igm.sh                    # simulation start script
│   │   ├── make_new_simulation_directory.sh    # makes simulation run files for a new location
│   │   └── create_calibration_folders.sh       # generates a calibration ensemble based on simulation_default_files/ and make_new_simulation_directory.sh 
│   ├── post_process/                           # Visualisation and data extraction scripts 
│   ├── pre_process/
│   │   ├── pre_processing_scripts
│   │   └── clip_simplified_glacial_index_method.py        # clips and pre-processes data to boundary
│   ├── sigma_make_simulation_directory/        # generates simulation run files for Sigma2 (HPC cluster) spesific environment.
│   └── validation/                             # validation and analysis scripts
└── README.md                               # <----- You are here!
```

## 2. Background
IGM is well suited to grab glacier data from the Randolph Glacier Inventory and adding available climate/mass balance and topography data. This is mostly focused towards recent and future projections. Here we instead load paleo climate data and use them in a custom module:
- [**CHELSA**](https://chelsa-climate.org): Paleo climate data (Precipitation and surface air temperature)
- [**GEBCO**](https://www.gebco.net/): Topography data
- [**RGI and ice thickness**](https://www.nature.com/articles/s41561-019-0300-3#data-availability): Optional ice thickness data for amending GEBCO.
- [**EPICA**](https://doi.pangaea.de/10.1594/PANGAEA.683655): Ice core data and delta T as a proxy for temperature

## 3. Prerequisites
- Python 3.10 (>3.11)
- pip
- Anaconda (recommended for environments)

## 4. First time setup 
The project consists of four parts, *download* (downloading relevant paleo climate data sets and topography data), *pre-processing* (for processing climate data), *simulation* (running IGM with the processed climate data) and *post-processing* (converts results to shapefiles).

>This installation process has been tested in WSL (Windows Subsystem for Linux).

### 4.1 Installing IGM and dependencies
The first step is to install the required dependencies. It is recommended to first install Anaconda or an equivalent for environment set up. 

```shell
wget https://repo.anaconda.com/archive/Anaconda3-2023.09-0-Linux-x86_64.sh
bash Anaconda3-2023.09-0-Linux-x86_64.sh
```

Create and activate a new environment with Python version 3.10:
``` 
conda create --name pre_process python=3.10
conda activate pre_process
```

The required packages and versions can be installed by pip with `requirements.txt` in the scripts/ directory:
```shell
cd scripts/
pip install -r requirements.txt
```

Install IGM ([see IGM wiki](https://github.com/jouvetg/igm/wiki/1.-Installation)). Installing IGM on a separate conda environment (separate from the pre_process) is recommended. 

>Here we use IGM v2.2.3. This version uses JSON config files for simulation parameters, instead of the newer YAML format. The new version is compatible with the custom modules, but not with most of the workflow scripts in this project.

```shell
git clone https://github.com/jouvetg/igm.git
cd igm
pip install -e . 
```


### 4.2 Downloading climate data
Navigate to the `scripts/download/` folder and run the `download_climate_data.py` script:
```shell
python download_climate_data.py
```
The script will download the data from various sources and store it under the `data/raw/climate/` directory. The total amount of data is ~18 GB, it may take some time to download. 

>Important note: The GEBCO topography dataset includes the present day ice surface elevation. Manual download of the [Farinotti/RGI data](https://www.nature.com/articles/s41561-019-0300-3#data-availability) and pre-processing required to get ice-free elevation.


#### CHELSA data file errors
The `download_chelsa.py` script uses an outdated link. If you get "unsupported file format" errors, or the CHELSA tif-files download in less than 1 second, download the files manually with the `chelsa_paths.txt` file:
```
wget --no-host-directories --force-directories --input-file=chelsa_paths.txt
```

If the files are located in sub folders, extract them all to  the same `climate/chelsa/` folder.

Alternatively, select and download manually from https://chelsa-climate.org/downloads/:

Under `GLOBAL/input/`, select:
- `dem_latlong.nc` for the DEM
Under `GLOBAL/climatologies/1981-2010/` select the folders:
- `pr/` for precipitation
- `tas/` for temperature

Download the wget `.txt` generated file. Run the command:
```
wget --no-host-directories --force-directories --input-file=envidatS3paths.txt
```

If the files are located in sub folders, extract them all to  the same `climate/chelsa/` folder.

### 4.3 Unavailable data: Local lapse Rate
For each region, a mean lapse rate is calculated for the bounding box by clipping and averaging a global lapse rate dataset (TODO: Link to Eline Paper here). This file must be placed in the `data/` folder before clipping can occur. 

## 5. Clipping data for a new region
Crop and automatically pre-process climate and topography data for selected regions. Suggested workflow:

- Create a polygon bounding box in GIS to define the area
    - Export its shapefile (Must be in NSIDC EASE-Grid 2.0 Global for this workflow)
        - Place the shapefile in `data/raw/location_boundaries/<area-name>`
    - Note down its extent in EPSG format (e.g. `-52549.60008263553 4495896.221676036 856472.3595563626 4927057.129636544` )
- Process the data with the extent information as described in example below.

### 5.1 Example: The Caucasus mountain range
```shell
python clip_simplified_glacial_index_method.py --crs "EPSG:6933" --bounds 3813003.992500 4767963.246100 4748752.838900 5133150.315100 --polygon ../../data/raw/location_boundaries/5_caucasus/caucasus_bb.shp --output_dir caucasus_500m --resolution 500
```

This will generate and place new files under the `igm_run/caucasus_500m/` directory like specified above. The new files will be all the data required to run the model:
```shell
/
└── data/
    ├── processed/
    │   └── caucasus_500m/
    │       ├── dT_composite_at_latitude.nc
    │       ├── dT_epica.nc
    │       ├── localised_lapse_rate.nc
    │       ├── localised_lapse_rate.txt
    │       ├── modeled_anomaly_clipped.nc
    │       ├── present_day_observed_atmosphere.nc
    │       ├── projection.txt
    │       └── topography.nc
```

After pre processing with `clip_simplified_glacial_index_method.py` run `./make_new_simulation_directory.sh caucasus_test ../../data/processed/caucasus` from the run_scripts folder to generate a simulation directory automatically. The script `make_new_simulation_directory.sh` will create a new directory `igm_run/caucasus_test/` and fill it with links to the required scrips (from the `simulation_default_files/` dir) and links to the processed data folder (`processed/caucasus_500m/`). 


## 6. Running IGM with paleo data

### 6.1 Simple run experiment
Redefine your `params.json` and run the script `paleo_igm.sh` to use the data in the example above (`igm_run/caucasus_test/`). This script will also run some post-processing script like converting the ice thickness files to an outline shapefile.

### 6.2 Calibration ensemble experiment
To define a calibration ensemble, first decide on a set of input value ranges for the whatever parameters is of interest. In this workflow, the scripts are set up for varying the parameters: LGM precipitation adjustment, sliding coefficient and degree day melt factors for ice and snow. See [Section 7. Custom modules](#7-Custom-modules) for a description. 

For example, you want to run a combination testing all these values:
```
Precipitation values - 0.5, 0.6, and 0.7
Sliding coefficients -  0.0225, 0.045, and 0.09 
Melt Rate Factors -  1.0, 1.5, and 2.0
```
and a polar amplification adjustment factor (PAF) of 0.44. Navigate to the `make_simulation_directory/` and modify `create_calibration_folders.sh` with the above values:

```
3   # SET PARAMETER VALUES
4   lgm_precip=(0.5 0.6 0.7)
5   iflo_sliding=(0.0225 0.045 0.09)
6   smb_melt=(1.0 1.5 2.0)
7   polar_amplification_adjustment=0.44
```

Run the script with the `caucasus_test/` as input argument. This will generate 27 sub-directories that are copies of `caucasus_test/`, with the params.json input file modified for the above set. Run all 27 sub-directory simulations one by one or make a "run-all" script. To vary other parameters than those listed, the full script has to be modified.

## 7. Custom modules
The `modules_custom` directory contains custom modules that are used by IGM to load the paleo climate data inputs. These modules include:
- `simplified_glacial_index_clim.py`: A module for initializing and updating the paleo climate variables using the Glacial Index Method.
- `paleo_smb.py`: A module for calculating surface mass balance.  

### 7.1 Climate module: `simplified_glacial_index_clim.py`
This module computes the spatial temperature, glacial index, and precipitation for each time step of the simulation at runtime.
It takes the mean lapse rate, precipitation adjustment parameter, and the polar adjustment factor (PAF) from `params.json`. It also takes the clipped CHELSA climate variables and elevation, and the EPICA delta temperature file (both NetCDF's from `data/processed/`). 

To compute a new air temperature at each point in the domain, the module use the CHELSA elevation combined with the simulated ice-surface elevation at runtime, to apply the lapse rate. This updates the temperature at each grid point:

$$\text{air}_{T} = \text{air}_{T} + (\text{lapse rate} * (\text{simulated surface} - \text{observed surface}))$$

where simulated and observed surface refer to the ice surface elevation of the simulation (at runtime) and CHELSA input elevation respectively. To compute a new precipitation value at each point in the domain, 

$$P_{x,y,t} = P_{\text{observed}} (G + P_{\text{LGM adjustment}} (1-G))$$

where $G$ is the glacial index (See 7.1.1), and $P_{\text{LGM adjustment}}$ is the LGM precipitation adjustment factor. Glacial index is also computed before simulation as described below.


#### 7.1.1 Glacial Index Method
The glacial index method is a climate forcing approach to create, taking the present day climate observations and modulating them with an ice core delta temperature signal.
To create the glacial index the EPICA delta temperature signal $\Delta T(t)$ is used with the values for LGM and present-day. The temperature signal is converted to a glacial index ($G$), by setting the LGM as 0 and present day to 1 as normalised scale. This way the precipitation is interpolated linearly between the two climate states. Glacial index ($G$) is calculated as:

$$G(t)=\frac{\Delta T(t)-\Delta T_{\text{LGM}}}{\Delta T_{\text{PD}} - \Delta T_{\text{LGM}}} $$

where $\Delta T_{\text{LGM}}$ and $\Delta T_{\text{PD}}$ is the EPICA temperature at LGM and present day respectively.



### 7.2 Surface Mass Balance module: `paleo_smb.py`
The SMB module computes the surface mass balance values at each grid point for each year in the simulation. It takes as input the melt rate factor, and optionally changes to the default ice-physics parameters like melting thresholds, densities and refreezing factors. 

Here we use a common factor to adjust the melt rate of both snow and ice in unison (`smb_melt`, or `smb_melt_factors_calibration`). Surface mass balance is estimated using the positive degree-day method. With precipitation, and run-time air temperature causing accumulation or
ablation. Snow depth is also considered for the two melt factors. 


## 8. Notes on running on a remote cluster
A dedicated make and run directory is created intended for running Paleo IGM on a remote cluster: `scripts/sigma_make_simulation_directory/`. These files are spesifically made to be run on [Sigma2/Saga](https://www.sigma2.no/documentation/hpc_machines/saga.html). Install IGM and this github project on the server before starting these steps.  

A slightly different workflow is in order for the project to run on the cluster. First, downloading data and pre-processing (Sections 4.2 to 5.1) should be done locally before syncing the produced files to the project on the cluster. 

To copy the processed data to the cluster, run (swap out path for project): 
```
cd data/
rsync -avz ./processed/ saga:/cluster/projects/nnXXXXXk/igm-paleo-glacier/data/processed/
```
Where `XXXXX` is your project code. Then make the run-directories with the `script/sigma_make_simulation_directory/make_new_simulation_directory.sh` etc. Assuming that all the correct run-directories are made prior to this step, no climate data is needed on the remote cluster. 

Then, modify and run `sigma_make_simulation_directory/create_calibration_folders.sh` with the base simulation made above as input path. Before running the ensemble (which now lies in your Sigma2 project folder) move it to the work directory (no storage restrictions) with the move script `move_sim_directory_to_userwork.sh`.  

A slurm batch script will be generated to queue the entire ensemble, this needs editing to decide allotted time, partition and other parameters before running with `sbatch submit.sh`. If you have gotten this far, we applaud you!

>Note: Specific paths and handling of server spaces are likely needed to make it all work together.


## 9. Validation and analysis 
After a full calibration ensemble is performed, the simulation extent files can be compared to the validation extent files and analysed with the scripts `validate_ensemble.py` and `analyze_score_lgm_pd.py`. This requires that the simulations cover both the LGM and present-day (year 2000). The script also requires validation shape files in the correct format (ESRI shape files exported in WGS84 standard format) and clipped to the same bounding box as the simulation ensemble. 

First, configure the `validate_ensemble.py` script with input paths (top of file) with the correct paths and names for the ensemble output directory. Then run it. For a visual analysis (box plots per input paramater) run the `analyze_score_lgm_pd.py` script with the previous output dir as input argument. for example:
```
analyze_score_lgm_pd.py caucasus_500m_full_calibation_rankings/ 
```

This path should contain the CSV files generated from `validate_ensemble.py`, and produce a parameter analysis box plot. 
