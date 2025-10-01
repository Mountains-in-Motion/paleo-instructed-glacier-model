#!/bin/bash
#SBATCH --account=nn12060k
#SBATCH --job-name=igm_glacier_calibration_ruwenzori
#SBATCH --partition=accel
#SBATCH --gpus=1
#SBATCH --array=2-27%27
#SBATCH --time=5:00:00
#SBATCH --mem=8G
#SBATCH --output=/cluster/projects/nn12060k/logs_ruwenzori/job_%A_%a.out
#SBATCH --error=/cluster/projects/nn12060k/logs_ruwenzori/job_%A_%a.err

# This array-batch script starts calibration runs simultaniously according to --array=2-27%7
# Where %7 is the number of simultanious jobs and 2-27 are the simulation numbers

module purge
module load Anaconda3/2022.10
module load CUDA/12.1.1

# Re-initialize conda for this session
eval "$(conda shell.bash hook)"
conda activate glacier-simulation

# Create job-specific work directory
#workdir=$USERWORK/$SLURM_JOB_ID
#mkdir -p $workdir

# Create logs directory in project area
mkdir -p /cluster/projects/nn12060k/logs_ruwenzori

# Copy the simulation directory to workdir before running
#echo "Copying simulation files to workdir: $workdir"
#rsync -av --copy-links albertine_rift_ruwanzori_calibration_${SLURM_ARRAY_TASK_ID}/ $workdir/albertine_rift_ruwanzori_calibration_${SLURM_ARRAY_TASK_ID}/

cd /cluster/projects/nn12060k/igm-paleo-glacier/run/albertine_rift_ruwanzori_calibration_${SLURM_ARRAY_TASK_ID}

echo "Working in: $(pwd)"
echo "now processing task id:  ${SLURM_ARRAY_TASK_ID}"

# Run the simulation job
./sigma_igm.sh

# Copy results to project area

mkdir -p /cluster/projects/nn12060k/results_ruwenzori/calibration_${SLURM_ARRAY_TASK_ID}
cp -r * /cluster/projects/nn12060k/results_ruwenzori/calibration_${SLURM_ARRAY_TASK_ID}/

echo "Task ${SLURM_ARRAY_TASK_ID} completed successfully"
