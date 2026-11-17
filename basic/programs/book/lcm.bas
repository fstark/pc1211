# Least Common Multiple, p.163
# steps 75
10 "LCM"INPUT X,Y:A=X:B=Y
20 Z=X-Y*INT(X/Y):X=Y:Y=Z:IF Z THEN 20
30 Z=ABS(AB/X):PRINT"LCM= ";Z:GOTO 1
#
#> LCM
#? 51
#? 119
#= LCM= 357.
