# Decimal to Fraction Conversion, p.57
# etc
# steps 130
10 "DF"INPUT X:A=INT X:B=1:C=X-A:D=0:E=1:F=1:G=0
20 H=AF+D:I=AG+E:Y=H/I-X:PRINT H;"/";I:PRINT"ERR= ";Y
30 A=INT(B/C):J=C:C=B-AC:B=J:D=F:F=H:E=G:G=I:GOTO 20
#
#> DF
#? π
#= 3. / 1.
#= ERR= -0.141592654
#= 22. / 7.
#= ERR= 1.26448885E-03
#= 333. / 106.
#= ERR= -8.322004E-05
#= 355. / 113.
#= ERR= 2.6635E-07
