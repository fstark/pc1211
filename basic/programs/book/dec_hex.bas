# Number Conversions-Decimal to Hexadecimal, p.195
# steps 88
10 "DH"INPUT"DEC?",D:B=0:A=D:C=1
20 E=D/16:D=INT E:F=E-D:B=B+16FC:C=100C:IF D THEN 20
30 PRINT A;"=(16)";B:GOTO 1
#
#> DH
#? 18
#= 18.=(16)102.
#> DH
#? 123
#= 123.=(16)711.
