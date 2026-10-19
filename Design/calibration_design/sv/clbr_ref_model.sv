/* -------------------------------------------------------------------
 * File       : clbr_ref_model.sv
 * Author     : Team A
 * Description: PRBS reference model for generating and checking PRBS patterns
 * Contains   : - prbs_ref_model class definition
          - new method for initialization
        - reset method to initialize the model
        - get_feedback method to calculate feedback based on PRBS type
        - step_tx method to generate next PRBS value and manage TX state
        - step_rx method to check received PRBS value against expected and count errors
 * ------------------------------------------------------------------- */


`ifndef CLBR_REF_MODEL
`define CLBR_REF_MODEL

class clbr_ref_model extends uvm_object;
  `uvm_object_utils(clbr_ref_model)

  // configuration
  // ------------------------------------------------------------
  bit [1:0]  prbs_sel;   // 0:PRBS7 1:PRBS15 2:PRBS23 3:PRBS31
  bit        tx_en;
  bit        rx_en;

  // LFSR variables
  bit [30:0] tx_lfsr;
  bit [30:0] rx_lfsr;

  // counters
  bit [31:0] rx_rcv_count;
  bit [31:0] rx_err_count;
  bit [31:0] bit_errors;

  // alignment flags
  bit first_tx;
  bit first_rx;


  // constructor
  // -------------------------------------------------------------------
  function new(string name="clbr_ref_model");
    super.new(name);
    reset();
  endfunction : new


  // reset model
  // ------------------------------------------------------------
  function void reset();
    // same seed as RTL
    tx_lfsr = 31'h55A_A55A;
    rx_lfsr = 31'h55A_A55A;

    rx_rcv_count = 0;
    rx_err_count = 0;
    bit_errors   = 0;

    first_tx = 1;
    first_rx = 1;
  endfunction : reset


  // ------------------------------------------------------------
  // feedback calculation
  // ------------------------------------------------------------
  function bit get_feedback(bit [30:0] lfsr);
    case(prbs_sel)
      2'b00: return lfsr[6]  ^ lfsr[5];   // PRBS7
      2'b01: return lfsr[14] ^ lfsr[13];  // PRBS15
      2'b10: return lfsr[22] ^ lfsr[17];  // PRBS23
      2'b11: return lfsr[30] ^ lfsr[27];  // PRBS31
      default: return lfsr[6] ^ lfsr[5];
    endcase
  endfunction : get_feedback


  // TX model
  // ------------------------------------------------------------
  function void step_tx(output bit [31:0] tx_data);
    bit fb;

    // first value = seed
    if(first_tx) begin
      tx_data  = {1'b0, tx_lfsr};
      first_tx = 0;
    end
    else begin
      fb      = get_feedback(tx_lfsr);
      tx_lfsr = {tx_lfsr[29:0], fb};
      tx_data = {1'b0, tx_lfsr};
    end
  endfunction : step_tx


  // RX model
  // ------------------------------------------------------------
  function void step_rx(input  bit [31:0] rx_data, output bit [31:0] exp_data);
    bit fb;
    bit [30:0] next_lfsr;
    bit [31:0] err_vec;

    bit_errors = 0;
    // first value = seed
    if(first_rx) begin
      exp_data = {1'b0, rx_lfsr};
      first_rx = 0;
    end
    else begin
      fb        = get_feedback(rx_lfsr);
      next_lfsr = {rx_lfsr[29:0], fb};
      exp_data  = {1'b0, next_lfsr};
      rx_lfsr   = next_lfsr;
    end


    // bit error calculation
    // --------------------------------------------------------
    err_vec = rx_data ^ exp_data;

    foreach(err_vec[i])
      bit_errors += err_vec[i];


    // counters
    // --------------------------------------------------------
    if(rx_rcv_count != 32'hFFFF_FFFF)
      rx_rcv_count++;
    if(bit_errors != 0) begin
      if(rx_err_count >= (32'hFFFF_FFFF - bit_errors))
        rx_err_count = 32'hFFFF_FFFF;
      else
        rx_err_count += bit_errors;
    end
  endfunction : step_rx
endclass: clbr_ref_model

`endif