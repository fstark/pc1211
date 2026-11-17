# Plotting-Three Dimensions, p.209
# steps 115
10 "3D"INPUT"ROTATION ANGLE?",R,"TILT ANGLE?",T
20 INPUT"X?",X,"Y?",Y,"Z?",Z:A=X*COS R-Y*SIN R:B=Z*COS T-(X*SIN R+Y*COS R)*SIN T:PRINT A,B:GOTO 20
30 GOTO 1
#
#> 3D
#? 27
#? 17
#? 0
#? 0
#? 0
#= 0. 0.
#? 0
#? 0
#? 1
#= 0. .956304756
#? 0
#? 1
#? 0
#= -.45399 -.260505
#? 1
#? 0
#? 0
#= .891006 -.132733
#? 0
#? 1
#? 1
#= -.45399 .695799
#? 1
#? 1
#? 0
#= .437016 -.393239
#? 1
#? 0
#? 1
#= .891006 .82357
#? 1
#? 1
#? 1
#= .437016 .563065
#?
