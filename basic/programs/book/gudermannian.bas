# Gudermannian Function and Inverse, p.135
# mode RAD
# steps 49
10 "GD"INPUT X:PRINT 2*ATN EXP X-2*ATN 1:GOTO 1
20 "IGD"INPUT X:PRINT LN TAN(ATN 1+X/2):GOTO 1
#
#> GD
#? 2
#= 1.301760336
#> IGD
#? 1
#= 1.226191171
