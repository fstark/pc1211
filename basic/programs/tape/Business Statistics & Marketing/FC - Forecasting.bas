# FC - Forecasting: "FC", from a Tandy tape (book "Business Statistics & Marketing")
# steps 459
# The tape's own bytes, listed by machine/tape.py: each line types back
# to exactly what the tape holds (.tap: the stream with its checksums).
10 " ":PRINT "      FORECASTING"
20 PAUSE "(C)1980 TANDY CORP."
100 J=30:INPUT "FIRST VALUE ?";A(J)
110 J=J+1:K=J-29:PAUSE USING "####";"VALUE #";K:INPUT A(J):GOTO 110
120 N=J-30:PRINT "# OF VALUES =";USING "####";N
130 E=0:F=0:G=0:H=0:I=0
140 FOR K=1TO N:J=K+29:X=K-1:E=E+X:H=H+A(J)
150 G=G+X*A(J):F=F+X^2:I=I+A(J)^2:NEXT K
160 M=(G*N-H*E)/(F*N-E*E):D=H/N-M*E/N
165 BEEP 3:S=√((I-D*H-M*G)/(N-2)):PRINT USING "#.#####^";"S.E. EST =";S
170 PRINT "SLOPE =";M:PRINT "INTERCEPT=";D
180 PRINT "  FORECASTING FOLLOWS"
190 INPUT "INDEX ?";X:Y=M*X+D:PRINT "FORECAST =";Y:GOTO 190
200 GOTO 165
