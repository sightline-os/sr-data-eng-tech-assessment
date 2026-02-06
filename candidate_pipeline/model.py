import re
import uuid
from datetime import date

from dateutil import parser
from pydantic import BaseModel, Field, field_validator, model_validator

from candidate_pipeline.configs.uom import UOM_MAPPING
from candidate_pipeline.configs.mappings import STORE_CODE_MAPPINGS, DISTRIBUTORS_MAPPING
from candidate_pipeline.utils import parse_date, strip_dollar, strip_to_alnum


class InvoiceRow(BaseModel):
    primary_key: str = Field(default_factory=lambda: str(uuid.uuid4()))
    invoice_id: str
    invoice_date: str
    delivery_date: str
    store_code: str
    distributor_code: str
    item_number: str
    item_description: str
    uom: str
    quantity: float
    unit_price: float
    extended_price: float | None = None

    @field_validator("invoice_date", "delivery_date", mode="before")
    @classmethod
    def normalize_date(cls, v: str) -> str:
        """
        Parse dates into YYYY-MM-DD format
        """
        return parse_date(v)

    @field_validator("quantity", "unit_price", "extended_price", mode="before")
    @classmethod
    def normalize_numbers(cls, v: str) -> str:
        """
        All empty strings turn to 0
        Otherwise remove any numbers that aren't '.' or '-'
        Keeps decimal and negatives. Removes things like $ symbols
        """
        if isinstance(v, str) and v.strip() == "":
            return "0"
        if isinstance(v, str):
            return re.sub(r'[^\d.\-]', '', v)
        return v

    @field_validator("uom", mode="before")
    @classmethod
    def normalize_uom(cls, v: str) -> str:
        """
        Apply to UOM mapping
        """
        mapping = UOM_MAPPING.get(v)
        if mapping is None:
            raise ValueError(f"Unknown UOM: {v!r}")
        return mapping["canonical_uom"]


class InvoiceRowTransformed(InvoiceRow):
    store_id: str | None = None
    store_name: str | None = None
    timezone: str | None = None
    distributor_name: str | None = None
    business_date: str | None = None

    @model_validator(mode="after")
    def enrich_store_fields(self):
        """
        Add in the join on UOM key. To keep data normalized
        """
        key = strip_to_alnum(self.store_code)
        mapping = STORE_CODE_MAPPINGS.get(key)
        if mapping:
            self.store_id = mapping.get("store_id")
            self.store_name = mapping.get("store_name")
            self.timezone = mapping.get("timezone")
        return self

    @model_validator(mode="after")
    def enrich_distributor_fields(self):
        """
        Add in the distributor code
        """
        if self.distributor_code not in DISTRIBUTORS_MAPPING:
            print(f"Unknown distributor: {self}")
        self.distributor_name = DISTRIBUTORS_MAPPING.get(self.distributor_code)
        return self

    @model_validator(mode="after")
    def set_business_date(self):
        """Set business_date as invoice_date"""
        self.business_date = self.invoice_date
        return self