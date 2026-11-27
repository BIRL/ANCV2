Here's a well-structured `README.md` tailored for your Over-Representation Analysis (ORA) pipeline:

---

## 🧬 Over-Representation Analysis (ORA) Pipeline

This repository implements a modular and scalable Over-Representation Analysis (ORA) pipeline designed to identify statistically enriched biological pathways from input gene lists. It supports gene set libraries such as **MSigDB** and **Enrichr**, with files hosted and fetched from **Supabase** storage.

---

### 📌 Features

- ✅ Supports **GMT** and **TXT** gene set libraries  
- ✅ Fetches files dynamically from Supabase Storage  
- ✅ Extracts and classifies gene sets (upregulated, downregulated, tumor suppressor, etc.)  
- ✅ Performs ORA using the **hypergeometric test**  
- ✅ Adjusts p-values using **Benjamini-Hochberg (FDR)** correction  
- ✅ Filters based on:
  - Adjusted p-value threshold
  - Minimum and maximum gene overlap size
  - Species (filters out mouse/rat pathways)
- ✅ Generates:
  - Detailed enrichment results
  - Enriched pathway → gene mapping
  - Unique list of genes involved in enriched pathways

---

### 📁 Project Structure

| Module | Description |
|--------|-------------|
| `build_annotations()` | Parses GMT/TXT files and builds gene-to-pathway mappings |
| `extract_gene_sets()` | Categorizes input genes based on their biological source |
| `read_background_gene_set()` | Loads the background gene set (e.g., all protein-coding genes) |
| `ora_analysis()` | Core enrichment logic: statistical testing, filtering, and enrichment metrics |
| `process_single_library()` | Wrapper to analyze a single gene set library |
| `run_ora_analysis()` | Orchestrates enrichment over multiple libraries |
| `generate_pathway_info_from_enriched_df()` | Generates expanded gene list per enriched pathway |
| `generate_unique_node_list_df()` | Summarizes all enriched genes and the libraries they belong to |

---

### 🔢 Input Format

**Input DataFrame (nodes_to_enrich_df)** should contain:

| Node List / Gene Name | Source / Node Source     |
|-----------------------|--------------------------|
| `TP53`                | `DEGs_Upregulated`       |
| `BRCA1`               | `Tumor_Suppressor`       |
| ...                   | ...                      |

Gene classification is inferred based on keywords in the `Source` column:
- `DEGs_Upregulated`, `DEGs_Downregulated`
- `Tumor_Suppressor`, `Oncogene`, `Driver`
- Any other source → `General`

---

### 🧪 Enrichment Logic Overview

1. **Filter pathways** by:
   - Total size (i.e., number of background genes)
   - Overlap with user input (`minGSSize <= overlap <= maxGSSize`)
2. **Compute enrichment** using:
   - Hypergeometric test (`scipy.stats.hypergeom`)
   - P-value adjustment (`fdr_bh`)
3. **Enrichment metrics** computed:
   - `GeneRatio`, `BgRatio`, `FoldEnrichment`, `OddsRatio`, `zScore`
4. **Filter enriched pathways** by:
   - Adjusted p-value (≤ 0.05)
   - Species exclusion (remove mouse/rat pathways)

---

### ⚙️ Configuration Parameters

| Parameter | Description |
|----------|-------------|
| `minGSSize` | Minimum overlap with input gene list |
| `maxGSSize` | Maximum overlap with input gene list |
| `padjust_threshold` | Maximum adjusted p-value to consider a result significant |
| `library_type` | Enum: `MSigDB` or `Enrichr` |
| `library_files` | List of gene set libraries to use (file names without extension) |

---

### 📤 Output

Results are returned as three pandas DataFrames per library:

1. **`detailed_enrichment`**  
   Contains pathway-level enrichment results (with p-values, gene counts, ratios, etc.)

2. **`pathway_info`**  
   Maps each enriched pathway to the complete list of associated genes

3. **`summary`**  
   Unique list of genes involved in enrichment along with associated libraries

---

### 📦 Dependencies

- `pandas`
- `numpy`
- `scipy`
- `statsmodels`
- `requests`
- `fastapi` (for API exceptions)
- Custom modules: `supabase_services`, `file_paths_enum`, `enums`

---

### 📌 Future Enhancements (Optional)

- Allow users to select species for inclusion/exclusion
- Add pathway description/title (`PATHID2NAME`)
- Support other gene set formats (e.g., JSON)
- Add visualization support (bar plots, dot plots)

---

Let me know if you'd like a shorter or longer version, or if you want it formatted for a specific platform (e.g., GitHub, internal docs, API docs).