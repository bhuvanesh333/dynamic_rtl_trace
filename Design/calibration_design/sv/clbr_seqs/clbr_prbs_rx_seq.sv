/* -------------------------------------------------------------------
 * File       : clbr_prbs_rx_seq.sv
 * Author     : Team A
 * Description: apb sequence for generating scenarios to verify PRBS
 * ------------------------------------------------------------------- */

 `ifndef CLBR_PRBS_RX_SEQ
 `define CLBR_PRBS_RX_SEQ
class clbr_prbs_rx_seq extends uvm_sequence #(clbr_prbs_rx_seq_item);

  `uvm_object_utils(clbr_prbs_rx_seq)

  rand bit [1:0 ] prbs_type;
  rand int        num_words;
  rand bit        inject_error;
  bit      [30:0] lfsr;

  function new(string name="clbr_prbs_rx_seq");
    super.new(name);
  endfunction: new

  function void init_lfsr();
    lfsr = 31'h55A_A55A;
  endfunction: init_lfsr


  function bit get_feedback();
    case(prbs_type)
      2'b00: return lfsr[6]  ^ lfsr[5];   // PRBS7
      2'b01: return lfsr[14] ^ lfsr[13];  // PRBS15
      2'b10: return lfsr[22] ^ lfsr[17];  // PRBS23
      2'b11: return lfsr[30] ^ lfsr[27];  // PRBS31
      default: return lfsr[6] ^ lfsr[5];
    endcase
  endfunction


  function bit [31:0] next_prbs_word();
    bit fb;
    fb   = get_feedback();
    lfsr = {lfsr[29:0], fb};
    return {1'b0, lfsr};
  endfunction


  task body();
    clbr_prbs_rx_seq_item item;
    init_lfsr();
    repeat(num_words) begin
      if(!inject_error)
        `uvm_do_with(item, {prbs_rx_valid == 1; prbs_rx_data == next_prbs_word();})
      else
        `uvm_do_with(item, {prbs_rx_valid == 1; prbs_rx_data == next_prbs_word() + 1;})
    end
  endtask
endclass: clbr_prbs_rx_seq
`endif