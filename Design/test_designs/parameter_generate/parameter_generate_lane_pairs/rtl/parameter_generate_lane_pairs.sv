// GROUPS must be at least 1.
module parameter_generate_lane_pairs #(
    parameter integer GROUPS = 4
) (
    input  wire [2*GROUPS-1:0] data,
    output wire [GROUPS-1:0]   paired
);
    for (genvar group_index = 0; group_index < GROUPS; group_index++) begin : g_pair
        assign paired[group_index] = data[2*group_index] ^ data[2*group_index+1];
    end
endmodule
