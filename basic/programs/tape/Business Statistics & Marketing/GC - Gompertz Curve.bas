# GC - Gompertz Curve: "GC", from a Tandy tape (book "Business Statistics & Marketing")
# steps 649
# The tape's own bytes, listed by machine/tape.py: each line types back
# to exactly what the tape holds (.tap: the stream with its checksums).
10 " ":PRINT "GOMPERTZ CURVE ANALYSIS"
20 PAUSE "(C)1980 TANDY CORP."
30 M=26:INPUT "TOTAL N ?";N:IF N/3=INT (N/3)THEN 50
40 PRINT "N MUST BE MULTIPLE OF 3!":GOTO 30
50 N=N/3:FOR K=1TO 3:PAUSE "DATA SET #";USING "####";K
60 FOR J=1TO N:PAUSE "VALUE #";J:M=M+1:INPUT A(M)
70 NEXT J:NEXT K
80 PAUSE "ALL DATA ENTERED"
90 X=0:Y=0:Z=0:FOR J=1TO N:X=X+LOG (A(26+J)):NEXT J
100 FOR J=N+1TO 2*N:Y=Y+LOG (A(26+J)):NEXT J
110 FOR J=2*N+1TO 3*N:Z=Z+LOG (A(26+J)):NEXT J
120 C=((Z-Y)/(Y-X))^(1/N)
130 B=(Y-X)*(C-1)/((C^N-1)*(C^N-1))
140 A=(X-(Y-X)/(C^N-1))/N
143 S=0:FOR J=0TO 3*N-1:T=10^(A+B*C^J):U=(A(J+27)-T):S=S+U*U:NEXT J:S=√(S/(3*N-2))
145 BEEP 3:PRINT USING "#.######^";"S.E. EST =";S
150 PRINT "LOG A =";A:PRINT "LOG B =";B:PRINT "C =";C
160 PAUSE "PROJECTIONS FOLLOW"
170 INPUT "INDEX # ?";D:E=10^(A+B*C^D):GOTO 180
175 GOTO 145
180 PRINT "PROJ Y =";E:GOTO 170
