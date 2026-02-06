## Writeup (please keep this short)

We’re evaluating how you think, communicate, and make tradeoffs. Bullet points are great.

Aim for ~1–2 pages.

---

## 1) What did you build?

Describe your pipeline flow at a high level (inputs → processing → outputs).

**Answer:**

* Mappings were turned into dictionaries in JSON structure for readability manually. I can quickly also read the csv and load the data model
* Pydantic was used to define Data Models and apply the transformations. There are two pydantic classes to distinguish the Models States between at Read, and then add Transform/Mapping
* etl.py defines a class structure to organize the ETL in a Reader Class, Writer Class, and Ingest Class


I specifically took more time to define the ETL class rather than create a bunch of functions to run linearly in __main__.py. The point is to make ETL readable, scalable, and systemic and stray away from a pipeline that runs code line-by-line in a notebook style

By making use of classes, the ETL is broken into parts this means
    * The ETL is more readable. It is broken into parts so the user can understand the transformation at states
    * The ETL can be extended - easier to pinpoint where changes need to occur (i.e new schemas, new stores)
    * The ETL follows a format. There's no individual line-by-line structure per data pipeline where one needs to code line by line - there is structure across SightlineOS ingestions.
    * The ETL can be extended - these classes are meant to be subclassed and methods overriden. That's why they have **kwargs as an argument. This way you extend the base model and can add your own specific methods that may require specific params. 

If you were to productionalize this further, if Sightline OS's dataLake grows and needs multiple paths to ingest from, parquet files, more complex transformations
    * Each ingestion can be written in a config.yaml
    * The Reader/Writer/ETL classes read keys of the config.yaml and load them in. You have a config to know more organizationally where data is coming from and coming out of
    
    ```
    reader:
        path: s3_path/first/data
        format: parquet
        schema: schemas/read_schema
        env:
            - ENVVAR1: VAl1
            - ENVVAR2: VAL2
    writer:
        path: s3_path/write_data/
        format: csv
        schema: schemas/write_schema
        env: 
            -ENVVAR3: VAL3
            -ENVVAR3: VAL4
    ```

---

## 2) What output did you produce?

What tables did you create in `output/warehouse.duckdb`? For the key output table(s), state:

- what each row represents (in plain English)
- primary keys / natural keys you rely on
- any important assumptions

**Answer:**

I was able to write the mapped/normalized data to /processed for the csvs - I didn't have time to setup the output/warehosue.duckdb.

For the most part, I didn't filter the final schema. 

* I was told to put in a primary_key in instructions, I just used uuid. You could also append cols to make a unique identifier
* I put in the joined files from mapping (store_id) and confirmed data in distributors_mapping
* On write, I added ingest_date from the argparse in the CLI. That way if you wanted to overwrite the data, you have a key of what rows to delete on

- Includes bare minimum which has README.md's
    - `org_id`
    - `business_date` (a date you choose for reporting; explain whether you use invoice date vs delivery date)
    - `store_id` (a stable store identifier; if you can’t map it, use a consistent placeholder and explain it)
    - `item_number` (the item identifier from the file; keep it consistent across runs)
    - `quantity` (numeric)
    - `spend_usd` (numeric)
“How much did we buy (quantity + spend) per day, per store, per item?”
Answer:
```
SELECT business_date, store_id, item_number, sum(spend_usd * quantity)
FROM DUCKDB.WAREHOUSE
GROUP BY 1,2,3
```

I would set it up as a class and embed the DB write into the Writer() class.
    * I would do an "INSERT ROWS INTO warehouse.db ()" 
    * If --append=False I would do a "DELETE ROWS FROM DB WHERE INGEST_DATE='2026-01-23' where ingest_date is from --input

---

## 3) Incremental + idempotent behavior

Assume files arrive in two steps:

- `raw_input_20260123` first
- then `raw_input_20260124` (includes corrections + new data)

Explain:

- how you avoid double-counting on re-run
- how you handle late-arriving corrections (what is “latest wins”, and what key/grain makes that safe?)
- what happens if the *same filename* is resent with different content (even if you didn’t implement it)

