# Polygon Area by Walkaround, p.225
# steps 124
10 "PW"S=0:INPUT"FIRST X?",T,"FIRST Y?",U:V=T:W=U
20 INPUT"NEXT X?",X,"NEXT Y?",Y:S=S+VY-XW:V=X:W=Y:GOTO 20
30 PRINT ABS((S+XU-TY)/2);" =AREA":GOTO 1
#
#> PW
#? .5
#? 4
#? 8
#? 2
#? 4.5
#? -1.5
#? 1
#? 1
#? .5
#? -2
#? -1.5
#? .5
#?
#= 28.75 =AREA
