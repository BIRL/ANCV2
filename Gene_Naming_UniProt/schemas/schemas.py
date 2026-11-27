class UniprotApiResponse:
    def __init__(
        self, ensemble_id, gdc_gene_name, jsonResponse=None, error=False, errorMsg=None
    ):
        self.ensembl_id = ensemble_id
        self.gdc_name = gdc_gene_name
        self.json_res = jsonResponse
        self.error = error
        self.errorMsg = errorMsg

    def __repr__(self):
        return (
            f"APIResponse(url={self.url}, status_code={self.status_code}, "
            f"json_response={self.json_res}, error={self.error})"
        )

    def to_dict(self):
        """Convert the object to a dictionary."""
        return {
            "url": self.url,
            "status_code": self.status_code,
            "json_response": self.json_res,
            "error": self.error,
            "params": self.params,
        }


class CustomException(Exception):
    def __init__(self, message, gene_id, gene_name):
        super().__init__(message)
        self.gene_id = gene_id
        self.gene_name = gene_name
