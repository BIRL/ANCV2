# Get the input and output directories from command line arguments
args <- commandArgs(trailingOnly=TRUE)
counts_data_file <- args[1]
metadata_file <- args[2]
output_file <- args[3]

# Load DESeq2 package
if (!requireNamespace("BiocManager", quietly = TRUE))
  install.packages("BiocManager")
BiocManager::install("DESeq2", force = TRUE)
library(DESeq2)

# Read count data
countData <- read.csv(counts_data_file, row.names = 1)

# Read metadata
metadata <- read.csv(metadata_file, header = TRUE, stringsAsFactors = FALSE)

# Ensure the 'Group' column exists and is properly formatted in metadata
if (!"Group" %in% colnames(metadata)) {
  stop("'Group' column not found in metadata")
}
metadata$Group <- as.factor(metadata$Group)

# Create DESeq2 object
dds <- DESeqDataSetFromMatrix(countData = countData, colData = metadata, design = ~ Group)

# Relevel the 'Group' factor if needed
dds$Group <- relevel(dds$Group, ref = "control")

# Perform DESeq2 analysis
dds <- DESeq(dds)

# Get differential expression results
results <- results(dds)

# Save results to the specified output file
write.csv(results, output_file)

# Print completion message
cat(paste("DESeq2 analysis completed. Results saved to", output_file, "\n"))
