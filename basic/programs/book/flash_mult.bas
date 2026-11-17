# Flash Cards - Multiplication Table, p.107
# seed
# steps 227
10 "MT"H=0:N=10:INPUT"LARGEST NUMBER?",N
20 FOR Z=1 TO 20:GOSUB 80:A=B:GOSUB 80
30 PAUSE A;" * ";B:INPUT Q:GOTO 50
40 GOTO 30
50 IF Q=AB PAUSE" YES !!!":H=H+1:GOTO 70
60 BEEP 3:C=AB:FOR Y=1 TO 5:PAUSE A;"*";B;"=";C;"!!!":NEXT Y
70 NEXT Z:S=5H:BEEP 5:PRINT"YOUR SCORE IS ";S;"%":GOTO 1
80 R=π+997R:R=R-INT R:B=1+INT (N-RRN):RETURN
#
#> MT
#? 10
#= 8. * 5.
#? 40
#= YES !!!
#= 2. * 8.
#?
#= 2. * 8.
#? 17
#= 2. * 8. =16.!!!
#= 2. * 8. =16.!!!
#= 2. * 8. =16.!!!
#= 2. * 8. =16.!!!
#= 2. * 8. =16.!!!
#= 6. *10.
#? 60
#= YES !!!
