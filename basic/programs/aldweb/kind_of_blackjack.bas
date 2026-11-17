# Kind Of Blackjack, Laurent Duveau (aldweb), 2026, for the 15th BASIC 10
# Liner Contest (PUR-80). Copyleft, attribution appreciated.
# https://bunsen.itch.io/kind-of-blackjack-sharp-pc-1211-by-aldweb
# steps 438 (per line: 47 34 62 69 54 54 26 24 30 38)
# run
1 PAUSE "WAIT...":FOR X=1 TO 22:A(X)=0:NEXT X:W=10:X=1:Q=1:GOTO 3
2 Z=221Z+.2113:Z=Z-INT Z:V=INT(9Z)+1:RETURN
3 GOSUB 2:A(X)=VQ:GOSUB 2:Y=X+7:A(Y)=V*(S<21)*(((S<=R)+(S<17))>0):USING "##."
4 R=R+A(X):T=W*(W*(W*(W*(W*(WA+B)+C)+D)+E)+F)+G+R/100:BEEP 1:PAUSE "TURN #";X
5 S=S+A(Y):U=W*(W*(W*(W*(W*(WH+I)+J)+K)+L)+M)+N+S/100
6 PRINT "YOU PICK";A(X);" I PICK";A(Y):USING "########.##":PRINT T,U
7 IF (R>21)+(S>21)+(X=7) GOTO 10
8 Q=0:INPUT "CARD (0/1)? ";Q
9 Q=INT Q:IF (Q>-1)*(Q<2) LET X=X+1:GOTO 3
10 USING "###":BEEP 2:PRINT "GAME OVER:";R;" <>";S:END
