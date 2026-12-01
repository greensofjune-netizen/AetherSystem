MODULE EngineBridge

    ! REFERENCE ONLY. This module intentionally contains no MoveL, MoveJ,
    ! SocketAccept, SocketReceive, or other physical/network execution.
    ! Validate it with ABB RobotStudio and the exact robot option set before
    ! adapting it. Tool, work object, payload, singularities, speed, zone,
    ! safeguarding, and controller safety configuration are not represented.

    CONST string EXPECTED_FORMAT := "[X,Y,Z,RX,RY,RZ,VELOCITY]";
    VAR bool reference_only;

    PROC Main()
        reference_only := TRUE;
        TPWrite "EngineBridge reference loaded; physical actuation is disabled.";
    ENDPROC

ENDMODULE
