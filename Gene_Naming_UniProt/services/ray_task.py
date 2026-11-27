import asyncio
import ray
from tqdm import tqdm
import time
import traceback
from Gene_Naming_UniProt.service_config import CONCURRENT_REQUESTS, FILE_PATH, WAIT_TIME
from Gene_Naming_UniProt.services.send_request import send_request
from Gene_Naming_UniProt.services.save_in_db import save_gene_protein_in_db_async
from Gene_Naming_UniProt.services.helper_funcs import (
    read_falid_pending_genes,
    update_status_in_file,
)


async def fetch_and_save_gene_protien_uniprot_async(ensembl_id, gene_name, retries=0):
    try:
        api_res_json = send_request(ensembl_id, gene_name)

        await save_gene_protein_in_db_async(
            api_res_json,
            ensembl_id,
            gene_name,
        )

        return {
            "args": {"ensembl_id": ensembl_id, "gene_name": gene_name},
        }
    except Exception as e:
        error_details = traceback.format_exc()  # Get traceback details
        return {
            "error": f"{e}\nTraceback:\n{error_details}",
            "args": {"ensembl_id": ensembl_id, "gene_name": gene_name},
        }


@ray.remote
def fetch_and_save_gene_protien_uniprot(ensembl_id, gene_name, retries=0):
    try:
        return asyncio.run(
            fetch_and_save_gene_protien_uniprot_async(ensembl_id, gene_name, retries=0)
        )
    except Exception as e:
        error_details = traceback.format_exc()  # Get traceback details
        return {
            "error": f"{e}\nTraceback:\n{error_details}",
            "args": {"ensembl_id": ensembl_id, "gene_name": gene_name},
        }


# Main function to handle batching, processing, and updating the CSV
async def start_uniprot_naming_service():
    # Read the CSV file
    genes_df = read_falid_pending_genes(FILE_PATH)
    genes_df["gene_id"] = genes_df["gene_id"].apply(lambda x: x.split(".")[0])

    completed_genes = 0
    Failed_genes = 0
    total_ids = len(genes_df)
    porgress_bar = tqdm(total=total_ids, desc="Processing Genes")
    porgress_bar.set_postfix({"Processed": completed_genes, "Failed": Failed_genes})

    for i in range(0, total_ids, CONCURRENT_REQUESTS):
        batch = genes_df.iloc[i : i + CONCURRENT_REQUESTS, [0, 1]]

        process_gene_tasks = [
            fetch_and_save_gene_protien_uniprot.remote(row["gene_id"], row["gene_name"])
            for _, row in batch.iterrows()
        ]

        while process_gene_tasks:
            done, process_gene_tasks = ray.wait(process_gene_tasks, num_returns=1)

            result = ray.get(done[0])

            if "error" in result:
                await update_status_in_file(
                    file_path=FILE_PATH,
                    gene_name=result["args"]["ensembl_id"],
                    new_status="Fails",
                    details=result["error"],
                )

                tqdm.write(f"Error: {result['error']}")

                Failed_genes += 1

            else:
                await update_status_in_file(
                    file_path=FILE_PATH,
                    gene_name=result["args"]["ensembl_id"],
                    new_status="Completed",
                )

                completed_genes += 1

            porgress_bar.set_postfix(
                {"Processed": completed_genes, "Failed": Failed_genes}
            )
            porgress_bar.update(1)

        # Wait before sending the next batch
        if i + CONCURRENT_REQUESTS < total_ids:
            time.sleep(WAIT_TIME)
