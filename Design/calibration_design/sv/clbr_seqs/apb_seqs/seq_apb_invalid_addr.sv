/* -------------------------------------------------------------------
 * File       : seq_apb_invalid_addr.sv
 * Author     : Team A
 * Description: apb sequence for generating scenarios to verify APB
 * Contains   :- seq_apb_invalid_addr class definition
		           - new constructor	
			         - body method
 * ------------------------------------------------------------------- */

 `ifndef SEQ_APB_INVALID_ADDR
 `define SEQ_APB_INVALID_ADDR

class seq_apb_invalid_addr extends clbr_apb_base_seq;
  `uvm_object_utils(seq_apb_invalid_addr)

  // constructor
  // -------------------------------------------------------------------
  function new(string name = "seq_apb_invalid_addr");
    super.new(name);
  endfunction
  // -------------------------------------------------------------------


  // body
  // -------------------------------------------------------------------
  task body();
    //`uvm_do_with(req, {paddr == 'h4000; pwrite == 1; pwdata == 1000;})
    // write invalid address
    $display("writing invalid regs=[==========================================]");
    ral_model.invalid_reg.write(ral_status, 32'h12345678);
    // read invalid address
    ral_model.invalid_reg.read(ral_status, value);
  endtask: body
    // -------------------------------------------------------------------

endclass
`endif //SEQ_APB_INVALID_ADDR