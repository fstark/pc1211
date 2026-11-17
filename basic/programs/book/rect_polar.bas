# Rectangular to Polar, p.245
# mode RAD
# steps 66
10 "RP"INPUT"X?",X,"Y?",Y
20 R=√(XX+YY):A=ACS(X/R):A=A*SGN Y+A*(Y=0):PRINT R,A:GOTO 1
#
#> RP
#? 3
#? 4
#= 5. 0.927295218
