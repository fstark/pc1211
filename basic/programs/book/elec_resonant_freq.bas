# Electronics-Resonant Frequency, p.91
# steps 133
10 "FLC"INPUT"F?",F,"L?",L,"C?",C
20 IF F=0 LET F=1/(2π*√LC):PRINT"F= ";F
30 IF L=0 LET L=1/4ππFFC:PRINT"L= ";L
40 IF C=0 LET C=1/4ππFFL:PRINT"C= ";C
50 X=2πFL:PRINT"X= ";X:GOTO 1
#
#> FLC
#? 0
#? .088
#? ᴇ-6
#= F= 536.5112037
#= X= 296.6479395
