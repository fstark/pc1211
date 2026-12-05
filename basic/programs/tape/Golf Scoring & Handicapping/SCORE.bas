# SCORE: "SCORE", from a Tandy tape (book "Golf Scoring & Handicapping")
# steps 501
# The tape's own bytes, listed by machine/tape.py: each line types back
# to exactly what the tape holds (.tap: the stream with its checksums).
1 " "PAUSE "SCORE":PAUSE "COPR. 1982 TANDY CORP."
10 "L"INPUT "LOAD TAPE, PRESS ENTER ";A$
11 INPUT #"G":END
20 "F"PRINT "COURSE: ";Q$:PRINT "DATE: ";R$:PRINT "GAME I.D.: ";S$:END
30 "G"PRINT "GAME SUMMARY":PRINT " ":PRINT "COURSE: ";Q$:PRINT "PAR: ";D:PRINT "RATING: ";A(112)
31 PRINT "DATE: ";R$:PRINT "GAME: ";S$
32 PRINT " ":PRINT "PLAYERS, HDCPS":FOR A=5TO 8:IF A$(A)="#"THEN 34
33 B=A+4:PRINT A$(A);" ";A(B):NEXT A
34 FOR A=1TO U:PRINT " ":B=17+5A:PRINT "HOLE ";A;" PAR ";A(B):FOR B=5TO 8:IF A$(B)="#"THEN 36
35 C=13+5A+B:PRINT " ";A$(B);" ";A(C):NEXT B
36 NEXT A:PRINT " ":FOR A=5TO 8:IF A$(A)="#"LET A=8:NEXT A:END
37 C=A+8:B=A(C)-A(A+4):PRINT A$(A);" ";A(C);" (";B;")":NEXT A
