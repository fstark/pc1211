# Simultaneous Equations-Flexible Size, p.253
# steps 457
10 "SIEQ"INPUT"# EQUATIONS?",A:A(AA+A+7)=0:FOR F=1 TO A:FOR E=1 TO A+1
20 INPUT A(FA+F+E-A+6):NEXT E:NEXT F:GOTO 50
30 D$=" COEF#":IF E=A+1 LET D$=" CONST"
40 PAUSE"EQ #";F;D$;E:GOTO 20
50 FOR F=1 TO A:E=F
60 IF ABS A(EA+E+F-A+6) GOTO 90
70 E=E+1:IF E<=A THEN 60
80 PRINT"UNSOLVABLE":GOTO 1
90 FOR G=1 TO A+1:B=FA+F+G-A+6:C=EA+E+G-A+6:D=A(B):A(B)=A(C):A(C)=D:NEXT G
100 B=A(FA+2F-A+6):FOR G=1 TO A+1:C=FA+F+G-A+6:A(C)=A(C)/B:NEXT G
110 FOR E=1 TO A:IF E=F THEN 130
120 B=A(EA+E+F-A+6):FOR G=1 TO A+1:C=EA+E+G-A+6:A(C)=A(C)-BA(FA+F+G-A+6):NEXT G
130 NEXT E:NEXT F:BEEP 1:FOR E=1 TO A:B=A(EA+E+7)
140 PRINT E;")= ";B:NEXT E:GOTO 1
#
#> SIEQ
#? 4
#? 1
#? 1
#? 1
#? 1
#? 18
#?
#= EQ #2. COEF#1.
#? 1
#? 5
#? 10
#? 25
#?
#= EQ #2. CONST5.
#? 223
#? 0
#? 5
#? 10
#? 0
#? 70
#? 0
#? 0
#? 10
#? 25
#? 200
#= 1.) = 3.
#= 2.) = 4.
#= 3.) = 5.
#= 4.) = 6.