**Answer:**
* The ingest date so if --append=False, then it overwrites on the ingestion_date
* The late arriving corrections can be rerun - you can manually remove the old data. You can also add a param to specify the new file to read from
* For the `same filename` In this example, there's no lookback and the data didn't get moved to remove. 
    * Bucket trigger to run a Lambda fixes this
    * Manually, you move the data to another path. You can set alerts if an already processed file exists

---

## 4) Data quality decisions

List 5–10 concrete data issues you saw in the raw inputs and how you handled each:

- reject vs quarantine vs “allow with warning”
- how you made issues debuggable (file/row pointers, issue types, severity, etc.)

**Answer:**

My notes on scratchpatch:
```
I have to account for the schema drift
* I logged a warning for a fake date row (2026-01-35)

Define the Pydantic data model
Check the Schema
For each row
	* Apply the UOM Change values on uom
	* Apply the date formatting on invoice_date, delivery_date
	* Remove the dollar from unit_price and extended_price
```

AI's notes from prompt `What data quality issues exist in the csv and what did i do to fix them`
```
1. Inconsistent date formats
  - Issue: Dates come in as 2026-01-05, 2026/01/05, 01-05-2026
  - Fix: parse_date() in utils.py normalizes all to YYYY-MM-DD

2. Invalid dates
  - Issue: Bad data like 2026-01-35 (day 35 doesn't exist)
  - Fix: ValidationError handling in Reader.read_csv() skips invalid rows and logs them

3. Inconsistent store codes
  - Issue: NYC001 vs NYC-001 vs nyc001
  - Fix: strip_to_alnum() normalizes to lowercase alphanumeric (nyc001) before mapping lookup

4. Inconsistent UOM values
  - Issue: EA, EACH, ea, LB, LBS, CS, CASE
  - Fix: normalize_uom() validator maps variants to canonical values via UOM_MAPPING

5. Price formatting with symbols
  - Issue: Values like $1,234.56 or $10.99
  - Fix: normalize_numbers() uses re.sub(r'[^\d.\-]', '', v) to keep only digits, decimals, negatives

6. Commas in numbers
  - Issue: Quantities like 1,000
  - Fix: Same normalize_numbers() regex strips commas

7. Empty numeric fields
  - Issue: Empty strings for extended_price
  - Fix: normalize_numbers() returns "0" for empty strings

8. Unknown distributors
  - Issue: Distributor codes not in mapping
  - Fix: Logs warning but continues processing (doesn't fail)
```

---

## 5) Client-facing: onboarding questions + debug playbook

Pretend you’re leading the customer implementation call.

### A) Questions you’d ask (8–12)

Examples: “What does delivery_date mean?”, “How are corrections sent?”, “What store identifier is canonical?”, “Do you have a store master / item master?”, etc.

**Answer:**
* how are you sending this (csv manually, schematically)
* what criteria do we have
* what deliveries and invoices are there, are there anything to join
* are there any unique identifiers I can know

### B) Debug playbook (when numbers don’t match)


**Answer:**
How would you trace a discrepancy from raw file → staged/model → final spend table? What queries/steps would you run?
* Inline code
* DQ Checks
* Deduplication
* Dead letter queue


### C) Explain 3 concrete issues from this dataset to a non-technical stakeholder

Pick 3 issues you actually observed (aliases, missing fields, corrections, negative qty, schema drift) and explain:

- what happened
- how it impacts reported spend
- what you did (or would do) to make it safe

**Answer:**
Mostly manual data
* Manual data entry, file names are inconsistent
* Any false dates will not be mapped to the final data. Since invoices are large items that can be grouped, they are missing a lot
* Need to keep join keys most specific
* Are there ways we can generate the data on your end? We want to automate as much human things out as possible

---

## 6) If this were production (brief)

What would you do next with more time? (orchestrator, storage layout, monitoring/alerts, scaling/cost, tests)

**Answer:**

* Run this as a client (EC2) looking for messages or package into lambdas
* Create the config.yaml model so it's easier to read different pipeline deployments
* On bucket delivery, have a bucket trigger set to fire the lambda and run 
* add slack logging, dq logging, alerting
* Create timed functions or cron on EC2 to check and alert for deliveries, what arrived, what didn't arrive
* Have persisted RDBs - the mappings are relatively easier to read in SQL joins
* Host code in Github, add in CICD for checks and packaging into lambda for deployment
* I wanna setup Airflow for professional data orchestration

