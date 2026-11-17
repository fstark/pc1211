# Curve Fit - Logarithmic, p.51
# steps 200
10 "CFLN"CLEAR
20 BEEP 1:INPUT"X?",X,"Y?",Y:X=LN X:C=C+X:D=D+XX:E=E+Y:F=F+YY:G=G+XY:I=I+1:GOTO 20
30 J=GI-CE:B=J/(DI-CC):A=(E-BC)/I:R=BJ/(FI-EE)
40 PRINT"Y=A+B*LN X":PRINT"A= ";A:PRINT"B= ";B:PRINT"R^2= ";R
50 INPUT"NEW X?",X:PRINT A+B*LN X:GOTO 50
60 GOTO 1
#
#> CFLN
#? 1
#? 5
#? 2
#? 7.8
#? 3
#? 9.4
#? 4
#? 10
#?
#= Y=A+B*LN X
#= A= 5.109167233
#= B= 3.701425997
#= R^2= .9909435456
#? 5
#= 11.06638256
#?
