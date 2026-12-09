import sys
sys.path.insert(0, "/home/claude/mmt/backtest/onr")
import prep_fresh as P
P.NQ_FROM = "2018-11-25 18:00"   # the first full session of the NQ 1-minute export (Sunday Nov 25 2018)
U = "/mnt/project-files/uploads/hearth/"
P.main("/home/claude/data_ext", [U + "c1727cd6-ab08-4e3a-9879-9a6004aa1885", U + "6cd4a8c0-1a58-4751-9c42-694c609ef43a"],
       [U + "02fe2c88-7ab8-42a7-b2af-d4a9026ee523", U + "9dcb43ce-7511-4788-be73-a2311214aefe"])
