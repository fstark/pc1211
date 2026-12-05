# PLAY: "PLAY", from a Tandy tape (book "Golf Scoring & Handicapping")
# steps 709
# The tape's own bytes, listed by machine/tape.py: each line types back
# to exactly what the tape holds (.tap: the stream with its checksums).
1 " "PAUSE "PLAY":PAUSE "COPR. 1982 TANDY CORP."
2 FOR A=5TO 8:B=A+4:A(B)=0:A$(A)="#":INPUT "NAME? ";A$(A),"HDCP? ";A(B):GOTO 4
3 A=8
4 NEXT A
5 "N"U=18:INPUT "COURSE? ";Q$,"HOLES? ";U,"RATNG? ";A(112),"GAME ID? ";S$,"DATE? ";R$
6 M=0:N=M:O=M:P=M:FOR A=23TO 107STEP 5:FOR B=ATO A+3:A(B)=M:NEXT B:NEXT A:END
10 "M"A=0:INPUT "HOLE? ";A:IF (A>0)*(A<=U)THEN 12
11 GOTO 10
12 B=17+5A:PRINT "HOLE ";A;" PAR NOW ";A(B)
13 D=D-A(B):INPUT "NEW PAR? ";A(B)
14 D=D+A(B):PRINT "COURSE PAR NOW ";D
15 FOR C=5TO 8:IF A$(C)="#"LET C=8:GOTO 20
16 B=13+5A+C:PRINT A$(C);" ";A(B);" FOR HOLE ";A
17 A(C+8)=A(C+8)-A(B)
18 INPUT "NEW SCORE? ";A(B)
19 A(C+8)=A(C+8)+A(B):B=C+8:PRINT A$(C);" GAME TOTAL ";A(B)
20 NEXT C:END
30 "H"A=0:INPUT "HOLE? ";A
31 IF (A<1)+(A>U)END
32 B=17+5A:PRINT "PAR ";A(B):FOR B=5TO 8:IF A$(B)="#"LET B=8:NEXT B:END
33 C=13+5A+B:PRINT A$(B),A(C)
34 NEXT B:END
40 "S"PRINT #"G":END
41 "L"INPUT #"G"
