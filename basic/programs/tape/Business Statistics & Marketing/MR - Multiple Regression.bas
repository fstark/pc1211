# MR - Multiple Regression: "MR", from a Tandy tape (book "Business Statistics & Marketing")
# steps 876
# The tape's own bytes, listed by machine/tape.py: each line types back
# to exactly what the tape holds (.tap: the stream with its checksums).
10 " ":PRINT "  MULTIPLE REGRESSION"
20 PAUSE "(C)1980 TANDY CORP."
25 INPUT "# OF IV (1 OR 2) ?";M:IF M>2THEN 25
30 N=1:A=0:B=0:C=0:D=0:E=0:F=0:G=0:H=0:I=0:Y=0
35 PAUSE "SUBJECT #";USING "####";N
40 INPUT "IV#1 ?";X:GOTO 60
50 N=N-1:PRINT "# OF SUBJECTS =";N:GOTO 123
60 IF M=2INPUT "IV#2 ?";Y
90 INPUT "DV ?";Z
100 A=A+X*Y:B=B+X*Z:C=C+Y*Z
110 D=D+X^2:E=E+Y^2:F=F+Z^2
120 G=G+X:H=H+Y:I=I+Z:N=N+1:GOTO 35
123 IF M=2THEN 130
125 R=(N*B-G*I)/√((N*D-G*G)*(N*F-I*I))
127 K=(N*B-G*I)/(N*D-G*G):J=I/N-K*(G/N):GOTO 200
130 O=D-G*G/N:P=E-H*H/N:Q=F-I*I/N
140 S=A-G*H/N:T=B-G*I/N:U=C-H*I/N
150 K=(P*T-S*U)/(O*P-S*S)
160 L=(O*U-S*T)/(O*P-S*S)
170 J=I/N-K*G/N-L*H/N
180 R=(K*T+L*U)/Q
200 BEEP 3:PRINT "  STATISTICS FOLLOW"
210 PRINT "CONSTANT =";USING "#.#######^";J
220 PRINT "COEF/IV#1=";K
225 IF M=1PRINT USING "####.######";"R =";R:GOTO 250
230 PRINT "COEF/IV#2=";L
240 PRINT USING "###.######";"R SQUARE =";R
250 PRINT " PREDICTIONS FOLLOW"
260 INPUT "ENTER IV#1 ?";X:GOTO 275
270 GOTO 200
275 IF M=1LET Z=K*X+J:GOTO 300
280 INPUT "ENTER IV#2 ?";Y
290 Z=J+K*X+L*Y
300 PRINT "PRED Y =";USING "#.########^";Z
310 GOTO 260
