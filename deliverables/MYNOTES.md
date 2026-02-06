* I edited the scaffolding to give me the raw_input and append (since it's something executed by the CLI, it's sensible I can get the params)
	* Otherwise its stateless - I would automatically just go into the entire data/s3/ path and take all csv files
	* If append=True, i'd have to go into my output, filter out the existing dates (or files parsed) and then get the difference
    
* I didn't have time to go through the DuckDB work. I would set it up and do an INSERT ROWS INTO DB SCHEMA. I would do a "DELETE ROWS FROM DB WHERE INGEST_DATE='2026-01-23' before inserting if --append=False.

* As I went through the code and documented the functions here's some things I noticed I need to fix
	* For better normalization - I should probably process joins better. In model.py:enrich_store_fields, I strip the store_code as a key to account for imperfections. If the input value was bad like NYC001 rather than NYC-001 it would join - I just need to add it back in
	* I had business_date be invoice date, and then added a separate ingest_date that is pulled directly from the argparse. Many dates, but keeping all 3 to visualize potentially different date granularities
	* I put in something in model:enrich_distributor_field where if it wasn't in the distribution_mapping, I just printed a "unknown distrubtor"
		* This is a flag, need to send it to dead letter queue or make note that its an improper entry
		* This applies for all mappings or joins - if it isn't within a fixed list, make note of it

* It looks like from the --append mode, it doesn't delete the workspace. I had it function where append mode where it would look through all the read in data, and then look specification for the same date (i.e --raw_input_20260123 --append meant it didn't reset the workspace, and then only looked for input files that were in 2026-01-23. There seems to be a date mismatch since that folder has data from 2026-01-05. I can change the function to take everything in if needed)

* I didn't move data from /pending into /processed. Generally, you want to keep a record still of the kept data. 

