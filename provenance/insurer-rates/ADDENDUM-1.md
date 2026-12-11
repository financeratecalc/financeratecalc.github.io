# Addendum 1 (2026-12-11, after stage A, before any rate file is read)

Stage A listed 801 insured in-network files. The registered choice rule (insured files naming a target state, smallest first)
picks telehealth, transplant-centre, acupuncture and vision networks: files with no hospital facility rates, so they cannot answer
the question. The rule is replaced, before stage B, by:

- Stage B reads one file: UnitedHealthcare's Choice Plus network file (network "Choice-Plus_8"). The 25 insured entities that
  post a Choice Plus file all post it at the same size (9,333,792,145 to 9,333,792,221 bytes), so it is one national network;
  the file posted under "UnitedHealthcare-Insurance-Company" is read.
- On the hospital side, UnitedHealthcare rows whose plan name names Medicare, Medicaid, a community plan, a special needs plan,
  CHIP or an exchange product are left out, since Choice Plus is a commercial network. All other UnitedHealthcare commercial rows
  are kept and their plan names shown as posted.
- Before the full read, stage B0 reads only the first bytes of that file to see its layout. B0 reads no rates for the comparison.
