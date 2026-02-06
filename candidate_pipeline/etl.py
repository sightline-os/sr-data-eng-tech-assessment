from __future__ import annotations
import csv
import datetime
import os
from pydantic import BaseModel, ValidationError
from candidate_pipeline.model import InvoiceRow, InvoiceRowTransformed
from candidate_pipeline.configs.mappings import DISTRIBUTORS_MAPPING


class ETL():
    """
    Layer that executes ETL. Reads from reader, runs a transformation, runs the writer
    """
    def __init__(self, reader: Reader, writer: Writer):
        self.reader = reader
        self.writer = writer
        self.transform_model = InvoiceRowTransformed

    def transform(self, df, **kwargs):
        """
        Can be overridden
        """
        transformed_df = []
        for invoice_row in df:
            # Check if the distributor code exists in distributors.csv. (This can also be done in the model.py)
            # InvoiceRowTransformed has the store mappings to join store_id, and add in distributor code
            if invoice_row.distributor_code not in DISTRIBUTORS_MAPPING:
                print(f"Unknown distributor: {row}")
            else:    
                transformed_row = self.transform_model(**invoice_row.model_dump())
                transformed_df.append(transformed_row)
        return transformed_df

    def run(self, **kwargs):
        # Note, you should do an overwrite mode. You should delete any paths from S3/DB with existing ingest_date
        read_df = self.reader.run()
        print("TRANSFORM: RUNNING")
        df = self.transform(read_df, **kwargs)
        print("TRANSFORM: FINISHED")
        self.writer.run(df)


class Reader():
    """
    Reader Class - Breaks Read steps into here. Can be subclassed for templating
    """
    def __init__(self, read_path):
        """
        read_path - relative path of csv (simulate s3Path)
        """
        self.read_path = read_path
        self.model = InvoiceRow

    def read_csv(self) -> list[BaseModel]:
        """Read a CSV invoice file, validate against schema, and return rows."""
        print(f"Reading from: {self.read_path}")
        with open(self.read_path, newline="") as f:
            reader = csv.DictReader(f)
            # 1. Pydantic can check schema. Just raising here if there is any other validation nec.
            # 2. Can check for duplicates as you loop. Just declare a set and append it with a unique-key
            # 3. Pydantic will do mappings/validations - see model.py
            df = []
            errors = []
            for i, row in enumerate(reader):
                try:
                    record = self.model(**row)
                    df.append(record)
                except ValidationError as e:
                    errors.append((i + 2, row, e))  # +2 for 1-indexed + header row
            if errors:
                print(f"  Skipped {len(errors)} invalid row(s):")
                for line_num, row, err in errors:
                    print(f"    Line {line_num}: {err.errors()[0]['msg']}")
        return df
    
    def run(self):
        print("READER: RUNNING")
        read_df = self.read_csv()
        print("READER: FINISHED")
        return read_df

class Writer():
    """
    Writer class here. 
    Can be subclassed, and extended to also do a duckdb write.
    """
    def __init__(self, write_path, ingest_date):
        """
        write_path - the relative path to write to (simulate s3path)
        ingest_date - day from argsparse for the ingestion (delivery date from client)
        """
        # If you have multiple schemas to read into, you can declare and then them here
        self.write_path = write_path
        self.model = InvoiceRow
        self.ingest_date = ingest_date

    def add_ingest_date(self, df, **kwargs):
        rows_out = []
        for row in df:
            ingest = row.model_dump()
            ingest["ingest_date"] = self.ingest_date
            rows_out.append(ingest)
        return rows_out
    
    def write(self, df, **kwargs):
        """
        write the csv to the write_path
        """
        if not df:
            raise ValueError("Empty DF - check to see if this is the case")

        print(f"Writing to: {self.write_path}")
        with open(self.write_path, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=df[0].keys())
            writer.writeheader()
            writer.writerows(df)
        return
            
    def run(self, df, **kwargs):
        """
        can be overriden
        """
        print("WRITER: RUNNING")
        df_add = self.add_ingest_date(df)
        self.write(df_add)
        print("WRITER: FINISHED")
