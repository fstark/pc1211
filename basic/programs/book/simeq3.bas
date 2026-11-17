# Simultaneous Equations-Size Three, p.251
# steps 208
10 "SE3"FOR I=1 TO 3:BEEP 1:PAUSE"EQ # ";I:FOR J=1 TO 4:INPUT A(4I+J+10):NEXT J:NEXT I
20 D=OTY+PUW+QSX-QTW-PSY-OUX:A=(RTY+PUZ+QVX-QTZ-PVY-RUX)/D
30 B=(OVY+RUW+QSZ-QVW-RSY-OUZ)/D:C=(OTZ+PVW+RSX-RTW-PSZ-OVX)/D
40 PRINT"1)= ";A:PRINT"2)= ";B:PRINT"3)= ";C:GOTO 1
#
#> SE3
#= EQ # 1.
#? 3
#? 2
#? -4
#? 7
#= EQ # 2.
#? 1
#? -3
#? 2
#? 5
#= EQ # 3.
# erratum: the book shows EQ # 3; the other two show the point
#? 0
#? 1
#? 5
#? 20
#= 1)= 5.369230769
#= 2)= 2.461538462
# erratum: the book shows 2)= 2.4615384562; eleven digits cannot be displayed
#= 3)= 3.507692308
# erratum: the book shows 3) 3.507692308; the listing prints "3)= "
