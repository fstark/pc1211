# STROKE: "STROKE", from a Tandy tape (book "Golf Scoring & Handicapping")
# steps 677
# The tape's own bytes, listed by machine/tape.py: each line types back
# to exactly what the tape holds (.tap: the stream with its checksums).
1 " "PAUSE "STROKE CONTROL":PAUSE "COPR. 1982 TANDY CORP."
2 "L"INPUT "LOAD TAPE, PRESS ENTER";A$
3 INPUT #"G"
10 "C"INPUT "PLAYER? ";A$:GOTO 12
11 GOTO 10
12 B=5
13 IF A$=A$(B)THEN 20
14 IF B<8LET B=B+1:GOTO 13
15 BEEP 1:GOTO 10
20 PRINT "PLAYER: ";A$:PRINT "COURSE: ";Q$:PRINT "PAR: ";D:PRINT "CRS RATING: ";A(112)
21 B=B+4:PRINT "HDCP: ";A(B):B=B+4:PRINT "STROKES: ";A(B):B=B-8
22 PRINT " ":PRINT " HOL PAR STR CON":PRINT " "
30 IF A(B+4)<=0LET A(113)=18:A(114)=1:GOTO 33
31 A(114)=INT ((A(B+4)/18+2):A(113)=A(B+4)-18*(A(114)-2)
33 A(115)=0
40 FOR A=1TO U:C=17+5A:A(116)=A(C):A(117)=A(C+B-4):C=A(117)-A(116)
41 IF (C<A(114))+(A(113)=0)THEN 50
44 IF C>A(114)LET C=A(114)
45 A(113)=A(113)-1
47 C=A(116)+C:A(115)=A(115)+C:USING "####":PRINT A;A(116);A(117);C:NEXT A:GOTO 60
50 IF C>A(114)-1LET C=A(114)-1
51 GOTO 47
60 USING :A=A(115)-A(112):PRINT "TOTAL DIFF ";A
