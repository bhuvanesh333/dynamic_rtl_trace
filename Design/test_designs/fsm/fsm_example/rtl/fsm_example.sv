module fsm_example (
    input  logic clk, reset, start, finish,
    output logic busy
);
    typedef enum logic {IDLE, ACTIVE} state_t;
    state_t state, next_state;

    always_ff @(posedge clk) begin
        if (reset)
            state <= IDLE;
        else
            state <= next_state;
    end

    always_comb begin
        next_state = state;
        case (state)
            IDLE:    if (start)  next_state = ACTIVE;
            ACTIVE:  if (finish) next_state = IDLE;
            default: next_state = IDLE;
        endcase
    end

    assign busy = (state == ACTIVE);
endmodule
