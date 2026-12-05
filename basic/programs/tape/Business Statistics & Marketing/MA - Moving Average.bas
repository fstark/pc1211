# MA - Moving Average: "MA", from a Tandy tape (book "Business Statistics & Marketing")
# steps 491
# The tape's own bytes, listed by machine/tape.py: each line types back
# to exactly what the tape holds (.tap: the stream with its checksums).
10 " ":PRINT "     MOVING AVERAGE":PAUSE "(C)1980 TANDY CORP.":N=14
20 N=N+1:K=N-14:PAUSE USING "####";"DATA VALUE #";K
30 INPUT A(N):GOTO 20
40 N=N-15:PRINT "# OF VALUES =";N
50 INPUT "# ITEMS IN AVG ?";M:K=N-M+1:GOTO 57
55 GOTO 10
57 IF M>NTHEN 50
58 FOR I=75TO 75+N:A(I)=0:NEXT I
60 FOR J=1TO K:FOR I=JTO J+M-1:A(J+74)=A(J+74)+A(I+14):NEXT I:NEXT J
70 I=1:IF M/2<>INT (M/2)THEN 90
75 IF M=NTHEN 90
80 I=2:K=K-1:FOR J=1TO K:A(J+74)=A(J+74)+A(J+75):NEXT J
90 FOR J=1TO K:A(J+74)=A(J+74)/M/I:NEXT J:BEEP 3:PRINT " MOVING AVERAGES FOLLOW"
100 FOR J=1TO K:C=J+M-1:PRINT "AVG FOR ITEM #";USING "####";C
110 PRINT USING ;A(J+74):NEXT J:GOTO 50
200 PRINT "TOO MUCH DATA!":GOTO 10
