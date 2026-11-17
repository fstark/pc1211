# Curve Fit - Linear, p.49
# steps 188
10 "CFL"CLEAR
20 BEEP 1:INPUT"X?",X,"Y?",Y:C=C+X:D=D+XX:E=E+Y:F=F+YY:G=G+XY:I=I+1:GOTO 20
30 J=GI-CE:B=J/(DI-CC):A=(E-BC)/I:R=BJ/(FI-EE)
40 PRINT"Y=A+BX":PRINT"A= ";A:PRINT"B= ";B:PRINT"R^2= ";R
50 INPUT"NEW X?",X:PRINT A+BX:GOTO 50
60 GOTO 1
#
#> CFL
#? 1
#? 1
#? 2
#? 1.9
#? 3
#? 3.1
#?
#= Y=A+BX
#= A= -0.1
#= B= 1.05
#= R^2= .9932432432
#? 4
#= 4.1
#?
