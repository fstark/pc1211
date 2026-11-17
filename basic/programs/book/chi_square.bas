# Chi-Square, p.25
# steps 76
10 "CHI"CLEAR
20 INPUT"OBS FREQ?",X,"EXP FREQ?",E:A=A+XX/E-2X+E:GOTO 20
30 PRINT"CHI^2= ";A:GOTO 1
#
#> CHI
#? 6
#? 10
#? 12
#? 10
#? 15
#? 10
#?
#= CHI^2= 4.5
