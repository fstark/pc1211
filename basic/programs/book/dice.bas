# Dice Thrower, p.65
# seed
# steps 62
10 "DICE"GOSUB"R":A=1+INT 6R:GOSUB"R":PRINT 1+INT 6R;A:GOTO 10
20 "R"R=π+983R:R=R-INT R:RETURN
#
# The book types DICE at >>> and ends with ON/BREAK (BREAK AT 10). It is
# not typed here: the program never waits for INPUT, so the run would not end.
# The rolls depend on R left over from before (not CLEARed).
#= 2.1.
#= 2.5.
#= 1.4.
#= 1.1.
#= 6.3.
#= 4.2.
