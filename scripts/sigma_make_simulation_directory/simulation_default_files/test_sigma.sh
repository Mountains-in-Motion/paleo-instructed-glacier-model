#!/bin/bash

#SBATCH --account=nn12060k --job-name=test_simulation
#SBATCH --partition=a100 --gpus=1
#SBATCH --time=12:00:00
#SBATCH --mem-per-cpu=5GB

module purge
module load Anaconda3/2022.10
module load CUDA/12.1.1
module load netCDF/4.9.0-gompi-2022b

# Re-initialize conda for this session
eval "$(conda shell.bash hook)"
conda activate glacier-simulation

# Debugging/Info
echo "Working directory: $(pwd)"
echo "Python path: $(which python)"
echo "GPU info:"
nvidia-smi

# Run IGM Paleo Glacier Simulation
./sigma_igm.sh
