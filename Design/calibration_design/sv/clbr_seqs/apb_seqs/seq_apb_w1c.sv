/* -------------------------------------------------------------------
 * File       : seq_apb_w1c.sv
 * Author     : Team A
 * Description: apb sequence for generating scenarios to verify APB
 * Contains   : - seq_apb_w1c class definition
		        - new constructor	
			    - body method
 * ------------------------------------------------------------------- */

 `ifndef SEQ_APB_W1C
 `define SEQ_APB_W1C
class seq_apb_w1c extends clbr_apb_base_seq;
    `uvm_object_utils(seq_apb_w1c)
    
    bit r1c;

    // constructor method
    // -------------------------------------------------------------------
    function new(string name = "");
        super.new(name);
    endfunction: new
    // -------------------------------------------------------------------



    // body method
    // -------------------------------------------------------------------
    task body();
      if(!r1c)begin
        `FLD_FATAL_INTERRUPT.set(32'h11111111);
        `REG_FATAL_INTERRUPT.update(ral_status);
         void'(`REG_FATAL_INTERRUPT.predict(32'h0));
        `REG_FATAL_INTERRUPT.mirror(ral_status,UVM_CHECK);
         assert(ral_status == UVM_IS_OK);
   
        `FLD_INTERRUPT_MASK_NON_FATAL.set(32'h11111111);
        `REG_INTERRUPT_MASK_NON_FATAL.update(ral_status);
         void'(`REG_INTERRUPT_MASK_NON_FATAL.predict(32'hFF0000FF));
        `REG_INTERRUPT_MASK_NON_FATAL.mirror(ral_status,UVM_CHECK);
         assert(ral_status == UVM_IS_OK);
   
   
        `FLD_NON_FATAL_INTERRUPT.set(32'h11111111);
        `REG_NON_FATAL_INTERRUPT.update(ral_status);
         void'(`REG_NON_FATAL_INTERRUPT.predict(32'h0));
        `REG_NON_FATAL_INTERRUPT.mirror(ral_status,UVM_CHECK);
         assert(ral_status == UVM_IS_OK);
       end else begin
         
       end

    endtask: body
    // -------------------------------------------------------------------

endclass: seq_apb_w1c
`endif //SEQ_APB_W1C