# Means - Arithmetic, Geometric, and Harmonic, p.181
# steps 127
10 "MNS"CLEAR:C=1
20 INPUT"X?",X:A=A+1:B=B+X:C=CX:D=D+1/X:GOTO 20
30 B=B/A:C=C^(1/A):D=A/D:PRINT"ARTH MN= ";B
40 PRINT"GEOM MN= ";C:PRINT"HRMNC MN= ";D:GOTO 1
#
#> MNS
#? 7
#? 9
#? 12
#? 15
#? 17
#?
#= ARTH MN= 12.
#= GEOM MN= 11.40282332
#= HRMNC MN= 10.80399475
