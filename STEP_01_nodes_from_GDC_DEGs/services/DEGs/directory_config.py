import os

class DirectoryConfig:
    """Configuration class for managing directory paths in the application."""
    
    # Base directory is the root of the project
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    
    # Directories for TSV Processing (First Endpoint)
    EXTRACTED_DATA_DIR = r"Z:\07_ANC-Pipeline\~Data_Files_Extracted"
    PROCESSED_DATA_DIR = r"Z:\07_ANC-Pipeline\~Data_Files_Processed"
    
    # Directories for DESeq2 Analysis (Second Endpoint)
    DEGS_RESULTS_DIR = r"Z:\07_ANC-Pipeline\~Data_Files_Processed"  # Same as PROCESSED_DATA_DIR
    
    @classmethod
    def get_cancer_type_dir_for_tsv(cls, cancer_type_value: str, is_processed: bool = False) -> str:
        """
        Get directory path for TSV processing endpoint.
        
        Args:
            cancer_type_value (str): The cancer type value
            is_processed (bool): If True, returns path in PROCESSED_DATA_DIR, 
                               if False, returns path in EXTRACTED_DATA_DIR
        """
        base_dir = cls.PROCESSED_DATA_DIR if is_processed else cls.EXTRACTED_DATA_DIR
        return os.path.join(base_dir, cancer_type_value)
    
    @classmethod
    def get_cancer_type_dir_for_deseq2(cls, cancer_type_value: str, is_output: bool = False) -> str:
        """
        Get directory path for DESeq2 analysis endpoint.
        
        Args:
            cancer_type_value (str): The cancer type value
            is_output (bool): If True, returns path for output, 
                            if False, returns path for input
        """
        # Both input and output are in PROCESSED_DATA_DIR/DEGS_RESULTS_DIR
        return os.path.join(cls.DEGS_RESULTS_DIR, cancer_type_value)