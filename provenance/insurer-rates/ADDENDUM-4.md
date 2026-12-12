# Addendum 4 (2026-12-12, before any of these files is read)

The Choice Plus file read so far ("Choice-Plus_8", 9.3 GB) carries facility (institutional) dollar rates for 2 of the 30
hospital locations. To see whether UnitedHealthcare posts the other hospitals' facility rates in other commercial network
files, two more files are read with the same reader and the same rules (Addendum 2 and 3), one run each:

- 2026-12-01_UHIC_Insurer_Choice-Plus_C2_in-network-rates.json.gz (15.2 GB): the other Choice Plus file in the directory.
- 2026-12-01_UnitedHealthcare-Insurance-Company_Insurer_PPO-00_P3_in-network-rates.json.gz (15.6 GB): the largest commercial
  PPO network file (the posting entity "UnitedHealthcare Insurance Company" is the one already read for Choice Plus).

Hospital NPIs are taken from the hospital-npis.json committed on 2026-12-11; NPPES is not queried again. Each file's result is
written to its own data/insurer-rates/ file. Hospital names stay out of the repository, as before.
