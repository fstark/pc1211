# Calendar - Date, p.13
# uses cal_dj.bas cal_jd.bas
# steps 454
10 "DATE"INPUT"MONTH?",M,"DAY?",D,"YEAR?",Y:GOSUB "DJ":GOTO 30
20 INPUT"AST JULIAN #?",J:GOSUB "JD"
30 PRINT"M.D.Y. = ";M;D;Y:PRINT"AST JULIAN #= ";J
40 PRINT"WEEKDAY (0=SU 6=SA) IS ";W:GOTO 1
#
#> DATE
#? 7
#? 4
#? 1776
#= M. D. Y.=7.4.1776.
#= AST JULIAN #= 2369916.
#= WEEKDAY (0=SU 6=SA) IS 4
