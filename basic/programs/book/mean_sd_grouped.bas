# Mean and Standard Deviation - Grouped Data, p.177
# steps 112
10 "MSDG"CLEAR
20 INPUT"X?",X,"FREQ?",F:A=A+F:B=B+FX:C=C+FXX:GOTO 20
30 M=B/A:S=√((C-BB/A)/(A-1))
40 PRINT"MEAN= ";M:PRINT"S.D.= ";S:GOTO 1
#
#> MSDG
#? 10
#? 4
#? 20
#? 5
#? 30
#? 5
#?
#= MEAN= 20.71428571
#= S.D.=8.287419302
