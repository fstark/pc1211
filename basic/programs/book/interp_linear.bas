# Interpolation - Linear, p.161
# steps 113
10 "LI"INPUT"X1?",A,"Y1?",B,"X2?",C,"Y2?",D
20 INPUT"X?",X:Y=(D-B)*(X-A)/(C-A):GOTO 40
30 INPUT"Y?",Y:X=(C-A)*(Y-B)/(D-B)
40 PRINT X,Y:GOTO 1
#
#> LI
#? -1
#? 1
#? 3
#? 9
#? 2.3
#= 2.3 6.6
