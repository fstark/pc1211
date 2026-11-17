# Mean and Standard Deviation - Ungrouped Data, p.179
# steps 99
10 "MSD"CLEAR
20 INPUT"X?",X:A=A+1:B=B+X:C=C+XX:GOTO 20
30 M=B/A:S=√((C-BB/A)/(A-1))
40 PRINT"MEAN= ";M:PRINT"S.D.= ";S:GOTO 1
#
#> MSD
#? 10
#? 20
#? 30
#? 35
#?
#= MEAN= 23.75
#= S.D.=11.08677891
