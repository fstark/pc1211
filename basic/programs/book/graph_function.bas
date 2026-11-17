# Graphing Helper - Plotting a Function, p.131
# steps 118
10 "FUN"INPUT"X?",X:GOSUB"FX":PRINT X,Y:GOTO 10
20 INPUT"A?",A,"B?",B,"INC?",C:FOR D=0 TO (B-A)/C:X=A+CD:GOSUB"FX":PRINT X,Y:NEXT D:GOTO 10
30 GOTO 1
900 "FX"Y=3XX-2X+7:RETURN
#
#> FUN
#? -2
#= -2. 23.
#? 0
#= 0. 7.
#?
#? 0
#? 2
#? .2
#= 0. 7.
#= 0.2 6.72
#= 0.4 6.68
#= 0.6 6.88
#= 0.8 7.32
#= 1. 8.
#= 1.2 8.92
#= 1.4 10.08
#= 1.6 11.48
#= 1.8 13.12
#= 2. 15.
#?
#?
