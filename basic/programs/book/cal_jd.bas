# Calendar subroutine JD, p.19: Julian day J to M, D, Y
# uses cal_dj.bas
# steps 303
950 "JD"G=J:Y=INT((J-1721061)/365.25+1):M=1:D=1
955 GOSUB "DJ":IF J>G LET Y=Y-1:GOTO 955
960 M=INT((G-J)/29+1)
965 GOSUB "DJ":IF J>G LET M=M-1:GOTO 965
970 D=G-J+1:GOTO "DJ"
