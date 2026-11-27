import os
import rpy2.robjects as ro
from rpy2.robjects.packages import importr
from rpy2.robjects import pandas2ri

# Set the R_HOME path (update with your R installation path)
os.environ['R_HOME'] = 'C:/Program Files/R/R-4.3.2'  # Adjust this path to your actual R installation

# Activate automatic conversion between pandas and R dataframes
pandas2ri.activate()

# Import base R functions and DESeq2
base = importr('base')
utils = importr('utils')
BiocManager = importr('BiocManager')

# Install DESeq2 if not already installed
if not BiocManager.is_installed("DESeq2")[0]:
    BiocManager.install("DESeq2")

deseq2 = importr('DESeq2')

def run_deseq2_analysis(counts_data_file, metadata_file, output_file):
    """
    Run DESeq2 analysis in an R environment from Python.
    
    Args:
    - counts_data_file (str): Path to the counts data CSV file.
    - metadata_file (str): Path to the metadata CSV file.
    - output_file (str): Path to save the results CSV file.
    """

    # Set the working directory if needed (comment out if not using)
    # ro.r('setwd("D:/~10_HNSCC/~TCGA-HNSC-13-06-2024/01-GDC-Derived-Nodes/04-DeSeq2-Analysis/Input/InputFiles/Check-Files")')

    # Read the count data and metadata using pandas, then convert them to R dataframes
    count_data_df = utils.read_csv(counts_data_file, row_names=1)
    metadata_df = utils.read_csv(metadata_file, header=True, stringsAsFactors=False)
    
    # Check if Group column exists in metadata
    if "Group" not in list(ro.r.colnames(metadata_df)):
        raise ValueError("'Group' column not found in metadata")

    # Ensure Group is treated as a factor
    metadata_df.rx2('Group')[:] = ro.r.factor(metadata_df.rx2('Group'))

    # Create DESeq2 object
    dds = deseq2.DESeqDataSetFromMatrix(countData=count_data_df, colData=metadata_df, design=ro.Formula('~ Group'))

    # Relevel Group factor to set 'control' as the reference level
    dds.rx2['Group'] = ro.r.relevel(dds.rx2['Group'], ref='control')

    # Perform DESeq2 analysis
    dds = deseq2.DESeq(dds)

    # Get differential expression results
    results = deseq2.results(dds)

    # Save results to the output CSV file
    ro.r.assign('results', results)
    ro.r(f"write.csv(results, '{output_file}')")
    print(f"DESeq2 analysis completed and saved to {output_file}")


if __name__ == "__main__":
    # Path to input files (adjust paths as needed)
    counts_data_file = "D:/path_to_your_data/HNSCC_counts_data.csv"
    metadata_file = "D:/path_to_your_data/HNSCC_unstranded_Metadata.csv"
    output_file = "D:/path_to_your_data/results.csv"

    # Run DESeq2 analysis
    run_deseq2_analysis(counts_data_file, metadata_file, output_file)
