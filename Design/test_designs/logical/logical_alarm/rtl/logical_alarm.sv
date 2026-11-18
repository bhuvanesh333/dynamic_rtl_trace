module logical_alarm (
    input  wire armed, door_open, window_open, bypass,
    output wire alarm
);
    assign alarm = armed && !bypass && (door_open || window_open);
endmodule
