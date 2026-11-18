module fsm_request_ack (
    input  logic clk, reset, request, ready,
    output logic acknowledge
);
    typedef enum logic [1:0] {IDLE, WAIT_READY, ACK} state_t;
    state_t state;

    always_ff @(posedge clk) begin
        if (reset)
            state <= IDLE;
        else begin
            case (state)
                IDLE:       if (request) state <= WAIT_READY;
                WAIT_READY: if (ready)   state <= ACK;
                ACK:        if (!request) state <= IDLE;
                default: state <= IDLE;
            endcase
        end
    end

    assign acknowledge = (state == ACK);
endmodule
