# Addendum 2 (2026-12-11, after the first comparison, before the second read of the insurer file)

The first comparison matched insurer rows to hospitals only by the EIN in the hospital's file name. It found facility
(institutional) rows for 2 of 15 EINs. Facility contracts are often listed under the hospital's organisation NPI with another
TIN, and one EIN can cover several facilities. So the second read also matches by NPI, and records which NPI and business name
each matched row carries.

Hospital NPIs (stage N, committed before the insurer file is read again):
- Source: the federal NPI registry (NPPES API, npiregistry.cms.hhs.gov), organisation records (NPI-2).
- Query per location: taxonomy "General Acute Care Hospital", the location's city and state (listed in
  scripts/insurer_rates.py LOCATION_CITY; city and state are the hospital's own published address).
- Kept: records whose organisation name, or other name, contains at least one distinctive word of the location name
  (four letters or more, not one of: hospital, medical, center, centre, health, healthcare, care, university, county, valley,
  memorial, regional, community, system, campus, the, and). Every kept and dropped record is listed in hospital-npis.json.

Second read (stage B2): the same insurer file, rows kept when a provider group lists one of the hospitals' EINs or one of
the kept NPIs. For institutional rows, each NPI carried is looked up in NPPES and its name, taxonomy and city recorded.

Comparison: for each location, insurer rows matched through its own NPI are used; rows matched only through the EIN are kept
in a separate column and counted separately. The outcome categories and tolerance are those of DEFINITION.md.
