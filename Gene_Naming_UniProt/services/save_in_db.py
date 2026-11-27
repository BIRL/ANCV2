import asyncio
from database.db_repositories.gene_protein_repository import GeneProteinRepository
from database.db_repositories.gene_repository import GeneRepository
from database.db_repositories.protein_repository import ProteinRepository
from database.models.gene_model import GeneCreate, GeneUpdate
from database.models.protein_model import ProteinCreate, ProteinUpdate


async def save_gene_protein_in_db_async(api_response, gdc_ensembl_id, gdc_gene_name):

    results = api_response.get("results", [])

    uniprot_gene_name = None
    uniprot_ensembl_id = None
    alternative_gene_names = []

    recommended_protein_name = None

    # Extract homo sapien entries.
    homo_entries = [
        homo_entry
        for homo_entry in results
        if homo_entry["organism"]["scientificName"] == "Homo sapiens"
    ]

    if len(homo_entries) > 0:
        try:
            # GENE
            # Extract gene name
            try:
                uniprot_gene_name = homo_entries[0]["genes"][0]["geneName"]["value"]
            except KeyError:
                uniprot_gene_name = None
                raise Exception("Gene not found in Uniprot result.")

            alternative_gene_names = []
            for homo_entry in homo_entries:

                # Extract ensemble id
                if uniprot_ensembl_id is None:
                    try:
                        cross_references = homo_entry["uniProtKBCrossReferences"]
                        for db in cross_references:
                            if db["database"] == "Ensembl":
                                for prop in db["properties"]:
                                    if prop["key"] == "GeneId":
                                        if gdc_ensembl_id == prop["value"].split(".")[0]:
                                            uniprot_ensembl_id = prop["value"].split(".")[0]
                                            break
                            if uniprot_ensembl_id:
                                break

                    except KeyError:
                        continue

                # check and ensemble id is same as requested
                if not uniprot_ensembl_id or uniprot_ensembl_id != gdc_ensembl_id:
                    raise Exception("Ensemble id not found or mismatched.")

                # Extract alternative names form all homo sapaien entries
                try:
                    alt_names = [
                        alt_name["value"]
                        for alt_name in homo_entry["genes"][0]["synonyms"]
                    ]

                    for alt_name in alt_names:
                        if alt_name not in alternative_gene_names:
                            alternative_gene_names.append(alt_name)

                except KeyError:
                    continue

            # Save gene in database if not already stored
            # check if gene is already saved
            gene_repo = GeneRepository()
            saved_gene = await gene_repo.get_gene_by_name(gene_name=gdc_gene_name)

            if saved_gene:  # update gene alredy saved in the database
                gene_to_update = GeneUpdate(
                    name=gdc_gene_name,
                    uniprot_name=uniprot_gene_name,
                    alternative_names=alternative_gene_names,
                    ensemble_id=uniprot_ensembl_id,
                )

                saved_gene = await gene_repo.update_gene(saved_gene.id, gene_to_update)
            else:  # create new gene in the database
                gene_to_save = GeneCreate(
                    name=gdc_gene_name,
                    uniprot_name=uniprot_gene_name,
                    alternative_names=alternative_gene_names,
                    ensemble_id=uniprot_ensembl_id,
                )

                saved_gene = await gene_repo.create_gene(gene_to_save)

            # PROTEIN
            # Extract protein name for each home sapien entry

            for homo_entry in homo_entries:

                try:
                    recommended_protein_name = homo_entry["proteinDescription"][
                        "recommendedName"
                    ]["fullName"]["value"]
                except KeyError:
                    recommended_protein_name = None
                    continue

                # Extract primary accession as uniport pirmary id
                try:
                    uniprot_primary_id = homo_entry["primaryAccession"]
                except KeyError:
                    uniprot_primary_id = None
                    continue

                # Extract primary accession as uniport pirmary id
                try:
                    uniprot_secondary_ids = homo_entry["secondaryAccessions"]
                except KeyError:
                    uniprot_secondary_ids = []

                # Extract alternative protein names
                alternative_protein_names = []
                try:
                    alt_names = [
                        alt_name["fullName"]["value"]
                        for alt_name in homo_entry["proteinDescription"][
                            "alternativeNames"
                        ]
                    ]

                    for alt_name in alt_names:
                        if alt_name not in alternative_protein_names:
                            alternative_protein_names.append(alt_name)

                except KeyError:
                    continue

                # Save protien in database if not saved already
                try:
                    protein_repo = ProteinRepository()
                    gene_protein_repo = GeneProteinRepository()

                    saved_protein = await protein_repo.get_protein_by_name(
                        recommended_protein_name
                    )

                    if saved_protein:  # update already saved protein
                        protein_obj = ProteinUpdate(
                            name=recommended_protein_name,
                            uniprot_primary_id=uniprot_primary_id,
                            uniprot_secondary_ids=uniprot_secondary_ids,
                            alternate_names=alternative_protein_names,
                        )

                        saved_protein = await protein_repo.update_protein(
                            saved_protein.id, protein_obj
                        )

                    else:  # Save new protien in database
                        protein_obj = ProteinCreate(
                            name=recommended_protein_name,
                            uniprot_primary_id=uniprot_primary_id,
                            uniprot_secondary_ids=uniprot_secondary_ids,
                            alternate_names=alternative_protein_names,
                        )

                        saved_protein = await protein_repo.create_protein(protein_obj)

                    # Check if relateionship between genes and protiens already exits
                    saved_gene_protien_rel = await gene_protein_repo.get_relationship(
                        gene_id=saved_gene.id, protein_id=saved_protein.id
                    )

                    # If not present already save a new relationship
                    if not saved_gene_protien_rel:
                        await gene_protein_repo.create_relationship(
                            gene_id=saved_gene.id, protein_id=saved_protein.id
                        )
                except Exception as e:
                    raise Exception(f"Error saving protien in DB")
        except Exception as error:
            raise Exception(f"Error for Gene_Id: {gdc_ensembl_id}. ERROR: {error}")


def save_gene_protein_in_db(api_response, ensembl_id, gene_name):
    return asyncio.run(
        save_gene_protein_in_db_async(api_response, ensembl_id, gene_name)
    )
