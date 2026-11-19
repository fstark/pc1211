# Quadratic Equations, p.233
# steps 154, 153 here
10 "QE"INPUT"AX^2+BX+C=0 A?",A,"B?",B,"C?",C
20 D=(BB-4AC)/4/AA:E=-B/2/A:F=√ABS D
# erratum: the book prints S=E-F,: and its 154 steps count the comma; error 1 on the real machine (BC29)
30 IF D LET S=E-F:PRINT E+F,S:GOTO 1
40 PRINT"COMPLEX RESULT FOLLOWS":PRINT" REAL= ";E:PRINT"+/-(I) = ";F:GOTO 1
#
#> QE
#? 1
#? 4
#? 3
#= -1. -3.
#> QE
#? 1
#? 2
#? 3
#= COMPLEX RESULT FOLLOWS
#= REAL= -1.
#= + / - (I) = 1.414213562
